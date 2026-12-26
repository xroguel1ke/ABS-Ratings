"""F922: one rule that suddenly changes very many books is stopped, held in later runs and released on the review list."""
import json, os, sys, tempfile, time
from datetime import datetime, timedelta, timezone
cfg = tempfile.mkdtemp(); os.environ['CONFIG_DIR'] = cfg
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
json.dump({'must_change_password': False}, open(os.path.join(cfg, 'settings.json'), 'w'))
import pytest
import abs_ratings as A
import brake as B
import ebook_meta as E
LIB = 'lib'
OLD, NEW = (time.time() - 90 * 86400) * 1000, (time.time() - 3600) * 1000
META = {'title': 'T', 'authors': [{'name': 'A B'}], 'narrators': ['N O'], 'genres': ['Fantasy'], 'publisher': None, 'publishedYear': '2001', 'description': 'A long text about the book.', 'series': []}


class Resp:
    status_code, text, content = 200, '', b'\xff\xd8\xffx'
    def json(self): return {'success': True}


class Sess:
    def __init__(self): self.writes = []
    def patch(self, url, json=None, **k): self.writes.append((url.split('/')[-2], json)); return Resp()
    def post(self, url, **k): self.writes.append((url.split('/')[-2], 'cover')); return Resp()
    def get(self, *a, **k): return Resp()


@pytest.fixture
def run(monkeypatch, tmp_path):
    """run(...) = a new process on the same data folder."""
    for n, f in (('CHANGES_FILE', 'changes.jsonl'), ('REVIEW_FILE', 'review_queue.json'), ('PLANNED_FILE', 'planned.jsonl'), ('RECHECK_FILE', 'recheck.json')): monkeypatch.setattr(A, n, str(tmp_path / f))
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'LIBRARY_IDS', [LIB]); monkeypatch.setattr(A, 'spell_map790', lambda: {})
    s = Sess(); monkeypatch.setattr(A, 'abs_session', s)
    def start(rid, dry=False, on=True, only=()):
        monkeypatch.setattr(A, 'RUN_ID', rid); monkeypatch.setattr(A, 'DRY_RUN', dry); monkeypatch.setattr(A, 'ONLY_ITEMS', list(only)); monkeypatch.setattr(B, 'ON', on)
        for n, e in (('_JOURNAL_LAST', {}), ('LAST_WRITTEN', {}), ('OUR_WRITTEN', set()), ('DRY_REVIEW', []), ('_UNDONE_VAL', {})): monkeypatch.setattr(A, n, e)
        B.RUN.reset(); B.begin(A); s.writes = []
        B.note(LIB, [{'id': f'o{i}', 'addedAt': OLD} for i in range(300)] + [{'id': f'n{i}', 'addedAt': NEW} for i in range(300)])
        return s
    start.dir = tmp_path; yield start
    B.RUN.reset()


def put(i, up, src='rule', old=None, **k): return A.abs_update(i, f'{LIB}_{i}', f'Book {i}', up, {**META, **(old or {})}, src, **k)
def load(run, f): return json.load(open(run.dir / f))
def decide(run, action, ts=None):
    x = load(run, 'review_queue.json')[0]
    json.dump({f"{x['kind']}|{x['key']}|{x['candidate']}": {'action': action, 'ts': (ts or datetime.now()).isoformat(timespec='seconds')}}, open(run.dir / 'review_decisions.json', 'w'))


def test_the_rest_waits_and_the_other_rules_go_on(run):
    s = run('r1'); got = [put(f'o{i}', {'title': 'Junk'}) for i in range(60)]
    assert got == [True] * 40 + [False] * 20 and len(s.writes) == 40
    assert put('o70', {'title': 'Fine'}, 'other') and put('o71', {'publishedYear': '1999'})  # another rule, another field
    n = len(s.writes); assert put('o72', {'title': 'Junk', 'subtitle': 'Tor'}, written=(w := {})) is False and w == {} and len(s.writes) == n  # never half: the title without its subtitle
    assert B.held('lib_o72', 'rule') and not B.held('lib_o1', 'rule') and not B.held('lib_o72', 'other')
    B.finish(A); q = load(run, 'review_queue.json')
    assert len(q) == 1 and q[0]['kind'] == 'brake' and q[0]['ctx']['n'] == 21 and 'Junk' in q[0]['ctx']['ex'][0]


