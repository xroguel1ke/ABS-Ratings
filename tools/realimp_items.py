"""Real-import replay, step 2 (offline): dataset + fake ABS items of the REAL chain imports in their ORIGINAL (as-imported) state.

Input (tools/realimp_extract.py): <dir>/snapshot_live.json (current library, expanded items) + <dir>/journal_live.json (journal entries).
  --dataset   -> <dir>/dataset.json  {key: book}, one book per item added since --since (default 2026-11-24, the chain era):
      original  per field the 'old' of the FIRST journal entry of that field (changes.jsonl + changes_manual_*.jsonl, oldest first;
                undone entries count too - their 'old' is still the value before the script), else the current value
      expected  the current value (title, subtitle, authors, narrators, series+seq, genres, year, language, publisher, asin)
      gold      hand-checked: a manual journal entry (manual_* file or source manual* / applied: / user*), a lock_* tag, manual_fields.json, or a field changed OUTSIDE the script (current
                value != the script's last write of it = a hand fix / chain repair) -> gold_why lists which
      meta_tags the audio file's tags; embedded books (embedded.json: the script wrote the cleaned values into the files) lose the raw
                chain tags -> rebuilt from the original metadata (meta_tags_synth = true)
  --out <run> --chunk N [--keys file] [--limit N] -> <run>/chunk_NNN.json ({lists: {library: listing}, items}, tools/fake_abs.py --extra:
      the ids REPLACE the books in the snapshot) + chunk_NNN_keys.txt. Each book = its current full item with the ORIGINAL metadata, the
      original tags without lock_* tags, addedAt one hour ago (new-book rules apply). Newest imports first.
Usage (abs_ratings image, repo at /src, data at /r):
  python -I tools/realimp_items.py --dir /r --dataset
  python -I tools/realimp_items.py --dir /r --out /r/runs/<run> --chunk 350"""
import argparse, copy, datetime, json, os, re, sys, time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'tools'))

MD_FIELDS = ('title', 'subtitle', 'authors', 'narrators', 'series', 'genres', 'publishedYear', 'publishedDate', 'publisher', 'description',
             'isbn', 'asin', 'language', 'explicit', 'abridged')
CMP_FIELDS = ('title', 'subtitle', 'authors', 'narrators', 'series', 'genres', 'publishedYear', 'language', 'publisher', 'asin')


def names(xs):
    if isinstance(xs, str): return [x.strip() for x in xs.split(',') if x.strip()]
    return [x.get('name') if isinstance(x, dict) else str(x) for x in xs or [] if x]


def sers(xs):
    return [[x.get('name'), str(x.get('sequence')) if x.get('sequence') not in (None, '') else None] for x in xs or [] if isinstance(x, dict) and x.get('name')]


def flat(md):
    """The compared fields of an ABS metadata dict in one comparable form (also used by tools/realimp_eval.py)."""
    y = md.get('publishedYear')
    return {'title': md.get('title') or None, 'subtitle': md.get('subtitle') or None, 'authors': names(md.get('authors')),
            'narrators': names(md.get('narrators')), 'series': sers(md.get('series')), 'genres': list(md.get('genres') or []),
            'publishedYear': str(y) if y not in (None, '') else None, 'language': md.get('language') or None,
            'publisher': md.get('publisher') or None, 'asin': md.get('asin') or None}


def build_dataset(snap, jr, since_ms):
    J, emb, mf = jr['journal'], jr.get('embedded') or {}, jr.get('manual_fields') or {}
    libname = {l['id']: l['name'] for l in (snap['libraries']['libraries'] if isinstance(snap['libraries'], dict) else snap['libraries'])}
    out = {}
    for iid, it in snap['items'].items():
        if (it.get('addedAt') or 0) < since_ms or it.get('mediaType') != 'book': continue
        lib = it['libraryId']; key = f"{lib}_{iid}"; md = it['media']['metadata']
        es = sorted(J.get(iid) or [], key=lambda e: e.get('ts') or '')
        orig_md, first, last, man_f, nj = dict(md), {}, {}, set(), {}
        tags_now = list(it['media'].get('tags') or []); orig_tags = tags_now
        for e in es:
            f = e.get('field')
            nj[f] = nj.get(f, 0) + 1
            if e.get('manual') or re.match(r'(manual|applied:|user)', str(e.get('source') or '')): man_f.add(f)  # hand fixes also go to changes.jsonl
            if f not in first: first[f] = e
            if not e.get('undone'): last[f] = e
        for f, e in first.items():
            if f in MD_FIELDS: orig_md[f] = e.get('old')
            elif f == 'tags': orig_tags = list(e.get('old') or [])
        exp, org = flat(md), flat(orig_md)
        outside = sorted(f for f, e in last.items() if f in CMP_FIELDS and flat({f: e.get('new')})[f] != exp[f])
        locks = sorted(t for t in tags_now if str(t).lower().startswith('lock'))
        why = (['manual journal: ' + ','.join(sorted(man_f))] if man_f else []) + (['lock tags: ' + ','.join(locks)] if locks else []) \
            + (['manual_fields'] if key in mf else []) + (['changed outside the script: ' + ','.join(outside)] if outside else [])
        afs = it['media'].get('audioFiles') or []
        out[key] = {'key': key, 'iid': iid, 'library': lib, 'library_name': libname.get(lib), 'addedAt': it.get('addedAt'), 'folder': it.get('relPath'),
                    'duration': it['media'].get('duration'), 'chapters': len(it['media'].get('chapters') or []), 'audio_files': len(afs),
                    'embedded': key in emb, 'meta_tags': (afs[0].get('metaTags') if afs else None), 'original': org, 'expected': exp,
                    'original_md_extra': {f: orig_md.get(f) for f in ('publishedDate', 'isbn', 'explicit', 'abridged', 'description')},
                    'original_tags': [t for t in orig_tags if not str(t).lower().startswith('lock')], 'journal_fields': nj,
                    'changed_fields': sorted(f for f in CMP_FIELDS if org[f] != exp[f]), 'gold': bool(why), 'gold_why': why, 'outside': outside}
    return out


