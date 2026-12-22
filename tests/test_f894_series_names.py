import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A


def test_single_book_series(monkeypatch):
    monkeypatch.setattr(A, 'LIB_SERIES_NAMES', {}); ok = [True]
    class S:
        def get(self, url, **k):
            if not ok[0] and not url.endswith('/series'): raise OSError('x')
            return type('R', (), {'json': lambda s: {'results': [{'name': 'The Cosmere'}]} if url.endswith('/series') else {'filterdata': {'series': [{'id': 1, 'name': 'Sanderson Curiosities'}]}}})()
    monkeypatch.setattr(A, 'abs_session', S()); A.load_series_names('L')
    assert A.LIB_SERIES_NAMES['L'] == {'the cosmere', 'sanderson curiosities'} and A.split_series_name('Sanderson Curiosities, The Cosmere', A.LIB_SERIES_NAMES['L']) == [('Sanderson Curiosities', ''), ('The Cosmere', '')]
    ok[0] = False; A.load_series_names('M'); assert A.LIB_SERIES_NAMES['M'] == {'the cosmere'}