def test_filling_new_books_and_same_values_never_count(run):
    run('r1')
    assert all(put(f'o{i}', {'publisher': 'Tor'}) for i in range(150))
    assert all(put(f'n{i}', {'title': 'Junk'}) for i in range(150))
    assert all(put(f'o{i}', {'title': 'Other'}, 'review_list') for i in range(150)) and all(put(f'o{i}', {'title': 'Other'}, 'applied:x') for i in range(150))
    assert not B.RUN.held and not B.RUN.seen


@pytest.mark.parametrize('field,old,new,lost', [
    ('title', 'A Title', 'a title', False), ('title', 'A', '', True), ('title', None, 'A', False),
    ('genres', ['Fantasy'], ['Fantasy', 'Epic'], False), ('genres', ['Fantasy', 'Epic'], ['Epic'], True), ('genres', ['Fantasy'], [], True),
    ('tags', ['Dragons', 'Audible 4.5+'], ['Dragons', 'Audible 4.7+'], False), ('tags', ['Dragons'], ['Audible 4.7+'], True),
    ('series', [{'name': 'S', 'sequence': None}], [{'name': 'S', 'sequence': '2'}], False), ('series', [{'name': 'S', 'sequence': '1'}], [{'name': 'S', 'sequence': '2'}], True),
    ('series', [{'name': 'S', 'sequence': '1'}], [], True), ('language', 'eng', 'English', False), ('language', 'English', 'German', True), ('publishedYear', '2001', None, True)])
def test_loses(field, old, new, lost): assert B.loses(A, field, old, new) is lost


def test_the_rating_lines_are_no_change_but_a_lost_source_is():
    f = lambda t, **r: A.build_description(t, r, {}, {})
    a = {'count': 100, 'rating': 4.5, 'Overall': 4.5}
    old = '─── Ratings & Infos ───<br>Goodreads (100):<br>x 4.1<br>Hardcover (20):<br>y 4.2<br>───────────────<br>The text.'
    assert set(A.parse_rating_block(old)) == {'Goodreads', 'Hardcover'}
    assert not B.loses(A, 'description', old, old.replace('4.1', '4.3')) and not B.loses(A, 'description', old, old.replace('The text.', 'The  text'))
    assert B.loses(A, 'description', old, old.replace('Hardcover (20):<br>y 4.2<br>', '')) and B.loses(A, 'description', old, old.replace('The text.', ''))


def test_small_runs_add_up_and_the_hold_stays(run):
    n = 0
    for r in range(5): run(f'q{r}'); n += sum(put(f'o{r * 10 + i}', {'narrators': ['X']}) for i in range(10)); B.finish(A)
    assert n == 40 and load(run, 'brake.json')['rules']['rule|narrators']['wave'] == 'q4'
    lines = [json.loads(l) for l in open(run.dir / 'changes.jsonl')]
    for l in lines: l['ts'] = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(timespec='seconds')  # days later: still held
    open(run.dir / 'changes.jsonl', 'w').writelines(json.dumps(l) + '\n' for l in lines)
    run('later'); assert put('o200', {'narrators': ['X']}) is False
    B.finish(A); q = load(run, 'review_queue.json'); assert len(q) == 1 and q[0]['ctx']['n'] == 11


def wave(run):
    run('r1'); [put(f'o{i}', {'title': 'Junk'}) for i in range(45)]; B.finish(A)


def test_apply_releases_for_some_days_and_the_books_are_due_again(run):
    wave(run); decide(run, 'accept'); run('r2')
    assert sorted(B.reopen(A, lambda k: True)) == sorted(f'lib_o{i}' for i in range(40, 45))
    assert all(put(f'o{i}', {'title': 'Junk'}) for i in range(150))
    B.taken(A, ['lib_o40']); run('r3'); assert 'lib_o40' not in B.reopen(A, lambda k: True) and 'lib_o41' in B.reopen(A, lambda k: True)
    b = load(run, 'brake.json'); b['rules']['rule|title']['until'] = (datetime.now() - timedelta(hours=1)).isoformat(); json.dump(b, open(run.dir / 'brake.json', 'w'))
    run('r4'); got = [put(f'o{i}', {'title': 'Junk'}, old={'title': 'U'}) for i in range(200, 260)]
    assert got.count(False) and load(run, 'review_queue.json')[-1]['candidate'] == 'r4'  # a new wave asks again


