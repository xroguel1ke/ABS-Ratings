"""F2190: the franchise's name in front of an audiobook's title of two parts; F2195 / F2196: one series name for the volumes of a row in the Graphic Audio library."""
import copy, os, re, sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abs_ratings as A, abs_series as S, ebook_meta as E, graphic_audio as G  # noqa: E402
from test_f1970_graphic_audio import w, html_, item, GA, AU  # noqa: E402,F401

WOW = [{'name': 'World of Warcraft', 'sequence': None}]; VJ, VS = "World of Warcraft: Vol'jin: Shadows of the Horde", "Vol'jin: Shadows of the Horde"
world = lambda n, *names: ((lambda k: n), {'world of warcraft', *names})


# ---- F2190
def test_the_name_goes_although_hardcover_has_it_too():
    cut = lambda t, p, wo: S.own_title810(t, WOW, 'English', VJ, p, wo)
    assert cut(VJ, (VJ,), world(3)) == VS and cut(VJ, (VJ, VS), world(3)) == VS and cut(VS, (VJ, VS), world(3)) is None  # Audible's title in the next run: the same short one
    assert cut(VJ, (VJ,), world(2)) is None and cut(VJ, (VJ,), None) is None


@pytest.mark.parametrize('t, ser, names', [
    ('Star Wars: Thrawn: Alliances', 'Star Wars', ()), ('Dune: House Atreides: The Beginning', 'Dune', ()), ('Mission: Impossible: To Resist', 'Mission', ()), ('A Thousand Li: The Third Cut: Into the Fire', 'A Thousand Li', ()),
    ('World of Warcraft: Traveler: The Spiral Path', 'World of Warcraft', ('world of warcraft traveler',)), ('World of Warcraft: Traveler', 'World of Warcraft', ()), ('World of Warcraft: War Crimes', 'World of Warcraft', ()),
    ('World of Warcraft: Arthas: A Fantasy Novel', 'World of Warcraft', ()), ('World of Warcraft: Volume 2: The Horde', 'World of Warcraft', ()), ('World of Warcraft: A: B: C', 'World of Warcraft', ()), ('Warcraft: Durotan: The Clan', 'World of Warcraft', ())])
def test_what_stays(t, ser, names): assert S.brand2190(t, [{'name': ser}], world(9, *names)) is None


def test_what_the_library_says(monkeypatch):
    b = lambda k, t: {'key': k, 'title': t}; rows = [b('a', VJ), b('b', 'War Crimes'), b('c', 'War Crimes'), b('d', 'Illidan'), b('e', 'World of Warcraft: Traveler'), b('f', 'Sylvanas')]
    monkeypatch.setattr(A, 'SERIES_BOOKS', {('l', 'world of warcraft'): rows, ('x', 'world of warcraft'): [b(str(i), f'T{i}') for i in range(9)], ('l', 'world of warcraft: traveler'): []}); monkeypatch.setattr(A, 'library_nonfiction1103', lambda l: l == 'nf')
    n, names = A.world2190('l', 'a', VJ); assert n(E.series_key732('World of Warcraft')) == 3 and names == {'world of warcraft', 'world of warcraft traveler'} and A.world2190('l', 'f', VJ)[0](E.series_key732('World of Warcraft')) == 2
    assert A.world2190('nf', 'a', VJ) is None and A.world2190('l', 'a', 'The Romanovs: The Final Chapter') is None and A.world2190('l', 'a', None) is None


def test_the_steps_ask_for_it():
    s = open(A.__file__, encoding='utf-8').read(); assert s.count('world2190(lib_id, key, ') == 3
    assert "title), world2190(lib_id, key, abs_updates['title'])))" in s and "world2190(lib_id, key, meta.get('title'))))" in s


