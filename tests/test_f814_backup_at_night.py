"""F814: the daily ABS backup is made at night, not in front of waiting audiobooks."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A


def test_f814_backup_due(monkeypatch):
    monkeypatch.setattr(A, 'ABS_BACKUP_HOURS', 24.0); due = A.backup_due814
    assert not due(25, 8) and not due(35, 20) and due(36, 8)          # by day only when it is really old
    assert due(20, 2) and due(12, 0) and not due(5, 3)                # at night, once