def test_dismiss_keeps_holding_without_a_second_entry(run):
    wave(run); decide(run, 'reject'); run('r2')
    assert put('o100', {'title': 'Junk'}) is False
    B.finish(A); assert len(load(run, 'review_queue.json')) == 1


def test_a_wave_on_purpose(run):
    wave(run); s = run('one', on=False, only=['lib_o1']); assert put('o41', {'title': 'Junk'}) and 'wave' in load(run, 'brake.json')['rules']['rule|title']
    s = run('r2', on=False); assert all(put(f'o{i}', {'title': 'Junk'}) for i in range(100)) and len(s.writes) == 100  # F2585: a ceiling
    assert 'wave' not in load(run, 'brake.json')['rules']['rule|title'] and len(load(run, 'brake.json')['reopen']) == 5
    run('r3'); assert put('o250', {'title': 'Junk'}) and len(B.RUN.seen['rule|title']) == 40  # the wave itself does not count afterwards, the 40 of r1 stop nothing


def test_a_dry_run_reports_and_plans_everything(run):
    run('d1', dry=True); assert all(put(f'o{i}', {'title': 'Junk'}) for i in range(60))
    B.finish(A)
    assert len(open(run.dir / 'planned.jsonl').readlines()) == 60 and not os.path.exists(run.dir / 'brake.json') and not os.path.exists(run.dir / 'review_queue.json')
    assert [x['ctx']['n'] for x in A.DRY_REVIEW] == [20]


def test_the_second_half_of_a_begun_change_goes_through(run):
    s = run('r1'); a = [{'name': 'one', 'sequence': '1'}]
    for i in range(39): put(f'o{i}', {'series': []}, 'series_merge', {'series': a})
    assert put('o39', {'series': []}, 'series_merge', {'series': a}) and put('o40', {'series': []}, 'series_merge', {'series': a}) is False
    assert put('o39', {'series': [{'name': 'One', 'sequence': '1'}]}, 'series_merge', {'series': [{'name': 'x', 'sequence': None}]})
    assert all(put(f'o{i}', {'series': [{'name': 'B', 'sequence': '1'}]}, 'series_spelling788', {'series': a}) for i in range(100))  # never half-renamed


def test_restoring_is_free_but_not_over_the_tools_own_value(run):
    run('r1', on=False); [put(f'n{i}', {'publishedYear': '1990'}, 'rule') for i in range(60)]
    run('r2'); assert all(put(f'o{i}', {'publishedYear': '1980'}, 'ebook_moved803') for i in range(150))  # what stands there came from the file
    got = [put(f'n{i}', {'publishedYear': '1980'}, 'ebook_moved803', {'publishedYear': '1990'}) for i in range(60)]
    assert got.count(False) == 20 and B.held('lib_n59', 'ebook_moved803')


def test_covers_and_author_order(run, monkeypatch):
    monkeypatch.setattr(A, 'COVERS_SET', set()); s = run('r1')
    got = [A.abs_set_cover(f'o{i}', f'lib_o{i}', 'T', 'http://x', 'audible_cover_verified', replace=True) for i in range(110)]
    assert got.count(True) == 100 and A.abs_set_cover('o95', 'lib_o95', 'T', 'http://x', 'audible_cover_verified')  # a missing cover
    monkeypatch.setattr(E, 'A', A); s.writes = []
    got = [E.set_cover_bytes750(f'o{i}', f'lib_o{i}', 'T', b'x', 'ebook_cover742', True) for i in range(110)]
    assert got.count(True) == 100 and len(s.writes) == 100


def test_undone_writes_leave_the_count(run, monkeypatch):
    run('r1'); [put(f'o{i}', {'title': 'Junk'}) for i in range(30)]
    e = [json.loads(l) for l in open(run.dir / 'changes.jsonl')]; assert all(x['counted'] for x in e)
    monkeypatch.setattr(A, '_undone_ids', lambda: {f"{x['run']}|{x['item']}|{x['field']}|{x['ts']}" for x in e[:20]})
    run('r2'); put('o200', {'title': 'Z'}); assert len(B.RUN.seen['rule|title']) == 11


