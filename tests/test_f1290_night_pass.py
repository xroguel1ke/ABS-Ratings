"""F1290 / F1154: the files of the old e-books are read once more at night: one read for both, how many, what stops it, the brake, the summary, the night job of the web UI. All books are made up."""
import json, os, sys, tempfile, time, types
cfg = tempfile.mkdtemp(); os.environ['CONFIG_DIR'] = cfg
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
json.dump({'must_change_password': False}, open(os.path.join(cfg, 'settings.json'), 'w'))
import pytest
import abs_ratings as A, brake as B, ebook_content as C, ebook_meta as E
from test_f1000_ebook_content import NOW, OTHER, epub as plain, w  # noqa: F401
from test_f1290_several_books import AU, EAGLE, FRONT, _before, _case, epub, novel, text, tp
DAY = 86400000


@pytest.fixture
def n(w, monkeypatch, tmp_path):
    """Night; go(rid) = a new process."""
    for k, v in (('REVIEW_FILE', str(tmp_path / 'review_queue.json')), ('REPORT_DIR', str(tmp_path / 'reports')), ('EBOOK_TEXT_ONLY', False), ('PROC_START', time.time()), ('HARDCOVER_ENABLED', False)): monkeypatch.setattr(A, k, v, raising=False)
    monkeypatch.setattr(C, 'night', lambda now=None: True); monkeypatch.setattr(B, 'ON', True); B.RUN.reset(); go = w.go
    def new(rid='r1', **k): B.RUN.reset(); monkeypatch.setattr(A, 'RUN_ID', rid); return go(**k)
    w.go = new; w.state = lambda: w.json(C.FILE); w.orders = lambda: {k[2:] for k in w.json('faults.json')}; w.text = lambda: (tmp_path / 'reports' / C.FINDINGS).read_text(encoding='utf-8')
    yield w
    B.RUN.reset()


BOX, GOOD = (epub([novel(t, size=101_000, n=4, **FRONT) for t in ('The Heron Has Landed', 'Touch the Ember', 'Confessional')]).read(), plain(EAGLE['t'], AU).read())


def _old(w, count, wrong=(), prefix='o'):
    """count old books that were 'right' before the rule; the files of wrong hold three novels."""
    s = w.state(); s.setdefault('books', {}); s['night'] = {}
    for i in range(count):
        k = f'{prefix}{i:02}'; x = json.loads(json.dumps(w.its['old'])); x.update(id=k, path=f'/data/media/books/ebooks/{AU}/{k}/{EAGLE["t"]}', addedAt=NOW - (100 + i) * DAY); x['media']['metadata'].update(title=EAGLE['t'], authorName=AU, description='')
        w.its[k] = x; w.abs.files[k] = BOX if i in wrong else GOOD; s['books'][f'L_{k}'] = {'s': C.Check.sig(x), 'p': [1, 1], 'ver': C.VERSION, 'v': 'right', 'yv': C.YI.VERSION, 'nv': C.YI.NAMES, 'm': 'x:2'}
    A.rw_json(str(w.tmp / C.FILE), s); st = w.json('state.json'); st.update({k: dict(st['old']) for k in w.its if k not in st}); A.rw_json(str(w.tmp / 'state.json'), st)


# ---- one read for both rules
def test_one_read_renews_the_whole_verdict(n):
    """F1154: 'right' by the rules of then, today's say 'wrong'; F1290's question is answered by the same read; the second run changes nothing."""
    n.go(); s = n.state(); m = n.its['old']; m['media']['metadata'].update(title='A Quiet Orchard', authorName='Nell Farrow', description=n.its['bad']['media']['metadata']['description']); n.abs.files['old'] = n.abs.files['bad']; m['path'] = '/data/media/books/ebooks/Nell Farrow/x/A Quiet Orchard'
    s['books']['L_old'].update(v='right'); [s['books']['L_old'].pop(x, None) for x in ('mv', 'why')]; s['night'] = {}; A.rw_json(str(n.tmp / C.FILE), s)
    n.go(); assert n.read() == ['old'] and n.state()['books']['L_old']['v'] == 'wrong' and 'mv' in n.state()['books']['L_old']; n.go(); assert not n.read() and 'old' in n.orders(); a = n.state(); n.go(); assert n.state() == a


def test_a_file_cut_off_on_the_way_changes_no_verdict(n):
    n.go(); _old(n, 1, wrong=(0,)); f = C.read; n.mp.setattr(C, 'read', lambda x: {**f(x), 'cut': True}); n.go(); e = n.state()['books']['L_o00']; assert e['v'] == 'right' and e['mv'] == C.SEVERAL


