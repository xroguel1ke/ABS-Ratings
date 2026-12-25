"""F1902: a missing volume gets OUR number, not Hardcover's, where Hardcover counts the series differently ('Ilse Witch' #19 there, #18 here)."""
import ebook_meta as E, abs_ratings as A
from test_f1160_reader_cases import shelf  # noqa: F401

SH, VO = 'Shannara (Chronological Order)', 'The Voyage of the Jerle Shannara'


def brooks(mk, *new):
    au = [mk('a', i, t, s, author='Terry Brooks') for i, t, s in (('16', 'The Elf Queen', [(SH, '16')]), ('17', 'The Talismans', [(SH, '17')]), ('21', 'Jarka Ruus', [(SH, '21')]), ('22', 'Tanequil', [(SH, '22')]), *new)]
    return au, {k: v['id'] for k, v in A.HC_CACHE.items()}


def test_the_neighbours_say_how_hardcover_counts(shelf):  # noqa: F811
    mk, out, ans, asked = shelf; au, hid = brooks(mk, ('v1', 'Ilse Witch', [(VO, '1')]), ('v2', 'Antrax', [(VO, '2')]), ('v3', 'Morgawr', [(VO, '3')]))
    ans.update({hid['a_v1']: ('Ilse Witch', [(VO, 1), (SH, 19)]), hid['a_v2']: ('Antrax', [(VO, 2), (SH, 20)]), hid['a_v3']: ('Morgawr', [(VO, 3), (SH, 21)]), hid['a_16']: ('The Elf Queen', [(SH, 17)]), hid['a_17']: ('The Talismans', [(SH, 18)]), hid['a_21']: ('Jarka Ruus', [(SH, 22)])})
    assert E.sub_series1161([], au, False, {}) == {'a_v1', 'a_v2', 'a_v3'} and out == [('a_v1', [(VO, '1'), (SH, '18')], 'series_gap1161'), ('a_v2', [(VO, '2'), (SH, '19')], 'series_gap1161'), ('a_v3', [(VO, '3'), (SH, '20')], 'series_gap1161')]
    assert len(asked) == 2  # the new books, then their neighbours together


def test_neighbours_that_disagree_or_no_answer(shelf, monkeypatch):  # noqa: F811
    mk, out, ans, _ = shelf; au, hid = brooks(mk, ('v1', 'Ilse Witch', [(VO, '1')]))
    au += [mk('a', i, t, [(SH, i)], author='Terry Brooks') for i, t in (('19', 'Antrax'), ('20', 'Morgawr'))]; ans.update({hid['a_v1']: ('Ilse Witch', [(SH, 19)]), hid['a_17']: ('The Talismans', [(SH, 17)]), hid['a_21']: ('Jarka Ruus', [(SH, 22)])})
    assert E.sub_series1161([], au, False, {}) == set() and out == []
    ans[hid['a_17']] = ('The Talismans', [(SH, 18)]); real = E._hc_live855
    monkeypatch.setattr(E, '_hc_live855', lambda q, v=None, wait=60: None if hid['a_21'] in v['i'] else real(q, v)); assert E.sub_series1161([], au, False, {}) == set() and out == []  # an outage is no proof
    monkeypatch.setattr(E, '_hc_live855', real); assert E.sub_series1161([], au, False, {}) == {'a_v1'} and out[0][1][-1] == (SH, '18')


def test_the_same_count_stays_as_it_was(shelf):  # noqa: F811
    mk, out, ans, _ = shelf; au, hid = brooks(mk, ('v1', 'Ilse Witch', [(VO, '1')]))
    au += [mk('a', i, t, [(SH, i)], author='Terry Brooks') for i, t in (('19', 'Antrax'), ('20', 'Morgawr'))]; ans.update({hid['a_v1']: ('Ilse Witch', [(SH, 18)]), hid['a_17']: ('The Talismans', [(SH, 17)])}); assert E.sub_series1161([], au, False, {}) == {'a_v1'} and out[0][1][-1] == (SH, '18')


# ---- second review (2026-12-25): the neighbours are those in HARDCOVER'S count
S = 'Damsels Road'


