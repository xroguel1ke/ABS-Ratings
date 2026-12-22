"""F862 (live 2026-12-22): 'The Book of Lost Things' -> 'The Book of Lost Things Series', 'Holes' -> 'Holes Series': the step that takes Audible's name on a
recent book wrote the shop name the series had just been freed of."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import abs_ratings as A, ebook_meta as E
from abs_series import series_key as _k, series_variant as _v
E.A = A
SAME = lambda a, b: a == b or (_k(a) == _k(b) and _v(a) == _v(b))
AUD = lambda n, q='1': [{'name': n, 'sequence': q}]


@pytest.fixture(autouse=True)
def lib(monkeypatch):
    monkeypatch.setattr(A, 'SERIES_ALIASES', {'L': {'The Book of Lost Things Series': 'The Book of Lost Things', 'Emily Wilde': 'Emily Wilde Series', 'A Jack Ryan Novel (chronological order)': 'Jack Ryan', 'Rai Kirah': 'Rai-kirah'}})
    monkeypatch.setattr(A, 'SERIES_INDEX', {}); monkeypatch.setattr(A, 'SERIES_BOOKS', {})


def step(cur, aud, title='T'):
    return A.audible_series_name720({'name': cur, 'sequence': '1'}, A.audible_series862(AUD(aud), 'L', 'k', title), SAME, False)


def test_the_shop_word_does_not_come_back():
    assert step('The Book of Lost Things', 'The Book of Lost Things Series') is None                # by the alias
    assert step('Holes', 'Holes Series', 'Holes') is None                                           # and without one
    assert step("Cousins O'Dwyer", "The Cousins O'Dwyer Trilogy")['name'] == "The Cousins O'Dwyer Trilogy"   # F720 still works
    assert A.audible_series862(AUD('The House Witch Series'), 'L', 'k', 'The House Witch 2')[0]['name'] == 'The House Witch'
    assert A.audible_series862(AUD('Harry Potter (Full-Cast Editions)'), 'L', 'k', 'x')[0]['name'] == 'Harry Potter (Full-Cast Editions)'


def test_the_librarys_name_wins(monkeypatch):
    monkeypatch.setattr(A, 'SERIES_BOOKS', {('L', 'kept series'): [{'key': 'other', 'name': 'Kept Series'}]})
    assert A.audible_series862(AUD('Kept Series'), 'L', 'k', 'x')[0]['name'] == 'Kept Series'        # other volumes carry it (locked / two orders)
    assert A.audible_series862(AUD('A Jack Ryan Novel (chronological order)'), 'L', 'k', 'x')[0]['name'] == 'Jack Ryan'


def test_an_old_merge_puts_no_series_back():
    assert A.canonical_series('L', 'Emily Wilde', ['Heather Fawcett']) == ('Emily Wilde', None) and A.lib_series818('Emily Wilde', 'L') == 'Emily Wilde' and A.lib_series818('Emily Wilde') == 'Emily Wilde'
    assert A.canonical_series('L', 'Rai Kirah', ['Carol Berg']) == ('Rai-kirah', 'alias')             # a real merge stays
    A.SERIES_ALIASES['L']['The Titan '] = 'The Titan'; assert A.canonical_series('L', 'The Titan ', ['X']) == ('The Titan', 'alias')


def test_the_book_step_uses_it():
    src = open(A.__file__, encoding='utf-8').read()
    assert 'audible_series_name720(x, aud_l862_, same,' in src and 'a_ for a_ in aud_l862_ if core679_' in src
