"""F798: one Hardcover pace + daily count for all processes; F799: e-books make room for new audiobooks."""
import os, sys, json, time, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import abs_ratings as A, ebook_meta as E
E.A = A


def test_two_processes_share_pace_and_count(tmp_path):
    code = ("import sys,time; sys.path.insert(0, %r); import abs_ratings as A; A.SCRIPT_DIR=%r; A.MIN_INTERVAL['hardcover']=0.3\n"
            "for _ in range(5): assert A.hc_slot(); print(time.time())") % (ROOT, str(tmp_path))
    env = {**os.environ, 'CONFIG_DIR': str(tmp_path), 'DATA_DIR': str(tmp_path)}
    ps = [subprocess.Popen([sys.executable, '-c', code], stdout=subprocess.PIPE, text=True, env=env, cwd=ROOT) for _ in range(2)]
    ts = sorted(float(x) for p in ps for x in p.communicate(timeout=60)[0].split() if x.replace('.', '').isdigit())
    assert len(ts) == 10 and min(b - a for a, b in zip(ts, ts[1:])) > 0.2
    assert json.load(open(tmp_path / 'hardcover_pace.json'))['requests'] == 10


def test_count_is_kept_and_a_new_day_starts_at_one(tmp_path, monkeypatch):
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setitem(A.MIN_INTERVAL, 'hardcover', 0)
    A.hc_usage_today(); day = A.HC_USAGE['day']; monkeypatch.setitem(A.HC_USAGE, 'requests', 40)
    assert A.hc_slot() and A.HC_USAGE['requests'] == 41
    p = tmp_path / 'hardcover_pace.json'; p.write_text(json.dumps({'t': 0, 'day': day, 'requests': 900})); assert A.hc_slot() and A.HC_USAGE['requests'] == 901
    A.HC_USAGE['requests'] = 0; p.write_text(json.dumps({'t': 0, 'day': '2020-01-01', 'requests': 900})); assert A.hc_slot() and A.HC_USAGE['requests'] == 1
    p.write_text('broken'); assert A.hc_slot() and A.HC_USAGE['requests'] == 2
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path / 'none')); assert A.hc_slot() is False


def test_backlog_share(monkeypatch):
    A.hc_usage_today(); monkeypatch.setattr(A, 'HC_DAILY_LIMIT', 5000); monkeypatch.setattr(A, 'hc_day_left836', lambda: 1.0)
    monkeypatch.setitem(A.HC_USAGE, 'requests', 2999); assert not A.hc_backlog_used()
    monkeypatch.setitem(A.HC_USAGE, 'requests', 3000); assert A.hc_backlog_used()


def test_new_audiobook_is_seen(monkeypatch):
    class S:
        added = 0
        def get(self, *a, **k): return type('R', (), {'json': lambda s: {'results': [{'addedAt': S.added * 1000}]}})()
    monkeypatch.setattr(A, 'abs_session', S()); monkeypatch.setattr(A, 'LIBRARY_IDS', ['L']); monkeypatch.setattr(A, 'PROC_START', 1000.0)
    E._YIELD799.update(t=0.0, hit=False); S.added = 900; assert not E.audio_waiting799()
    S.added = 1100; assert not E.audio_waiting799()  # asked once a minute only
    E._YIELD799['t'] = 0.0; assert E.audio_waiting799()
