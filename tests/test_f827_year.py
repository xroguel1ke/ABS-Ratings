import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import abs_ratings as A, ebook_meta as E
E.A = A


@pytest.fixture(autouse=True)
def _no_request(monkeypatch): monkeypatch.setattr(A, 'hc_year_language_ok', lambda *a: True); monkeypatch.setattr(A, 'HC_PREFETCH', {1: {}})  # asked in bulk before


def _y(monkeypatch, y, ey, lang='English', genres=()):
    monkeypatch.setattr(A, 'HC_CACHE', {'k': {'id': 1, 'y': y, 'ey': ey}}); return E.hc_year827('k', {'language': lang, 'genres': list(genres)})


def test_stored_year(monkeypatch):
    assert _y(monkeypatch, 2014, [2014, 2014, 2014]) == '2014' and _y(monkeypatch, 8, [8, 2013, 2013, 2013]) == '2013'
    assert _y(monkeypatch, 1983, [1983, 1983]) is None  # older books wait for Wikidata
    assert _y(monkeypatch, 2021, [2019, 2019, 2021, 2021, 2021]) is None  # two earlier editions: unclear
    assert _y(monkeypatch, 2020, [2020, 2021, 2021, 2021]) == '2021'  # F828
    assert _y(monkeypatch, 2017, [2017], 'German') is None and _y(monkeypatch, 2017, []) is None


def test_step_writes_only_an_empty_year(monkeypatch):
    monkeypatch.setattr(A, 'HC_CACHE', {'k': {'id': 1, 'y': 2014, 'ey': [2014]}}); monkeypatch.setattr(E, 'twin_year766', lambda *a: (None, None, '')); wrote = []
    monkeypatch.setattr(A, 'user_year666', lambda *a: False); monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: wrote.append(up) or True)
    em = {'title': 'Revival', 'language': 'English', 'publishedYear': '2015'}
    assert not E.year_step766('i', 'k', em, set(), '/p') and not wrote
    em['publishedYear'] = ''; assert E.year_step766('i', 'k', em, set(), '/p') and wrote == [{'publishedYear': '2014'}]
    assert not E.year_step766('i', 'k', em, set(), '/p') and not E.year_step766('i', 'k', dict(em, publishedYear=''), {'lock_year'}, '/p')


def test_candidate_without_a_request(monkeypatch):
    monkeypatch.setattr(A, 'hc_year_language_ok', lambda *a: 1 / 0)
    for y, ey, want in ((2014, [2014], '2014'), (8, [8, 2013], '2013'), (1983, [1983], None), (2021, [2019, 2019, 2021, 2021, 2021], None)):
        monkeypatch.setattr(A, 'HC_CACHE', {'k': {'id': 1, 'y': y, 'ey': ey}}); assert E.hc_year827('k', {'language': 'English'}, ask=False) == want


def test_first_year828():
    for eys, want in (([2020] + [2021] * 6, 2021), ([2014] * 4 + [2015] * 6, 2014), ([2016, 2016, 2017, 2017, 2017, 2017], None), ([2019], 2019), ([2012, 2013], 2012), ([2017, 2017, 2017, 2018] + [2019] * 5, 2017), ([], None),
                      ([2014, 2015, 2016, 2016, 2016], None)): assert E.first_year828(eys) == want, eys


def test_full_answer(monkeypatch):
    hc = {'id': 1, 'year': 2020, 'edition_years': [2020] + [2021] * 5}; em = {'language': 'English', 'genres': []}
    assert E.hc_year767(hc, em) == '2021'
    assert E.hc_year767(dict(hc, contributions=[{'contribution': 'Translator'}]), em) is None
    assert E.hc_year767(dict(hc, contributions=[{'contribution': 'Narrator'}, {'contribution': None}]), em) == '2021'


def test_audiobook_side():
    f = A.hc_lone_year828
    assert f(2021, [2021, 2022, 2022, 2022, 2022]) == 2022 and f(2021, [2021, 2021, 2022, 2022, 2022]) == 2021
    assert f(2017, [2017, 2019, 2019, 2019]) == 2017 and f(2021, [2021, 2022, 2022]) == 2021 and f(None, []) is None and f(2022, [2021, 2022, 2022, 2022]) == 2022
    assert f(2021, [2021, 2022, 2022, 2022], [{'contribution': 'Translator'}]) == 2021
    r = A.hc_result({'id': 1, 'title': 'T', 'release_year': 2021, 'editions': [{'release_date': f'{y}-01-01'} for y in (2021, 2022, 2022, 2022)]}, 'x'); assert r['year'] == 2022 and r['edition_years'] == [2021, 2022, 2022, 2022]
