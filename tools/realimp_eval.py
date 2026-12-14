"""Evaluate a real-import replay (tools/realimp_run.sh): per book and field the REPLAY result (original state + everything written into the
fake ABS, patches.jsonl) against the EXPECTED (current, known-good) state from dataset.json.

Every diff is 'needs review' - it can be a replay bug OR a still-wrong live value. Direction labels:
  kept_original    replay == original != expected: the replay did not change what live changed (old code / hand fix / replay limitation)
  replay_changed   replay != original == expected: the replay changes what live left alone (new behaviour - better or a new bug)
  both_differ      original, replay and expected all differ
Clusters = field + direction + a short pattern (genres: per genre +G = only in the replay, -G = only expected).
Usage (abs_ratings image, repo at /src, data at /r):
  python -I tools/realimp_eval.py /r/runs/<run> [--dataset /r/dataset.json] [--complete-keys keys.txt] [--md report.md] [--json out.json]
         [--tsv diffs.tsv] [--examples 3] [--top 40]
  --complete-keys  books whose Audible / Hardcover answers were fully recorded (the record run's chunks): counted separately, the other
                   books replay with missing answers (HTTP 599 = source down) and mostly show replay limitations.
  --max-chunk-misses N  F681 (f680: the record run stopped at its Hardcover budget in chunk_021, chunks 022/023 were never recorded -
                   40 books replayed on HTTP 599 answers looked like 'never processed'): books of a chunk with more than N missed requests
                   (chunk_NNN/_misses.jsonl) are left out of every count and listed as excluded."""
import argparse, collections, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from realimp_items import CMP_FIELDS, flat


def norm(f, v):
    if f == 'genres': return sorted(str(x).strip() for x in v or [])
    if isinstance(v, str): return re.sub(r'\s+', ' ', v).strip() or None
    if isinstance(v, list): return [norm(f, x) if not isinstance(x, list) else [str(y).strip() if y is not None else None for y in x] for x in v]
    return v


def excluded_keys(run, max_misses):
    """F681: keys of the books in chunks whose replay missed more than max_misses recorded answers."""
    out = set()
    for kf in sorted(glob.glob(os.path.join(run, 'chunk_*_keys.txt'))):
        mf = kf[:-len('_keys.txt')] + '/_misses.jsonl'
        n = sum(1 for ln in open(mf, encoding='utf-8') if ln.strip()) if os.path.exists(mf) else 0
        if n > max_misses: out.update(x for x in open(kf, encoding='utf-8').read().split() if x)
    return out


def load_replay(run):
    """{key: final flat metadata} of every replayed book + {key: status}."""
    out, status = {}, {}
    for cf in sorted(glob.glob(os.path.join(run, 'chunk_[0-9][0-9][0-9].json'))):
        c = os.path.splitext(os.path.basename(cf))[0]; ch = json.load(open(cf, encoding='utf-8'))
        md = {iid: dict(it['media']['metadata']) for iid, it in ch['items'].items()}
        lib = {iid: it['libraryId'] for iid, it in ch['items'].items()}
        pp = os.path.join(run, c, 'patches.jsonl')
        if os.path.exists(pp):
            for l in open(pp, encoding='utf-8'):
                if not l.strip(): continue
                e = json.loads(l)
                if e.get('kind') == 'media' and e.get('item') in md: md[e['item']].update((e.get('body') or {}).get('metadata') or {})
        res = {}
        rp = os.path.join(run, c, 'results.json')
        if os.path.exists(rp): res = json.load(open(rp, encoding='utf-8'))
        for iid, m in md.items():
            k = f"{lib[iid]}_{iid}"; out[k] = flat(m); status[k] = (res.get(k) or {}).get('status') or 'no result'
    return out, status


def pattern(f, o, r, x):
    if f == 'genres':
        rs, xs = set(r or []), set(x or [])
        return [f"+{g}" for g in sorted(rs - xs)] + [f"-{g}" for g in sorted(xs - rs)]
    if f in ('authors', 'narrators'):
        if sorted(r or []) == sorted(x or []): return ['order']
        return (['replay has extra'] if set(r or []) - set(x or []) else []) + (['replay misses'] if set(x or []) - set(r or []) else [])
    if f == 'series':
        if not r: return ['replay none']
        if not x: return ['expected none']
        if [s[0] for s in r] == [s[0] for s in x]: return ['sequence differs']
        return ['name differs']
    if f == 'publishedYear':
        if not r or not x: return ['replay none' if not r else 'expected none']
        return ['replay not a year' if not re.fullmatch(r'\d{4}', str(r)) else 'year differs']
    if f in ('title', 'subtitle'):
        if not r: return ['replay empty']
        if not x: return ['expected empty']
        rl, xl = r.lower(), x.lower()
        if rl == xl: return ['case']
        if xl in rl: return ['replay longer']
        if rl in xl: return ['replay shorter']
        return ['other text']
    if f == 'asin':
        if not r or not x: return ['replay none' if not r else 'expected none']
        return ['replay not an ASIN' if not re.fullmatch(r'B0[0-9A-Z]{8}|\d{9}[\dX]', r) else 'different ASIN']
    return [f"{r!s:.40} vs {x!s:.40}"]  # language, publisher: the value pair is the pattern


