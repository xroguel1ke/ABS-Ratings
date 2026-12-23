"""F918: an author abbreviated on one volume ('Valor': 'M Sisa', the 21 other volumes of the series 'Michael Sisa')."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E

S = 'Legend of the Arch Magus'


def go(monkeypatch, *rows):
    """rows (author list, series, folder's author, e-book?) -> {index: new list}"""
    monkeypatch.setattr(E, 'A', A); return {i: v for (_, i), v in E.author_plan856([('l', n, list(a), [s] if s else [], fo, eb) for n, (a, s, fo, eb) in enumerate(rows)]).items()}


def test_f918(monkeypatch):
    f = lambda *a: (a, S, 'Michael Sisa', True); full = [f('Michael Sisa')] * 3
    assert go(monkeypatch, f('M Sisa'), *full) == {0: ['Michael Sisa']} == go(monkeypatch, f('M. Sisa'), *full) and go(monkeypatch, f('Michael Sisa'), *full) == {}
    assert go(monkeypatch, f('M Sisa', 'Ann Bee'), *full) == {0: ['Michael Sisa', 'Ann Bee']} and go(monkeypatch, f('M Sisa', 'Michael Sisa'), *full) == {}


def test_f918_not(monkeypatch):
    f = lambda *a, s=S: (a, s, 'Somebody', True); full = [f('Michael Sisa')] * 3
    assert go(monkeypatch, f('M Sisa', s='Another Series'), *full) == {} == go(monkeypatch, f('M Sisa', s=None), *full) == go(monkeypatch, f('K Sisa'), *full)  # no common series, another initial
    assert go(monkeypatch, f('M Sisa'), *full, f('Maria Sisa')) == {} == go(monkeypatch, f('M Sisa'), f('Michael Sisa'))  # two could be meant; not more frequent
    assert go(monkeypatch, f('J.N. Chaney'), f('J.N. Chaney'), f('Jeffrey Chaney')) == {} == go(monkeypatch, f('J.K. Sisa'), *[f('John Sisa')] * 3)  # really published with initials; the second one is missing
    assert go(monkeypatch, f('J.K. Rowling'), *[f('Joanne Kathleen Rowling')] * 2) == {0: ['Joanne Kathleen Rowling']}
    b = [f('Michael Sisa', s='Other')] * 9; assert go(monkeypatch, *[f('M Sisa')] * 3, f('Michael Sisa'), *b) == {} == go(monkeypatch, *[f('M Sisa')] * 2, *[f('Michael Sisa')] * 2, *b)  # review: he signs this series with initials
    assert go(monkeypatch, (['M Sisa'], S, 'Somebody', False), *full) == {} and go(monkeypatch, (['M Sisa'], S, 'Michael Sisa', False), *full) == {0: ['Michael Sisa']}  # an audiobook: only its folder's form
    assert go(monkeypatch, (['M Sisa'], S, 'M Sisa', False), *full) == {}  # the audiobook's folder leads (F659): it would come back


def test_f918_three_runs(monkeypatch):
    rows = [(['M Sisa'], S, 'Michael Sisa', True)] + [(['Michael Sisa'], S, 'Michael Sisa', True)] * 3; out = []
    for _ in range(3): p = go(monkeypatch, *rows); out.append(p); rows = [(p.get(i, a), *r) for i, (a, *r) in enumerate(rows)]
    assert out == [{0: ['Michael Sisa']}, {}, {}]
