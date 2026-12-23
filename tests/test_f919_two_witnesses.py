"""F919 / F920: years two sources contradict ('Stalingrad' 1999 -> 1998, 'Day' 2006 -> 1961, 'The Year of the Locust' 2018 -> 2023) and empty ones that Hardcover's editions make clear."""
import copy, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E

YS = A.YS; n_ = lambda d: [y for y, c in d.items() for _ in range(c)]


def test_f919_wikidata_contradicted():
    f = lambda wy, d, oy, **x: YS.contradicted919(wy, {'ey': n_(d), 'en': True, **x}, oy)
    assert f(1999, {1998: 22, 2007: 1, 2017: 1}, 1998) == 1998 and f(1991, {1990: 8, 2009: 1}, 1990) == 1990 and f(2001, {2000: 5, 2009: 1}, 2000) == 2000
    assert not f(2013, {2012: 7, 2013: 2, 2016: 1}, 2012) and not f(1997, {1996: 8, 1997: 2}, 1996)  # 'The Third Kingdom', 'Dragonseye'
    assert not f(1999, {1998: 4, 2007: 1}, 1998) and not f(1999, {1998: 22}, 1997) and not f(1999, {1998: 22}, None) and not f(1999, {1997: 1, 1998: 22}, 1998) and not f(1999, {1998: 5, 2007: 5}, 1998)
    assert not f(1999, {1998: 22}, 1998, ln=True) and not f(1950, {1940: 60}, 1940) and f(1950, {1940: 59, 1960: 1}, 1940) == 1940 and not YS.contradicted919(1999, None, 1998) and not f(1997, {1998: 22}, 1998)
    assert not f(2013, {2012: 7, 2016: 1}, 2012, rec={2013}) and not f(2013, {2012: 7, 2016: 1}, 2012, all={2012, 2013}) and f(2013, {2012: 7, 2016: 1}, 2012, rec={2014}, all={2012})  # review: 'The Third Kingdom' without its two editions of 2013
    assert YS.contradicted919(2013, {'ey': n_({2012: 7})}, 2012, 2013) is None and YS.decide([{'q': 'Q1', 'l': True, 'y': [2013], 's': []}], 2012, {'y': 2012}, 2013, eds={'ey': n_({2012: 7, 2016: 1}), 'en': True}, cur='2013')[0] == 2013
    wd = [{'q': 'Q1', 'l': True, 'y': [1999], 's': []}]; eds = {'ey': n_({1998: 22, 2007: 1}), 'tr': None, 'ln': False, 'en': True}
    assert all(YS.decide(wd, 1998, {'y': 1998}, eds=eds, cur=c)[:2] == (1998, 'year_hc_ed840') for c in (None, '1998', '1999')) and YS.decide(wd, 1998, None, eds=eds, cur='1999')[0] == 1999


def P(monkeypatch, *rows, title='Day', author='Elie Wiesel'):
    """rows (key, year, {edition year: number}, extra) -> {key: year}"""
    monkeypatch.setattr(E, 'A', A)
    ev = {k: (n_(d), (x.get('wd'), x.get('ol')), x.get('aud', ''), x.get('last', ('', '')), {'eds': {'ey': n_(d)}, **x}) for k, y, d, x in rows}
    return {k: v[0] for k, v in E.two_witnesses919([(k, k == 'h', x.get('t', title), x.get('a', author), y, x.get('s', []), None) for k, y, d, x in rows], ev.get).items()}


def test_f919_gap(monkeypatch):
    f = lambda y, d, *more, **x: P(monkeypatch, ('e', y, d, x), *more); day = {1961: 2, 2009: 1}
    assert f('2006', day) == {'e': '1961'} and f('2011', {2002: 2, 2020: 2}) == {'e': '2002'} and f('2010', {1974: 4, 2019: 1}) == {'e': '1974'}
    assert f('1911', {1910: 60}) == {} == f('1998', {1997: 4, 2011: 1}) == f('2009', {1983: 5, 1984: 14, 1999: 1}) == f('2006', {1961: 1, 2009: 1}) == f('2009', day)  # 'The Secret Garden', 'Vision of the Future', 'The Book of Lost Tales, Part II'
    assert f('2006', day, wd=2006) == {} == f('2006', day, own=True) == f('2006', day, no={'1961'})
    assert f('2006', day, ('h', '2006', {}, {})) == {'e': '1961', 'h': '1961'} == f('2006', day, ('h', '2006', day, {})) and f('2006', day, ('h', '1961', {}, {})) == {'e': '1961'}  # its own answer without years
    assert f('2006', day, ('h', '2006', day, {'own': True})) == {} == f('2006', day, ('h', '1977', day, {})) == f('2006', day, ('h', '2006', day, {'wd': 2006}))  # together or not at all
    assert f('2006', day, ('h', '2006', {}, {'no': {'1961'}})) == {'e': '1961'} and f('2006', day, ('h', '2006', {}, {'a': 'Bob Wiesel'})) == {'e': '1961'}  # undone there; another person's book


