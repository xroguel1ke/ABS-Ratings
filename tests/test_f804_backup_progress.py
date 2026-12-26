import os, sys, time, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A


class _S:
    def __init__(s, code=200, wait=0.0): s.code, s.wait = code, wait
    def get(s, *a, **k): return type('R', (), {'json': lambda x: {'backups': [{'createdAt': 1000, 'fileSize': 5.6e9}, {'createdAt': 500, 'fileSize': 1}]}})()
    def post(s, *a, **k): time.sleep(s.wait); return type('R', (), {'status_code': s.code, 'text': 'no'})()


def test_progress_lines(monkeypatch, tmp_path, caplog):
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'BACKUP_STEP804', 0.1); monkeypatch.setattr(A, 'abs_session', _S(wait=0.45)); caplog.set_level('INFO')
    (tmp_path / 'backup_time.json').write_text(json.dumps({'rate': 5.6e9}))
    assert A.create_abs_backup() is True
    t = caplog.text; assert 'last backup 5.6 GB' in t and t.count('ABS backup running') >= 3 and '%' in t and 'left' in t and 'created before this run' in t
    n = caplog.text.count('running'); time.sleep(0.3); assert caplog.text.count('running') == n  # the thread ended


def test_failure_still_stops_the_run(monkeypatch, tmp_path, caplog):
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'abs_session', _S(code=500)); monkeypatch.setattr(A, 'BACKUP_WAITS2393', (0, 0)); assert A.create_abs_backup() is False
