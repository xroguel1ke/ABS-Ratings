"""F1242 ('The Grand Game, Book 1'): the first volume is called like the series; its number is no part of the title."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E


def T(t='The Grand Game, Book 1', q='1', hc='The Grand Game', slug='the-grand-game', others=9, named=0, ser='The Grand Game'):
    return E.clean_title879(t, [(ser, q)], ['X Y'], '', hc, lambda: '', 'English', others, slug, '', named)


def test_goes(monkeypatch):
    monkeypatch.setattr(E, 'A', A); assert T() == 'The Grand Game' and T('The Grand Game') is None


@pytest.mark.parametrize('kw', [dict(named=1), dict(q='2', t='The Grand Game, Book 2'), dict(others=2), dict(hc='', slug=''), dict(hc='The Grand Game, Book 1', slug='the-grand-game-book-1')])
def test_stays(monkeypatch, kw):
    """Other volumes are named this way too ('Best Horror of the Year, Volume 4', light novels) / not the first / too few volumes / Hardcover does not say so."""
    monkeypatch.setattr(E, 'A', A); assert T(**kw) is None
