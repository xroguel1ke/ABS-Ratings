"""F1265 ('Children of Blood and Bone', replaced by a new entry): a redownload order of a book that is no longer in ABS leaves the list, also without an open review entry."""
import json, os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A


class R:
    status_code = 200
    def __init__(self, j): self._j = j
    def json(self): return self._j


@pytest.fixture
def listing(monkeypatch, tmp_path):
    for f in ('REVIEW_FILE', 'META_FP_FILE', 'REDOWNLOAD_FILE', 'ITEM_PATHS_FILE'): monkeypatch.setattr(A, f, str(tmp_path / (f + '.json')))
    monkeypatch.setattr(A, 'load_series_names', lambda *a, **k: None); monkeypatch.setattr(A, 'RESULTS', {}); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'LISTING_FAILED', set())
    monkeypatch.setattr(A, 'PENDING_MANUAL', set())
    def run(ans, orders=('L_gone', 'L_here', 'L_lost', 'M_other'), review=()):
        A.rw_json(A.REDOWNLOAD_FILE, {k: {'item_id': k} for k in orders}); A.rw_json(A.REVIEW_FILE, list(review))
        def get(*a, **k):
            if isinstance(ans, Exception): raise ans
            return R(ans)
        monkeypatch.setattr(A.abs_session, 'get', get); A.build_queue('L', {}, {})
        return set(A.rw_json(A.REDOWNLOAD_FILE) or {})
    return run


it = lambda i, **k: {'id': i, 'path': f'/a/Ann Example/{i} Book', 'mediaType': 'book', 'updatedAt': 1, 'addedAt': 1, 'media': {'tags': ['lock_all'], 'metadata': {'title': f'{i} Book', 'authorName': 'Ann Example'}}, **k}
FULL = {'results': [it('here'), it('lost', isMissing=True)], 'total': 2}
ALL = {'L_gone', 'L_here', 'L_lost', 'M_other'}


def test_only_the_order_of_the_book_that_is_gone(listing):
    assert listing(FULL) == ALL - {'L_gone'}                          # one ABS only marks as missing is still an entry, the other library was not asked
    assert listing(FULL, ('L_here',)) == {'L_here'}


def test_an_open_review_entry_goes_with_it(listing):
    assert listing(FULL, review=[{'key': 'L_gone', 'kind': 'chapters', 'status': 'open'}]) == ALL - {'L_gone'} and A.rw_json(A.REVIEW_FILE)[0]['status'] == 'obsolete'


def test_a_listing_that_says_nothing_clears_nothing(listing):
    assert listing({'results': []}) == ALL and listing(OSError('down')) == ALL and listing({'error': 'x'}) == ALL
    assert listing({'results': [], 'total': 0}) == {'M_other'}        # ABS says itself that the library is empty


def test_dry_run(listing, monkeypatch):
    monkeypatch.setattr(A, 'DRY_RUN', True); A.rw_json(A.REDOWNLOAD_FILE, {})
    p = A.REDOWNLOAD_FILE; json.dump({'L_gone': {}}, open(p, 'w')); monkeypatch.setattr(A.abs_session, 'get', lambda *a, **k: R(FULL)); A.build_queue('L', {}, {})
    assert json.load(open(p)) == {'L_gone': {}}


def test_a_part_of_the_listing_clears_nothing(listing):
    """Review: 1 of 3 books delivered (ABS says 'total': 3), or no total at all."""
    part = {'results': [it('here')], 'total': 3}
    assert listing(part) == ALL and listing({'results': [it('here')]}) == ALL
    assert listing(part, review=[{'key': 'L_gone', 'kind': 'chapters', 'status': 'open'}]) == ALL and A.rw_json(A.REVIEW_FILE)[0]['status'] == 'open'
