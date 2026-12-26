"""F2285 - F2287: Hardcover's day after the paid plan (2027-01-18): the limit, what is left for new books, the true reason in the source check."""
import os, sys, time
from datetime import datetime, timezone
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E


@pytest.fixture
def day(monkeypatch, tmp_path):
    """day(date, used by Hardcover's own count, its real limit) = a server that counts."""
    class D: pass
    D = D(); mp = D.mp = monkeypatch; D.now = [0]; D.used = 0; D.real = 5000; D.head = None; D.log = []
    class Dt(datetime):
        @classmethod
        def now(cls, tz=None): return datetime.fromtimestamp(D.now[0], tz)
    mp.setattr(A, 'datetime', Dt); mp.setattr(A.time, 'time', lambda: D.now[0]); mp.setattr(A.time, 'sleep', lambda s: None); mp.setattr(A, 'throttle', lambda *a: None)
    mp.setattr(A, 'SCRIPT_DIR', str(tmp_path)); mp.setattr(A, 'HC_USAGE_FILE', str(tmp_path / 'u.json')); mp.setitem(A.MIN_INTERVAL, 'hardcover', 0); mp.setattr(A, 'HC_USAGE', {'day': '', 'requests': 0}); mp.setattr(A, 'EBOOK_ONLY', False)
    class R:
        status_code = 200; text = ''
        def __init__(s): s.headers = {'X-Ratelimit-Daily-Remaining': str(D.real - D.used), **({D.head: str(D.real)} if D.head else {})}
        def json(s): return {'data': {'ok': 1}}
    def post(*a, **k):
        if D.used >= D.real: r = R(); r.status_code = 429; return r
        D.used += 1; return R()
    mp.setattr(A.requests, 'post', post)
    def at(date, hour=0.5): D.now[0] = datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp() + hour * 3600
    def run(only=()): mp.setattr(A, 'ONLY_ITEMS', list(only)); mp.setattr(A, 'HC_STATE', {'disabled': None, 'requests': 0, 'daily_left': None, 'cooldowns': 0})
    D.at, D.run = at, run; mp.setattr(A, 'HARDCOVER_PAID', True); mp.setattr(A, 'HC_DAILY_LIMIT', 50000); run(); at('2027-01-20'); return D


def test_a_forgotten_switch_harms_nothing(day):
    assert A.hc_limit2285() == 5000 and A.hc_query('q') and A.hc_usage_today() == 1 and not A.hc_backlog_used()
    day.at('2027-01-10'); day.run(); day.real = 50000; day.used = 0; assert A.hc_limit2285() == 50000 and A.hc_query('q') and A.hc_usage_today() == 1


def test_a_plan_that_goes_on_is_seen(day):
    day.real = 50000; assert A.hc_query('q') and A.hc_limit2285() == 50000 and A.hc_usage_today() == 1
    day.at('2027-01-21'); assert A.hc_limit2285() == 5000   # what was left yesterday says nothing about today


def test_the_answer_names_the_limit(day):
    day.head = 'X-RateLimit-Daily-Limit'; day.at('2026-12-28'); assert A.hc_limit2285() == 50000 and A.hc_query('q') and A.hc_limit2285() == 5000   # ended early
    day.real = 100000; day.at('2026-12-29'); day.used = 0; A.hc_query('q'); assert A.hc_limit2285() == 50000   # never more than the setting
    day.mp.setattr(A, 'HARDCOVER_PAID', False); day.mp.setattr(A, 'HC_DAILY_LIMIT', 5000); assert A.hc_limit2285() == 5000


def test_new_books_always_get_their_questions(day):
    """A day with a wave over the stock (5,376 e-books, more questions than the day has): what is asked only for the stock ends at its share, a run over the library leaves 500, 75 new books find what they need."""
    n = 0
    while not A.hc_backlog_used(): assert A.hc_query('q'); n += 1
    assert 2990 <= n <= 3100
    while A.hc_query('q'): n += 1   # the rest of the full run (books that are due)
    assert n == 4500 and 'the last 500 are for new books' in A.HC_STATE['disabled']
    for b in range(75):
        day.run(only=[f'L_{b}']); assert all(A.hc_query('q') for _ in range(6))   # 6.4 per new book were measured
    day.at('2027-01-21', 0.1); day.used = 0; day.run(); assert A.hc_query('q')