def test_the_pass_over_the_stock(monkeypatch):
    its = {}
    def add(i, t, lib='a-lib', ser='World of Warcraft', tags=()): its[i] = {'id': i, 'libraryId': lib, 'path': f'/b/{t}', 'media': {'tags': list(tags), 'metadata': {'title': t, 'subtitle': '', 'authorName': f'Writer {i}', 'seriesName': ser, 'series': [{'name': ser}]}}}
    add('v', VJ); add('1', 'War Crimes'); add('2', 'Illidan'); add('3', 'World of Warcraft: Traveler', ser='World of Warcraft: Traveler'); wrote = []
    def upd(i, k, t, up, *a, **q): wrote.append((i, up)); its[i]['media']['metadata'].update(up); return True
    for n, v in dict(LIBRARY_IDS=['a-lib'], RESULTS={'a-lib_v': {'compare': {'Titel': [VJ, VJ, VJ]}}}, HC_CACHE={'a-lib_v': {'t': VJ}}, MANUAL_FIELDS={}, SOURCE_STATE={}, DRY_RUN=False, abs_update=upd, library_nonfiction1103=lambda l: False).items(): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(E, 'A', A, raising=False); monkeypatch.setattr(E, 'full', lambda i: copy.deepcopy(its[i])); monkeypatch.setattr(E, 'lib_series_names732', lambda l: {'world of warcraft', 'world of warcraft: traveler'})
    go = lambda: (wrote.clear(), E.own_titles852([('a-lib', i) for i in its.values()], {}, False))[0] or list(wrote)
    assert go() == []; add('4', 'Sylvanas'); its['v']['media']['tags'] = ['lock_title']; assert go() == []
    its['v']['media']['tags'] = []; assert go() == [('v', {'title': VS})] and go() == []


# ---- F2195 / F2196
P = 'A Tale of the Coven'; SAL = ('R.A. Salvatore',)


def vol(w, i, no, t, c):
    u = f"v{no}.html"; w.map[:] = [(f"v{n}.html", f"{P} {n}: {x}") for n, x in ((1, T1), (2, T2), (3, T3))]; w.pages[u] = html_(P, t, 'R.A. Salvatore', 'Jul 24, 2019', 3 + no, f'Colleen Delany as {c}, Kimberly Gilbert as Narrator', isbn=f'978164541913{no}')
    w.its[i] = item(i, f'{t} [Dramatized Adaptation]', 60 * (3 + no), SAL, path=f'R.A. Salvatore/{P}/0{no} - {t} [Dramatized Adaptation] {{Full Cast}}', readers=('Full Cast',))


T1, T2, T3 = 'Child of a Mad God', 'Reckoning of Fallen Gods', 'Song of the Risen God'
ser = lambda w, i: [(s['name'], s['sequence']) for s in w.m(i)['series']]
ed = lambda no, t, s='The Coven': item(f'o{no}', t, 900, SAL, series=[(s, str(no))], meta={'authorName': SAL[0], 'seriesName': f'{s} #{no}'})


@pytest.fixture
def two(w): vol(w, 'c', 1, T1, 'Aoleyn'); vol(w, 'r', 2, T2, 'Khotai'); return w


def test_without_any_edition_the_publishers_name(two): two.run(); assert ser(two, 'c') == [(P, '1')] and ser(two, 'r') == [(P, '2')]; two.wrote.clear(); two.run(); assert not two.wrote


def test_the_row_follows_in_the_same_run_and_stays(two):
    two.run(); two.other = [ed(2, T2)]; two.wrote.clear(); two.run()
    assert ser(two, 'c') == [('The Coven', '1')] and ser(two, 'r') == [('The Coven', '2')] and sorted(i for i, u in two.wrote if 'series' in u) == ['c', 'r']
    two.wrote.clear(); two.run(); assert not two.wrote
    two.other = []; two.run(); assert not two.wrote  # the edition is being replaced
    del two.its['r']; two.run(); assert not two.wrote and ser(two, 'c') == [('The Coven', '1')]  # the volume that knew it is gone


def test_a_new_volume_and_a_quick_run(two):
    two.other = [ed(2, T2)]; two.run(); assert ser(two, 'c') == [('The Coven', '1')]
    vol(two, 's', 3, T3, 'Talmadge'); two.run(only_new=True); assert ser(two, 's') == [('The Coven', '3')]
    two.wrote.clear(); two.run(); assert not two.wrote


def test_a_quick_run_with_the_first_known_volume(w):
    vol(w, 'c', 1, T1, 'Aoleyn'); w.run(); assert ser(w, 'c') == [(P, '1')]
    vol(w, 'r', 2, T2, 'Khotai'); w.other = [ed(2, T2)]; w.run(only_new=True); assert ser(w, 'c') == [('The Coven', '1')]


