"""F692 (user 2026-12-15, hard rule): the franchise umbrella series ('Star Wars' for canon books, 'Star Wars Legends' for Legends books)
is UNNUMBERED, the LAST series of the book, from every path - Audible's catch-all 'Star Wars' #55, the chain's folder 'Star Wars/55 - ...',
the series task (folder numbers, umbrella numbers from sub-series, merges), any write (abs_update guard) - and is never completed (no
missing volumes, no series index, no gap report). Real book step (process_queue, DRY_RUN) twice + the series-task passes twice."""
import os
import sys
import tempfile
os.environ.setdefault('CONFIG_DIR', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402
from test_shadow_p1 import run_book, _product, last  # noqa: E402

REL = 'Alan Dean Foster/Star Wars/55 - The Force Awakens {Marc Thompson}'


def _apply(md, calls):
    md = dict(md)
    for _, u in calls:
        for k, v in u.items():
            if k == 'series': v = S.strip_umbrella_numbers692(v)  # what abs_update writes (guard)
            md[k] = v
    return md


def _record(md, rel, iid):
    return {'id': iid, 'lib': 'L', 'title': md['title'], 'subtitle': md.get('subtitle'), 'asin': md.get('asin'), 'tags': set(), 'path': rel,
            'series': [{'name': x['name'], 'sequence': x.get('sequence')} for x in md.get('series') or []], 'genres': md.get('genres') or ['Science Fiction'],
            'authors': [a['name'] for a in md.get('authors') or []], 'year': md.get('publishedYear'), 'tag_subtitle': '', 'added': None}


def _series_task(recs, tmp):
    calls = []
    ctx = {'abs_update': lambda iid, key, t, upd, old, src, *a, **k: calls.append((t, src, upd)) or True, 'dry_run': False,
           'audible_series_names': {'Star Wars', 'Star Wars: Legends'}, 'franchise_members': {}, 'index_file': os.path.join(tmp, 'series_index.json'),
           'new_book_days': 0}
    S.franchise_books692(ctx, recs)
    S.fill_folder_series(ctx, recs)
    S.fill_folder_numbers(ctx, recs)
    S.fill_from_subseries(ctx, recs)
    merges, _ = S.find_merges(recs, {}, ctx['audible_series_names'])
    S.write_series_index(ctx, recs, merges)
    return calls, merges


def test_force_awakens_twice_no_number_no_ping_pong(tmp_path):
    p = _product('B0145UL4MI', 'Star Wars: The Force Awakens', ['Alan Dean Foster'], ['Marc Thompson'], 620, series=[('Star Wars', '55', 'B01DJPPUQG')])
    md0 = {'title': 'The Force Awakens', 'authors': [{'name': 'Alan Dean Foster'}], 'narrators': ['Marc Thompson'], 'asin': p['asin'],
           'series': [{'id': 's1', 'name': 'Star Wars', 'sequence': '55'}]}
    c1 = run_book(REL, md0, p)
    assert last(c1, 'series') == [{'name': 'Star Wars', 'sequence': None}], c1  # #55 gone, the canon umbrella stays unnumbered
    md1 = _apply(md0, c1)
    c2 = run_book(REL, md1, p)
    assert last(c2, 'series') is None and last(c2, 'title') is None, c2  # second run: nothing to change
    # series task twice: nothing numbers / renames / merges the umbrella, no index entry
    recs = [_record(md1, REL, 'fa'),
            # two more canon books in the same chain folder, one with a sub-series
            _record({'title': 'Light of the Jedi', 'asin': '0593215508', 'authors': [{'name': 'Charles Soule'}], 'publishedYear': '2021',
                     'series': [{'name': 'Star Wars: The High Republic Phase I', 'sequence': '1'}, {'name': 'Star Wars', 'sequence': None}]},
                    'Alan Dean Foster/Star Wars/04 - Light of the Jedi', 'lj'),
            _record({'title': 'Master & Apprentice', 'asin': 'B07FTDBKGZ', 'authors': [{'name': 'Alan Dean Foster'}], 'publishedYear': '2019',
                     'series': [{'name': 'Star Wars', 'sequence': None}]}, 'Alan Dean Foster/Star Wars/10 - Master & Apprentice', 'ma')]
    for _ in range(2):
        calls, merges = _series_task(recs, str(tmp_path))
        assert not calls and not merges, calls
    assert all(x['sequence'] is None for r in recs for x in r['series'] if x['name'] == 'Star Wars')
    idx = open(os.path.join(str(tmp_path), 'series_index.json'), encoding='utf-8').read()
    assert '"Star Wars"' not in idx and 'The High Republic' in idx
    # missing volumes: the umbrella is no series to complete
    A.SERIES_BOOKS.clear()
    A.note_listing_item('L', {'id': 'fa', 'relPath': REL, 'media': {'duration': 1, 'metadata': {
        'title': 'The Force Awakens', 'authorName': 'Alan Dean Foster', 'seriesName': 'Star Wars #55, Star Wars: The High Republic #1',
        'language': 'English', 'asin': 'B0145UL4MI'}}})
    assert not any(k[1] == 'star wars' for k in A.SERIES_BOOKS) and any('high republic' in k[1] for k in A.SERIES_BOOKS), A.SERIES_BOOKS


def test_legends_umbrella_and_order():
    p = _product('B006PFYCW6', 'Star Wars: Darth Plagueis', ['James Luceno'], ['Daniel Davis'], 900, series=[('Star Wars: Legends', '', 'B01DPPIPVC')])
    md0 = {'title': 'Star Wars: Darth Plagueis', 'authors': [{'name': 'James Luceno'}], 'narrators': ['Daniel Davis'], 'asin': p['asin'],
           'series': [{'id': 's2', 'name': 'Star Wars: Legends', 'sequence': '12'}]}
    rel = 'James Luceno/Star Wars - Darth Plagueis {Daniel Davis}'
    c1 = run_book(rel, md0, p)
    assert last(c1, 'title') == 'Darth Plagueis' and last(c1, 'series') == [{'name': 'Star Wars Legends', 'sequence': None}], c1
    c2 = run_book(rel, _apply(md0, c1), p)
    assert last(c2, 'series') is None and last(c2, 'title') is None, c2
    # sub-series FIRST (the card shows the first series), umbrella last
    p = _product('B00875DTH6', 'Star Wars: Dark Force Rising: The Thrawn Trilogy, Book 2', ['Timothy Zahn'], ['Marc Thompson'], 900,
                 series=[('Star Wars: The Thrawn Trilogy - Legends', '2', 'B0C447PKXY'), ('Star Wars: Legends', '', 'B01DPPIPVC')])
    c = run_book('Timothy Zahn/Star Wars - The Thrawn Trilogy - Legends/02 - Dark Force Rising {Marc Thompson}',
                 {'title': 'Star Wars: Dark Force Rising', 'authors': [{'name': 'Timothy Zahn'}], 'narrators': ['Marc Thompson'], 'asin': p['asin'],
                  'series': [{'id': 's3', 'name': 'Star Wars', 'sequence': '2'}]}, p)
    assert last(c, 'series') == [{'name': 'Star Wars Legends: The Thrawn Trilogy', 'sequence': '2'}, {'name': 'Star Wars Legends', 'sequence': None}], c


def test_abs_update_guard_strips_umbrella_numbers():
    saved = A.DRY_RUN
    try:
        A.DRY_RUN = True
        w = {}
        assert A.abs_update('i', 'L_i', 'X', {'series': [{'name': 'Star Wars: X-Wing', 'sequence': '1'}, {'name': 'Star Wars', 'sequence': '55'}]},
                            {'series': []}, 'test', written=w)
        assert w.get('series') in (None, [{'name': 'Star Wars: X-Wing', 'sequence': '1'}, {'name': 'Star Wars', 'sequence': None}]), w
        # only the number would change: no write at all
        w = {}
        assert A.abs_update('i', 'L_i', 'X', {'series': [{'name': 'Star Wars Legends', 'sequence': '3'}]},
                            {'series': [{'name': 'Star Wars Legends', 'sequence': None}]}, 'folder_number', written=w)
        assert 'series' not in w
    finally:
        A.DRY_RUN = saved
    assert S.strip_umbrella_numbers692([{'name': 'Discworld', 'sequence': '34'}]) == [{'name': 'Discworld', 'sequence': '34'}]


def test_umbrella_mode_switch(monkeypatch):
    sers = [{'name': 'Star Wars: Legends', 'sequence': None}]
    assert S.franchise_fix692('Allegiance', None, sers, [], (), ['Science Fiction'], '2007')[2] == [{'name': 'Star Wars Legends', 'sequence': None}]
    monkeypatch.setenv('FRANCHISE_UMBRELLA_MODE', 'single')
    assert S.franchise_fix692('Allegiance', None, sers, [], (), ['Science Fiction'], '2007')[2] == [{'name': 'Star Wars', 'sequence': None}]
    monkeypatch.setenv('FRANCHISE_UMBRELLA_MODE', 'none')
    assert S.franchise_fix692('Allegiance', None, sers, [], (), ['Science Fiction'], '2007')[2] == []


def test_canon_legends_classification():
    k = S.franchise_kind692
    assert k([{'name': 'Star Wars: Legends'}], [], 'Darth Plagueis', None)[0] == 'legends'
    assert k([], [{'name': 'Star Wars: Fate of the Jedi - Legends', 'sequence': '9'}], 'Apocalypse', None)[0] == 'legends'
    assert k([], [], 'Shatterpoint: Star Wars Legends', None, '2022')[0] == 'legends'  # the banner beats the reissue year
    assert k([], [], 'Shadow Hunter', 'Star Wars Legends (Darth Maul)')[0] == 'legends'
    assert k([], [{'name': 'Star Wars', 'sequence': '55'}], 'The Force Awakens', None)[0] == 'canon'
    assert k([], [], "Queen's Peril", None, '2020')[0] == 'canon'
    assert k([], [], 'Outbound Flight', None, '2006')[0] == 'legends'
    assert k([], [], 'Ahsoka', None, None) == ('canon', 'default (no Legends hint, no year)')