def test_a_damaged_state_file_never_stops_a_run(run):
    for bad in ('[1]', '{"rules": [1], "reopen": 3}', '{broken', '{"rules": 5, "reopen": null}'):
        open(run.dir / 'brake.json', 'w').write(bad); run('r1')
        assert put('o1', {'title': 'Junk'})
        [put(f'o{i}', {'genres': ['Junk']}) for i in range(110)]; B.finish(A); assert load(run, 'brake.json')['rules']['rule|genres']['wave'] == 'r1'; os.remove(run.dir / 'changes.jsonl')


def test_web_entry_and_buttons(run):
    from webui import app as W, core
    wave(run); q = load(run, 'review_queue.json'); json.dump(q, open(os.path.join(cfg, 'review_queue.json'), 'w'))
    c = W.app.test_client()
    with c.session_transaction() as s: s['auth'] = True
    h = c.get('/review').get_data(as_text=True); assert 'Mass-change brake' in h and 'rule / title' in h and '5 more books' in h
    x = core.open_queue()[0]; c.post('/queue-decide', data={'accept': json.dumps([x['id']]), 'reject': '[]'})
    d = core.queue_decisions(); assert d[x['id']]['action'] == 'accept' and not core.open_queue()
    json.dump(d, open(run.dir / 'review_decisions.json', 'w')); run('r2'); assert 'until' in B.RUN.held['rule|title']
    os.remove(os.path.join(cfg, 'review_decisions.json')); r = c.post(f"/queue/{x['id']}/reject"); assert r.status_code in (302, 303) and core.queue_decisions()[x['id']]['action'] == 'reject'


def test_one_message_per_wave_whoever_ran_it(monkeypatch, tmp_path):
    from webui import core
    q = [{'kind': 'brake', 'key': 'brake_a / title', 'candidate': 'goodreads-1', 'status': 'open', 'ctx': {'source': 'a', 'field': 'title', 'n': 312, 'limit': 48}}]; sent = []; up = [False]
    monkeypatch.setattr(core, 'BRAKE_SENT', str(tmp_path / 'sent.json')); monkeypatch.setattr(core, 'queue_decisions', lambda: dec); dec = {}
    monkeypatch.setattr(core, 'review_queue', lambda: q); monkeypatch.setattr(core, 'notify', lambda s, t, b, **k: up[0] and not sent.append(b))
    go = lambda ev='errors': core.brake_notify({'notify_events': [ev]})
    go('scan_done'); go(); assert not sent  # not asked for / the service did not answer
    up[0] = True; go('scan_done'); assert not sent
    go(); go(); go('review_new'); assert len(sent) == 1 and '312 more books' in sent[0]
    q.append(dict(q[0], candidate='r9')); dec['brake|brake_a / title|r9'] = {'action': 'accept'}; go(); assert len(sent) == 1  # decided already
    dec.clear(); go(); assert len(sent) == 2 and sent[1].count('\n') == 0
    q.append(dict(q[0], candidate='r10', ctx={'source': 'ebook_text_check', 'field': 'file', 'n': 9, 'limit': 8})); go(); assert len(sent) == 2  # F1290: held download orders are no message


def test_released_ebooks_are_due_again(run, monkeypatch):
    json.dump({'rules': {}, 'reopen': ['eb_1', 'lib_2']}, open(run.dir / 'brake.json', 'w')); json.dump({'1': {'t': 9e15, 'iv': 5, 'sv': 3}}, open(run.dir / 'state.json', 'w')); run('r1')
    class Stop(Exception): pass
    def stop(*a): raise Stop
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(A, 'LIBRARY_IDS', []); monkeypatch.setattr(E, 'items', lambda l: [])
    monkeypatch.setattr(E, 'snapshot803', lambda *a, **k: None); monkeypatch.setattr(E, 'index_hc833', stop); monkeypatch.setattr(E, 'repair837', lambda *a: None)
    with pytest.raises(Stop): E.run_task(A, ['eb'], str(run.dir / 'state.json'))
    assert load(run, 'state.json') == {'1': {'t': 1}} and load(run, 'brake.json')['reopen'] == ['lib_2']


