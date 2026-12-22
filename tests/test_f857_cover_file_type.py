"""F857: a cover file ABS cannot show counts as no cover."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A


def test_shown():
    f = lambda p: E.shown_cover857({'coverPath': p})
    assert f('/metadata/items/x/cover.jpg') and f('/m/cover.PNG') and f('/m/a.webp') and f('/m/a.jpeg')
    assert not f('/m/cover.xhtml') and not f('/m/cover.gif') and not f(None) and not f('/m/cover') and not E.shown_cover857(None)


def test_replaced(monkeypatch):
    put = []
    it = {'id': 'i', 'media': {'coverPath': '/m/cover.gif', 'metadata': {'title': 'Hitler', 'authors': [{'name': 'Ian Kershaw'}]}, 'tags': []}}
    monkeypatch.setattr(E, 'full', lambda i: it); monkeypatch.setattr(E, 'best_cover765', lambda *a, **k: (b'x', 'Apple Books')); monkeypatch.setattr(E, '_CVSTATE765', {})
    monkeypatch.setattr(E, 'set_cover_bytes750', lambda *a: put.append(a) or True)
    assert E.cover_step742('L', it, False, {}) and put[0][3] == b'x'