def test_hardcover_did_not_answer_for_an_old_book(n):
    """The question of F1154 is asked again on the next days: without a digest it was lost for a book that is no new one."""
    n.go(); _old(n, 1); f = C.judge; n.mp.setattr(C, 'judge', lambda d, b, l: {'v': 'unclear', 'why': 'x', 'ev': {'work': 'The Other Work'}} if b['id'] == 'o00' else f(d, b, l)); shelf = [None]; n.mp.setattr(C.Check, 'shelf', lambda s, b: shelf[0])
    n.go(); e = n.state()['books']['L_o00']; assert e['v'] == 'unclear' and e['ht'] == 1 and e['dg']; n.go(); assert not n.read()                                      # tomorrow
    s = n.state(); s['books']['L_o00']['w'] = 0; A.rw_json(str(n.tmp / C.FILE), s); shelf[0] = [{'id': 1, 'title': 'The Other Work'}, {'id': 2, 'title': EAGLE['t']}]
    n.mp.setattr(C, 'night', lambda now=None: False); n.go(); assert not n.read()                                                                                   # the file of an old book: not by day
    n.mp.setattr(C, 'night', lambda now=None: True); n.go(); assert n.read() == ['o00'] and n.state()['books']['L_o00']['v'] == 'wrong'


def test_state_does_not_keep_the_text_of_old_books(n):
    n.go(); _old(n, 1); n.its['o00'].update(mtimeMs=NOW); s = n.state(); s['books']['L_o00']['s'] = C.Check.sig(n.its['o00']); A.rw_json(str(n.tmp / C.FILE), s)   # its file was written to yesterday (metadata put into it)
    n.mp.setattr(C, 'may_hold_several', lambda d: True); n.go(); e = n.state()['books']['L_o00']; assert e['mv'] and 'dg' not in e and len(json.dumps(e)) < 400


# ---- the brake
def test_brake_orders_eight_a_day_and_notes_the_others(n):
    n.go(); _old(n, 12, wrong=range(11)); n.go('r2'); B.finish(A); s = n.state(); assert sum(e['v'] == 'wrong' for k, e in s['books'].items() if k[2] == 'o') == 11
    n.go('r3'); o = n.orders() - {'bad'}; assert o == {f'o{i:02}' for i in range(C.STOCK_ORDERS)} and {k for k, e in n.state()['books'].items() if e.get('hold')} == {'L_o08', 'L_o09', 'L_o10'}                                        # the newest books first
    q = [x for x in A.rw_json(A.REVIEW_FILE) if x['kind'] == 'brake']; assert len(q) == 1 and q[0]['ctx']['n'] == 3 and q[0]['ctx']['limit'] == 8 and 'file holds 3 books' in q[0]['ctx']['ex'][0]
    r = n.json('ebook_review.json'); assert 'only noted' in r['L_o09|text']['reason'] and 'loads another file' in r['L_o01|text']['reason']
    t = n.text(); assert t.count('ORDERED') == 8 and t.count('NOTED ONLY') == 3 and 'id o10' in t and 'Touch the Ember; Confessional' in t
    a = n.state(); n.mp.setattr(B, 'ON', False); n.go('r4'); assert n.orders() - {'bad'} == o and n.state() == a                                                                                                      # BRAKE=false is a wave of metadata, no release of downloads
    n.mp.setattr(B, 'ON', True); A.rw_json(str(n.tmp / 'review_decisions.json'), {f"brake|{q[0]['key']}|{q[0]['candidate']}": {'action': 'accept', 'ts': time.strftime('%Y-%m-%dT%H:%M:%S')}})
    n.go('r5'); assert len(n.orders() - {'bad'}) == 11 and not any(e.get('hold') for e in n.state()['books'].values())


def test_new_books_are_ordered_at_once_and_do_not_count(n):
    n.go(); _old(n, 9, wrong=range(9)); n.go('r2')
    _case(n); n.its['new'].update(size=4444); n.go('r3', new_only=True); assert 'new' in n.orders() and not n.state()['books']['L_new'].get('hold') and all(x['k'] != 'L_new' for x in n.state()['finds'])


def test_a_replaced_file_ends_the_note(n):
    n.go(); n.mp.setattr(C, 'STOCK_ORDERS', 0); _old(n, 1, wrong=(0,)); n.go('r2'); n.go('r3'); assert n.state()['books']['L_o00']['hold'] and 'o00' not in n.orders()
    n.abs.files['o00'] = GOOD; n.its['o00'].update(size=7777, mtimeMs=NOW); n.go('r4'); e = n.state()['books']['L_o00']; assert e['v'] == 'right' and 'hold' not in e and 'L_o00|text' not in n.json('ebook_review.json')


def test_an_order_that_stands_is_no_finding(n): n.go(); assert 'bad' in n.orders() and not n.state().get('finds'); n.go('r2'); assert not n.state().get('finds') and not (n.tmp / 'reports' / C.FINDINGS).exists()