def saga(mk, ans, have, new, lib='a', own=(), first=1):
    """have {our number: Hardcover's number or None}, new [(id, title, Hardcover's number)]"""
    au = [mk(lib, f'{lib}h{x}', f'Volume {chr(65 + x)}', [(S, str(x)), *([(VO, str(own[x]))] if x in own else [])], author='Terry Brooks') for x in have] + [mk(lib, f'{lib}{i}', t, [(VO, str(first))], author='Terry Brooks') for i, t, _ in new]
    for n, (_, it) in enumerate(au): A.HC_CACHE[f"{lib}_{it['id']}"]['id'] = n + (500 if lib == 'a' else 700)  # each its own record
    for x, y in have.items(): ans[A.HC_CACHE[f'{lib}_{lib}h{x}']['id']] = (f'Volume {chr(65 + x)}', [(S, y)] if y else [])
    for i, t, y in new: ans[A.HC_CACHE[f'{lib}_{lib}{i}']['id']] = (t, [(S, y)])
    return au


def got(out): return {k: s[-1][1] for k, s, _ in out if s[-1][0] == S}


def test_a_count_that_differs_by_several(shelf):  # noqa: F811
    mk, out, ans, _ = shelf; au = saga(mk, ans, {x: x + 4 for x in (1, 2, 3, 4, 6, 7, 8, 9)}, [('n', 'New One', 9)]); assert E.sub_series1161([], au, False, {}) == {'a_an'} and got(out) == {'a_an': '5'}


def test_an_extra_novella_between_two_volumes(shelf):  # noqa: F811
    """Hardcover's extra one is between our 3 and 4 (its #4): behind it the count differs by one, before it not - and a hole with the extra one in it is not decided."""
    mk, out, ans, _ = shelf; au = saga(mk, ans, {1: 1, 3: 3, 4: 5, 5: 6, 7: 8, 8: 9}, [('n', 'New One', 7), ('m', 'New Two', 2)]); assert E.sub_series1161([], au, False, {}) == {'a_an', 'a_am'} and got(out) == {'a_an': '6', 'a_am': '2'}
    out.clear(); A.HC_CACHE.clear(); ans.clear(); au = saga(mk, ans, {1: 1, 2: 2, 5: 6, 6: 7}, [('n', 'New One', 4)]); assert E.sub_series1161([], au, False, {}) == set() and out == []


def test_known_on_one_side_only(shelf):  # noqa: F811
    mk, out, ans, _ = shelf; au = saga(mk, ans, {1: 2, 2: 3}, [('n', 'New One', 4)], own={2: 0}); assert E.sub_series1161([], au, False, {}, only={'a_an'}) == set()  # F2042: the first one of its own series there
    out.clear(); A.HC_CACHE.clear(); ans.clear(); au = saga(mk, ans, {1: 2, 2: 3}, [('n', 'New One', 4)], first=3, own={1: 1, 2: 2}); assert E.sub_series1161([], au, False, {}, only={'a_an'}) == {'a_an'} and got(out) == {'a_an': '3'}  # behind the last one, without a hole
    out.clear(); A.HC_CACHE.clear(); ans.clear(); au = saga(mk, ans, {1: None, 2: 3, 5: None, 6: None}, [('n', 'New One', 5)]); assert E.sub_series1161([], au, False, {}) == set() and out == []  # what is #4 there?


def test_no_volume_known_there(shelf):  # noqa: F811
    mk, out, ans, _ = shelf; au = saga(mk, ans, {1: None, 2: None, 6: None}, [('n', 'New One', 4)]); assert E.sub_series1161([], au, False, {}) == set() and out == []  # #3, #4 or #5
    out.clear(); A.HC_CACHE.clear(); ans.clear(); au = saga(mk, ans, {1: None, 3: None}, [('n', 'New One', 2)]); assert E.sub_series1161([], au, False, {}) == {'a_an'} and got(out) == {'a_an': '2'}  # as before


def test_two_editions_with_two_numbers(shelf):  # noqa: F811
    mk, out, ans, _ = shelf; have = {1: 1, 2: 2, 4: 4}; au, eb = saga(mk, ans, have, [('n', 'New One', 3)]), saga(mk, ans, have, [('n', 'New One', 4)], 'e'); assert E.sub_series1161(eb, au, False, {}) == set() and out == []
    ans[A.HC_CACHE['e_en']['id']] = ('New One', [(S, 3)]); assert E.sub_series1161(eb, au, False, {}) == {'a_an', 'e_en'} and got(out) == {'a_an': '3', 'e_en': '3'}


def test_different_books_with_one_core_title(shelf):  # noqa: F811
    mk, out, ans, _ = shelf; au = saga(mk, ans, {1: 1, 2: 2, 4: 4}, [('n', 'Genghis: Birth of an Empire', 3), ('m', 'Genghis: Lords of the Bow', 9)]); ans[A.HC_CACHE['a_am']['id']] = ('Genghis: Lords of the Bow', []); assert E.sub_series1161([], au, False, {}) == set() and out == []