def test_f919_gap_review(monkeypatch):
    f = lambda y, d, *more, **x: P(monkeypatch, ('e', y, d, x), *more); day = {1961: 2, 2009: 1}
    assert f('2011', {1967: 15, 1974: 1, 1991: 1}, ol=2011) == {} == f('2006', day, ol=2006) == f('2010', {2005: 8, 2007: 1}, ol=2010) and f('2006', day, ol=1961) == {'e': '1961'}  # 'Sapiens', 'Fall of Giants' without the editions of the real year
    assert f('2012', {1965: 2, 1969: 58}) == {} == f('2020', {1995: 3, 2001: 13})  # 'Dune Messiah', 'Grave Peril': the first two are another book's
    assert f('2006', day, eds={'ey': n_(day), 'all': {1961, 2006}}) == {} == f('2006', day, ('h', '2006', {2006: 9}, {}))  # another Hardcover entry of the book has the present year
    assert f('2006', day, t='Night Trilogy') == {} == f('2006', day, s=[('Night', '1-3')]) and f('2006', day, s=[('Night', '3')]) == {'e': '1961'} and f('2006', day, aud='1959') == {}  # a double volume carries its volumes' years; recorded before


def test_f919_lone(monkeypatch):
    d = {2018: 1, 2022: 2, 2023: 4, 2024: 1}; w = {'aud': '2024', 'last': ('book_year', '2018')}; f = lambda oy, dd=d, y='2018', ox=w, **x: P(monkeypatch, ('e', y, dd, x), ('h', oy, {}, ox))
    assert f('2023') == {'e': '2023'} == f('2023', ox={'own': True}) == f('2023', ox={}, ol=2023)  # the audiobook's year may be yours: it is the witness
    # review: first published by the author himself, then by a house with the audiobook - Audible's release, Hardcover's year again or a copy is no witness; nor when Open Library has the early one
    assert f('2023', ox={}) == {} == f('2023', ox={'aud': '2023', 'last': ('audible_meta', '2023')}) == f('2023', ox={'aud': '2024', 'last': ('book_year', '2023')}) == f('2023', ox={'aud': '2024', 'last': ('year_pair877', '2023')}) == f('2023', ol=2018) == f('2023', ox={**w, 'aud': '2019'})
    assert f('2022') == {} == f('') == f('2023', {2018: 2, 2023: 4}) == f('2023', {2018: 1, 2023: 3}) == f('2020', {2018: 1, 2020: 9}) == f('2023', trl=True) == f('2023', wd=2018) == f('2023', {2018: 1, 2022: 4, 2023: 4})


def test_f920_empty(monkeypatch):
    f = lambda d, *more, **x: P(monkeypatch, ('e', '', d, x), *more)
    assert f({1847: 1, 1927: 59}) == {'e': '1927'} and f({2022: 2, 2023: 17, 2024: 1}) == {'e': '2023'} and f({1990: 16, 1991: 3}, ol=1990) == {'e': '1990'}
    assert f({2001: 3, 2004: 1, 2005: 2, 2006: 4}) == {'e': '2001'} and f({2013: 2, 2015: 2}, ol=2013) == {'e': '2013'}
    assert f({2013: 2, 2015: 2}) == {} == f({1990: 16, 1991: 3}, ol=1991) == f({1967: 15, 1974: 1, 1991: 1}, ol=2011) == f({1847: 2, 1927: 3}) == f({1995: 3, 2001: 13}) == f({1927: 59}, t='The Complete Sherlock Holmes')  # review: two editions alone, sources that differ, a collection
    assert f({2021: 2, 2022: 8}) == {} == f({2020: 1}) == f({1937: 1, 2021: 4, 2022: 2}) == f({2002: 1, 2005: 1, 2008: 4}) == f({2099: 9}) == f({}) == f({2013: 3}, wd=2012) == f({2013: 3}, own=True)
    assert f({2013: 3}, ('h', '2012', {}, {})) == {} == f({2013: 3}, aud='2011') and f({2013: 3}, ('h', '2013', {}, {})) == {'e': '2013'}


