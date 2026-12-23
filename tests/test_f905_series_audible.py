"""F905 - F907: collections, a trilogy's volume 7, one series in two spellings (all series read on 2026-12-23)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
E.A = A


def _run(monkeypatch, books, reihe, others=(), status='ok', tags=()):
    its, wr = {}, []
    def it(i, t, s): its[i] = {'id': i, 'media': {'tags': list(tags), 'metadata': {'title': t, 'authorName': 'Ann Bee', 'seriesName': ', '.join(f'{n} #{q}' if q else n for n, q in s), 'series': [{'name': n, 'sequence': q} for n, q in s]}}}; return its[i]
    bs = [('AU', it(f'a{i}', t, s)) for i, (t, s) in enumerate(books)]; os_ = [('EB', it(f'e{i}', t, s)) for i, (t, s) in enumerate(others)]
    monkeypatch.setattr(A, 'RESULTS', {f'AU_a{i}': {'status': status, 'compare': {'Reihe': r}} for i, r in enumerate(reihe) if r}); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'SERIES_ALIASES', {}); monkeypatch.setattr(A, '_UNDONE_VAL', {}); monkeypatch.setattr(A, 'DRY_RUN', False)
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: None); monkeypatch.setattr(E, 'full', lambda i: its[i])
    def up(i, k, t, u, em, src): wr.append((t, [(x['name'], x['sequence']) for x in u['series']])); return True
    monkeypatch.setattr(A, 'abs_update', up); E.audible_series905(bs, os_, False, {}); return wr


def test_f905_collection(monkeypatch):
    t = ('Nova Terra: Titan and Greymane', [('The Titan', '1')]); r = [['The Titan #1', 'Titan #1-2', '']]; e = [('Nova Terra: Titan', [('The Titan', '1')]), ('Nova Terra: Greymane', [('The Titan', '2')])]
    assert _run(monkeypatch, [t], r, e) == [('Nova Terra: Titan and Greymane', [('The Titan', '1-2')])]
    assert not _run(monkeypatch, [t], r) and not _run(monkeypatch, [t], r, e, tags=['lock_series']) and not _run(monkeypatch, [t], r, e, status='wrong')
    assert not _run(monkeypatch, [('To Green Angel Tower', [('Memory, Sorrow & Thorn', '3')])], [['', 'Memory, Sorrow & Thorn #3-4', '']], [('To Green Angel Tower', [('Memory, Sorrow & Thorn', '3')])])


def test_f906_trilogy_volume_7(monkeypatch):
    b = [('Battleground', [('The Expansion Wars Trilogy', '7')]), ('Destroyer', [('The Expansion Wars Trilogy', '3')])]; r = [['', 'The Unification War Trilogy #1', 'Black Fleet Saga #7'], ['', 'The Expansion Wars Trilogy #3', '']]
    assert _run(monkeypatch, b, r) == [('Battleground', [('The Unification War Trilogy', '1')])]
    assert not _run(monkeypatch, [('Empire', [('Unbound', '10')])], [['', 'Other #1', '']])
    assert not _run(monkeypatch, b[:1], [['', 'X #1; Y #2', '']])  # not one clear answer


def test_f907_one_name():
    row = lambda i, n, l='AU', lock=False: (n, n, l, {'id': i}, {}, lock)
    g = {'dark imperium - w': [row('1', 'Dark Imperium - W')], 'dark imperium: w': [row(str(i), 'Dark Imperium: W', 'EB') for i in range(3)]}
    assert E.one_name907(g, {}, {}, {}) == {'dark imperium - w': 'Dark Imperium: W'}
    assert E.one_name907(g, {}, {'EB': {'Dark Imperium: W': 'Dark Imperium - W'}}, {}) == {'dark imperium: w': 'Dark Imperium - W'}
    g['dark imperium: w'][0] = row('0', 'Dark Imperium: W', 'EB', True); assert not E.one_name907(g, {}, {}, {})
    g = {'greentown': [row('1', 'GreenTown'), row('2', 'GreenTown')]}; c = lambda a, h: {'compare': {'Reihe': ['GreenTown #1', a, h]}}
    assert E.one_name907(g, {}, {}, {'AU_1': c('GreenTown #1', 'Green Town #1'), 'AU_2': c('Green Town #3', '')}) == {'greentown': 'Green Town'}
    assert not E.one_name907(g, {}, {}, {'AU_1': c('GreenTown #1', 'Green Town #1')}) and not E.one_name907({'realmgate': [row('1', 'RealmGate')]}, {}, {}, {})


def test_f905_main_run_keeps_the_range():  # trial 2026-12-23: the main run wrote '1' over '1-2', the e-book task '1-2' again - in every run
    import re
    r = lambda s: re.match(r'\s*(\d+(?:\.\d+)?)\s*[-–&]\s*(\d+(?:\.\d+)?)\s*$', s)
    assert A.keeps_range905('1-2', r('1-2')) and A.keeps_range905('1 – 4', r('01-04'))
    assert not any(A.keeps_range905(q, r('1-2')) for q in ('1', '1-3', '2', '', None))
    src = open(A.__file__, encoding='utf-8').read()
    assert src.index("keeps_range905(existing.get('sequence'), rng_)") < src.index('range_clash629(lib_id, existing') < src.index('(the book folder and Audible agree)")')


def test_f905_f906_proof_and_your_series(monkeypatch):
    t = ('Titan and Greymane', [('The Titan', '1')]); r = [['', 'Titan #1-2', '']]; e = [('Greymane', [('The Titan', '2')])]
    b = [('Battleground', [('The Expansion Wars Trilogy', '7')])]; rb = [['', 'The Unification War Trilogy #1', '']]
    assert _run(monkeypatch, [t], r, e) and _run(monkeypatch, b, rb)
    mine = {'source': 'applied:series_page', 'old': [{'name': 'X'}], 'new': [{'name': 'The Titan'}]}
    with monkeypatch.context() as m:
        m.setattr(A, 'journal_last', lambda k, f: mine if f == 'series' and k else None); assert not _run(m, [t], r, e)
    with monkeypatch.context() as m:  # your join: Audible's series is this one here, its volume 7 is right
        m.setattr(A, 'canonical_series', lambda l, n, a, v=None: ('The Expansion Wars Trilogy', 'alias')); assert not _run(m, b, rb)
    assert not _run(monkeypatch, b, rb, [('Another Book', [('The Unification War Trilogy', '1')])])  # another book is that volume
    al = E.author_list732; monkeypatch.setattr(E, 'author_list732', lambda v, c=[0]: c.__setitem__(0, c[0] + 1) or ['Other Man'] if c[0] == 1 else c.__setitem__(0, c[0] + 1) or al(v))
    assert not _run(monkeypatch, [t], r, e)  # number 2 only in another author's 'The Titan'


def test_f907_your_names_stay(monkeypatch):
    row = lambda i, n, l='AU': (n, n, l, {'id': i}, {}, False)
    g = {'greentown': [row('1', 'GreenTown')]}; res = {'AU_1': {'compare': {'Reihe': ['', 'Green Town #1', 'Green Town #1']}}}; monkeypatch.setattr(A, 'MANUAL_FIELDS', {})
    assert E.one_name907(g, {}, {}, res) == {'greentown': 'Green Town'}
    assert not E.one_name907(g, {}, {'AU': {'Green Town': 'GreenTown'}}, res)                    # joined to this name before
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {'AU_1': {'series': {}}}); assert not E.one_name907(g, {}, {}, res)
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'journal_last', lambda k, f: {'source': 'applied:series_page', 'old': [{'name': 'Green Town'}], 'new': [{'name': 'GreenTown'}]})
    assert not E.one_name907(g, {}, {}, res)
