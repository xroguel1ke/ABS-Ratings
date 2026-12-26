"""F2040 / F2041: the number in the umbrella series from the row of our own volumes ('Antrax' = 'Shannara (Chronological Order)' #19), and a series Hardcover counts otherwise."""
import ebook_meta as E, abs_ratings as A, pytest
from test_f1160_reader_cases import shelf  # noqa: F401

SH, VO, HI, HE = 'Shannara (Chronological Order)', 'The Voyage of the Jerle Shannara', 'High Druid of Shannara', 'Heritage of Shannara'
HELD = [('16', 'The Elf Queen', [(HE, '3'), (SH, '16')], 17), ('17', 'The Talismans', [(HE, '4'), (SH, '17')], 18), ('18', 'Ilse Witch', [(VO, '1'), (SH, '18')], 19), ('21', 'Jarka Ruus', [(HI, '1'), (SH, '21')], 22), ('22', 'Tanequil', [(HI, '2'), (SH, '22')], 23)]


def brooks(mk, ans, new, held=HELD, lib='a', plus=0):
    """new [(id, title, series, Hardcover's number or None)]; Hardcover: number + its own"""
    au = [mk(lib, lib + i, t, s, author='Terry Brooks') for i, t, s, _ in [*held, *new]]
    for n, (i, t, s, q) in enumerate([*held, *new]):
        A.HC_CACHE[f'{lib}_{lib}{i}']['id'] = n + 500 + plus; ans[n + 500 + plus] = (t, [(SH, q)] if q else [])
    return au


ANTRAX = ('n', 'Antrax', [(VO, '2')], 19)


@pytest.mark.parametrize('only', [None, {'a_an'}])
def test_antrax(shelf, only):  # noqa: F811
    """Hardcover has #19 for 'Ilse Witch' AND 'Antrax': its number alone decides nothing."""
    mk, out, ans, asked = shelf; au = brooks(mk, ans, [ANTRAX]); assert E.sub_series1161([], au, False, {}, only=only) == {'a_an'} and out == [('a_an', [(VO, '2'), (SH, '19')], 'series_gap1161')] and len(asked) == 2
    out.clear(); au[-1][1]['media']['metadata']['seriesName'] = f'{VO} #2, {SH} #19'; assert E.sub_series1161([], au, False, {}, only=only) == set() and out == []


def test_two_new_ones_and_both_editions(shelf):  # noqa: F811
    mk, out, ans, _ = shelf; new = [ANTRAX, ('m', 'Morgawr', [(VO, '3')], 21)]; au, eb = brooks(mk, ans, new), brooks(mk, ans, new, lib='e')
    assert E.sub_series1161(eb, au, False, {}) == {'a_an', 'a_am', 'e_en', 'e_em'} and {(k, s[-1]) for k, s, _ in out} == {('a_an', (SH, '19')), ('e_en', (SH, '19')), ('a_am', (SH, '20')), ('e_em', (SH, '20'))}
    out.clear(); mk.off = {'a_an'}; au, eb = brooks(mk, ans, [ANTRAX]), brooks(mk, ans, [ANTRAX], lib='e'); assert E.sub_series1161(eb, au, False, {}) == set() and out == []  # together or none


@pytest.mark.parametrize('new, held', [
    (('n', 'Antrax', [(VO, '2')], None), HELD),  # Hardcover does not list it there: one volume alone is no proof
    (('n', 'Antrax', [(VO, '2')], 26), HELD),  # it stands somewhere else there
    (('n', 'Antrax', [(VO, '4')], 19), HELD),  # no room: #21 is held
    (('n', 'Antrax', [(VO, '2.5')], 19), HELD), (('n', 'Antrax', [(VO, '0')], 19), HELD), (('n', 'Antrax', [], 19), HELD),  # no volume of a row
    (ANTRAX, HELD[:3]),  # nothing behind it
    (ANTRAX, [*HELD, ('x', 'Another One', [(SH, '19')], 20)]),  # taken
    (ANTRAX, [*HELD, ('x', 'A Novella', [(VO, '1.5'), (SH, '20')], 21)]),  # a novella counts there
    (ANTRAX, [*HELD, ('x', 'Voyage Five', [(VO, '5'), (SH, '24')], 25)]),  # another distance
    (ANTRAX, [*HELD, ('x', 'Voyage Five', [(VO, '5')], 25)]),  # a fifth volume has no room
])
def test_not_proven(shelf, new, held):  # noqa: F811
    mk, out, ans, _ = shelf; au = brooks(mk, ans, [new], held); E.sub_series1161([], au, False, {}); assert not [x for x in out if x[0] == 'a_an']