def _runs(monkeypatch, tmp_path, items, hc, wd={'wd': [], 'ol': None}, live=None, lang='English', writes='German', contributions=[], tags=(), back=None, steps=('book_year', 'year_hc_ol', 'year_hc_ed840', 'year_hc767', 'year_series847', 'ebook_twin725')):
    """three runs of the real pass; between them the books' own steps ask for the old and Hardcover's plain year. items [(id, year)], hc {id: {edition year: n}} -> [writes], prefetched keys"""
    J = {}; asked = []; HC = {f'l_{i}': {'id': 7, 'y': min(d), 'ey': n_(d)} for i, d in hc.items()}
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True)
    for n, v in dict(HC_CACHE=HC, RESULTS={}, YEAR_PAIR877={}, MANUAL_FIELDS={}, LIB_SERIES_NAMES={}, SOURCE_STATE={}, _EY840={}, HC_PREFETCH={}, _UNDONE_VAL={}, HC_STATE={}).items(): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(A, 'journal_last', lambda k, f: J.get(k)); monkeypatch.setattr(A, 'user_year666', lambda *a: False); monkeypatch.setattr(A, 'origin_year851', lambda *a: None); monkeypatch.setattr(YS, 'cached', lambda k: wd)
    wd = dict(wd); monkeypatch.setattr(YS, 'lookup', lambda k, t, a, want_ol=False, live=True, new=live: (asked.append(('years', k, t, a)), wd.update(new or {}))); monkeypatch.setattr(YS, 'author_lang723', lambda n, live=True: writes)
    monkeypatch.setattr(A, 'hc_prefetch', lambda ks: (asked.append(list(ks)), contributions is not None and A.HC_PREFETCH.update({7: {'contributions': contributions}})))
    L = [('l', {'id': i, 'path': f'/m/{i}/X/01 - Y', 'media': {'duration': i == 'h', 'tags': list(tags), 'metadata': {'title': 'Some Book', 'authorName': 'Ann Author', 'publishedYear': y, 'seriesName': '', 'genres': [], 'language': lang}}}) for i, y in items]
    md, out = {v['id']: v['media']['metadata'] for _, v in L}, []
    def upd(i, k, t, u, em, src):
        u = u if src == 'year_pair877' else A.guard867(k, u, em, t, src)
        if u and str(md[i]['publishedYear'] or '') != u['publishedYear']: J[k] = {'source': src, 'old': md[i]['publishedYear'], 'new': u['publishedYear']}; md[i].update(u); out[-1].append((i, u['publishedYear'], src))
        return True
    monkeypatch.setattr(E, 'full', lambda i: copy.deepcopy(next(v for _, v in L if v['id'] == i))); monkeypatch.setattr(A, 'abs_update', upd)
    for n in range(3):
        out.append([]); E.year_pair_pass877(L, False, {})
        if back and n == 0: md[back]['publishedYear'] = dict(items)[back]; continue  # ABS read the file again
        for i, y in items:
            for s in (*steps, *(['year_wikidata'] if wd.get('wd') else [])):
                for v in {y, str(min(hc.get(i) or [0]))} - {'', '0', None}:
                    if n_(hc.get(i, {})).count(int(v)) < 2: upd(i, f'l_{i}', 'Some Book', {'publishedYear': v}, dict(md[i]), s)
    return [sorted(r) for r in out], asked


