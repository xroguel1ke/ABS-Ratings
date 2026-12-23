"""F915: the missing volume number of a new book's series from the cross-checked Hardcover book, in the first run."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
E.A = A
X = 'Star Wars Legends: X-Wing'


def go(ser, hc, title='Starfighters of Adumar', others=(('1', 'a'), ('8', 'b')), **k):
    A.SERIES_BOOKS.clear(); A.NUM_TAKEN915.clear()
    for n_, _ in ser: A.SERIES_BOOKS[('L', n_.lower())] = [{'num': q, 'key': k_} for q, k_ in others]
    a = {x: k.pop(x) for x in ('aud_series', 'path') if x in k}; sub = k.pop('sub', ''); hct = k.pop('hct', title)
    r = A.hc_number915([{'name': n, 'sequence': q} for n, q in ser], {'title': hct, 'series': hc, **k}, title, sub, 'L', 'me', **a); A.SERIES_BOOKS.clear()
    return r and [(s['name'], s['sequence']) for s in r]


def test_f915_number():
    assert go([(X, None), ('Star Wars Legends', None)], [('Star Wars: X-Wing', 9.0)]) == [(X, '9'), ('Star Wars Legends', None)]
    assert go([('Politics of Place', None)], [('Politics of Place', 5)], 'The Future of Geography') == [('Politics of Place', '5')]
    assert go([(X, None)], [('Star Wars: X-Wing', 8)]) is None  # another book holds it
    assert go([(X, '7')], [('Star Wars: X-Wing', 9)]) is None and go([(X, None)], [('Star Wars: Thrawn', 9)]) is None and go([(X, None)], [('Star Wars: X-Wing', 0)]) is None
    assert go([(X, None)], [('Star Wars: X-Wing', 9)], others=((None, 'a'), (None, 'b'), ('3', 'c'))) is None  # a collection without an order
    assert go([(X, None)], [('Star Wars: X-Wing', 9)], range='9-10') is None and go([(X, None)], [('Star Wars: X-Wing', None)]) is None
    assert go([('The Riyria Chronicles', None)], [('Riyria Universe', 3)]) is None


def test_f915_same_series():
    assert E.same_series859('Star Wars: X-Wing', X) and not E.same_series859('Star Wars: Thrawn', X) and not E.same_series859('Star Wars', X) and not E.same_series859('X-Wing', 'Thrawn')
    assert not E.same_series859('Star Wars: Thrawn (Disney Canon)', 'Star Wars Legends: Thrawn')


def sib(monkeypatch, **pos):
    """Hardcover's stored positions of the other volumes a, b."""
    monkeypatch.setattr(A, 'HC_CACHE', {k: {'sp': [n.lower(), float(q)]} for k, (n, q) in pos.items()}); monkeypatch.setattr(A, 'RESULTS', {})


def test_f915_counting(monkeypatch):
    H, J = 'The Hunger Games', 'Jack Ryan'
    sib(monkeypatch, a=(H, 4), b=(H, 2))  # the library's prequel #0 is Hardcover's #4: another counting
    assert go([(H, None)], [(H, 5)], 'Sunrise on the Reaping', others=(('0', 'a'), ('2', 'b'))) is None
    sib(monkeypatch, a=(H, 1), b=(H, 2))
    assert go([(H, None)], [(H, 3)], 'Mockingjay', others=(('1', 'a'), ('2', 'b'))) == [(H, '3')]
    assert go([(J, None)], [('Jack Ryan Universe', 29)], 'Code of Honor', others=()) is None  # Hardcover's universe counts other books too
    monkeypatch.setattr(A, 'HC_CACHE', {}); monkeypatch.setattr(A, 'RESULTS', {'a': {'compare': {'Reihe': ['', '', H + ' #4']}}})
    assert go([(H, None)], [(H, 5)], 'Sunrise on the Reaping', others=(('0', 'a'),)) is None


def test_f915_other_number_named(monkeypatch):
    sib(monkeypatch); S, K = 'The Politics of Place', 'Die Königsmörder-Chronik'; ok = [(S, '5')]
    assert go([(S, None)], [(S, 5)], 'The Future of Geography', others=(), path='/x/Politics/05 - The Future of Geography') == ok
    assert go([(S, None)], [(S, 5)], 'The Future of Geography', others=(), path='/x/Politics/04 - The Future of Geography') is None
    assert go([(S, None)], [(S, 5)], 'The Future of Geography', others=(), sub='Politics of Place, Book 6') is None
    assert go([(S, None)], [(S, 5)], 'The Future of Geography', others=(), aud_series=[{'name': 'Politics of Place', 'sequence': '4-5'}]) is None
    assert go([(S, None)], [(S, 5)], 'The Future of Geography', others=(), aud_series=[{'name': S, 'sequence': None}]) == ok
    assert go([(K, None)], [(K, 2)], 'Die Furcht des Weisen 1', others=(), hct='The Wise Man\'s Fear') is None
    assert go([(K, None)], [(K, 2)], 'Die Furcht des Weisen 2', others=(), hct='The Wise Man\'s Fear') is None  # a part of the original's volume 2
    assert go([('Inheritance Trilogy', None)], [('Inheritance Trilogy', 4)], 'The Awakened Kingdom', others=()) is None


