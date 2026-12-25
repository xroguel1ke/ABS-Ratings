"""F672: the Hardcover subtitle fill never writes back a subtitle an earlier run of ours removed (ping-pong across runs)."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('CONFIG_DIR', tempfile.mkdtemp())
import abs_ratings as A


def _journal(tmp, rows):
    p = os.path.join(tmp, 'changes.jsonl')
    with open(p, 'w', encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r) + '\n')
    return p


def test_dropped_subtitle_not_refilled(monkeypatch):
    tmp = tempfile.mkdtemp()
    p = _journal(tmp, [
        {"run": "r1", "ts": "2026-12-13T10:00:00", "item": "i1", "key": "L_i1", "field": "subtitle", "old": "Movie Tie In", "new": "", "source": "audible_meta"},
        {"run": "r1", "ts": "2026-12-13T10:00:01", "item": "i2", "key": "L_i2", "field": "subtitle", "old": None, "new": "Real Subtitle", "source": "audible_meta"},
    ])
    monkeypatch.setattr(A, 'CHANGES_FILE', p)
    monkeypatch.setattr(A, '_undone_ids', lambda: set())
    A._JOURNAL_LAST.clear(); A._SUB_DROPPED672.clear()
    assert A.sub_dropped672('L_i1', 'Movie Tie In')
    assert A.sub_dropped672('L_i1', 'Movie Tie-In')  # same after normalising
    assert not A.sub_dropped672('L_i1', 'A Novel')
    assert not A.sub_dropped672('L_i2', 'Real Subtitle')  # we set it, never removed it
    assert not A.sub_dropped672('L_i3', 'Anything')
    A._JOURNAL_LAST.clear(); A._SUB_DROPPED672.clear()


def test_label_plus_tail_from_this_run(monkeypatch):
    monkeypatch.setattr(A, 'CHANGES_FILE', os.path.join(tempfile.mkdtemp(), 'none.jsonl'))
    A._JOURNAL_LAST.clear(); A._SUB_DROPPED672.clear()
    s = 'Maarten S. Sneijder und Sabine Nemez 5'
    assert A.sub_dropped672('L_x', s + ' - Thriller', s)
    assert not A.sub_dropped672('L_x', 'Thriller', '')
    A._JOURNAL_LAST.clear(); A._SUB_DROPPED672.clear()


def test_guard_in_fill_condition():
    src = open(A.__file__, encoding='utf-8').read()
    i = src.index("and not sub_repeats667(hs_, meta.get('title') or title, meta.get('series'))")
    blk = src[i:i + 700]
    assert "and not sub_dropped672(key, hs_, locals().get('sub_start669_') or '')" in blk
    assert blk.index('sub_dropped672') < blk.index("'hardcover_subtitle'")
