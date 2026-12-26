"""F2501 / F2505 readers of dramas, F2502 urban fantasy, F2506 a series called LitRPG by its publisher, F2507 the volumes beside a translation. All made up but the names of the rules' first finds."""
import abs_ratings as A, abs_series as S, ebook_meta as E, genre_order as GO, graphic_audio as G
from test_f729_ebook import _eb759, _f759_env, _h762


def _st(*casts):
    G._ONE2501.update(k=None, m={}); return {'pages': {i: {'cast': list(c)} for i, c in enumerate(casts)}, 'audible': {}}


def test_f2501_one_spelling_per_reader():
    f = lambda *c: G.one_person(_st(*c))
    assert f(*[['Chris Low']] * 3, ['Christopher Low']) == {'Christopher Low': 'Chris Low'} and f(*[["K'Lai Roe"]] * 3, ["K'lai Roe"]) == {"K'lai Roe": "K'Lai Roe"}
    assert f(*[['Ann Dale']] * 2, *[['Ann Mary Dale']] * 4) == {'Ann Dale': 'Ann Mary Dale'}
    assert not f(*[['Ann Dale']] * 3, ['Ann Mary Dale'], ['Ann Rose Dale'])      # two middle names: two people
    assert not f(*[['Chris Low', 'Christopher Low']] * 3)                          # both on one production
    assert not f(['Chris Low'], ['Christopher Low']) and not f(*[['Dan Low']] * 3, ['Dean Low'])  # too few; another first name


def test_f2505_full_cast_only_where_nobody_is_named():
    assert G.cast(['Full Cast']) == ['Full Cast'] and G.cast(['A Low', 'Full Cast']) == ['A Low'] and len(G.cast([f'Reader {c}' for c in 'abcdefghijklmnop'])) == 12
    p = lambda text, *n: {'narrators': [{'name': x} for x in n], 'publisher_summary': text}; T = '<p>A story.</p><p>Narrated by: Ann Dale, Bob Fern, Cleo Gray and Dora Hill.</p><p>Please note: for adults.</p>'
    assert G.told(p(T, 'full cast')) == ['Ann Dale', 'Bob Fern', 'Cleo Gray', 'Dora Hill'] and G.told(p(T, 'Eve Ives')) == ['Eve Ives']
    assert G.told(p('<p>Narrated by: Ann Dale.</p>', 'full cast')) == ['full cast'] and G.told(p('<p>A story.</p>', 'full cast')) == ['full cast']


def test_f2502_urban_fantasy_is_a_strong_genre():
    assert 'urbanfantasy' in GO.STRONG


def test_f2506_the_text_of_a_volume_calls_the_series_litrpg():
    f = lambda d, s='', n=('Tin Bear',): E.litrpg_series2506({'subtitle': s, 'description': d}, n)
    assert f('<p>Bears!</p><p>The epic conclusion to the new litrpg saga!</p>') and f('', 'A LitRPG/GameLit Series') and f('This series falls into the Progression Fantasy and Gamelit categories, but it also has more.')
    assert f('From the bestselling author of others comes Tin Bear, a LitRPG series.') and not f('From the author of the LitRPG series Other World comes a cosy crime.')
    assert not f('For fans of any LitRPG series.') and not f('This story has light LitRPG elements.') and not f('A long series of murders.')


def test_f2506_all_volumes_get_it_and_the_second_run_nothing(monkeypatch):
    def it(i, q, text='', a='Ann Low', g=('Fantasy',), ser='Tin Bear'): return {'id': i, 'path': f'/b/{i}', 'media': {'tags': [], 'metadata': {'title': f'T{i}', 'authorName': a, 'seriesName': f'{ser} #{q}' if q else ser, 'genres': list(g), 'description': text}}}
    its = {x['id']: x for x in (it('1', 1), it('2', 2), it('3', 3, 'The end of the new litrpg saga!', g=('Fantasy', 'LitRPG')), it('4', 1, a='Bob Fern'), it('5', None), it('6', 4), it('7', 5, g=()))}; wr = []
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(E, 'full', lambda i: its[i]); monkeypatch.setattr(E, 'lib_series_names732', lambda l: ['Tin Bear']); monkeypatch.setattr(A, 'library_fiction756', lambda l: True)
    monkeypatch.setattr(A, 'litrpg_known846', lambda *a: False); monkeypatch.setattr(A, 'litrpg_refused846', lambda k: k == 'L_6'); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, '_LITRPG846', {})
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, u, o, s, **kw: wr.append(i) or its[i]['media']['metadata'].update(u) or True)
    go = lambda: E.litrpg_pass846([('L', x) for x in its.values()], {}, False)
    go(); assert wr == ['1', '2']; go(); assert wr == ['1', '2']