def test_f919_pass(monkeypatch, tmp_path):
    c = iter(range(99)); go = lambda *a, **k: _runs(monkeypatch, (lambda d: d.mkdir() or d)(tmp_path / str(next(c))), *a, **k); p = 'year_pair877'
    wd = {'wd': [{'q': 'Q1', 'l': True, 'y': [1999], 's': []}], 'ol': {'y': 1998}}; st = {1998: 22, 2007: 1}; both = [('e', '1998', p), ('h', '1998', p)]
    assert go([('h', '1999'), ('e', '1999')], {'h': st, 'e': st}, wd) == ([both, [], []], [])  # Wikidata does not turn it back
    assert go([('h', '2006'), ('e', '2006')], {'e': {1961: 2, 2009: 1}}) == ([[('e', '1961', p), ('h', '1961', p)], [], []], [])
    assert go([('h', '2023'), ('e', '2018')], {'e': {2018: 1, 2022: 2, 2023: 4}}, {'wd': [], 'ol': {'y': 2023}}) == ([[('e', '2023', p)], [], []], [['l_e']])
    assert go([('h', '2023'), ('e', '2018')], {'e': {2018: 1, 2022: 2, 2023: 4}}, {'wd': [], 'ol': {'y': 2023}}, contributions=None)[0] == [[], [], []]  # who translated it is not known
    assert go([('e', '2006')], {'e': {1961: 2, 2009: 1}}, back='e')[0] == [[('e', '1961', p)]] * 2 + [[]] and go([('e', '2006')], {'e': {1961: 2}}, tags=['lock_year']) == ([[], [], []], [])


def test_f919_not_asked_is_no_answer(monkeypatch, tmp_path):
    c = iter(range(99)); go = lambda *a, **k: _runs(monkeypatch, (lambda d: d.mkdir() or d)(tmp_path / str(next(c))), *a, **k); p = 'year_pair877'; h = {'e': {1961: 2, 2009: 1}}; q = ('years', 'l_e', ['Some Book'], ['Ann Author']); L = [('e', '2006')]
    assert go(L, h, {}) == ([[], [], []], [q] * 3) and go(L, h, {'wd': []})[0] == [[], [], []]  # a new import, no answer: nothing is written, asked again
    assert go(L, h, {}, live={'wd': [], 'ol': None}) == ([[('e', '1961', p)], [], []], [q]) and go(L, h, {}, live={'wd': [], 'ol': {'y': 2006}}) == ([[], [], []], [q])
    assert go(L, h, {}, live={'wd': [{'q': 'Q1', 'l': True, 'y': [2006], 's': []}], 'ol': None})[0] == [[], [], []] and go(L, {'e': {2006: 9}}, {}) == ([[], [], []], [])  # no candidate: not asked


def test_f920_german_and_kept_answer(monkeypatch, tmp_path):
    c = iter(range(99)); go = lambda *a, **k: _runs(monkeypatch, (lambda d: d.mkdir() or d)(tmp_path / str(next(c))), *a, steps=(), **k); p = 'year_pair877'; h = {'e': {2001: 4}}
    assert go([('e', None)], h, lang='German')[0] == [[('e', '2001', p)], [], []]
    for w in ('English', '', None): assert go([('e', None)], h, lang='German', writes=w) == ([[], [], []], [])  # a translation nobody is credited for; not known; no answer
    r, a = go([('e', None)], {'e': {1850: 1, 1927: 59}}, back='e'); assert r == [[('e', '1927', p)]] * 2 + [[]] and a == [['l_e']]  # ABS took it off again: a second write, no second request


def test_f920_pass(monkeypatch, tmp_path):
    c = iter(range(99)); go = lambda *a, **k: _runs(monkeypatch, (lambda d: d.mkdir() or d)(tmp_path / str(next(c))), *a, **k); p = 'year_pair877'; f = {1847: 1, 1927: 59}
    assert go([('e', None)], {'e': f}) == ([[('e', '1927', p)], [], []], [['l_e']]) and A.YEAR_PAIR877 == {'l_e': {'y': '1927', 'bad': '1847', 'adv': 1}}  # Hardcover's plain year is kept out
    assert go([('e', None)], {'e': f}, contributions=[{'contribution': 'Translator'}], steps=()) == ([[], [], []], [['l_e']])  # a translation: the original is older
    assert go([('e', None)], {'e': f}, contributions=None, steps=()) == ([[], [], []], [['l_e']]) and go([('e', '')], {'e': f}, tags=['lock_all'], steps=()) == ([[], [], []], [])  # no answer: not guessed
    assert go([('e', None)], {'e': {2021: 2, 2022: 8}}, steps=()) == ([[], [], []], []) == go([('e', None)], {'e': {2020: 9}}, steps=())  # unclear; F827 asks for the books of 2005 and later