def test_without_a_number_of_hardcover(shelf):  # noqa: F811
    """Volumes on both sides, or two in front and a gap they fill."""
    row = [('1', 'One', [(VO, '1'), (SH, '18')], None), ('4', 'Four', [(VO, '4'), (SH, '21')], None), ('5', 'Other', [(HI, '1'), (SH, '22')], None), ('6', 'Before', [(HE, '1'), (SH, '17')], None)]
    mk, out, ans, _ = shelf; au = brooks(mk, ans, [('n', 'Antrax', [(VO, '2')], None)], row); assert E.sub_series1161([], au, False, {}) == {'a_an'} and out[0][1][-1] == (SH, '19')
    out.clear(); A.HC_CACHE.clear(); ans.clear(); two = [('1', 'One', [(VO, '1'), (SH, '18')], None), ('2', 'Two', [(VO, '2'), (SH, '19')], None)]
    au = brooks(mk, ans, [('n', 'Morgawr', [(VO, '3')], None)], [*two, ('5', 'Other', [(HI, '1'), (SH, '21')], None)]); assert E.sub_series1161([], au, False, {}) == {'a_an'} and out[0][1][-1] == (SH, '20')
    out.clear(); A.HC_CACHE.clear(); ans.clear(); au = brooks(mk, ans, [('n', 'Morgawr', [(VO, '3')], None)], [*two, ('5', 'Other', [(HI, '1'), (SH, '22')], None)]); assert E.sub_series1161([], au, False, {}) == set() and out == []  # room is left


def test_never_the_other_way_round(shelf):  # noqa: F811
    """'Jarka Ruus' is no volume of the 'Voyage': there the umbrella would be the row and the sub-series the count."""
    mk, out, ans, _ = shelf; held = [('18', 'Ilse Witch', [(VO, '1'), (SH, '18')], None), ('20', 'Morgawr', [(VO, '3'), (SH, '20')], None), ('24', 'Late One', [(VO, '7'), (SH, '24')], None), ('22', 'Tanequil', [(SH, '22')], None)]
    au = brooks(mk, ans, [('n', 'Jarka Ruus', [(SH, '21')], None)], held); assert E.sub_series1161([], au, False, {}) == set() and out == []


def test_yours_and_what_was_taken_off(shelf):  # noqa: F811
    mk, out, ans, _ = shelf; au = brooks(mk, ans, [ANTRAX]); run = lambda: E.sub_series1161([], au, False, {})
    mk.last[('a_an', 'series')] = {'old': [{'name': SH, 'sequence': '19'}], 'new': [{'name': VO, 'sequence': '2'}]}; assert run() == set(); mk.last.clear()
    A.MANUAL_FIELDS['a_an'] = {'series': 1}; assert run() == set(); A.MANUAL_FIELDS.clear()
    au[-1][1]['media']['tags'] = ['lock_series']; assert run() == set() and out == []; au[-1][1]['media']['tags'] = []; assert run() == {'a_an'}


def test_an_outage_is_not_not_listed(shelf, monkeypatch):  # noqa: F811
    """Second review: without an answer of Hardcover for the new book the row alone writes nothing, the next run asks again."""
    row = [('1', 'One', [(VO, '1'), (SH, '18')], None), ('4', 'Four', [(VO, '4'), (SH, '21')], None), ('5', 'Other', [(HI, '1'), (SH, '22')], None)]
    mk, out, ans, _ = shelf; au = brooks(mk, ans, [('n', 'Antrax', [(VO, '2')], None)], row); real = E._hc_live855
    monkeypatch.setattr(E, '_hc_live855', lambda q, v=None, wait=60: None); assert E.sub_series1161([], au, False, {}) == set() and out == []
    monkeypatch.setattr(E, '_hc_live855', real); assert E.sub_series1161([], au, False, {}) == {'a_an'} and out[0][1][-1] == (SH, '19')


