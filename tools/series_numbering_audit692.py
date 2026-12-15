"""F692 offline DRY audit (user proposal 2026-12-15, NOT a rule yet): 'an umbrella / collection-like series is numbered only when a large
majority of its Audible members carry a number'. Lists the library series whose Audible list is numbered below the threshold and the
library books that would LOSE their number under such a rule. Nothing is written except --out; no network, no ABS writes.

  python tools/series_numbering_audit692.py [--data /config] [--listing items.json ...] [--abs] [--threshold 0.8] [--out audit.tsv]

Library series: --listing (saved ABS /api/libraries/<id>/items answers) or --abs (read-only GET of every library with the script's
settings, inside the container). Audible lists: audible_series.json (series name -> series ASINs) + series_members.json (cached lists,
'num' per member); a library series whose name has no cached Audible list is counted as 'no data' (summary only). Completed: Hardcover's
'is_completed' is not cached today - the column says 'unknown' unless a hardcover_cache entry carries it.
Output TSV (sorted by % numbered): series, library books, library books numbered, Audible members, members numbered, % numbered,
duplicate numbers, completed, books that would lose their number (title #n)."""
import argparse, json, os, re, sys
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import abs_series as S  # noqa: E402


def _load(p):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return {}


def _items_listing(paths):
    for path in paths:
        d = _load(path)
        for it in (d.get('results') if isinstance(d, dict) else d) or []:
            yield it


def _items_abs():
    os.environ.setdefault('CONFIG_DIR', '/config'); os.environ.setdefault('DATA_DIR', '/config')
    from webui import core
    os.environ.update({k: v for k, v in core.script_env(core.load_settings(), dict(DATA_DIR='/config', NOTIFY='0')).items() if isinstance(v, str)})
    import abs_ratings as A
    for lib in A.LIBRARY_IDS:
        for it in A.abs_session.get(f"{A.ABS_URL}/api/libraries/{lib}/items", timeout=120).json().get('results') or []:
            yield it


def _series_of(it):
    """[(name, sequence)] of a listing item ('seriesName' = 'A #1, B #2' in the minified listing, or the expanded 'series' list)."""
    md = (it.get('media') or {}).get('metadata') or {}
    if isinstance(md.get('series'), list):
        return [(x.get('name'), str(x.get('sequence') or '').strip() or None) for x in md['series'] if isinstance(x, dict) and x.get('name')]
    out = []
    for part in re.split(r',\s+(?=[^,]*(?:#|$))', str(md.get('seriesName') or '')):
        m = re.match(r'^(.*?)(?:\s+#([^#]+))?$', part.strip())
        if m and m.group(1): out.append((m.group(1).strip(), (m.group(2) or '').strip() or None))
    return out


def audit(items, data, threshold=0.8):
    names = _load(os.path.join(data, 'audible_series.json'))
    members = _load(os.path.join(data, 'series_members.json'))
    hc = _load(os.path.join(data, 'hardcover_cache.json'))
    by_key = defaultdict(set)
    for n, asins in names.items():
        by_key[S.series_key(n)].update(asins or [])
        if (c := S.franchise_series692(n)) and c[0] == 'sub': by_key[S.series_key(c[2])].update(asins or [])
    lists = defaultdict(list)  # series asin -> members (any host, freshest wins)
    for k, v in members.items():
        if isinstance(v, dict) and v.get('members'):
            sa = k.rsplit('|', 1)[-1]
            if not lists[sa] or len(v['members']) > len(lists[sa]): lists[sa] = v['members']
    lib = defaultdict(list)
    for it in items:
        title = ((it.get('media') or {}).get('metadata') or {}).get('title') or '?'
        for n, q in _series_of(it):
            lib[n].append((title, q))
    done = {}
    for v in hc.values():
        if isinstance(v, dict) and isinstance(v.get('series_completed'), dict): done.update(v['series_completed'])
    rows, no_data = [], 0
    for name, books in lib.items():
        mem = [m for sa in sorted(by_key.get(S.series_key(name)) or ()) for m in lists.get(sa) or []]
        if not mem: no_data += 1; continue
        seen, uniq = set(), []
        for m in mem:
            if m.get('asin') not in seen: seen.add(m.get('asin')); uniq.append(m)
        nums = [str(m.get('num') or '').strip() for m in uniq]
        numbered = [x for x in nums if re.fullmatch(r'\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?', x)]
        pct = len(numbered) / len(uniq)
        dup = len(numbered) - len(set(numbered))
        if pct >= threshold: continue
        lose = [f"{t} #{q}" for t, q in books if q]
        rows.append((name, len(books), sum(1 for _, q in books if q), len(uniq), len(numbered), round(100 * pct), dup,
                     done.get(name, 'unknown'), '; '.join(lose), S.umbrella_series692(name)))
    rows.sort(key=lambda r: (r[5], r[0].lower()))
    return rows, no_data, len(lib)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='/config'); ap.add_argument('--listing', nargs='*'); ap.add_argument('--abs', action='store_true')
    ap.add_argument('--threshold', type=float, default=0.8); ap.add_argument('--out')
    a = ap.parse_args()
    items = list(_items_listing(a.listing)) if a.listing else list(_items_abs()) if a.abs else []
    if not items: sys.exit('no library items: --listing items.json ... or --abs')
    rows, no_data, total = audit(items, a.data, a.threshold)
    head = ['series', 'lib_books', 'lib_numbered', 'audible_members', 'members_numbered', 'pct_numbered', 'dup_numbers', 'completed',
            'would_lose_number', 'franchise_umbrella']
    lines = ['\t'.join(head)] + ['\t'.join(str(x) for x in r) for r in rows]
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f: f.write('\n'.join(lines) + '\n')
    else: print('\n'.join(lines))
    lose_n = sum(len([x for x in r[8].split('; ') if x]) for r in rows)
    print(f"{total} library series, {no_data} without a cached Audible list; {len(rows)} below {a.threshold:.0%} numbered on Audible; "
          f"{lose_n} library books would lose their number", file=sys.stderr)


if __name__ == '__main__':
    main()