# ---- how much, and what stops it
def test_all_of_them_in_one_night_beside_the_new_files(n):
    n.mp.setattr(C, 'PER_NIGHT', 3); n.go(); _old(n, 8); n.go(); assert len(n.read()) == 8 and n.state()['night']['m'] == 8 and n.state()['open'] == {'v': C.work_sig(), 'n': 0} and not C.open_work(n.state())
    n.mp.setattr(C, 'SEVERAL_NIGHT', 2); _old(n, 5, prefix='q'); n.go(); s = n.state(); assert len(n.read()) == 2 and s['open']['n'] == 3 and s['open']['full'] and not C.open_work(s); s['open']['full'] = '2026-01-01'; assert C.open_work(s) and C.open_work({})


def test_a_waiting_import_ends_the_pass(n):
    n.go(); _old(n, 12); get = n.abs.get; seen = []
    def ask(url, params=None, **k):
        if not url.endswith('/items'): return get(url, **k)
        seen.append(params); return types.SimpleNamespace(json=lambda: {'results': [{'addedAt': (A.PROC_START + (5 if len(n.abs.asked) >= 10 else -5)) * 1000}]})
    n.mp.setattr(n.abs, 'get', ask, raising=False); init = C.Check.__init__
    class Old(list):   # asked before every portion, not every 30 s
        def __setitem__(self, i, v): list.__setitem__(self, i, 0 if i == 0 else v)
    n.mp.setattr(C.Check, '__init__', lambda s, *a: (init(s, *a), setattr(s, 'asked_', Old([0, False])))[0]); n.go()
    assert len(n.abs.asked) == 10 and n.state()['open']['n'] == 2 and C.open_work(n.state()) and seen[0]['limit'] == 3
    n.mp.setattr(C.Check, '__init__', init); n.mp.setattr(n.abs, 'get', get); n.go(); assert len(n.read()) == 2 and not C.open_work(n.state())                          # the rest, nothing twice


def test_abs_away_ends_the_pass_and_costs_five_files_one_try(n):
    n.go(); _old(n, 20); n.abs.status = 503; n.go(); s = n.state()['books']; assert len(n.read()) == C.MAX_FAILS and sum('mf' in e for e in s.values()) == 5 and all(e['v'] == 'right' for k, e in s.items() if k[2] == 'o')
    n.abs.status = 200; n.go(); assert len(n.read()) == 15


def test_night_job_reads_and_writes_nothing_else(n):
    n.go(); _old(n, 6, wrong=(2,)); n.mp.setattr(A, 'EBOOK_TEXT_ONLY', True); n.mp.setenv('EBOOK_TEXT_UNTIL', str(int(time.time()) + 100)); before = {p.name: p.read_bytes() for p in n.tmp.iterdir() if p.is_file()}; n.abs.asked.clear(); n.log = []
    E.text_task(A, ['L']); now = {p.name: p.read_bytes() for p in n.tmp.iterdir() if p.is_file()}; assert len(n.read()) == 6 and not n.log and {k for k in now if now[k] != before.get(k)} == {C.FILE}
    n.mp.setattr(A, 'EBOOK_TEXT_ONLY', False); m = n.state()['books']['L_o02']['m']; n.go(); assert not n.read() and 'o02' in n.orders() and n.state()['books']['L_o02']['m'] == m                                                       # the job saw the books as the e-book task does
    _old(n, 6); n.mp.setattr(A, 'EBOOK_TEXT_ONLY', True); n.mp.setenv('EBOOK_TEXT_UNTIL', str(int(time.time()) - 1)); n.abs.asked.clear(); E.text_task(A, ['L']); assert not n.read()                                                        # its time is up


# ---- the web UI
@pytest.fixture
def ui(monkeypatch, tmp_path):
    from webui import core
    monkeypatch.setattr(core, 'CONFIG_DIR', str(tmp_path)); monkeypatch.setattr(core, 'PENDING_FILE', str(tmp_path / 'pending_items.json')); monkeypatch.setattr(C, 'night', lambda now=None: True)
    clock = [time.mktime((2026, 12, 25, 3, 0, 0, 0, 0, -1))]
    class D(core.datetime):
        @classmethod
        def now(cls, tz=None): return cls.fromtimestamp(clock[0], tz)
    monkeypatch.setattr(core, 'datetime', D); monkeypatch.setattr(core.time, 'time', lambda: clock[0])
    started = []; R = types.SimpleNamespace(running=lambda: False, start=lambda kind, **k: started.append((kind, dict(core._texts['env'])))); monkeypatch.setattr(core, 'RUNNER', R)
    monkeypatch.setattr(core, '_texts', {'next': 0, 'off': '', 'env': {}, 'open': (None, False)}); monkeypatch.setattr(core, '_quick', {**core._quick, 't': clock[0] - 10})
    s = {'EBOOK_LIBRARY_IDS': 'L', 'QUICK_MODE_MINUTES': 5, 'DRY_RUN': False, 'schedule_enabled': True, 'schedule_time': '02:30', 'schedule_days': list(range(7))}
    put = lambda **o: (tmp_path / C.FILE).write_text(json.dumps({'books': {}, 'open': {'v': C.work_sig(), 'n': 9, **o}})); put()
    return types.SimpleNamespace(core=core, clock=clock, started=started, R=R, s=s, put=put, poll=lambda: (started.clear(), core.texts_poll(s))[0] or len(started), mp=monkeypatch, tmp=tmp_path)


