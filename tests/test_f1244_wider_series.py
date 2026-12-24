"""F1244 ("Two's Company" without a number in 'The First Law Trilogy', Hardcover: 'First Law World'): the wider of two series here."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
import main_fields as MF
from tests.test_f924_main_fields import AU, EB, lib  # noqa: F401 (the small library)
W, N = 'First Law World', 'The First Law Trilogy'


def stock(lib, monkeypatch, says=W, narrow=((N, None),), more=True, aud=None):
    for i, t in enumerate(('The Blade', 'The Hanged', 'The Kings'), 1): lib.add(EB, f'v{i}', t, ['Joe A'], series=[(N, str(i)), (W, str(i))])
    if more: lib.add(EB, 'v4', 'The Cold', ['Joe A'], series=[(W, '4')])
    k = lib.add(EB, 's', "Two's Company", ['Joe A'], series=list(narrow))
    monkeypatch.setattr(A, 'HC_CACHE', {k: {'id': 5}}); monkeypatch.setattr(E, 'answer_get855', lambda q: {'b': ["Two's Company", says]} if q == E.key863(5) else None)
    if aud: A.SOURCE_STATE[k] = {'aud': {'meta_raw': {'series': [{'name': aud}]}}}
    return k


def test_goes_to_the_wider_one(lib, monkeypatch):
    k = stock(lib, monkeypatch); assert lib.run() == [(k, 'series', [(W, None)])] and lib.run() == []


def test_hardcovers_number_comes_along(lib, monkeypatch):
    k = stock(lib, monkeypatch, f'{W} #4.5'); assert lib.run() == [(k, 'series', [(W, '4.5')])] and lib.run() == []


@pytest.mark.parametrize('kw', [dict(says=N), dict(says=f'{W}; {N}'), dict(says='Another World'), dict(says=''), dict(narrow=((N, '3.5'),)), dict(more=False), dict(aud=N), dict(narrow=((N, None), (W, None)))])
def test_stays(lib, monkeypatch, kw):
    """Hardcover names ours (too) / one we do not have / nothing / a number of its own / b is no wider than a / Audible names ours / it is in both already."""
    stock(lib, monkeypatch, **kw); assert not [x for x in lib.run() if x[1] == 'series']
