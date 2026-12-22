"""F848: a clear majority of Hardcover's earliest editions beats the reprint's year from the file."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import year_source as YS
F = YS.first_edition_year848


def test_rule():
    assert F('2017', 1997, [1984, 1991] + [1997] * 58)[0] == '1997'                 # Harry Potter 1, two broken dates
    assert F('2017', 1887, [1887] * 60)[0] == '1887'
    assert F('2010', 2005, [2005] * 8 + [2010] * 52) is None                        # Fall of Giants: few of many
    assert F('2011', 1990, [1990] * 3 + [1991]) is None                             # too few editions
    assert F('1999', 1998, [1998] * 60) is None                                     # one year apart: the sources argue, nothing is guessed
    assert F('1980', 1997, [1997] * 60) is None and F('', 1997, [1997] * 60) is None and F('2017', None, [1997] * 60) is None
    assert F('2014', 2007, [2007] + [2008] * 9) is None
    assert F('2017', 1997, [1950] * 10 + [1997] * 30) is None                       # many earlier editions: an older original


def test_main_year_after_the_editions():
    assert F('2024', 1911, [1910] * 60)[0] == '1911'                                # The Secret Garden: the serial's year on the editions
    assert F('2014', 1955, [1954] * 60, 1954)[0] == '1954' and F('2014', 1955, [1954] * 60, 1960)[0] == '1955'  # The Lord of the Rings: Open Library decides
    assert F('2017', 1935, [1935] * 3 + [1936] * 57)[0] == '1936'                   # The ABC Murders: the other way round stays
    assert F('2013', 1911, [1910] * 60, '')[0] == '1911' and F('1913', 1911, [1910] * 60) is None


def test_two_strong_years_are_unclear():
    assert F('2020', 2014, [2014] * 5 + [2020] * 5) is None                         # Livewired: 2020 is right
    assert F('2022', 2018, [2018] * 6 + [2022] * 5) is None                         # The Rise of the Dragon: 2022 is right
    assert F('2004', 1959, [1959] * 37 + [1966] * 23) is None                       # Flowers for Algernon: the story and the novel
    assert F('2007', 2002, [2002] * 5 + [2007] * 2)[0] == '2002'


def test_the_pass_hands_over_open_library(monkeypatch):
    import abs_ratings as A, ebook_meta as E
    E.A = A; w = []; it = {'id': 'i', 'path': '/b/T/L', 'media': {'metadata': {'title': 'L', 'publishedYear': '2014', 'genres': []}, 'tags': []}}
    for n, v in dict(full=lambda i: it, lib_series_names732=lambda l: set(), year_writes847=lambda k: [], twin_year766=lambda *a: (None, None, '')).items(): monkeypatch.setattr(E, n, v)
    monkeypatch.setattr(A, 'HC_CACHE', {'l_i': {'id': 1, 'y': 1955, 'ey': [1954] * 60}}); monkeypatch.setattr(A, 'user_year666', lambda *a: False); monkeypatch.setattr(A, 'journal_last', lambda *a: None)
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, u, *a, **kw: w.append(u) or True); monkeypatch.setattr(YS, 'CACHE', {'l_i': {'wd': [], 'ol': {'y': 1954}}})
    E.series_years847([('l', it)], {}, False); assert w == [{'publishedYear': '1954'}]