def test_f2507_the_neighbours_are_no_candidates_but_neighbours(monkeypatch):
    k = E.series_key732('Die Henkerstochter-Saga'); hs = "The Hangman's Daughter"; a = 'Oliver Pötzsch'
    e6 = _eb759('Die Henkerstochter und das Spiel des Todes', a=a, s=[('Die Henkerstochter-Saga', '6')]); ours = _h762('The Play of Death', a, [(hs, 6)], 6); two, seven = _h762('Der schwarze Mönch', a, [(hs, 2)], 2), _h762('Der Rat der Zwölf', a, [(hs, 7)], 7)
    monkeypatch.setattr(E, '_CTX759', {'sib': {k: {('potzsch', 2, '2', 'german'), ('potzsch', 7, '7', 'german')}}})
    assert not E.between762(e6, [ours], {2, 6, 7}, {'potzsch'}) and E.between762(e6, [ours], {2, 6, 7}, {'potzsch'}, [two, ours, seven])['id'] == 6
    assert not E.between762(e6, [], {2, 6, 7}, {'potzsch'}, [two, ours, seven])  # taken off as another volume: never a candidate
    assert not E.between762(e6, [ours], {2, 6, 7}, {'potzsch'}, [_h762('X', a, [(hs, 3)], 2), ours, seven])  # one neighbour contradicts
    assert not E.between762(e6, [_h762('Two orders', a, [(hs, 6), (hs, 8)], 9)], {2, 6, 7, 9}, {'potzsch'}, [two, seven])  # review ('Foundation and Empire' = 'Foundation' #2 and #4): two numbers in one series prove none


def test_f2507_the_whole_search(monkeypatch):
    """The records of the other volumes are taken off as 'another volume' (F849); the search finds the book by them all the same."""
    _f759_env(monkeypatch); k = E.series_key732('Die Henkerstochter-Saga'); hs = "The Hangman's Daughter"; a = 'Oliver Pötzsch'
    rows = [_h762('Der schwarze Mönch', a, [(hs, 2)], 2), _h762('The Play of Death', a, [(hs, 6)], 6), _h762('Der Rat der Zwölf', a, [(hs, 7)], 7)]
    monkeypatch.setattr(E, '_CTX759', {'sib': {k: {('potzsch', 2, '2', 'german'), ('potzsch', 7, '7', 'german')}}})
    for n, v in {'hc_match759': lambda *x: (None, False, 'none'), 'twin_hc759': lambda *x: None, 'shelf762': lambda kind, v: rows if kind != 't' else [], 'hc_book759': lambda i: next(r for r in rows if r['id'] == i),
                 'edition_tie759': lambda *x: '', 'split_twin759': lambda *x: '', 'bad849': lambda key, em, b, path=None: 'another volume' if b['id'] != 6 else ''}.items(): monkeypatch.setattr(E, n, v)
    t = 'Die Henkerstochter und das Spiel des Todes'; hc, ok, why = E.hc_match762('L_x', _eb759(t, a=a, s=[('Die Henkerstochter-Saga', '6')]), '/b/x', [t], t)
    assert ok and hc['id'] == 6 and 'volumes before and after' in why


def test_the_kept_choice_of_f2322_goes_first(monkeypatch):
    """F2322 and F2501 were built side by side: the first one's choice is kept in the state, the second only adds what it does not know; never two people of one cast, and what comes out stays."""
    import graphic_audio as G
    st = {'pages': {str(i): {'cast': c} for i, c in enumerate([['Christopher Walker']] * 4 + [['Chris Walker']])}, 'audible': {}}
    assert G.spelled(st, ['Chris Walker']) == ['Christopher Walker'] and G.persons2322(st) == {}
    monkeypatch.setattr(G, 'persons2322', lambda s: {'Christopher Walker': 'Chris Walker', 'Chris Walker': 'Chris Walker'})
    assert G.spelled(st, ['Christopher Walker', 'Chris Walker']) == ['Chris Walker'] * 2
