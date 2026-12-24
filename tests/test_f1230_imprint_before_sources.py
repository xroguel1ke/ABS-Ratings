"""F1230 ('Swordheart', import 2026-12-23): the e-book's copyright line says 2020, the book is of 2018. The line filled the empty year before Hardcover had been asked, and its year stayed afterwards."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_f1107_year_imprint import lib, A, E, Y  # noqa: F401

HC = {'id': 7, 'y': 2018, 'ey': [2018] * 4 + [2021] * 3 + [2023, 2024, 2024, 2025]}


@pytest.fixture
def one(lib, monkeypatch):  # noqa: F811
    lib.add('e_b', '', False); lib.J.clear(); lib.yr['e_b'] = {'v': 'right', 'yv': Y.VERSION, 'yr': {'c': [2020]}}
    lib.state = {'other': {'t': 1}}; monkeypatch.setitem(E._ASKED1230, 's', lib.state); return lib


def passes(w, n=1):
    import json
    w.out.clear(); (w.tmp / 'ebook_content.json').write_text(json.dumps({'books': w.yr}))
    for _ in range(n): E.year_pair_pass877(list(w.its.values()), False, {})
    return list(w.out)


def step(w):  # the sweep over the books without a year
    A.HC_PREFETCH[7] = {'contributions': []}; l, x = w.its['e_b']; w.out.clear(); E.year_step766('b', 'e_b', dict(x['media']['metadata']), set(), x['path']); return list(w.out)


def test_a_new_book_waits_for_hardcover(one):
    assert passes(one, 2) == [] and not one.year('e_b')
    for s in ({'t': 5, 'hv': 0}, {'t': 5, 'hv': 1, 'yp': True}): one.state['b'] = s; assert passes(one) == []  # Hardcover did not answer, the year waits
    one.state['b'] = {'t': 5, 'hv': 1}; assert passes(one, 2) == [('e_b', '2020', Y.SOURCE)]                # asked, nobody has a year


def test_hardcover_answers_first(one):
    A.HC_CACHE['e_b'] = HC; assert step(one) == [('e_b', '2018', 'year_hc767')]; one.state['b'] = {'t': 5, 'hv': 1}; assert passes(one, 3) == [] and step(one) == []


def test_first_published_needs_no_source(one): one.yr['e_b']['yr'] = {'f': [2020]}; assert passes(one) == [('e_b', '2020', Y.SOURCE)]


def test_a_year_of_the_imprint_alone_is_judged_again(one):
    one.state['b'] = {'t': 5, 'hv': 1}; passes(one); A.HC_CACHE['e_b'] = HC
    assert passes(one) == [] and A.YEAR_IMPRINT1107['e_b']['open'] == '2020' and A.imprint_open1230('e_b', '2020') and not E.year_verified('e_b', '2020', {'e_b': [{'new': '2020', 'source': Y.SOURCE}]})
    one.yr['e_b'] = {'v': 'right'}; assert passes(one) == [] and A.imprint_open1230('e_b', '2020'); one.yr['e_b'] = {'v': 'right', 'yv': Y.VERSION, 'yr': {'c': [2020]}}  # a file that waits to be read
    assert step(one) == [('e_b', '2018', 'year_hc767')] and passes(one, 3) == [] and step(one) == [] and one.year('e_b') == '2018' and not A.YEAR_IMPRINT1107


@pytest.mark.parametrize('yr,ey,open_', [({'c': [2020]}, [2020] * 3, 0), ({'c': [2020]}, [2021] * 3, 1), ({'f': [2020]}, [2021] * 3, 0), ({'c': [2020]}, [2023] * 3, 0), ({'f': [2020]}, [2018] * 3, 1), ({'c': [2020]}, [], 0),
                                          ({'f': [2020]}, [2019] * 3, 0), ({'c': [2020], 'r': [2020]}, [2019] * 3, 0), ({'c': [2020]}, [2019] * 3, 1)])
def test_which_years_are_open(yr, ey, open_): assert bool(Y.again1230(yr, '2020', ey)) == bool(open_) and not Y.again1230(yr, '2019', ey)


def test_yours_and_an_audiobooks_year_stay(one):
    one.state['b'] = {'t': 5, 'hv': 1}; passes(one); A.HC_CACHE['e_b'] = HC; one.J[('e_b', 'publishedYear')] = {'source': 'manual', 'new': '2020', 'old': ''}
    passes(one); assert not A.imprint_open1230('e_b', '2020') and one.year('e_b') == '2020'


def test_no_later_editions_year_comes_in(one):  # a lone date opens it, Hardcover's sure year is a later edition's ('The Remaining')
    one.state['b'] = {'t': 5, 'hv': 1}; passes(one); A.HC_CACHE['e_b'] = {'id': 7, 'y': 2021, 'ey': [2021] + [2022] * 4}
    assert passes(one) == [] and A.YEAR_IMPRINT1107['e_b']['top'] == 2021 and E.hc_year827('e_b', {'language': 'English'}, ask=False) == '2022' and step(one) == [] and passes(one, 2) == [] and one.year('e_b') == '2020'
    assert A.imprint_late1230('e_b', '2020', '2022') and not A.imprint_late1230('e_b', '2020', '2021')
    A.HC_CACHE['e_b'] = {'id': 7, 'y': 2021, 'ey': [2021] * 3}; passes(one); assert step(one) == [('e_b', '2021', 'year_hc767')] and passes(one, 2) == [] and one.year('e_b') == '2021'  # January after the copyright


def test_asked_means_asked(one):
    for d in ({}, {'b': {'t': 1}}):  # a lost state file; reopened (F922) or seeded: no 'hv' yet
        E._ASKED1230['s'] = d; assert passes(one) == []
    A.HC_CACHE['e_b'] = {'id': 7}; assert E.asked1230('b', 'e_b')  # it knows the book, without a year


def test_a_standing_year_keeps_its_decision_while_the_book_is_asked_again(one):
    one.state['b'] = {'t': 5, 'hv': 1}; passes(one); one.state['b']['hv'] = 0; assert passes(one, 2) == [] and A.YEAR_IMPRINT1107['e_b']['y'] == '2020'


def test_the_gate_stands_in_abs_update():
    import inspect; assert 'imprint_late1230(' in inspect.getsource(A.abs_update)
