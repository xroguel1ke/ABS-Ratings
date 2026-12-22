import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A


def test_reserve_shrinks_with_the_day(monkeypatch):
    monkeypatch.setattr(A, 'HC_DAILY_LIMIT', 50000); monkeypatch.setattr(A, 'HC_BACKLOG_SHARE', 0.7); u, t = [0], [0]
    monkeypatch.setattr(A, 'hc_usage_today', lambda: u[0]); monkeypatch.setattr(A.time, 'time', lambda: 86400 * 20000 + t[0] * 3600)
    f = lambda hour, used: (t.__setitem__(0, hour), u.__setitem__(0, used), A.hc_backlog_used())[2]
    assert not f(0, 34900) and f(0, 35100)      # morning: 30 % kept
    assert not f(12, 42000) and f(12, 42600)    # noon UTC: 15 %
    assert not f(23.9, 48000) and f(23.9, 48600)  # never less than 3 %
