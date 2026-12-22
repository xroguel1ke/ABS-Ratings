import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A
EM = {'title': 'Gone With the Wind', 'language': 'English', 'publishedYear': '2008', 'authors': [{'name': 'Margaret Mitchell'}], 'genres': ['Classics']}


def _set(mp, ey, ay='1936', wd=None, contr=()):
    mp.setattr(A, 'HC_CACHE', {'k': {'id': 7, 'ey': ey, 'y': ey[0]}}); mp.setattr(A, 'HC_PREFETCH', {7: {'contributions': [{'contribution': c} for c in contr]}})
    mp.setattr(E, '_AUDIO_HC833', {'7': {'title': 'Gone with the Wind', 'publishedYear': ay, 'language': 'English'}}); mp.setattr(A.YS, 'cached', lambda k: {'wd': wd or []})


def test_year(monkeypatch):
    f = lambda em=EM, **k: E.twin_hc_year833('k', em, **k)
    _set(monkeypatch, [1936, 1936, 1936, 1964, 2008]); assert f() == '1936' == f(ask=False)
    _set(monkeypatch, [1936, 1964, 1999, 2008]); assert f() is None  # one edition only: not proven
    _set(monkeypatch, [1936] * 4, ay='2008'); assert f() is None
    _set(monkeypatch, [1936] * 4, wd=[{'y': [1936]}]); assert f() is None  # Wikidata's book
    _set(monkeypatch, [1936] * 4, contr=['Translator']); assert f() is None
    _set(monkeypatch, [1936] * 4); assert f(dict(EM, language='German')) is None and f(dict(EM, genres=['Light Novel'])) is None and f(dict(EM, title='Gone With the Wind 2')) is None
    monkeypatch.setattr(A, 'HC_PREFETCH', {}); assert f() is None and f(ask=False) == '1936'


def test_written_once(monkeypatch):
    _set(monkeypatch, [1936] * 4); w = []; em = dict(EM)
    monkeypatch.setattr(E, 'twin_year766', lambda *a: (None, None, '')); monkeypatch.setattr(A, 'user_year666', lambda *a: False)
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: w.append(up) or True)
    assert E.year_step766('i', 'k', em, set(), '/x') and w == [{'publishedYear': '1936'}] and E.year_step766('i', 'k', em, set(), '/x') and len(w) == 1
    assert not E.year_step766('i', 'k', dict(EM), {'lock_year'}, '/x')


def test_index(monkeypatch):
    it = lambda i, y, l='English': ('L', {'id': i, 'media': {'metadata': {'title': 'T', 'publishedYear': y, 'language': l}}})
    monkeypatch.setattr(A, 'HC_CACHE', {'L_a': {'id': 1}, 'L_b': {'id': 2}, 'L_c': {'id': 2}, 'L_d': {'id': 3}}); monkeypatch.setattr(E, '_AUDIO_HC833', {})
    E.index_hc833([it('a', '1936'), it('b', '2001'), it('c', '2002'), it('d', '1999', 'German'), it('e', '2000')])
    assert list(E._AUDIO_HC833) == ['1']
