"""F819: the known Hardcover books of the next e-books are asked in bulk; what the bulk answer lacks is asked singly."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
E.A = A


def test_f819_bulk_then_single(monkeypatch):
    calls = []
    def q(query, variables=None):
        calls.append(variables)
        if 'editions(order_by' in query and 'ids' in variables: return {'books': [{'id': i, 'description': f'd{i}', 'editions': [{'isbn_13': str(i)}]} for i in variables['ids'] if i != 7]}
        if 'ids' in variables: return {'books': [{'id': i, 'title': f't{i}'} for i in variables['ids']]}
        return {'books_by_pk': {'description': 'single'}, 'editions': []}
    monkeypatch.setattr(A, 'hc_query', q); monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'HC_PREFETCH', {}); monkeypatch.setattr(E, '_EDS766', {})
    monkeypatch.setattr(A, 'HC_CACHE', {f'L_{i}': {'id': i} for i in range(1, 26)}); monkeypatch.setitem(A.HC_STATE, 'disabled', None); keys = [f'L_{i}' for i in range(1, 26)] + ['L_new']
    assert E.prefetch819(keys) == 25 and len(calls) == 4 and len(A.HC_PREFETCH) == 25   # 1 x books, 3 x editions
    assert E.editions766(3) == {'books_by_pk': {'description': 'd3'}, 'editions': [{'isbn_13': '3'}]} and len(calls) == 4
    assert E.editions766(7)['books_by_pk']['description'] == 'single' and len(calls) == 5
    E.prefetch819(keys); assert len(calls) == 5                                          # nothing asked twice
    monkeypatch.setitem(A.HC_STATE, 'disabled', 'x'); assert E.prefetch819(['L_1']) == 0
    monkeypatch.setitem(A.HC_STATE, 'disabled', None); A.HC_PREFETCH.clear(); E._EDS766.clear(); calls.clear(); E.prefetch819(keys, books=False); assert len(calls) == 3 and not A.HC_PREFETCH  # F822: only the editions
