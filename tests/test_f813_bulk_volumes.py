"""F813 (user 2026-12-22 'the runs take too long'): the volumes of all stale series in requests of 50."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A


def test_f813_bulk_and_single_give_the_same_members(monkeypatch):
    H = 'api.audible.com'; calls = []; lack = set()
    kids = {f'S{s}': [f'S{s}V{v}' for v in range(1, 4)] for s in range(20)}
    class R:
        status_code = 200
        def __init__(s, j): s.j = j
        def json(s): return s.j
    def get(url, params=None, **k):
        calls.append(params); rel = lambda s: [{'asin': a, 'sequence': str(i + 1), 'sort': str(i + 1), 'relationship_to_product': 'child'} for i, a in enumerate(kids[s])]
        if 'asins' not in params: s = url.rsplit('/', 1)[-1]; return R({'product': {'asin': s, 'relationships': rel(s)}})
        ids = params['asins'].split(',')
        if params['response_groups'] == 'relationships': return R({'products': [{'asin': s, 'relationships': rel(s)} for s in ids]})
        return R({'products': [{'asin': a, 'title': 'T ' + a, 'release_date': '2020-01-01', 'language': 'english'} for a in ids if not (a in lack and len(ids) > 3)]})
    monkeypatch.setattr(A.requests, 'get', get); monkeypatch.setattr(A, 'throttle', lambda *a, **k: None)
    monkeypatch.setattr(A, '_SERIES_REL_PREFETCH', {}); monkeypatch.setattr(A, '_SERIES_PROD_PREFETCH', {})
    single = {s: A.series_members_full(H, s, {}) for s in kids}; n1 = len(calls); calls.clear(); lack.add('S3V2')
    c = {}; A.prefetch_series_relationships([(H, s) for s in kids], c); bulk = {s: A.series_members_full(H, s, c) for s in kids}
    assert bulk == single and n1 == 40 and len(calls) == 4  # 1 + 2 bulk requests + the one volume the bulk answer lacked