def test_the_twins_year_waits_instead_of_taking_another(run, monkeypatch):
    run('r1'); monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(E, 'twin_year766', lambda *a: ('1990', 'year_hc767', 'x')); monkeypatch.setattr(A, 'origin_year851', lambda *a: None)
    monkeypatch.setattr(A, 'user_year666', lambda *a: False); monkeypatch.setattr(E, 'year_writes847', lambda k: [])
    got = [E.year_step766(f'o{i}', f'lib_o{i}', dict(META), set(), None) for i in range(110)]
    assert all(got) and len(B.RUN.held['year_hc767|publishedYear']['keys']) == 10


def test_the_brake_is_on_unless_one_run_leaves_it_off(monkeypatch):
    from webui import core
    env = lambda rs=None: core.script_env({**core.load_settings(), **(rs or {})})['BRAKE']
    assert core.DEFAULTS['BRAKE'] is True and env() == 'true' and env({'BRAKE': False}) == 'false' and 'BRAKE' in core.RUN_OVERRIDABLE
    got = {}  # the queue entry of CLAUDE.md: only its run_settings switch the brake off
    monkeypatch.setattr(core, 'PENDING_FILE', os.path.join(cfg, 'pending_items.json')); monkeypatch.setattr(core.RUNNER, 'running', lambda: False); monkeypatch.setattr(core.RUNNER, 'start', lambda kind, **k: (got.update(k, kind=kind) or 'id', None))
    json.dump([{'kind': 'full', 'kw': {'label': 'x', 'trigger': 'manual', 'run_settings': {'BRAKE': False}}}], open(core.PENDING_FILE, 'w'))
    core.start_pending(); assert got['run_settings'] == {'BRAKE': False} and got['kind'] == 'full'
    os.remove(core.PENDING_FILE)


def test_an_error_inside_the_brake_lets_the_write_pass(run, monkeypatch, caplog):
    s = run('r1'); monkeypatch.setattr(B, 'loses', lambda *a: 1 / 0)
    assert all(put(f'o{i}', {'title': 'Junk'}) for i in range(60)) and len(s.writes) == 60
    assert sum('Brake' in r.message for r in caplog.records) == 1  # said once
    B.RUN.reset(); json.dump({'rules': {'rule|title': {'wave': 'x', 'keys': 7}}, 'reopen': []}, open(run.dir / 'brake.json', 'w')); json.dump([3], open(run.dir / 'review_decisions.json', 'w'))
    B.begin(A); B.past({'ts': None}); B.note('l', [None, {'id': 1, 'addedAt': 'x'}]); B.finish(A); assert B.reopen(A, lambda k: True) == []


def test_a_state_file_that_cannot_be_written(run, monkeypatch):
    real = A.rw_json; monkeypatch.setattr(A, 'rw_json', lambda p, d=None, **k: None if d is not None and p.endswith('brake.json') else real(p, d, **k))
    run('r1'); assert [put(f'o{i}', {'title': 'Junk'}) for i in range(60)].count(False) == 20; B.finish(A)
    run('r2'); assert put('o200', {'title': 'Junk'}) is False  # the journal alone holds the rest


def test_a_run_longer_than_a_day_counts_24_hours(run):
    run('r1'); [put(f'o{i}', {'title': 'Junk'}) for i in range(40)]
    for k in list(B.RUN.seen['rule|title'])[:30]: B.RUN.seen['rule|title'][k] -= 25 * 3600
    assert put('o100', {'title': 'Junk'}) and len(B.RUN.seen['rule|title']) == 11


def test_a_held_field_does_not_count_the_others(run):
    run('r1'); [put(f'o{i}', {'title': 'Junk', 'subtitle': 'x'}, old={'subtitle': 'y'}) for i in range(240)]
    assert len(B.RUN.seen['rule|subtitle']) == 40 and list(B.RUN.held) == ['rule|title']  # nothing of the 200 was written


def test_a_discarded_hold_ends_after_30_days(run):
    wave(run); decide(run, 'reject', datetime.now() - timedelta(days=29)); run('r2'); assert put('o100', {'title': 'Junk'}) is False
    decide(run, 'reject', datetime.now() - timedelta(days=31)); os.remove(run.dir / 'changes.jsonl'); run('r3')
    assert B.reopen(A, lambda k: True) == [] and [put(f'o{i}', {'title': 'Junk'}) for i in range(60)].count(False) == 20
    B.finish(A); assert load(run, 'review_queue.json')[-1]['candidate'] == 'r3' and len([x for x in load(run, 'review_queue.json')]) == 2


