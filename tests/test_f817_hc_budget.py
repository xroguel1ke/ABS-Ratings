"""F817: Hardcover's own daily remainder is the budget, not only this tool's count."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A


def test_f817_server_count_wins(monkeypatch, tmp_path):
    class R:
        status_code = 200; text = ''; headers = {'X-Ratelimit-Daily-Remaining': '1000'}
        def json(s): return {'data': {'ok': 1}}
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'HC_USAGE_FILE', str(tmp_path / 'u.json')); monkeypatch.setattr(A, 'HC_DAILY_LIMIT', 5000)
    monkeypatch.setattr(A, 'throttle', lambda *a, **k: None); monkeypatch.setitem(A.MIN_INTERVAL, 'hardcover', 0); monkeypatch.setattr(A.requests, 'post', lambda *a, **k: R())
    monkeypatch.setattr(A, 'HC_USAGE', {'day': '', 'requests': 0}); monkeypatch.setattr(A, 'HC_STATE', {'disabled': None, 'requests': 0, 'daily_left': None, 'cooldowns': 0})
    monkeypatch.setattr(A, 'hc_day_left836', lambda: 1.0)
    assert A.hc_query('q') == {'ok': 1} and A.hc_usage_today() == 4000 and A.hc_backlog_used()   # others used 4000: the backlog stops
    R.headers = {'X-Ratelimit-Daily-Remaining': '4990'}; A.hc_query('q'); assert A.hc_usage_today() == 4001  # never backwards within the day