def test_f915_needs_confirmation(monkeypatch):
    """Another order, a translation, a book named like its series: only when another volume is counted like Hardcover counts."""
    P = 'Pern'; cases = (((P, 3), 'Dragonsblood', {'series_raw': 'Pern (Chronological Order)'}), ((P, 3), 'Drachenblut', {'hct': 'The White Dragon'}), ((P, 3), 'Pern', {}))
    for h, t, k in cases:
        sib(monkeypatch); assert go([(P, None)], [h], t, others=(('8', 'a'),), **k) is None, t
        sib(monkeypatch, a=(P, 8)); assert go([(P, None)], [h], t, others=(('8', 'a'),), **k) == [(P, E.num(h[1]))], t
    sib(monkeypatch, a=(P, 8)); f = ([(P, None)], [(P, 1.5)], 'Runner')  # between two volumes: the folder must say it too
    assert go(*f, others=(('8', 'a'),)) is None and go(*f, others=(), path='/x/Pern/1.5 - Runner') == [(P, '1.5')]


def test_f915_your_decision(monkeypatch):
    sib(monkeypatch); a = ([('Pern', None)], [('Pern', 3)], 'The White Dragon'); last = {}
    monkeypatch.setattr(A, 'journal_last', lambda k, f: last.get(f))
    assert go(*a, others=()) == [('Pern', '3')]
    for src in ('manual', 'applied:review_series', 'book_page'):
        last['series'] = {'source': src}; assert go(*a, others=()) is None, src
    last['series'] = {'source': 'hardcover_meta'}; assert go(*a, others=())
    monkeypatch.setitem(A.MANUAL_FIELDS, 'me', {'series': {'value': 'Pern'}}); assert go(*a, others=()) is None


def test_f859_clash_of_a_franchise_series():
    """The library counts X-Wing otherwise than Hardcover's 'Star Wars: X-Wing': its number is no proof for the volume without one."""
    H = 'Star Wars: X-Wing'; row = lambda i, q, h: (i, [(X, q)], [], [(H, h)], None)
    assert E.number_plan859([row('a', '8', '8'), row('b', '', '9')]) == {'b': [(X, '9')]}
    assert E.number_plan859([row('a', '7', '8'), row('b', '', '9')]) == {}


def test_f915_raw_name_kept():
    r = A.hc_result({'id': 1, 'title': 'T', 'featured_series': {'position': 3, 'series': {'name': 'Pern (Chronological Order)'}}}, 'ASIN')
    assert r['series'] == [('Pern', 3)] and r['series_raw'] == 'Pern (Chronological Order)'


def test_f915_audibles_number_as_audible_gives_it(monkeypatch):
    """Audible's series of a product carry their number under 'part' - the check looked for 'sequence' only and never saw one."""
    sib(monkeypatch); S = 'The Politics of Place'; f = lambda q: go([(S, None)], [(S, 5)], 'The Future of Geography', others=(), aud_series=[{'name': 'Politics of Place', 'part': q, 'asin': 'B0'}])
    assert f('4-5') is None and f('6') is None and f('') == f('5') == [(S, '5')]


def two(k, hc=9, name=X):
    return A.hc_number915([{'name': name, 'sequence': None}], {'title': 'Starfighters of Adumar', 'series': [('Star Wars: X-Wing', hc)]}, 'Starfighters of Adumar', '', 'L', k)