def test_a_release_during_a_run_counts_from_the_next_run(run):
    run('r1'); [put(f'o{i}', {'title': 'Junk'}) for i in range(45)]; decide(run, 'accept')
    assert put('o50', {'title': 'Junk'}) is False; B.finish(A)
    run('r2'); assert put('o50', {'title': 'Junk'}) and 'lib_o50' in B.reopen(A, lambda k: True)


def test_a_released_pass_over_the_library_costs_no_second_look(run):
    run('r1'); [put(f'o{i}', {'publisher': 'X'}, 'spelling790', {'publisher': 'Y'}) for i in range(120)]; B.finish(A)
    assert len(load(run, 'brake.json')['rules']['spelling790|publisher']['keys']) == 20
    decide(run, 'accept'); run('r2'); assert B.reopen(A, lambda k: True) == [] and put('o119', {'publisher': 'X'}, 'spelling790', {'publisher': 'Y'})


def test_every_library_pass_is_known():
    """The sources of abs_series.py (and of the passes at the end of the e-book task) are in EVERY_RUN - a new one belongs there too."""
    import re
    src = open(os.path.join(os.path.dirname(B.__file__), 'abs_series.py'), encoding='utf-8').read()
    used = {m for m in re.findall(r"\}, '([a-z_]+\d*)'(?:\)|,)", src)} | set(re.findall(r"'([a-z_]+\d*)', (?:tags|extra)=", src)) | set(put_ := re.findall(r"put_series1900\(ctx, r, .*, '([a-z_]+\d*)'\)", src))  # F1900
    assert len(put_) == len(re.findall(r"put_series1900\(", src)) - 1  # each call names its source in this form (one is the function itself)
    assert {'tag_cleanup', 'genre_series', 'folder_number'} <= used and not used - B.EVERY_RUN


def test_released_audiobooks_are_due_again(run, monkeypatch):
    old = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(timespec='seconds'); its = [{'id': f'o{i}', 'addedAt': OLD, 'updatedAt': 1, 'media': {'metadata': {'title': f'Book {i}', 'authorName': 'A B'}}} for i in range(50)]
    wave(run); decide(run, 'accept'); s = run('r2')
    class R(Resp):
        def json(self): return {'results': its, 'total': len(its)}
    monkeypatch.setattr(s, 'get', lambda *a, **k: R()); monkeypatch.setattr(A, 'enabled_sources', lambda: [])
    recheck = {}; hist = {f'lib_{i["id"]}': old for i in its}
    due = lambda: {x['id'] for x in A.build_queue(LIB, dict(hist), recheck)}
    before = due(); recheck.update({k: datetime.now(timezone.utc).isoformat(timespec='seconds') for k in B.reopen(A, lambda k: k.split('_', 1)[0] in A.LIBRARY_IDS)})
    assert due() - before == {f'o{i}' for i in range(40, 45)}


def test_no_search_for_a_cover_that_waits(run, monkeypatch):
    s = run('r1'); monkeypatch.setattr(E, 'A', A); [E.set_cover_bytes750(f'o{i}', f'lib_o{i}', 'T', b'x', E.COVER_SOURCE742, True) for i in range(101)]
    asked = []; monkeypatch.setattr(E, 'best_cover765', lambda *a, **k: asked.append(1) or (None, '')); monkeypatch.setattr(E, 'full', lambda i: {'media': {'metadata': dict(META), 'tags': []}})
    monkeypatch.setattr(E, 'shown_cover857', lambda m: bool(m)); monkeypatch.setattr(E, 'cover_bad750', lambda d: 'tiny'); monkeypatch.setattr(E, 'image_size742', lambda d: (10, 10)); monkeypatch.setattr(E, '_HCF760', {'failed': False}); monkeypatch.setattr(E, '_CVSTATE765', {})
    go = lambda i, media: E.cover_step742(LIB, {'id': i, 'media': media, 'path': '/x/' + i}, False, {})
    go('o200', {'c': 1}); assert not asked and 'lib_o200' in B.RUN.held['ebook_cover742|cover']['keys']  # noted for the release
    go('n5', {'c': 1}); assert len(asked) == 1  # a new book is searched as always
    go('o201', {}); assert len(asked) == 2  # no cover at all: a gap, never held


