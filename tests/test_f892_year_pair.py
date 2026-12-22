import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E


def test_year_pair(monkeypatch):
    monkeypatch.setattr(E, 'A', A)
    def P(hy, ey, eds, aud='', last=('', ''), q='9', t='Echsengötter'):
        s = [('Phileasson', q)] if q else []; r = E.year_pair_plan892([('h', True, t, 'Bernhard Hennen', hy, s), ('e', False, t, 'Bernhard Hennen', ey, s)], lambda k: (eds, None, aud, last) if k == 'h' else (eds, None, '', ('', '')))
        return {k: v[0] for k, v in r.items()}
    assert P('2022', '2020', [2020, 2020], '2022') == {'h': '2020'} and not P('2022', '2020', [2020, 2022, 2022], '2022') and not P('2022', '2020', [2020, 2020], '2021')
    assert not P('2013', '2012', [2012] * 40 + [2013] * 3, '2013', q=None) and P('2017', '1961', [1961] * 60, '2017', q=None) == {'h': '1961'}  # And the Mountains Echoed / Catch-22
    assert not P('2013', '2012', [2012] * 40 + [2013] * 3, '2013')
    assert P('1935', None, [1935] * 9, last=('book_year', '1935')) == {'e': '1935'} and not P('2023', None, []) and P(None, '1995', [1995]) == {'h': '1995'}
    assert P('2013', '2012', [2012] * 5 + [2013], last=('year_wikidata', '2013')) == {'e': '2013'} and not P('2016', '2017', [2016] + [2017] * 20, last=('book_year', '2016'))  # Jade City
    assert not P('2008', '2011', [2008] * 3 + [2011] * 7, last=('book_year', '2008')) and not P('2020', '2020', [2020])
    assert not E.year_pair_plan892([('h', True, 'X y', 'A B', '2022', []), ('g', True, 'X y', 'A B', '2021', []), ('e', False, 'X y', 'A B', '2020', [])], lambda k: ([2020, 2020], None, '2022', ('', '')))


def test_year_pair_review(monkeypatch):
    monkeypatch.setattr(E, 'A', A)
    def P(hy, ey, eds, aud='', last=('', ''), q='1', wd=None, ol=None):
        s = [('Riyria', q)] if q else []; r = E.year_pair_plan892([('h', True, 'Rise of Empire', 'Michael J. Sullivan', hy, s), ('e', False, 'Rise of Empire', 'Michael J. Sullivan', ey, s)], lambda k: (eds, (wd, ol), aud, last) if k == 'h' else (eds, (wd, ol), '', ('', '')))
        return {k: v[0] for k, v in r.items()}
    by = lambda y: ('book_year', y)
    assert not P('2010', '2011', [2009] + [2010] * 4 + [2011] * 2, last=by('2010'), ol=2011) and P('2010', '2011', [2009] + [2010] * 4 + [2011] * 2, last=by('2010')) == {'e': '2010'}
    assert not P('2018', '2019', [2018] * 2 + [2019] * 16, last=by('2018')) and not P('2021', None, [2021] * 2 + [2022] * 8, last=by('2021'))  # The Sword of Kaigen, The Maze Cutter
    assert P('2002', '2003', [2002] * 60, last=by('2002'), wd=2003, ol=2000) == {'e': '2002'} and P('1984', '1987', [1984] * 15 + [1987] * 43, last=by('1984')) == {'e': '1984'}
    # Bloodfire Quest, had the audiobook been right from the start: Wikidata's 2013 is no mere release year
    assert not P('2013', '2012', [2012] * 5 + [2013], '2013', wd=2013) and P('2013', '2012', [2012] * 5 + [2013], '2013') == {'h': '2012'}


def _pass(monkeypatch, tmp_path, items, hc, plan877=None, tags=()):
    """three runs on a fake ABS -> [(writes, requests)]"""
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False); L = {}
    for n in ('HC_CACHE', 'RESULTS', 'YEAR_PAIR877', 'MANUAL_FIELDS', 'LIB_SERIES_NAMES'): monkeypatch.setattr(A, n, {})
    A.LIB_SERIES_NAMES.update(a={'s'}, b={'s'}); A.HC_CACHE.update(hc); J = {}; monkeypatch.setattr(A, 'journal_last', lambda k, f: J.get(k)); monkeypatch.setattr(A, 'user_year666', lambda *a: False)
    if plan877 is not None: monkeypatch.setattr(E, 'year_pair_plan877', plan877)
    for l_, i, y, src in items:
        L[i] = (l_, {'id': i, 'media': {'duration': 1 if l_ == 'a' else 0, 'tags': list(tags), 'metadata': {'title': 'Some Book', 'authorName': 'Jo Doe', 'publishedYear': y, 'seriesName': 'S #3', 'genres': []}}})
        J[f'{l_}_{i}'] = {'source': src, 'new': y}
    out, req = [], []
    def full(i): req.append(i); return __import__('copy').deepcopy(L[i][1])
    def upd(i, k, t, u, em, src):
        u = A.guard867(k, u, em, t, src) if src != 'year_pair877' else u
        if u: L[i][1]['media']['metadata'].update(u); J[k] = {'source': src, 'new': u['publishedYear']}; out[-1][0].append((i, u['publishedYear']))
        return True
    monkeypatch.setattr(E, 'full', full); monkeypatch.setattr(A, 'abs_update', upd)
    for _ in range(3): out.append(([], [])); req.clear(); E.year_pair_pass877(list(L.values()), False, {}); out[-1][1].extend(req)
    return out


def test_not_both_editions_at_once(monkeypatch, tmp_path):  # F877 gives the audiobook the e-book's year, F892 the e-book the audiobook's: they swapped
    p877 = lambda rows: {r[0]: ('2020', [2020]) for r in rows if r[1] and r[4] == '2004'}
    r = _pass(monkeypatch, tmp_path, [('a', 'h', '2004', 'book_year'), ('b', 'e', '2020', '')], {'b_e': {'ey': [2004] * 6 + [2020]}}, p877)
    assert [w for w, _ in r] == [[('h', '2020')], [], []]


def test_locked_no_request(monkeypatch, tmp_path):
    a = [('a', 'h', '1935', 'book_year'), ('b', 'e', '', '')]; hc = {'b_e': {'ey': [1935] * 9}}
    assert _pass(monkeypatch, tmp_path, a, hc) == [([('e', '1935')], ['e']), ([], []), ([], [])] and _pass(monkeypatch, tmp_path, a, hc, tags=['lock_year']) == [([], [])] * 3


def test_first_published_by_the_author(monkeypatch):  # 'Blood Song': 28 editions of 2011, one of 2012 - Wikidata names the publisher's edition
    monkeypatch.setattr(E, 'A', A)
    P = lambda eds: E.year_pair_plan892([('h', True, 'Blood Song', 'Anthony Ryan', '2012', []), ('e', False, 'Blood Song', 'Anthony Ryan', '2011', [])], lambda k: (eds, None, '', ('year_wikidata', '2012') if k == 'h' else ('', '')))
    assert not P([2011] * 28 + [2012]) and P([2011] * 5 + [2012])['e'][0] == '2012'
