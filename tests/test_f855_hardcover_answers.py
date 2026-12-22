"""F855: Hardcover's answers are kept on disk; ratings and failures never."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A


def _setup(monkeypatch, tmp_path, answer):
    calls = []
    monkeypatch.setenv('DATA_DIR', str(tmp_path)); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A.recorder, 'REPLAY_DIR', ''); monkeypatch.setattr(A.recorder, 'RECORD_DIR', '')
    monkeypatch.setitem(A.HC_STATE, 'disabled', None); monkeypatch.setattr(A, 'hc_query', lambda q, v=None: calls.append(q) or answer(q, v)); E._EDS766.clear(); E.open_answers855()
    return calls


def test_asked_once_over_runs(monkeypatch, tmp_path):
    c = _setup(monkeypatch, tmp_path, lambda q, v: {'series': [{'id': 1}]})
    for _ in range(2): assert E.hc_ask760('query series', {'i': [1]}) == {'series': [{'id': 1}]}; E.open_answers855()
    assert len(c) == 1 and E.hc_ask760('query series', {'i': [2]}) and len(c) == 2


def test_editions_per_book(monkeypatch, tmp_path):
    c = _setup(monkeypatch, tmp_path, lambda q, v: {'books_by_pk': {'description': 'x'}, 'editions': [{'title': 'T'}]})
    a = E.editions766(7); E._EDS766.clear(); E.open_answers855()
    assert E.editions766(7) == a and len(c) == 1


def test_ratings_and_failures_not_kept(monkeypatch, tmp_path):
    c = _setup(monkeypatch, tmp_path, lambda q, v: {'books': [{'id': 1}]}); q = 'query{ books{ ' + A.HC_BOOK_FIELDS + ' } }'
    E.hc_ask760(q); E.hc_ask760(q); assert len(c) == 2
    c = _setup(monkeypatch, tmp_path, lambda q, v: None); assert E.hc_ask760('q2') is None and E.hc_ask760('q2') is None and len(c) == 2


def test_empty_short_and_damaged_file(monkeypatch, tmp_path):
    c = _setup(monkeypatch, tmp_path, lambda q, v: {'editions': []}); E.hc_ask760('q3'); t = E.time.time()
    monkeypatch.setattr(E.time, 'time', lambda: t + 3 * 86400); E.hc_ask760('q3'); assert len(c) == 2
    monkeypatch.undo(); (tmp_path / 'hardcover_answers.sqlite').write_bytes(b'junk' * 500)
    c = _setup(monkeypatch, tmp_path, lambda q, v: {'editions': [1]}); assert E.hc_ask760('q4') == {'editions': [1]} and E._KEEP855['path']  # a damaged file starts anew
    E.hc_ask760('q4'); assert len(c) == 1


def test_count_per_purpose(monkeypatch):
    class R:
        status_code, headers, text = 200, {}, ''
        def json(self): return {'data': {'x': 1}}
    monkeypatch.setattr(A.requests, 'post', lambda *a, **k: R()); monkeypatch.setattr(A, 'throttle', lambda *a: None); monkeypatch.setattr(A, 'hc_slot', lambda: True)
    monkeypatch.setattr(A, 'hc_usage_today', lambda: 0); monkeypatch.setitem(A.HC_STATE, 'disabled', None); monkeypatch.setitem(A.HC_STATE, 'who', {}); monkeypatch.setitem(E._KEEP855, 'path', None)
    def ask_shelf(): return E.hc_ask760('q')
    assert ask_shelf() == {'x': 1} and A.HC_STATE['who'] == {'ask_shelf': 1}


def test_review_edition_key_empty_editions_and_replay(monkeypatch, tmp_path):
    c = _setup(monkeypatch, tmp_path, lambda q, v: {'books_by_pk': {'description': 'x'}, 'editions': []}); E.editions766(7); E._EDS766.clear(); t = E.time.time()
    monkeypatch.setattr(E.time, 'time', lambda: t + 3 * 86400); E.editions766(7); assert len(c) == 2      # no editions yet: asked again after 2 days
    c = _setup(monkeypatch, tmp_path, lambda q, v: {'editions': [{'title': 'T'}]}); E.editions766(8); E._EDS766.clear()
    monkeypatch.setattr(E, 'HC_EDITIONS766', E.HC_EDITIONS766 + ' '); E.editions766(8); assert len(c) == 2  # another query text: not the old answer
    monkeypatch.setattr(A.recorder, 'REPLAY_DIR', 'x'); E.open_answers855(); assert E._KEEP855['path'] is None and E.answer_get855('x') is None


def test_review_read_only_file_and_many_writers(monkeypatch, tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    c = _setup(monkeypatch, tmp_path, lambda q, v: {'series': [v]})
    with ThreadPoolExecutor(8) as ex: list(ex.map(lambda i: E.hc_ask760('q', {'i': i % 40}), range(200)))
    n = len(c); assert all(E.hc_ask760('q', {'i': i}) == {'series': [{'i': i}]} for i in range(40)) and len(c) == n
    import sqlite3
    real = sqlite3.connect; monkeypatch.setattr(sqlite3, 'connect', lambda p, **k: real(f'file:{p}?mode=ro', uri=True, **k)); E.open_answers855()
    assert E._KEEP855['path'] is None and (tmp_path / 'hardcover_answers.sqlite').exists() and E.hc_ask760('q', {'i': 1}) and len(c) == n + 1