def test_a_single_click_releases_or_discards(run):
    from webui import app as W, core
    wave(run); json.dump(load(run, 'review_queue.json'), open(os.path.join(cfg, 'review_queue.json'), 'w'))
    if os.path.exists(p := os.path.join(cfg, 'review_decisions.json')): os.remove(p)
    c = W.app.test_client()
    with c.session_transaction() as s: s['auth'] = True
    x = core.open_queue()[0]; assert c.post(f"/queue/{x['id']}/accept").status_code in (302, 303) and core.queue_decisions()[x['id']]['action'] == 'accept' and not core.open_queue()
    h = c.get('/runs').get_data(as_text=True); assert 'name="brake" checked' in h


def test_the_image_holds_every_module():
    root = os.path.dirname(B.__file__); d = open(os.path.join(root, 'Dockerfile')).read(); y = open(os.path.join(root, '.github/workflows/docker.yml')).read()
    assert ' brake.py ' in d and ' brake.py ' in y


@pytest.mark.parametrize('field, bad', [('title', 'Junk'), ('series', [{'name': 'Junk', 'sequence': '1'}]), ('authors', [{'name': 'Junk'}]), ('narrators', ['Junk']), ('asin', 'B000000001')])
def test_a_wave_on_purpose_has_a_ceiling(run, field, bad):
    """F2585: BRAKE=false (every first run after a release) wrote whatever a rule wanted; the fields a book is known by stop at 100 books or 1 % of the library."""
    old = {'series': [{'name': 'S', 'sequence': '1'}], 'asin': 'B0TESTTEST'}; go = lambda a, b, src='rule': [put(f'o{i}', {field: bad}, src, old) for i in range(a, b)]
    run('r1', on=False); assert go(0, 130) == [True] * 100 + [False] * 30 and all(go(0, 100)) and all(go(0, 100, 'other')) and B.held('lib_o120', 'rule')
    assert all(put(f'n{i}', {field: bad}, 'rule', old) for i in range(150))                                       # new books
    B.finish(A); q = load(run, 'review_queue.json'); assert len(q) == 1 and q[0]['ctx']['n'] == 30
    run('r2', on=False); assert not any(go(130, 140)) and not put('o141', {field: bad, 'subtitle': 'x'}, 'rule', old)  # the next release does not free it, and never half
    run('r3'); assert not any(go(130, 140))                                                                        # nor does an ordinary run
    decide(run, 'accept'); run('r4', on=False); assert all(go(100, 290))                                           # you said so: no ceiling


def test_a_wave_leaves_the_other_fields_free(run):
    run('r1', on=False); assert all(put(f'o{i}', {'description': 'Another text', 'genres': ['Horror']}) for i in range(290)) and all(put(f'o{i}', {'title': 'Yours'}, 'review_list') for i in range(290)) and not B.RUN.held
    run('r2'); assert put('o1', {'title': 'x'})  # what a wave wrote does not count for the next day


def test_a_hold_of_an_ordinary_run_released_by_a_wave_keeps_the_ceiling(run):
    run('r1'); [put(f'o{i}', {'title': 'Junk'}) for i in range(60)]; B.finish(A); run('r2', on=False); assert [put(f'o{i}', {'title': 'Junk'}) for i in range(100, 250)] == [True] * 100 + [False] * 50


def test_a_dropped_hold_of_a_wave_leaves_its_books(run):
    run('r1', on=False); [put(f'o{i}', {'title': 'Junk'}) for i in range(110)]; B.finish(A); d = load(run, 'brake.json'); d['rules']['rule|title']['since'] = '2020-01-01 10:00'; json.dump(d, open(run.dir / 'brake.json', 'w'))
    run('r2', on=False); assert not put('o105', {'title': 'Junk'}) and put('o200', {'title': 'Junk'})


def test_a_held_wave_says_it_once_and_new_books_go_on(run, caplog):
    """Second review of F2585: the same rule in every later release run - no second alarm, one entry on the review list; hundreds of new books are never counted."""
    says = lambda: [r for r in caplog.records if r.levelname == 'WARNING' and 'without the brake' in r.getMessage()]
    for r in range(4):
        run(f'w{r}', on=False); [put(f'o{i}', {'title': 'Junk'}) for i in range(150)]; assert all(put(f'n{i}', {'title': 'Junk'}) for i in range(300)); B.finish(A)
        assert len(says()) == 1 and len(load(run, 'review_queue.json')) == 1
