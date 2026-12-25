"""F916: an audiobook's year from one lone advance entry of Hardcover ('War Storm' 2017: 1 edition, 2018: 23)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
E.A = A


def go(eds, y, src='book_year', kn=(None, None), e=None, esrc='year_hc767'):
    rows = ([('e', False, 'War Storm', 'Victoria Aveyard', e, [])] if e else []) + [('h', True, 'War Storm', 'Victoria Aveyard', y, [])]
    ev = {'h': (eds, kn, '', (src, y)), 'e': (eds, kn, '', (esrc, e))}
    return {k: v[0] for k, v in E.early_entry898(rows, ev.get).items()}


def test_f916_audiobook():
    assert go([2017] + [2018] * 23, '2017') == {'h': '2018'} and go([2017] + [2018] * 23, '2017', e='2017') == {'h': '2018', 'e': '2018'}
    assert go([2015] + [2018] * 6, '2015', kn=(None, 2018)) == {'h': '2018'}  # 'Timeless'
    assert not go([2015] + [2018] * 6, '2015') and not go([2017] + [2018] * 7, '2017') and not go([2017] * 2 + [2018] * 15, '2017') and not go([2017] * 3 + [2018] * 40, '2017')
    assert go([2017] * 2 + [2018] * 23, '2017') == {'h': '2018'}  # F1865: was a refusal; two against sixteen or more in the very next year, 12 of 12 stock books (8 by Wikidata, 2 by Open Library)
    assert not go([2017] + [2018] * 23, '2017', src='year_wikidata') and not go([2017] + [2018] * 23, '2017', kn=(None, 2017)) and not go([2017] + [2018] * 23, '2017', src='manual')


def test_f916_witness():  # 'The Lords of the North': the audiobook keeps its 2006, so does the e-book
    assert not go([2006] + [2007] * 17, '2006', src='year_wikidata', e='2006')


def test_f916_one_decision_per_book():
    """rows (key, audio, year, source, extra) of one book: the lone 2017 against 2018 with 23 editions"""
    def P(*rows, author='Victoria Aveyard'):
        ev = {k: ([2017] + [2018] * 23, x.get('kn', (None, None)), x.get('aud', ''), (s, x.get('ly', y)), x) for k, _, y, s, x in rows}
        return {k: v[0] for k, v in E.early_entry898([(k, a, x.get('t', 'War Storm'), x.get('a', author), y, [], x.get('f')) for k, a, y, s, x in rows], ev.get).items()}
    h, e, both = ('h', True, '2017', 'book_year', {}), ('e', False, '2017', 'year_hc767', {}), {'h': '2018', 'e': '2018'}
    w = lambda r, **x: (*r[:4], x)
    assert P(h, e) == both == P(e, h) == P(h, ('e', False, '2017', 'ebook_twin725', {})) == P(h, ('e', False, '2017', 'year_pair877', {}))  # a copy of the audiobook's year goes with it
    assert not P(h, ('e', False, '2017', '', {})) and P(h, ('e', False, '2018', '', {})) == {'h': '2018'}  # the e-book's file is a witness ('The Mad Ship')
    assert P(w(h, wd=True), w(e, wd=False)) == both == P(w(h, wd=False), w(e, wd=True)) and not P(w(h, wd=False), w(e, wd=False))  # Wikidata was asked for one of them
    assert not P(w(h, kn=(2017, None)), e) and not P(h, w(e, kn=(None, 2017))) and not P(w(h, aud='2017'), e) and P(w(h, aud='2018'), e) == both  # recorded in 2017: it was out
    assert not P(w(h, own=True), e) and not P(h, w(e, own=True)) and not P(w(h, no={'2018'}), e) and not P(w(h, trl=True), e)
    assert not P(h, ('g', True, '2017', '', {}), e) and P(h, ('g', True, '2017', 'book_year', {}), e) == {**both, 'g': '2018'}  # two audiobooks of one title
    assert P(w(h, f=('va', 'war storm')), ('e', False, '2017', '', {'t': 'War Storm (Red Queen)', 'f': ('va', 'war storm')})) == {}  # another title, the same folder
    assert P(w(h, wd=False), ('g', True, '2018', '', {'a': 'Jim Aveyard', 'wd': True})) == {}  # another person's book does not answer for this one
    assert P(w(h, ly='2018'), e) == {} and P(('h', True, '2017', 'year_pair877', {'ly': '2018'}), e) == both  # turned back by a rescan of ABS


def _runs(monkeypatch, tmp_path, items, between=lambda n, md, J: None, tags=(), wd={'a_h': [], 'b_e': []}):
    """three runs of the pass over [(library, id, year, source)] in one folder; the audiobook's own Hardcover answer has no edition years, as in the stock"""
    import copy
    J = {f'{l}_{i}': {'source': s, 'new': y} for l, i, y, s in items}; hc = {'a_h': {'id': 7}, 'b_e': {'id': 7}, 'c_x': {'id': 7, 'ey': [2017] + [2018] * 23}}
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False)
    for n, v in dict(HC_CACHE=hc, RESULTS={}, YEAR_PAIR877={}, MANUAL_FIELDS={}, LIB_SERIES_NAMES={'a': {'s'}, 'b': {'s'}}, SOURCE_STATE={}, _EY840={}, HC_PREFETCH={}, _UNDONE_VAL={}).items(): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(A, 'journal_last', lambda k, f: J.get(k)); monkeypatch.setattr(A, 'user_year666', lambda *a: False); monkeypatch.setattr(A, 'origin_year851', lambda *a: None)
    monkeypatch.setattr(A.YS, 'cached', lambda k: {'wd': wd[k]} if k in wd else {})
    L = [(l, {'id': i, 'path': f"/m/{'audiobooks' if l == 'a' else 'ebooks'}/Victoria Aveyard/Red Queen/04 - War Storm", 'media': {'duration': l == 'a', 'tags': list(tags) if l == 'a' else [], 'metadata': {
        'title': 'War Storm', 'authorName': 'Victoria Aveyard', 'publishedYear': y, 'seriesName': 'S #4', 'genres': [], 'language': 'English'}}}) for l, i, y, _ in items]
    md, out = {v['id']: v['media']['metadata'] for _, v in L}, []
    def upd(i, k, t, u, em, src):
        u = u if src == 'year_pair877' else A.guard867(k, u, em, t, src)
        if u: md[i].update(u); J[k] = {'source': src, 'new': u['publishedYear']}; out[-1].append((i, u['publishedYear'], src))
        return True
    monkeypatch.setattr(E, 'full', lambda i: copy.deepcopy(next(v for _, v in L if v['id'] == i))); monkeypatch.setattr(A, 'abs_update', upd)
    for n in range(3):
        out.append([]); E.year_pair_pass877(L, False, {})
        for l, i, _, s0 in items:  # the books' own steps want Hardcover's first year again (never one for the e-book with its file's year)
            if not s0: continue
            for s in ('book_year', 'year_hc_ol', 'year_hc_ed840', 'year_hc767', 'year_series847'): upd(i, f'{l}_{i}', 'War Storm', {'publishedYear': '2017'}, dict(md[i]), s) if md[i]['publishedYear'] == '2018' else None
        between(n, md, J)
    return out


