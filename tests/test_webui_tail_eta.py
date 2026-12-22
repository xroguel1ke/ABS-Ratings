"""Time left includes the tasks after the books (user 2026-11-16: the run sat at 100 % while the library tasks ran)."""
import datetime as dt
from webui import core


def _log(lines):
    return ''.join(f"2026-11-16 {t},000 - INFO - {m}\n" for t, m in lines)


PREV = _log([('09:00:00', 'start'), ('09:00:10', '(1/100) [ETA: …] A [ASIN: X]'), ('09:10:00', '(100/100) [ETA: 0s] B [ASIN: Y]'),
             ('09:10:30', '📚 SERIES & LIBRARY TASK'), ('09:13:00', 'Fingerprints refreshed for 3 book(s)'), ('09:13:40', '  Duration: 13m 40s')])


def _run(tmp_path, monkeypatch, cur_lines, now, expired=0):
    logs = tmp_path / 'logs'; logs.mkdir()
    (logs / 'run_prev.log').write_text(PREV, encoding='utf-8')
    cur = logs / 'run_cur.log'; cur.write_text(_log(cur_lines), encoding='utf-8')
    monkeypatch.setattr(core, 'LOG_DIR', str(logs))
    monkeypatch.setattr(core.RUNNER, 'runs', lambda: [{'id': 'cur', 'kind': 'full', 'status': 'running', 'log': 'run_cur.log'},
                                                      {'id': 'prev', 'kind': 'full', 'status': 'ok', 'log': 'run_prev.log'}])
    old = (now.astimezone(dt.timezone.utc) - dt.timedelta(days=3)).isoformat()  # relative to the test's fixed 'now' (was: the real date - failed from 2026-11-18 on)
    monkeypatch.setattr(core, '_load_json', lambda p, d: {f'v2|h|{i}': {'ts': old} for i in range(expired)} if p.endswith('series_members.json') else d)
    monkeypatch.setattr(core, 'load_settings', lambda: {'SERIES_LIST_DAYS': 1})
    class F(dt.datetime):
        @classmethod
        def now(cls, tz=None): return now.astimezone(tz) if tz else now
    monkeypatch.setattr(core, 'datetime', F)
    core._prog_cache.clear(); core._tail_cache.clear()
    return core.run_progress(str(cur), {'id': 'cur', 'kind': 'full', '_log_path': str(cur)})


def test_books_done_library_tasks_counted(tmp_path, monkeypatch):
    d = _run(tmp_path, monkeypatch, [('10:00:00', 'start'), ('10:00:10', '(1/100) [ETA: …] A [ASIN: X]'),
                                    ('10:10:00', '(100/100) [ETA: 0s] B [ASIN: Y]')], dt.datetime(2026, 11, 16, 10, 11, 0))
    # previous run: 3 min between its last book and the missing-volumes step; 1 min of it is over; + 30 s missing volumes
    assert d['phase'] == 'library' and d['eta'] == '2m 30s' and d['finish'] == '10:13' and d['pct'] < 100


def test_expired_series_lists_make_missing_volumes_longer(tmp_path, monkeypatch):
    d = _run(tmp_path, monkeypatch, [('10:00:00', 'start'), ('10:00:10', '(1/100) [ETA: …] A [ASIN: X]'),
                                    ('10:10:00', '(100/100) [ETA: 0s] B [ASIN: Y]'), ('10:13:00', 'Fingerprints refreshed for 2 book(s)')],
             dt.datetime(2026, 11, 16, 10, 13, 30), expired=300)
    assert d['phase'] == 'missing' and d['eta'] == '6m 30s'  # 30 s + 300 x 1.3 s - 30 s elapsed


def test_missing_volumes_progress_lines(tmp_path, monkeypatch):
    d = _run(tmp_path, monkeypatch, [('10:00:00', 'start'), ('10:00:10', '(1/100) [ETA: …] A [ASIN: X]'),
                                    ('10:10:00', '(100/100) [ETA: 0s] B [ASIN: Y]'), ('10:13:00', 'Fingerprints refreshed for 2 book(s)'),
                                    ('10:15:00', '   … 100/400 series checked')], dt.datetime(2026, 11, 16, 10, 15, 0), expired=300)
    assert d['eta'] == '6m 0s'  # 2 min for 100 series -> 300 left = 6 min


def test_f805_bar_shows_the_step_that_is_running(tmp_path, monkeypatch):
    # user 2026-12-22: 5 min of ABS backup filled half of the bar
    d = _run(tmp_path, monkeypatch, [('10:00:00', 'start'), ('10:00:01', '💾 ABS is creating its backup, the books follow after it (last backup 5.6 GB, about 5:11 min)'),
                                    ('10:02:31', '💾 ABS backup running: 2:30 min, about 48 %, 2:41 min left')], dt.datetime(2026, 11, 16, 10, 2, 41))
    assert d['phase'] == 'backup' and d['pct'] == 48 and d['eta'] == '2m 31s'


def test_f805_books_after_the_backup_start_at_zero(tmp_path, monkeypatch):
    L = [('10:00:00', 'start'), ('10:05:30', '💾 ABS backup created before this run (5:30 min).'), ('10:05:35', '(1/50) [ETA: …] A [ASIN: X]')]
    d = _run(tmp_path, monkeypatch, L, dt.datetime(2026, 11, 16, 10, 5, 40)); assert d['phase'] == 'books' and d['pct'] == 0 and d['n'] == 0 and d['eta'] == ''


def test_f805_books_and_ebooks_are_counted(tmp_path, monkeypatch):
    L = [('10:00:00', 'start'), ('10:00:00', '(1/50) [ETA: …] A [ASIN: X]'), ('10:02:00', '(11/50) [ETA: 1s] B [ASIN: Y]')]
    d = _run(tmp_path, monkeypatch, L, dt.datetime(2026, 11, 16, 10, 2, 0)); assert (d['phase'], d['n'], d['total'], d['pct'], d['eta']) == ('books', 10, 50, 20.0, '8m 0s')


def test_f805_ebook_part(tmp_path, monkeypatch):
    L = [('10:00:00', 'start'), ('10:10:00', '📕 E-books: 3728 due, this run 300 (Hardcover + Goodreads only, audiobook twins)'), ('10:15:00', '📕 E-books: 100/300 done')]
    d = _run(tmp_path, monkeypatch, L, dt.datetime(2026, 11, 16, 10, 15, 0)); assert (d['phase'], d['n'], d['total'], d['pct'], d['eta']) == ('ebooks', 100, 300, 33.3, '10m 0s')


def test_f806_every_book_is_counted_once(tmp_path, monkeypatch):
    L = [('10:00:00', '(1/4) [ETA: …] A [ASIN: X]'), ('10:00:01', '✅ SUCCESS on www.audible.com (Count: 9, Rating: 4)'), ('10:00:02', '      -> 📊 Audible result: none'),
         ('10:00:03', '(2/4) [ETA: …] B [ASIN: Y]'), ('10:00:04', '      -> 📊 Audible result: rated'), ('10:00:05', '(3/4) [ETA: …] C [ASIN: Z]'), ('10:00:06', '      -> 📊 Audible result: unrated')]
    d = _run(tmp_path, monkeypatch, L, dt.datetime(2026, 11, 16, 10, 0, 6)); assert (d['audible_found'], d['audible_unrated'], d['no_audible']) == (1, 1, 1)