@pytest.mark.parametrize('how', ['lock', 'manual', 'ignore', 'yours'])
def test_yours_stays(two, how, monkeypatch):
    two.run(); two.other = [ed(2, T2)]
    if how == 'lock': two.its['c']['media']['tags'] = ['lock_series']
    if how == 'manual': monkeypatch.setattr(A, 'MANUAL_FIELDS', {f'{GA}_c': {'series': 1}})
    if how == 'ignore': monkeypatch.setattr(A, 'OVERRIDES', {f'{GA}_c': {'ignore': True}})
    if how == 'yours': two.m('c')['series'] = [{'name': 'Mine', 'sequence': '1'}]
    before = ser(two, 'c'); two.run(); assert ser(two, 'c') == before and ser(two, 'r') == [('The Coven', '2')]


def test_who_names_the_row():
    e = lambda s, no, work=None, au='B', **k: {'kind': 'ga', 'hit': {'pages': [{'authors': [au]}], 'label': {'series': s, 'no': no}}, 'work': work and {'series': work}, 'w': {}, **k}
    m = lambda *r: {'books': {str(i): x for i, x in enumerate(r)}}; n = lambda *r: G.row_name(m(*r), '0', r[0]); M, W, X = 'The Mistborn Saga', 'Era 2', 'Era 1'
    assert n(e('Mistborn', '6'), e('Mistborn', '1', [[X, '1'], [M, '1']]), e('Mistborn', '5', [[W, '2'], [M, '5'], ['The Cosmere', '']])) == M  # only this one has the publisher's numbers everywhere
    assert n(e('Mistborn', '6'), e('Mistborn', '1', [[X, '1'], [M, '1']])) == '' and n(e('Mistborn', '6', row=M), e('Mistborn', '1', [[X, '1'], [M, '1']])) == M
    assert n(e('Coven', '1'), e('Coven', '2', [['The Coven', '2']], au='Z')) == '' == n(e('Coven', '1'), e('Other', '2', [['The Coven', '2']])) == n(e('Coven', '1'), e('Coven', '2', [['Y', '3']])) == n(e('Coven', None), e('Coven', '2', [['Y', '2']]))


# ---- second review
def _b(no, work=None, s='Mistborn', **k): return {'kind': 'ga', 'hit': {'pages': [{'authors': ['B']}], 'label': {'series': s, 'no': no}}, 'work': work and {'series': work}, 'w': {}, **k}
def _n(*r): return G.row_name({'books': {str(i): x for i, x in enumerate(r)}}, '0', r[0])


def test_part_series_give_no_name():
    one = [_b(str(i), [['Era 1', str(i)]]) for i in (1, 2, 3)]
    assert _n(_b('5'), *one, _b('4', [['Era 2', '1']])) == '' and _n(_b('5', row='Saga'), *one, _b('4', [['Era 2', '1']])) == 'Saga'
    assert _n(_b('5'), *[_b(str(i), [['Era 1', str(i)], ['Mistborn', '']]) for i in (1, 2, 3)]) == ''  # the publisher's own series is here, too
    assert _n(_b('5'), *one, _b('4', [['Saga', '4']])) == 'Era 1'  # most volumes


def test_a_passing_fault_does_not_drag_the_row():
    e = _b('1', row='The Coven'); good, bad = _b('2', [['The Coven', '2']]), _b('2', [['Wrong', '2']])
    assert _n(e, bad) == 'The Coven' and e['turn'][0] == 'Wrong' and _n(e, good) == 'The Coven' and 'turn' not in e
    _n(e, bad); e['turn'][1] -= 90000; assert _n(e, bad) == 'Wrong'  # it stood for a day: renamed for good


def test_a_new_volume_takes_the_row_of_its_sisters(): assert _n(_b('3'), _b('1', row='The Coven')) == 'The Coven' and _n(_b('3'), _b('1', row='A'), _b('2', row='B')) == ''


def test_a_short_title_stays_short_when_a_volume_is_away(): assert S.own_title810(VJ, WOW, 'English', VJ, (VJ, VS), world(2)) == VS and S.own_title810(VJ, WOW, 'English', VJ, (VJ, VJ), world(2)) is None and S.own_title810('Star Wars: Thrawn: Alliances', [{'name': 'Star Wars'}], 'English', None, ('', 'Thrawn: Alliances'), world(9)) is None