def synth_tags(o):
    j = lambda xs: ', '.join(xs)
    s = (o['series'] or [[None, None]])[0]
    t = {'tagTitle': o['title'], 'tagSubtitle': o['subtitle'], 'tagAlbum': o['title'], 'tagArtist': j(o['authors']), 'tagAlbumArtist': j(o['authors']),
         'tagComposer': j(o['narrators']), 'tagGenre': ', '.join(o['genres']) or None, 'tagSeries': s[0], 'tagSeriesPart': s[1],
         'tagASIN': o['asin'], 'tagDate': o['publishedYear'], 'tagPublisher': o['publisher'], 'tagLanguage': o['language']}
    return {k: v for k, v in t.items() if v}


def make_item(cur, b, now_ms):
    it = copy.deepcopy(cur); md = it['media']['metadata']; o = b['original']
    aid = {a.get('name'): a.get('id') for a in md.get('authors') or [] if isinstance(a, dict)}
    sid = {x.get('name'): x.get('id') for x in md.get('series') or [] if isinstance(x, dict)}
    new = {k: md.get(k) for k in MD_FIELDS}
    new.update({'title': o['title'], 'subtitle': o['subtitle'], 'authors': [{'id': aid.get(a) or f"au-{a}", 'name': a} for a in o['authors']],
                'narrators': o['narrators'], 'series': [{'id': sid.get(n) or f"ser-{n}", 'name': n, 'sequence': q} for n, q in o['series']],
                'genres': o['genres'], 'publishedYear': o['publishedYear'], 'publisher': o['publisher'], 'asin': o['asin'], 'language': o['language']})
    new.update(b['original_md_extra'])
    it['media']['metadata'] = new
    it['media']['tags'] = list(b['original_tags'])
    it['addedAt'] = it['updatedAt'] = now_ms; it['tags'] = []
    for af in it['media'].get('audioFiles') or []:
        af['addedAt'] = af['updatedAt'] = now_ms
        if b['embedded']: af['metaTags'] = synth_tags(o)  # the raw chain tags were overwritten by the embed
    j = lambda xs: ', '.join(xs)
    lmd = dict(new, authorName=j(o['authors']), narratorName=j(o['narrators']),
               seriesName=', '.join(f"{n} #{q}" if q else n for n, q in o['series']), titleIgnorePrefix=o['title'])
    for k in ('authors', 'narrators', 'series'): lmd.pop(k)
    listing = dict(it, media={k: v for k, v in it['media'].items() if k not in ('audioFiles', 'chapters', 'tracks', 'libraryFiles')} | {'metadata': lmd})
    listing.pop('libraryFiles', None)
    return it, listing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True); ap.add_argument('--dataset', action='store_true'); ap.add_argument('--since', default='2026-11-24')
    ap.add_argument('--out', default=''); ap.add_argument('--chunk', type=int, default=350); ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--keys', default='', help='only these keys (one per line)')
    a = ap.parse_args()
    snap = json.load(open(os.path.join(a.dir, 'snapshot_live.json'), encoding='utf-8'))
    if a.dataset:
        since = int(datetime.datetime.fromisoformat(a.since).timestamp() * 1000)
        ds = build_dataset(snap, json.load(open(os.path.join(a.dir, 'journal_live.json'), encoding='utf-8')), since)
        json.dump(ds, open(os.path.join(a.dir, 'dataset.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        print(f"dataset: {len(ds)} books, gold {sum(b['gold'] for b in ds.values())}, embedded {sum(b['embedded'] for b in ds.values())}, "
              f"changed by the script/hand {sum(bool(b['changed_fields']) for b in ds.values())}")
    if a.out:
        ds = json.load(open(os.path.join(a.dir, 'dataset.json'), encoding='utf-8'))
        keys = sorted(ds, key=lambda k: -(ds[k]['addedAt'] or 0))
        if a.keys: want = set(open(a.keys).read().split()); keys = [k for k in keys if k in want]
        if a.limit: keys = keys[:a.limit]
        os.makedirs(a.out, exist_ok=True)
        now_ms = int(time.time() * 1000) - 3600_000
        n = 0
        for c in range(0, len(keys), a.chunk):
            items, lists = {}, {}
            for k in keys[c:c + a.chunk]:
                b = ds[k]; it, li = make_item(snap['items'][b['iid']], b, now_ms)
                items[b['iid']] = it; lists.setdefault(b['library'], []).append(li)
            name = f"chunk_{c // a.chunk:03d}"
            json.dump({'lists': lists, 'items': items, 'library': next(iter(lists)), 'list': []},
                      open(os.path.join(a.out, name + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
            open(os.path.join(a.out, name + '_keys.txt'), 'w').write('\n'.join(keys[c:c + a.chunk]) + '\n')
            n += 1
        print(f"{len(keys)} books -> {n} chunk(s) in {a.out}")


if __name__ == '__main__': main()
