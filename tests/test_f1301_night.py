"""F1301: the longer look at the covers at night - only in a run over the library, only until 05:00, never while an import waits."""
import os, sys, time
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abs_ratings as A, cover_text as CT, ebook_meta as E, ebook_content as EC

REAL = time.strftime, time.gmtime, time.sleep


@pytest.fixture
def go(monkeypatch):
    """go(hour, only=(), items=(), added=age of the newest book in ABS) -> seconds the look took: every cover 10 s, 100 covers."""
    T = {'m': 0.0}; W = {}
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(CT, 'A', A); monkeypatch.setattr(CT, 'E', E); monkeypatch.setattr(CT, 'store', lambda: {'i': {}, 'x': {}}); monkeypatch.setattr(CT, 'save', lambda dry: None)
    monkeypatch.setattr(CT, 'refused_list', lambda: []); monkeypatch.setattr(CT, 'one', lambda *a: None); monkeypatch.setattr(E, 'shown_cover857', lambda m: True); monkeypatch.setattr(A, 'item_tags', lambda i: set())
    def cover(i): T['m'] += 10; return b'x'
    monkeypatch.setattr(E, '_abs_cover763', cover); monkeypatch.setattr(A, 'LIBRARY_IDS', ['a']); monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', ['e']); monkeypatch.setattr(A, 'PROC_START', 1000.0)
    class S:
        def get(self, url, **k): return type('R', (), {'json': lambda s: {'results': [{'addedAt': W['added'](T['m']) * 1000}] if '/e/' in url else []}})()
    monkeypatch.setattr(A, 'abs_session', S())
    class Clock:
        monotonic = staticmethod(lambda: T['m']); time = staticmethod(lambda: 5000 + T['m']); strftime, gmtime, sleep = map(staticmethod, REAL)
        localtime = staticmethod(lambda *a: time.struct_time((2026, 12, 25, *divmod(int(W['at'] * 60 + T['m'] / 60), 60), 0, 4, 359, 0)))
    monkeypatch.setattr(CT, 'time', Clock); monkeypatch.setattr(EC, 'time', Clock)
    def run(at, only=(), items=(), added=lambda t: 0, seconds=None):
        T['m'] = 0.0; W.update(at=at, added=added); monkeypatch.setattr(A, 'ONLY_ITEMS', list(items))
        CT.look([('e', {'id': str(i), 'media': {'metadata': {'title': 'T'}}}) for i in range(100)], {}, only=only, seconds=seconds); return T['m']
    return run


def test_by_day_and_at_night(go): assert go(14) == 30 and go(3) == 310 and go(1.9) == 30 and go(5) == 30 and go(3, seconds=50) == 60
def test_a_run_for_new_books_is_short(go): assert go(3, only=['e_1']) == 30 == go(3, items=['a_1'])  # the quick mode's run: ONLY_ITEMS with FOLLOW_UP_TASKS does the e-book task, too
def test_it_ends_at_five(go): assert go(4 + 58 / 60) == 120
def test_an_import_does_not_wait(go): assert go(3, added=lambda t: 2000 if t > 100 else 0) <= 140