@pytest.mark.parametrize('q, right', [(None, None), (14, '14')])
def test_the_gap_belongs_to_the_other_row(shelf, q, right):  # noqa: F811
    """Second review: 'Voyage' #1 and #2 are 10 and 11, 13 is #2 of another row: 12 is its #1, not our #3 (that is 14)."""
    mk, out, ans, _ = shelf; row = [('1', 'One', [(VO, '1'), (SH, '10')], 10), ('2', 'Two', [(VO, '2'), (SH, '11')], 11), ('4', 'Four', [(HI, '2'), (SH, '13')], 13), ('9', 'Nine', [(HE, '1'), (SH, '15')], 15)]
    au = brooks(mk, ans, [('n', 'Three', [(VO, '3')], q)], row); E.sub_series1161([], au, False, {}); assert [s[-1][1] for k, s, _ in out if k == 'a_an'] == ([right] if right else [])


def test_the_row_has_the_language_of_the_book(shelf):  # noqa: F811
    """A translation in two parts counts otherwise: the English volumes are no row for a German one."""
    mk, out, ans, _ = shelf; au = brooks(mk, ans, [ANTRAX]); au[-1][1]['media']['metadata']['language'] = 'German'
    for x in au[:2]: x[1]['media']['metadata']['language'] = 'German'
    assert E.sub_series1161([], au, False, {}) == set() and out == []


# ---- F2041
S = 'Damsels Road'


def saga(mk, ans, have, new):
    """have {our number: Hardcover's}; Hardcover's main series says the same: it counts otherwise (clash)"""
    au = [mk('a', f'h{x}', f'Volume {chr(65 + x)}', [(S, str(x))], author='Terry Brooks') for x in have] + [mk('a', 'n', 'New One', [], author='Terry Brooks')]
    for n, (x, y) in enumerate([*have.items(), (0, new)]):
        k = f'a_h{x}' if x else 'a_n'; A.HC_CACHE[k].update(id=n + 500, sp=[S.lower(), float(y)]); ans[n + 500] = (f'Volume {chr(65 + x)}' if x else 'New One', [(S, y)])
    return au


def test_another_count_on_both_sides(shelf):  # noqa: F811
    mk, out, ans, asked = shelf; mk.keep(); au = saga(mk, ans, {1: 2, 2: 3, 4: 5, 5: 6}, 4); assert E.sub_series1161([], au, False, {}) == {'a_n'} and out[0][1] == [(S, '3')] and len(asked) == 1 and set(asked[0]) == {500, 501, 502, 503, 504}  # the volumes beside it in the same question


def test_another_order_or_one_side_only(shelf):  # noqa: F811
    mk, out, ans, _ = shelf; mk.keep(); au = saga(mk, ans, {1: 3, 2: 2, 4: 5, 5: 6}, 4); assert E.sub_series1161([], au, False, {}) == set() and out == []  # 1 and 2 are swapped there: no shift settles it


def test_one_side_only(shelf):  # noqa: F811
    mk, out, ans, _ = shelf; mk.keep(); au = saga(mk, ans, {1: 2, 2: 3}, 4); assert E.sub_series1161([], au, False, {}, only={'a_n'}) == set() and out == []


def test_no_request_of_its_own(shelf):  # noqa: F811
    """The new book's answer is kept, those of the others are not: nothing is asked for the sake of F2041, nothing is written."""
    mk, out, ans, asked = shelf; mk.keep(); au = saga(mk, ans, {1: 2, 2: 3, 4: 5, 5: 6}, 4); E.hc_lists1161([504]); asked.clear(); assert E.sub_series1161([], au, False, {}) == set() and out == asked == []


# ---- F2043: the umbrella was renamed to its bare name, Hardcover still has it by its orders
PU = 'Shannara (Publication Order)'