def test_ui_starts_the_job_only_when_nothing_else_is_to_do(ui):
    assert ui.poll() == 1 and ui.started[0][0] == 'texts' and float(ui.started[0][1]['EBOOK_TEXT_UNTIL']) == ui.clock[0] + 600 and float(ui.started[0][1]['EBOOK_TEXT_SINCE']) == ui.clock[0] - 10
    new = lambda **k: ui.core._texts.update(next=0, off='') or ui.put(**k)
    new(n=0); assert ui.poll() == 0
    new(n=0, v='old'); assert ui.poll() == 1                                                         # new rules
    new(); ui.core._quick['t'] = ui.clock[0] - 301; assert ui.poll() == 0; ui.core._quick['t'] = ui.clock[0]   # the quick mode looks first
    new(); ui.R.running = lambda: True; assert ui.poll() == 0; ui.R.running = lambda: False
    (ui.tmp / 'pending_items.json').write_text('[{"kind": "item", "kw": {}}]'); assert ui.poll() == 0; (ui.tmp / 'pending_items.json').write_text('[]')
    for k, v in (('DRY_RUN', True), ('EBOOK_LIBRARY_IDS', '')): old = ui.s[k]; ui.s[k] = v; assert ui.poll() == 0; ui.s[k] = old
    ui.mp.setattr(C, 'night', lambda now=None: False); assert ui.poll() == 0; ui.mp.setattr(C, 'night', lambda now=None: True)
    ui.mp.setattr(C, 'MODE', 'new'); assert ui.poll() == 0; ui.mp.setattr(C, 'MODE', 'auto'); new(); assert ui.poll() == 1


def test_ui_leaves_room_for_the_scheduled_scan_and_the_end_of_the_night(ui):
    at = lambda h, m: (ui.core._texts.update(next=0), ui.clock.__setitem__(0, time.mktime((2026, 12, 25, h, m, 0, 0, 0, -1))), ui.core._quick.update(t=ui.clock[0]))
    at(2, 25); assert ui.poll() == 1 and float(ui.started[0][1]['EBOOK_TEXT_UNTIL']) == ui.clock[0] + 270
    at(2, 28); assert ui.poll() == 0
    at(4, 55); assert ui.poll() == 1 and float(ui.started[0][1]['EBOOK_TEXT_UNTIL']) == ui.clock[0] + 300
    at(4, 59); assert ui.poll() == 0


def test_ui_after_a_portion(ui):
    run = lambda ago, **k: ui.core.texts_ended({'start': ui.core.datetime.fromtimestamp(ui.clock[0] - ago).isoformat(timespec='seconds'), 'returncode': 0, 'status': 'ok', **k})
    run(600); assert ui.core._quick['t'] == 0 and ui.poll() == 0; ui.core._quick['t'] = ui.clock[0]; assert ui.poll() == 1                # first the quick mode, then the next portion
    ui.core._texts['next'] = 0; run(10, returncode=1, status='error'); ui.core._quick['t'] = ui.clock[0]; assert ui.poll() == 0; ui.clock[0] += 901; ui.core._quick['t'] = ui.clock[0]; assert ui.poll() == 1
    ui.core._texts['next'] = 0; run(300, returncode=-15, status='stopped'); ui.core._quick['t'] = ui.clock[0]; assert ui.poll() == 0      # stopped by hand: not again in this night


def test_ui_gives_the_job_its_settings():
    s = open('webui/core.py', encoding='utf-8').read(); assert "if kind == 'texts': extra.update(EBOOK_TEXT_ONLY='true', **_texts['env'])" in s and "('E-book files', lambda: texts_poll(s))" in s and s.index("('Quick mode', lambda") < s.index("('E-book files', lambda")
    m = open('abs_ratings.py', encoding='utf-8').read(); i = m.index('    if EBOOK_TEXT_ONLY:'); assert i < m.index('NB.begin(sys_') and 'write_env_file' not in m[i:i + 900]