def test_f916_pass(monkeypatch, tmp_path):
    n = iter(range(99)); d = lambda: (tmp_path / (x := str(next(n)))).mkdir() or tmp_path / x; p = 'year_pair877'
    pair = [('b', 'e', '2017', 'year_hc767'), ('a', 'h', '2017', 'book_year')]; one = [('e', '2018', p), ('h', '2018', p)]
    go_ = lambda *a, **k: [sorted(r) for r in _runs(monkeypatch, d(), *a, **k)]
    assert go_(pair) == [one, [], []]  # the audiobook's own folder and its empty Hardcover answer kept it out
    assert go_(pair[1:]) == [one[1:], [], []] and go_(pair, wd={'a_h': []}) == [one, [], []] and go_(pair, wd={}) == [[], [], []]
    assert go_(pair, tags=['lock_year']) == [[], [], []]  # yours: both keep it
    assert go_(pair, lambda n, md, J: md['h'].update(publishedYear='2017') if n == 0 else None) == [one, one[1:], []]  # a rescan of ABS
    assert go_([('b', 'e', '2021', ''), pair[1]]) == [one[1:], one[:1], []]  # 'Käpt'n Blaubär': the e-book had its file's year


def test_f916_guard(monkeypatch):
    monkeypatch.setattr(A, 'YEAR_PAIR877', {'a_h': {'y': '2018', 'bad': '2017', 'adv': 1}})
    g = lambda s: bool(A.guard867('a_h', {'publishedYear': '2017'}, {'publishedYear': '2018'}, 'War Storm', s))
    assert not any(g(s) for s in ('book_year', 'year_hc_ol', 'year_hc_ed840', 'year_ol697')) and g('year_wikidata') and g('year_origin851')


def test_f916_not_a_release_year():  # F892 took the corrected year for Audible's release year when the e-book's own Hardcover entry differs
    rows = [('h', True, 'War Storm', 'Victoria Aveyard', '2018', [('S', '4')]), ('e', False, 'War Storm', 'Victoria Aveyard', '2017', [('S', '4')])]
    ev = lambda src: lambda k: ([2017] * 2, (None, None), '2018' if k == 'h' else '', (src, '2018') if k == 'h' else ('', ''))
    assert not E.year_pair_plan892(rows, ev('year_pair877')) and E.year_pair_plan892(rows, ev('audible_meta'))['h'][0] == '2017'