def bare(mk, ans, new, kept=True, pub=lambda n: 40 - n):
    early = [(f'e{x}', f'Early {chr(64 + x)}', [(SH, str(x))], x) for x in range(1, 9)]; au = brooks(mk, ans, new, [*early, *HELD])
    for n, (h, (t, ls)) in enumerate(sorted(ans.items())): ans[h] = (t, [*ls, (PU, pub(n))] if ls else ls)
    for _, it in au:
        m = it['media']['metadata']; m['seriesName'] = str(m.get('seriesName') or '').replace(SH, 'Shannara'); m['series'] = [dict(s, name=s['name'].replace(SH, 'Shannara')) for s in m.get('series') or []]
    if kept: E.hc_lists1161(list(ans))
    return au


@pytest.mark.parametrize('only', [None, {'a_an', 'a_am'}])
@pytest.mark.parametrize('kept', [True, False])
def test_a_renamed_umbrella(shelf, only, kept, monkeypatch):  # noqa: F811
    """'Antrax' and 'Morgawr' in 'Shannara'; without kept answers the volumes ride along in the question for the new books."""
    mk, out, ans, asked = shelf; mk.keep(); monkeypatch.setattr(A, 'SERIES_ALIASES', {'a': {SH: 'Shannara'}}); au = bare(mk, ans, [ANTRAX, ('m', 'Morgawr', [(VO, '3')], 21)], kept); asked.clear()
    assert E.sub_series1161([], au, False, {}, only=only) == {'a_an', 'a_am'} and {(k, s[-1]) for k, s, _ in out} == {('a_an', ('Shannara', '19')), ('a_am', ('Shannara', '20'))} and len(asked) == (0 if kept else 1)


def test_which_order_of_hardcover(shelf):  # noqa: F811
    o = lambda names, *rows: E.order2043(names, {x: [[(SH, a), (PU, b)]] for x, a, b in rows}); three = ((1, 1, 9), (2, 2, 11), (3, 3, 10))
    assert o({'Shannara'}, *three) == SH and o({'Shannara'}, *[(x, b, a) for x, a, b in three]) == PU
    assert o({'Shannara'}, *three[:2]) is None  # two volumes prove nothing
    assert o({'Shannara'}, (1, 1, 1), (2, 2, 2), (3, 3, 3)) is None  # both fit
    assert o({'Shannara'}, (1, 2, 9), (2, 3, 11), (3, 4, 10)) is None  # neither has our numbers
    assert o({SH}, *three) is None and o({'Other'}, *three) is None
    assert E.order2043({'Shannara'}, {x: [[(SH, x), ('Shannara', x + 1)]] for x in (1, 2, 3)}) is None  # Hardcover has one with the bare name, too
    assert o({'Shannara'}, *three, (4, 4, 4)) == SH  # they agree on one volume, the others decide
    assert E.order2043({'Shannara'}, {x: [[(SH, x), *([(PU, x)] if x < 3 else [])]] for x in (1, 2, 3, 4)}) is None  # nothing here speaks against the other one


def test_all_answers_decide_the_order(shelf, monkeypatch):  # noqa: F811
    """Second review: three kept answers show one order, the others (asked for the claim) that both agree there: nothing written."""
    mk, out, ans, asked = shelf; mk.keep(); au = bare(mk, ans, [ANTRAX], False); ids = sorted(ans)
    for h in ids[:3]: ans[h] = (ans[h][0], [x for x in ans[h][1] if x[0] != PU])
    for h in ids[3:]: ans[h] = (ans[h][0], [(n, dict(ans[h][1])[SH]) if n == PU else (n, q) for n, q in ans[h][1]])
    E.hc_lists1161([*ids[:3], ids[-1]]); asked.clear(); assert E.sub_series1161([], au, False, {}, only={'a_an'}) == set() and out == [] and len(asked) == 1


def test_the_new_book_stands_in_the_bare_name(shelf):  # noqa: F811
    """Second review: Hardcover has a 'Shannara', too, only the new book says so: its number there is none of the order."""
    mk, out, ans, _ = shelf; mk.keep(); au = bare(mk, ans, [('19', 'Antrax', [(SH, '19')], 20), ('n', 'Side Story', [], 21)]); h = max(ans); run = lambda: E.sub_series1161([], au, False, {}, only={'a_an'})
    ans[h] = ('Side Story', [('Shannara', 21)]); E._KEEP855.update(all=None); __import__('sqlite3').connect(E._KEEP855['path']).executescript('DELETE FROM a'); E.hc_lists1161(list(ans)); assert run() == set() and out == []
