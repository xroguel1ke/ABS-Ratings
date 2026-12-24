"""Review of F1270 - F1272 (2026-12-24): pages of another volume, books published by their author first, series told out of order, a refused year in the log."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abs_ratings as A, ebook_meta as E, year_imprint as Y, year_source as YS
from test_f1270_weak_years import D, dark, lib  # noqa: F401 (fixture)


def test_the_page_of_another_volume():
    yr = {'o': [2012], 'f': [2012], 't': [2013]}; assert D(yr, [2014], hc=[2015]) is None                    # Sphären der Macht = The Broken Eye (2014)
    assert D(yr, [2013], hc=[2013]) == 2012 and D({'f': [2020], 't': [2023]}, [2021], hc=[2021], ey=[2021]) == 2020   # Slime 16


def test_not_asked_is_not_unknown():
    assert D({'f': [2021], 'c': [2021], 't': [2023]}, [2023], hc=[2023], asked=False) is None is D({'c': [2018], 'b': [2022], 't': [2022]}, [2024], ol=[2024], asked=False)


def test_one_line_for_the_whole_series(lib):
    for q in range(1, 5): lib['add'](f'e{q}', q, str(2020 + q), hc=[2020 + q], yr={'c': [2017], 'f': [2017], 't': [2020 + q]})
    assert lib['run']() == [('e1', '2017')] and lib['run']() == []                                              # Solo Leveling: only the first volume is proven


def test_three_volumes_of_one_year(lib):
    for q in range(1, 4): lib['add'](f'e{q}', q, '2010', hc=[2010], yr={'f': [2008], 't': [2010]})
    assert lib['run']() == [(f'e{q}', '2008') for q in range(1, 4)]                                             # Night Angel
    assert not Y.repeated1270({1: 2017, 2: 2017, 3: 2017, 4: 2018}) and Y.repeated1270(dict.fromkeys(range(8), 2017))


def test_published_by_the_author_first():
    pr = {'c': [2023], 'e': [2023]}; assert D(pr, [2021], hc=[2021], ey=[2021] + [2023] * 11) is None         # Spark of the Everflame
    assert D(pr, [2021], hc=[2021], ey=[2021] * 3 + [2023] * 11) is None is D(pr, [2017], hc=[2017], ey=[2017] + [2023] * 11)
    assert D({'c': [2016]}, [2010], hc=[2010], ey=[2010] * 2 + [2016] * 8) is None is D({'p': [2014]}, [2009], hc=[2014], ey=[2009] * 4 + [2014], aud=2014)


def test_a_new_first_volume(lib):
    k = {'hc': [1986] + [2012] * 3, 'yr': {'c': [2012]}}; lib['add']('e1', 1, '2010', wd=[2010]); lib['add']('e2', 2, '1984', hc=[1984]); lib['add']('e3', 3, '1986', **k); lib['add']('e4', 4, '1988', hc=[1988])
    assert lib['run']() == []                                                                                    # the prequel is out of order, not the three others


def test_proven_volumes_out_of_order(lib):
    k = {'hc': [1986] + [2012] * 3, 'yr': {'c': [2012]}}; lib['add']('e1', 1, '2010', wd=[2010]); lib['add']('e2', 2, '1984', wd=[1984]); lib['add']('e3', 3, '1986', **k)
    for q in range(4, 9): lib['add'](f'e{q}', q, str(2008 + q), wd=[2008 + q])
    assert lib['run']() == []


def test_an_entry_without_labels_is_no_answer(lib):
    dark(lib)
    for k in ('e_e1', 'a_a1'): YS.CACHE[k] = {'sig': 'x vol 2 | quill', 'wd': [{'q': 'Q9', 'l': True, 'y': [2021], 's': []}], 'ol': None}
    assert lib['run']() == []


def test_a_refused_year_is_not_noted(monkeypatch):
    m = {'title': 'Challenger', 'publishedYear': '2024', 'genres': [], 'language': 'English'}; up = []; monkeypatch.setattr(E, 'A', A)
    for n, v in dict(YEAR_PAIR877={'e_x': {'y': '2024', 'bad': '2025', 'adv': 1}}, YEAR_IMPRINT1107={}, HC_CACHE={}, MANUAL_FIELDS={}, user_year666=lambda *a, **k: False, origin_year851=lambda *a, **k: None, eds840=lambda *a, **k: {}).items(): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(YS, 'lookup', lambda *a, **k: ({'wd': [], 'ol': {'y': 2025}}, False)); monkeypatch.setattr(YS, 'ENABLED', True)
    f = lambda y: A.year690('x', 'e_x', 'Challenger', m, set(), ['Challenger'], ['Ann Quill'], None, y, True, update=lambda *a, **k: up.append(a[3]) or True)
    assert f(2025) is True and not up and m['publishedYear'] == '2024'
    monkeypatch.setattr(E, 'twin_year766', lambda *a: ('2025', 'year_hc_ol', '')); monkeypatch.setattr(A, 'abs_update', lambda *a, **k: up.append(a[3]) or True)
    assert E.year_step766('x', 'e_x', m, set(), '/x') is True and not up and m['publishedYear'] == '2024'
    A.YEAR_PAIR877.clear(); assert f(2025) is True and up == [{'publishedYear': '2025'}] and m['publishedYear'] == '2025'


def test_half_of_a_book_is_another_title():
    m = lambda t: {'title': t, 'seriesName': 'Dark Blade #4'}
    assert not E.same_work1272(m('Part One: The Long War'), m('The Long War')) and E.same_work1272(m('Khan: The Long War'), m('The Long War'))
