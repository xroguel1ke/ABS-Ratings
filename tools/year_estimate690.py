"""F690 offline DRY estimate: which library books would get another publishedYear from the cached first-publication answers
(year_cache.json, filled by runs / dry runs within YEAR_LOOKUPS_PER_RUN) - no network, no ABS access, nothing written except --out.

  python tools/year_estimate690.py [--data /config] [--listing items.json ...] [--out plan.tsv] [--all]

Book facts come from --listing (ABS /api/libraries/<id>/items answers saved as JSON: title, authors, current year, lock tags, added) or,
without it, from results.json (title / author / ABS year of each book's last check - lock tags unknown there, may be stale).
Hand-set years (journal 'manual...' entries, user_year666) are skipped like in the run. Hardcover's own year: hardcover_cache 'y' (F689).
Output TSV: title, author, old, new, source, why, key (sorted by source, title); summary on stderr."""
import argparse, glob, json, os, sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import year_source as Y  # noqa: E402


def _load(p):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return {}


def manual_years(data):
    """{item id: [(ts, year, manual?)]} like abs_ratings.year_writes666."""
    out = {}
    for fn in [os.path.join(data, 'changes.jsonl')] + sorted(glob.glob(os.path.join(data, 'changes_manual*.jsonl'))):
        try: fh = open(fn, encoding='utf-8', errors='replace')
        except OSError: continue
        for line in fh:
            if '"publishedYear"' not in line: continue
            try: e = json.loads(line)
            except ValueError: continue
            if not isinstance(e, dict) or e.get('dry_run') or e.get('field') != 'publishedYear' or not e.get('item'): continue
            src = str(e.get('source') or '')
            if 'undo' in src: continue
            out.setdefault(e['item'], []).append((str(e.get('ts') or '')[:19], str(e.get('new') or '').strip(), src.startswith('manual')))
    return out


def hand_set(writes, key, cur):
    ws = [w for w in writes.get(key.split('_')[-1]) or [] if w[1] == cur]
    return bool(cur) and bool(ws) and max(ws, key=lambda w: w[0])[2]


def books(args, results):
    if args.listing:
        for path in args.listing:
            d = _load(path)
            items = d.get('results') if isinstance(d, dict) else d
            lib = os.path.basename(path).split('.')[0]
            for it in items or []:
                md = (it.get('media') or {}).get('metadata') or {}
                lib_ = it.get('libraryId') or lib
                tags = set((it.get('tags') or []) + ((it.get('media') or {}).get('tags') or []))
                yield {'key': f"{lib_}_{it['id']}", 'title': str(md.get('title') or '').strip(), 'year': str(md.get('publishedYear') or '').strip(),
                       'authors': [a.strip() for a in str(md.get('authorName') or '').split(',') if a.strip()],
                       'locked': bool(tags & {'lock_year', 'lock_metadata', 'lock_all'})}
        return
    for k, r in results.items():
        if not isinstance(r, dict): continue
        cmp_ = (r.get('compare') or {}).get('Jahr') or []
        yield {'key': k, 'title': str(r.get('title') or '').strip(), 'year': str(cmp_[0] if cmp_ else '').strip(),
               'authors': [a.strip() for a in str(r.get('author') or '').split(',') if a.strip()], 'locked': False}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=os.getenv('DATA_DIR') or '/config')
    ap.add_argument('--listing', nargs='*')
    ap.add_argument('--out')
    ap.add_argument('--all', action='store_true', help='also list books whose year stays (source of the confirmation)')
    a = ap.parse_args(argv)
    cache, hc, results = _load(os.path.join(a.data, 'year_cache.json')), _load(os.path.join(a.data, 'hardcover_cache.json')), _load(os.path.join(a.data, 'results.json'))
    writes = manual_years(a.data)
    rows, cnt = [], Counter()
    for b in books(a, results):
        cnt['books'] += 1
        e = cache.get(b['key']) or {}
        if b['locked']: cnt['lock_year'] += 1; continue
        if not b['title'] or not b['authors']: cnt['no title/author'] += 1; continue
        if 'wd_ts' not in e: cnt['not asked yet'] += 1; continue
        if e.get('sig') != Y.sig([b['title']], b['authors']): cnt['asked for another title/author (asked again)'] += 1; continue
        if hand_set(writes, b['key'], b['year']): cnt['set by hand (kept)'] += 1; continue
        cmp_ = ((results.get(b['key']) or {}).get('compare') or {}).get('Jahr') or []
        ay = int(cmp_[1]) if len(cmp_) > 1 and str(cmp_[1] or '').isdigit() else None
        y, src, why = Y.decide(e.get('wd'), (hc.get(b['key']) or {}).get('y'), e.get('ol'), ay)
        if not y: cnt['no answer (Hardcover / Audible decide)'] += 1; continue
        if str(y) == b['year']:
            cnt['already right'] += 1
            if a.all: rows.append((src, b['title'], b['authors'][0], b['year'], str(y), why, b['key']))
            continue
        cnt[f'would change ({src})'] += 1
        rows.append((src, b['title'], b['authors'][0], b['year'], str(y), why, b['key']))
    out = ['title\tauthor\told\tnew\tsource\twhy\tkey'] + ['\t'.join(str(x).replace('\t', ' ') for x in (t, au, o, n, s, w, k))
                                                          for s, t, au, o, n, w, k in sorted(rows)]
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f: f.write('\n'.join(out) + '\n')
    else: print('\n'.join(out))
    print(' | '.join(f'{k}: {v}' for k, v in cnt.items()), file=sys.stderr)
    return rows, cnt


if __name__ == '__main__':
    main()