def test_f915_same_number_twice_in_a_run(monkeypatch):
    """Two new books of one run (the listing knows neither number): the second gets none - also when three books run at a time."""
    import threading
    sib(monkeypatch); A.NUM_TAKEN915.clear(); A.SERIES_BOOKS.clear()
    assert two('a') and two('b') is None and two('a') and two('b', 8)  # the second pass of the same book keeps its number
    A.numbers_note915('L_a', [{'name': X, 'sequence': None}]); assert two('b') is None  # another key: nothing freed
    A.NUM_TAKEN915.clear(); assert two('L_a'); A.numbers_note915('L_a', [{'name': X, 'sequence': None}], True); assert two('L_b')  # not written: free
    A.NUM_TAKEN915.clear(); A.numbers_note915('L_c', [{'name': X, 'sequence': '9'}]); assert two('L_b') is None  # Audible's number, written in this run
    for _ in range(20):
        A.NUM_TAKEN915.clear(); got, gate = [], threading.Barrier(8)
        def run(i): gate.wait(); got.append(two(f'L_{i}') is not None)
        ts = [threading.Thread(target=run, args=(i,)) for i in range(8)]; [t.start() for t in ts]; [t.join() for t in ts]
        assert sorted(got) == [False] * 7 + [True]
    A.NUM_TAKEN915.clear()


def test_f915_abs_update_notes_the_number(monkeypatch):
    A.NUM_TAKEN915.clear(); monkeypatch.setattr(A, 'DRY_RUN', True); monkeypatch.setattr(A, 'journal_change', lambda *a, **k: None)
    assert A.abs_update('a', 'L_a', 'T', {'series': [{'name': X, 'sequence': '9'}]}, {'series': []}, 'audible_meta') and two('L_b') is None
    A.NUM_TAKEN915.clear()


def test_f915_folder_counts_another_series(monkeypatch):
    sib(monkeypatch); a = ([('The Romanovs', None), ('Great Lives', '2')], [('The Romanovs', 3)], 'Emperor')
    assert go(*a, others=(), path='/x/Great Lives/02 - Emperor') == [('The Romanovs', '3'), ('Great Lives', '2')]
    assert go(*a, others=(), path='/x/The Romanovs/04 - Emperor') is None


def test_f859_does_not_set_what_f915_refused(monkeypatch):
    """The same judgement at the end of the run (number_pass859): each case was refused by the book step and numbered one run later."""
    import test_f859_series_number as P
    c = lambda t, s, hc=None, aud='': {'Titel': [t, t if aud else '', hc or t], 'Reihe': ['', aud, s]}
    b = lambda t, *s: (t, ', '.join(s), [(x, None) for x in s], [])
    books = {'uni': b('Code of Honor', 'Jack Ryan'), 'title': b('Emperor 2', 'The Romanovs'), 'frac': b('Runner', 'Dune'), 'order': b('Dragonsblood', 'Pern'), 'own': b('Four Past Midnight', 'Four Past Midnight'),
             'tri': b('The Awakened Kingdom', 'Inheritance Trilogy'), 'aud': b('Homo Deus', 'Homo'), 'good': b('Starfighters of Adumar', X)}
    res = {'uni': c('Code of Honor', 'Jack Ryan Universe #29'), 'title': c('Emperor 2', 'The Romanovs #3'), 'frac': c('Runner', 'Dune #1.5'), 'order': c('Dragonsblood', 'Pern (Chronological Order) #3'),
           'own': c('Four Past Midnight', 'Four Past Midnight #1'), 'tri': c('The Awakened Kingdom', 'Inheritance Trilogy #4'), 'aud': c('Homo Deus', 'Homo #2', aud='The Homo Series #1-2'), 'good': c('Starfighters of Adumar', 'Star Wars: X-Wing #9')}
    monkeypatch.setattr(A, 'journal_last', lambda k, f: None)
    its, out = P._stock(monkeypatch, books, res); E.number_pass859('L', its, False, {}); assert out == [('good', [(X, '9')])]
    monkeypatch.setattr(A, 'journal_last', lambda k, f: {'source': 'book_page'}); out.clear(); E.number_pass859('L', its, False, {}); assert out == []  # you left it without a number
    monkeypatch.setattr(A, 'journal_last', lambda k, f: None)
    res['frac'] = c('Runner', 'Dune #1.5', aud='Dune #1.5'); its, out = P._stock(monkeypatch, {'frac': books['frac']}, res); E.number_pass859('L', its, False, {}); assert out == [('frac', [('Dune', '1.5')])]  # Audible says it too


def test_f915_universe_both_ways():
    assert not E.same_counting915('Threshold', 'Threshold Universe') and not E.same_counting915('Jack Ryan Universe', 'Jack Ryan') and E.same_counting915('Threshold Series', 'Threshold')


def test_f915_stored_comparison_keeps_the_order():
    v = lambda **h: A.compare_view('T', ['A'], {}, 0, {}, {'title': 'T', 'series': [('Pern', 3)], **h})['Reihe'][2]
    assert v(series_raw='Pern (Chronological Order)') == 'Pern (Chronological Order) #3' and v(series_raw='Pern') == v() == 'Pern #3' and v(series_raw='Pern (Deutsch)') == 'Pern #3'