def evaluate(ds, rep, status, complete=None):
    diffs = []
    for k, b in ds.items():
        if k not in rep: continue
        o, r, x = b['original'], rep[k], b['expected']
        for f in CMP_FIELDS:
            on, rn, xn = norm(f, o[f]), norm(f, r[f]), norm(f, x[f])
            if rn == xn: continue
            d = 'kept_original' if rn == on else 'replay_changed' if xn == on else 'both_differ'
            for p in pattern(f, on, rn, xn):
                diffs.append({'key': k, 'asin': x.get('asin') or o.get('asin'), 'title': x.get('title') or o.get('title'), 'field': f, 'dir': d,
                              'pattern': p, 'original': o[f], 'replay': r[f], 'expected': x[f], 'gold': b['gold'], 'status': status.get(k),
                              'complete': (k in complete) if complete is not None else None, 'library': b.get('library_name')})
    return diffs


def summary(ds, rep, diffs, complete):
    books = [k for k in ds if k in rep]
    groups = {'all': books, 'gold': [k for k in books if ds[k]['gold']]}
    if complete is not None:
        groups['complete recordings'] = [k for k in books if k in complete]
        groups['partial recordings'] = [k for k in books if k not in complete]
    rows = []
    for g, ks in groups.items():
        ks_ = set(ks); dd = [d for d in diffs if d['key'] in ks_]
        per = {f: len({d['key'] for d in dd if d['field'] == f}) for f in CMP_FIELDS}
        rows.append((g, len(ks), len({d['key'] for d in dd}), per))
    return rows


def fmt(v):
    if isinstance(v, list): return '; '.join(fmt(x) for x in v) if v and not all(isinstance(x, str) for x in v) else ', '.join(v) if v else '∅'
    return '∅' if v in (None, '') else str(v)


def report_md(run, ds, rep, diffs, rows, n_ex, top, complete):
    L = [f"# Real-import replay: {os.path.basename(run.rstrip('/'))}", '',
         f"Dataset {len(ds)} books, replayed {len(rep)}. Every diff below **needs review** (replay bug OR still-wrong live value).", '',
         '| group | books | books with a diff | ' + ' | '.join(CMP_FIELDS) + ' |', '|' + '---|' * (3 + len(CMP_FIELDS))]
    for g, n, nd, per in rows:
        L.append(f"| {g} | {n} | {nd} ({100 * nd / max(n, 1):.1f} %) | " + ' | '.join(str(per[f]) for f in CMP_FIELDS) + ' |')
    cl = collections.defaultdict(list)
    for d in diffs: cl[(d['field'], d['dir'], d['pattern'])].append(d)
    L += ['', f"## Top {top} clusters (field / direction / pattern: books, gold)", '']
    for (f, dr, p), ds_ in sorted(cl.items(), key=lambda kv: -len(kv[1]))[:top]:
        L.append(f"### {f} / {dr} / {p}: {len(ds_)} (gold {sum(d['gold'] for d in ds_)}"
                 + (f", complete {sum(bool(d['complete']) for d in ds_)}" if complete is not None else '') + ')')
        for d in ds_[:n_ex]:
            L.append(f"- {d['asin']} *{(d['title'] or '')[:60]}*: {fmt(d['original'])[:90]} → replay {fmt(d['replay'])[:90]} | expected {fmt(d['expected'])[:90]}")
        L.append('')
    return '\n'.join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run'); ap.add_argument('--dataset', default=''); ap.add_argument('--complete-keys', default='')
    ap.add_argument('--md', default=''); ap.add_argument('--json', default=''); ap.add_argument('--tsv', default='')
    ap.add_argument('--examples', type=int, default=3); ap.add_argument('--top', type=int, default=40)
    ap.add_argument('--max-chunk-misses', type=int, default=-1)
    a = ap.parse_args()
    ds = json.load(open(a.dataset or os.path.join(a.run, '..', '..', 'dataset.json'), encoding='utf-8'))
    rep, status = load_replay(a.run)
    if a.max_chunk_misses >= 0:
        bad_ = excluded_keys(a.run, a.max_chunk_misses)
        rep = {k: v for k, v in rep.items() if k not in bad_}; status = {k: v for k, v in status.items() if k not in bad_}
        print(f"excluded: {len(bad_)} books in chunks with > {a.max_chunk_misses} missed requests")
    complete = set(open(a.complete_keys).read().split()) if a.complete_keys else None
    diffs = evaluate(ds, rep, status, complete)
    rows = summary(ds, rep, diffs, complete)
    for g, n, nd, per in rows:
        print(f"{g}: {n} books, {nd} with a diff ({100 * nd / max(n, 1):.1f} %) | " + ' '.join(f"{f}={per[f]}" for f in CMP_FIELDS if per[f]))
    if a.md: open(a.md, 'w', encoding='utf-8').write(report_md(a.run, ds, rep, diffs, rows, a.examples, a.top, complete))
    if a.json: json.dump({'diffs': diffs, 'status': status}, open(a.json, 'w', encoding='utf-8'), ensure_ascii=False)
    if a.tsv:
        with open(a.tsv, 'w', encoding='utf-8') as f:
            f.write('key\tasin\ttitle\tfield\tdir\tpattern\tgold\tcomplete\toriginal\treplay\texpected\n')
            for d in diffs:
                f.write('\t'.join(str(x) for x in (d['key'], d['asin'], d['title'], d['field'], d['dir'], d['pattern'], d['gold'], d['complete'],
                                                   fmt(d['original']), fmt(d['replay']), fmt(d['expected']))) + '\n')


if __name__ == '__main__': main()