def test_the_matches_are_verified_within_the_share_of_the_stock(day, monkeypatch, tmp_path):
    E.A = A; monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); asked = []; monkeypatch.setattr(E, 'items', lambda l: asked.append(l) or []); monkeypatch.setattr(A, 'LIBRARY_IDS', ['L']); monkeypatch.setattr(A, 'note849', lambda b: None)
    monkeypatch.setattr(A, 'hc_backlog_used', lambda: True); E.verify_matches771([], {}, False, {}); assert not asked
    monkeypatch.setattr(A, 'hc_backlog_used', lambda: False); E.verify_matches771([], {}, False, {}); assert asked


@pytest.mark.parametrize('why, down', [('token rejected (HTTP 401)', {'hardcover': 'token rejected (HTTP 401)'}), ('own daily budget used (4500 of 5000, free plan)', {}), ('daily request limit reached', {})])
def test_the_source_check_says_why(monkeypatch, why, down, tmp_path):
    slept, said = [], {}; monkeypatch.setattr(A.time, 'sleep', slept.append); monkeypatch.setattr(A, 'SOURCE_CANARY', True); monkeypatch.setattr(A, 'USE_AUDIBLE_API', True); monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path))
    monkeypatch.setattr(A, 'HC_STATE', {'disabled': None}); monkeypatch.setattr(A, 'source_down', lambda s, w: said.update({s: w}))
    def run(*a, **k): A.HC_STATE['disabled'] = why; return {'hardcover': "check search 'x': no answer"}
    monkeypatch.setattr(A.SH, 'run_canaries', run); A.source_canaries(); assert said == down and not slept


def fresh(day, only=(), used=None):
    """Another process: nothing in memory but the count the last one saved."""
    day.run(only=only); day.mp.setattr(A, 'HC_USAGE', {'day': datetime.fromtimestamp(day.now[0], timezone.utc).strftime('%Y-%m-%d'), 'requests': used} if used is not None else {'day': '', 'requests': 0})


def test_a_process_that_starts_at_noon_learns_from_the_others(day):
    """The plan goes on after the date: the first process of the day learned it from its answers, the next one finds 6,000 requests used and must not take that for the end of a day of 5,000."""
    day.real = 50000; assert A.hc_query('q') and A.hc_query('q'); day.used = 6000; day.at('2027-01-20', 12); fresh(day, ['L_b'], used=6000)
    assert A.hc_limit2285() == 50000 and A.hc_query('q') and not A.hc_backlog_used()
    day.used = 45100; assert A.hc_query('q') and A.hc_query('q') and A.hc_limit2285() == 50000   # the last 5,000 of the plan are used, too
    day.at('2027-01-21', 12); fresh(day, used=0); assert A.hc_limit2285() == 5000   # yesterday's note says nothing


def test_a_limit_one_process_saw_holds_for_all(day):
    day.head = 'X-RateLimit-Daily-Limit'; day.real = 5000; day.at('2026-12-28'); assert A.hc_query('q') and A.hc_query('q'); day.head = None; fresh(day, used=2); assert A.hc_query('q') and A.hc_limit2285() == 5000


def test_a_run_over_midnight_goes_on(day):
    day.used = 4600; assert A.hc_query('q') and not A.hc_query('q') and A.HC_STATE['disabled']
    day.at('2027-01-21', 0.01); day.used = 0; assert not A.hc_backlog_used() and not A.HC_STATE['disabled'] and A.hc_query('q')
    A.HC_STATE['disabled'] = 'token rejected (HTTP 401)'; day.at('2027-01-22'); A.hc_usage_today(); assert A.HC_STATE['disabled']


def test_a_damaged_pace_file_stops_nothing(day, tmp_path):
    for t in ('[]', '{', '{"told": 3}', '{"told": {"left2285": "x", "limit2285": ["2027-01-20", null]}}'): (tmp_path / 'hardcover_pace.json').write_text(t); fresh(day); assert A.hc_limit2285() == 5000 and A.hc_query('q')