def test_a_record_that_is_gone_and_the_second_run(shelf, monkeypatch):  # noqa: F811
    """Hardcover joined the record of one volume with another one: it says nothing, the others still do. The answers are kept: no request in the second run, no change."""
    mk, out, ans, asked = shelf; mk.keep(); au = saga(mk, ans, {1: 2, 2: 3, 4: 5, 5: 6}, [('n', 'New One', 4)]); gone = A.HC_CACHE['a_ah5']['id']; real = E._hc_live855
    monkeypatch.setattr(E, '_hc_live855', lambda q, v=None, wait=60: {'books': [b for b in real(q, v)['books'] if b['id'] != gone]}); assert E.sub_series1161([], au, False, {}) == {'a_an'} and got(out) == {'a_an': '3'} and len(asked) == 2
    out.clear(); asked.clear(); au[-1][1]['media']['metadata']['series'] = [{'name': VO, 'sequence': '1'}]; au[-1][1]['media']['metadata']['seriesName'] = VO + ' #1'; assert E.sub_series1161([], au, True, {}) == {'a_an'} and asked == []  # taken from the kept answers
    out.clear(); assert E.sub_series1161([], au, False, {}) == set() and out == asked == []


# ---- F2042 (second review of F2040): a thin shelf
NEAR = {'a_17': ('The Talismans', [(SH, 18)]), 'a_21': ('Jarka Ruus', [(SH, 22)])}


def test_a_longer_hole_needs_a_volume_of_its_own_series(shelf):  # noqa: F811
    """Without 'Ilse Witch' (#19 there, too) 'Antrax' got #18: its #1 has no room between 'The Talismans' and it."""
    mk, out, ans, _ = shelf; real = NEAR
    au, hid = brooks(mk, ('v2', 'Antrax', [(VO, '2')])); ans.update({hid['a_v2']: ('Antrax', [(VO, 2), (SH, 19)]), **{hid[k]: v for k, v in real.items()}}); assert E.sub_series1161([], au, False, {}) == set() and out == []
    assert E.sub_series1161([], [x for x in au if x[1]['id'] in ('16', '17', 'v2')], False, {}, only={'a_v2'}) == set() and out == []  # nor behind the last volume here


def test_a_volume_of_its_own_series_says_the_same(shelf):  # noqa: F811
    mk, out, ans, _ = shelf; real = NEAR; au, hid = brooks(mk, ('v2', 'Antrax', [(VO, '2')]), ('v3', 'Morgawr', [(VO, '3'), (SH, '20')])); ans.update({hid['a_v2']: ('Antrax', [(VO, 2), (SH, 20)]), **{hid[k]: v for k, v in real.items()}})
    assert E.sub_series1161([], au, False, {}) == {'a_v2'} and out == [('a_v2', [(VO, '2'), (SH, '19')], 'series_gap1161')]  # 'Morgawr' says the same


def test_two_new_ones_with_one_number_there(shelf):  # noqa: F811
    mk, out, ans, _ = shelf; au = saga(mk, ans, {1: 1, 4: 4}, [('n', 'New One', 2), ('m', 'New Two', 2)]); assert E.sub_series1161([], au, False, {}) == set() and out == []
    out.clear(); A.HC_CACHE.clear(); ans.clear(); au = saga(mk, ans, {1: 1, 4: 4}, [('n', 'New One', 2), ('m', 'New Two', 3)]); assert E.sub_series1161([], au, False, {}) == {'a_an', 'a_am'} and got(out) == {'a_an': '2', 'a_am': '3'}


def test_a_book_without_a_series_of_its_own(shelf):  # noqa: F811
    mk, out, ans, _ = shelf
    for have, new, ok in (({1: 1, 2: 2, 5: 5}, 3, True), ({1: 1, 2: 2, 5: 6}, 3, False), ({1: None, 2: None}, 3, True), ({1: None, 2: None, 6: None}, 4, False), ({1: 1, 2: 2}, 3, True)):
        out.clear(); A.HC_CACHE.clear(); ans.clear(); au = saga(mk, ans, have, [('n', 'New One', new)]); au[-1][1]['media']['metadata'].update(seriesName='', series=[])
        assert E.sub_series1161([], au, False, {}, only={'a_an'}) == ({'a_an'} if ok else set()), have
