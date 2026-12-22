"""F859: a missing series number from Audible / Hardcover."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A
R = lambda i, ser, au='', hc='', fo=None: (i, [(n, q) for n, q in ser], E.source_series859(au), E.source_series859(hc), fo)
P = lambda *r: E.number_plan859(list(r))


def test_parse():
    assert E.source_series859('Great Lives; The Romanovs #3') == [('Great Lives', ''), ('The Romanovs', '3')] and E.source_series859('') == [] and E.source_series859('X #1.0') == [('X', '1')]


def test_filled():
    o = [('The Chronicles of Osreth', '')]
    assert P(R('a', o, 'The Chronicles of Osreth', 'The Chronicles of Osreth #1')) == {'a': [('The Chronicles of Osreth', '1')]}
    assert P(R('a', [('Great Lives', ''), ('The Romanovs', '')], 'The Romanovs', 'The Romanovs #3')) == {'a': [('Great Lives', ''), ('The Romanovs', '3')]}
    assert P(R('a', [('Midnight Library', '')], 'Midnight Library', 'The Midnight World #2', ('2', 'The Midnight World'))) == {'a': [('Midnight Library', '2')]}


def test_left_alone():
    s = [('Homo', '')]
    assert P(R('a', s, 'Homo #1', 'Homo #2')) == {} and P(R('a', s, '', 'Other #1')) == {} and P(R('a', s, '', 'Homo #0')) == {}
    assert P(R('a', s, '', 'Homo #1'), R('b', [('Homo', '1')])) == {}                                     # taken
    assert P(R('a', s, '', 'Homo #1'), R('b', s, '', 'Homo #1')) .keys() == {'a'}                         # never twice
    assert P(R('a', s, '', 'Homo #4'), R('b', [('Homo', '2')], '', 'Homo #3')) == {}                      # Hardcover counts differently here
    assert P(R('a', [('Star Wars', '')], 'Star Wars #57', '')) == {}
    c = [('The Cosmere', '')]
    assert P(R('a', [('Stormlight', '2'), *c], 'Stormlight #2', '', ('2', 'Stormlight'))) == {}                           # another series' number
    assert P(R('a', c, '', 'The Cosmere #11'), R('b', c), R('c', c), R('d', [('The Cosmere', '1')])) == {}  # a collection


def test_parse_commas_and_ranges():
    assert E.source_series859("So I'm a Spider, So What? #6") == [("So I'm a Spider, So What?", '6')] and E.source_series859('Have Sword, Will Travel #2; X') == [('Have Sword, Will Travel', '2'), ('X', '')]
    assert E.source_series859('Arch Magus #5-6') == [('Arch Magus', '5-6')] and E.source_series859('Elric Saga #1-3, 8') == [('Elric Saga', '1-3, 8')]


def test_only_the_same_series():
    for a, b in (('Threshold', 'Threshold Universe'), ('The Fae & Alchemy Series', 'Fae & Alchemy'), ('The Romanovs', 'The Romanovs'), ('Night Angel', 'Night Angel (Deutsch)')): assert E.same_series859(a, b), (a, b)
    for a, b in (('The Riyria Chronicles', 'Riyria Universe'), ('Inheritance Trilogy', 'Inheritance Cycle'), ('Pern Novels [publication order]', 'Pern Novels'), ('Pern Novels [publication order]', 'Pern Novels [chronological order]'),
                 ('Discworld (Witches)', 'Discworld'), ('Pern Novels [publication order]', 'Pern')): assert not E.same_series859(a, b), (a, b)
    assert P(R('a', [('Riyria Universe', '')], 'The Riyria Chronicles #3')) == {}
    assert P(R('a', [('Arch Magus', '')], 'Arch Magus #5-6', 'Arch Magus #5')) == {}                      # an omnibus


def test_folder_needs_the_name_too():
    s = [('Osten Ard', '')]
    assert P(R('a', s, 'Osten Ard', "Flann's Crows #1", ('1', 'Osten Ard'))) == {}                       # 'The Splintered Sun': number 1 of another series
    assert P(R('a', s, 'Osten Ard', "Flann's Crows #1", ('1', "Flann's Crows"))) == {'a': [('Osten Ard', '1')]}
    assert P(R('a', s, 'Osten Ard', "Flann's Crows #1", ('1', "Flann's Crows")), R('b', [("Flann's Crows", '1')])) == {}


def _stock(monkeypatch, books, res, manual=None):
    """books {id: (title, seriesName, series list, tags)}; -> writes"""
    out = []; its = []
    for i, (t, sn, ser, tags) in books.items():
        its.append({'id': i, 'path': f'/data/A/{t}', 'media': {'tags': tags, 'metadata': {'title': t, 'seriesName': sn, 'authorName': 'George Mann', 'publishedYear': '2024'}}})
    def full(i):
        t, sn, ser, tags = books[i]
        if ser is None: raise OSError('no answer')
        return {'id': i, 'media': {'tags': tags, 'metadata': {'title': t, 'authors': [{'name': 'George Mann'}], 'publishedYear': '2024', 'series': [{'name': n, 'sequence': q} for n, q in ser]}}}
    monkeypatch.setattr(E, 'full', full); monkeypatch.setattr(E, 'lib_series_names732', lambda l: None)
    monkeypatch.setattr(A, 'RESULTS', {f'L_{i}': {'compare': c} for i, c in res.items()}); monkeypatch.setattr(A, 'MANUAL_FIELDS', manual or {}); monkeypatch.setattr(A, 'DRY_RUN', False)
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, u, em, src, **kw: out.append((i, [(x['name'], x['sequence']) for x in u['series']])) or True)
    return its, out


def test_pass(monkeypatch):
    b = lambda t, s, tags=(): (t, s, [(s, None)], list(tags))
    c = lambda t, s, hc=None: {'Titel': [t, '', hc or t], 'Reihe': ['', '', s]}
    books = {'dead': ('Dead', 'S0', None, []), 'ok': b('Good', 'S1'), 'lock': b('Locked', 'S2', ['lock_series']), 'man': b('Mine', 'S3'), 'box': b('All: Books 1-3', 'S4'),
             'other': b('Emma', 'S5'), 'par': b('Threshing Day (Wing and Claw Collection)', 'S6'), 'held': ('X / Y / Z', 'S7 #1', [('S7', '1')], []), 'late': b('Late', 'S7')}
    res = {'dead': c('Dead', 'S0 #1'), 'ok': c('Good', 'S1 #1'), 'lock': c('Locked', 'S2 #1'), 'man': c('Mine', 'S3 #1'), 'box': c('All', 'S4 #1'), 'other': c('Emma', 'S5 #2', 'Pride and Prejudice'),
           'par': c('Threshing Day', 'S6 #3.5'), 'late': c('Late', 'S7 #1')}
    its, out = _stock(monkeypatch, books, res, {'L_man': {'series': 1}}); st = {}
    E.number_pass859('L', its, False, st)
    assert out == [('ok', [('S1', '1')]), ('par', [('S6', '3.5')])] and st == {'numbers859': 2}


def test_fixed_pass860(monkeypatch):
    H = 'Star Wars: The High Republic Phase III'; U = 'Star Wars'
    books = {'dead': ('Tears of the Nameless', U, None, []), 'new': ('Tears of the Nameless', U, [(U, None)], []), 'odd': ('The Eye of Darkness', f'{H} #1.2, {U}', [(H, '1.2'), (U, None)], []),
             'done': ('Tears of the Nameless', f'{U}, {H} #2.2', [(U, None), (H, '2.2')], []), 'lock': ('Tears of the Nameless', U, [(U, None)], ['lock_all'])}
    its, out = _stock(monkeypatch, books, {}); st = {}
    E.fixed_series_pass860([('L', x) for x in its], False, st)
    assert out == [('new', [(H, '2.2'), (U, None)]), ('odd', [(H, '1'), (U, None)])] and st == {'series': 2}
    its[1]['media']['metadata']['authorName'] = ''; out.clear(); E.fixed_series_pass860([('L', its[1])], False, st); assert out == []   # the title alone proves nothing
    its[1]['media']['metadata']['authorName'] = 'Someone Else'; E.fixed_series_pass860([('L', its[1])], False, st); assert out == []


def test_fixed_pass860_second_name(monkeypatch):
    """Queen's Hope: the right entry is there already, the second Padmé name still goes; the next run writes nothing."""
    P1, P2, U = 'Star Wars: Padmé', 'Star Wars: The Padmé Trilogy', 'Star Wars'
    books = {'q': ("Queen's Hope", f'{P1} #3, {P2} #3, {U}', [(P1, '3'), (P2, '3'), (U, None)], [])}
    its, out = _stock(monkeypatch, books, {}); its[0]['media']['metadata']['authorName'] = 'E.K. Johnston'
    f0 = E.full; monkeypatch.setattr(E, 'full', lambda i: (lambda f: (f['media']['metadata'].update(authors=[{'name': 'E.K. Johnston'}]), f)[1])(f0(i)))
    E.fixed_series_pass860([('L', its[0])], False, {}); assert out == [('q', [(P1, '3'), (U, None)])]
    its[0]['media']['metadata']['seriesName'] = f'{P1} #3, {U}'; E.fixed_series_pass860([('L', its[0])], False, {}); assert len(out) == 1
