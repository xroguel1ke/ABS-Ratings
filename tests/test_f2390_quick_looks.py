"""F2390 - F2396 (audit R20 of 2026-12-26): a new proof from the recording and a nightly move of the e-books get a quick run of their own; the settled title comes back after a move; a folder number far above the known volumes;
the backup is tried again; the days of the next look are spread; the weekly check names what two rules stopped."""
import json, os, sys, tempfile, time
os.environ.setdefault('CONFIG_DIR', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import pytest, requests
import abs_ratings as A, abs_series as S, source_state as SST, weekly_check as W
from webui import core as C


class R:
    def __init__(s, j=None, code=200): s.j, s.status_code, s.text = j, code, 'x'
    def json(s): return s.j


def book(i, narr='', asin=None, path=None, tags=()): return {'id': i, 'path': path or f'/b/{i}', 'media': {'tags': list(tags), 'coverPath': '/c', 'metadata': {'title': i, 'narratorName': narr, 'asin': asin}}}


@pytest.fixture
def web(monkeypatch, tmp_path):
    class X: books, ebooks, started, answer = [], [], [], ('run', None)
    monkeypatch.setattr(C, 'CONFIG_DIR', str(tmp_path)); monkeypatch.setattr(C, '_quick', {'t': 0, 'tried': {}, 'cover': {}, 'dry_new': set(), 'embed': {}, 'embed_wait': set(), 'again_seen': {}})
    monkeypatch.setattr(C, 'abs_get', lambda s, p, timeout=30: R({'results': X.ebooks if '/E/' in p else X.books})); monkeypatch.setattr(C.RUNNER, 'running', lambda: False)
    monkeypatch.setattr(C, 'file_print', lambda it: {'n': it['id']}); monkeypatch.setattr(C.EN, 'same_print', lambda a, b: True)
    monkeypatch.setattr(C.RUNNER, 'start', lambda kind, **k: X.started.append((kind, k.get('only_items'))) or X.answer)
    X.put = lambda f, d: (tmp_path / f).write_text(json.dumps(d)); X.get = lambda f: json.loads((tmp_path / f).read_text())
    def poll(hours=0, **s):
        C._quick['t'] = 0
        if hours: C._quick['proof_t'] = C._quick.get('proof_t', 0) - hours * 3600
        del X.started[:]; C.quick_poll({'QUICK_MODE_MINUTES': 5, 'LIBRARY_IDS': 'L', **s}); return X.started[:]
    X.poll = poll; return X


def heard(i, names, **k): return {'abs_id': i, 'path': f'/b/{i}', 'duration': 100.0, 'heard': names, **k}


def test_f2390_each_new_transcript_once(web):
    web.books = [book('a'), book('b', 'Kate Reading'), book('c', 'Tatiana Maslany'), book('d', tags=['lock_all']), book('e', path='/b/other'), book('n')]
    web.put('rating_history.json', {f'L_{i}': '2026-01-01T00:00:00+00:00' for i in 'abcdef'} | {'L_n': '2026-01-01T00:00:00+00:00'}); web.put('spoken_narrators.json', {'a': heard('a', ['Old Voice'])})
    assert web.poll() == [] and list(web.get('proof_looks2390.json')) == ['s:a']  # what is there on the first day is only taken down
    web.put('spoken_narrators.json', {'a': heard('a', ['Old Voice']), 'b': heard('b', ['Kate Redding']), 'c': heard('c', ['Carolyn McCormick']), 'd': heard('d', ['X Y']), 'e': heard('e', ['X Y']), 'n': heard('n', ['New Voice']), 'z': heard('z', ['Not Here'])})
    assert web.poll() == []  # hourly
    web.answer = (None, 'a run is on'); assert web.poll(1) == [('full', ['L_c', 'L_n'])]  # misheard, locked, another folder, unknown: none of them
    web.answer = ('run', None); assert web.poll() == [('full', ['L_c', 'L_n'])] and web.poll(1) == [] and not {'s:e', 's:z'} & set(web.get('proof_looks2390.json'))
    web.books[4]['path'] = '/b/e'; assert web.poll(1) == [('full', ['L_e'])] and web.poll(1) == []
    web.put('spoken_narrators.json', {'c': heard('c', ['Somebody Else'])}); assert web.poll(1, DRY_RUN=True) == [] and web.poll(1) == [('full', ['L_c'])]  # heard anew


def test_f2390_proven_edition(web):
    e = lambda i, a: {'abs_id': i, 'path': f'/b/{i}', 'asin': a, 'date': '2026-12-24', 'audio_bytes': 5}
    web.books = [book('a'), book('b', asin='B000000001')]; web.put('rating_history.json', {'L_a': '2026-01-01T00:00:00+00:00', 'L_b': '2026-01-01T00:00:00+00:00'}); assert web.poll() == []
    web.put('proven_editions.json', {'a': e('a', 'B000000002'), 'b': e('b', 'B000000001')}); assert web.poll(1) == [('full', ['L_a'])] and web.poll(1) == []
    web.put('proven_editions.json', '{broken'); assert web.poll(1) == []


def test_f2391_moved_ebooks(web):
    eb = lambda i, c, s=5: {'id': i, 'path': f'/e/{i}', 'size': s, 'ctimeMs': c, 'media': {'metadata': {}}}
    web.put('ebook_state.json', {'1': {}, '2': {}, '3': {}}); web.put('ebook_snapshot.json', {f'E_{i}': {'p': f'/e/{i}', 's': 5, 'c': 1} for i in '123'}); go = lambda: web.poll(EBOOK_LIBRARY_IDS='E')
    web.ebooks = [eb('1', 1), eb('2', 1), eb('3', 1, 6)]; assert go() == [] and go() == []
    web.ebooks = [eb('1', 2), eb('2', 1), eb('3', 2, 6)]; assert go() == []                       # Audiobookshelf may still be at it; '3' is a new file
    web.ebooks[1] = eb('2', 2); assert go() == [] and go() == [('ebook', None)] and go() == []      # at most every ten minutes
    C._quick['eb_t'] = 0; assert go() == [('ebook', None)]; C._quick['eb_t'] = 0; assert go() == []  # twice for nothing: the run over the library
    web.put('ebook_snapshot.json', {f'E_{i}': {'p': f'/e/{i}', 's': 5, 'c': 2} for i in '123'}); assert go() == []


def test_f2391_one_stubborn_book_starts_nothing_for_ever(web):
    eb = lambda i, c: {'id': i, 'path': f'/e/{i}', 'size': 5, 'ctimeMs': c, 'media': {'metadata': {}}}; web.put('ebook_state.json', {str(i): {} for i in range(9)}); snap = {f'E_{i}': {'p': f'/e/{i}', 's': 5, 'c': 1} for i in range(9)}; n = 0
    for i in range(1, 9):  # '0' never comes right; every night another one is moved beside it, and that one does
        web.put('ebook_snapshot.json', snap); web.ebooks = [eb('0', 2), eb(str(i), 2)]
        for _ in range(4): C._quick['eb_t'] = 0; n += len(web.poll(EBOOK_LIBRARY_IDS='E'))
        web.ebooks = [eb('0', 2)]
        for _ in range(4): C._quick['eb_t'] = 0; n += len(web.poll(EBOOK_LIBRARY_IDS='E'))
    assert n <= 2 * 8  # at most two for each night's own book, none for the stubborn one alone


def test_f2390_the_chain_is_writing_at_the_first_look(web):
    web.books = [book('a')]; web.put('rating_history.json', {'L_a': '2026-01-01T00:00:00+00:00'}); p = os.path.join(C.CONFIG_DIR, 'spoken_narrators.json')
    with open(p, 'w') as f: f.write('{"a": {"abs')
    assert web.poll() == [] and not os.path.exists(os.path.join(C.CONFIG_DIR, 'proof_looks2390.json'))
    web.put('spoken_narrators.json', {'a': heard('a', ['Old Voice'])}); assert web.poll() == [] and web.poll(1) == []  # an old entry, no new proof


def test_f2391_the_settled_title_comes_back(monkeypatch):
    k = 'E_1'; monkeypatch.setitem(A.SAME_TITLE867, k, {'t': 'The Time of the Transference', 'b': 'The Time of Transference', 's': ''}); g = lambda new, old: A.guard867(k, {'title': new}, {'title': old}, None, 'ebook_moved803')
    assert g('The Time of the Transference', 'The Time of Transference') == {'title': 'The Time of the Transference'} and g('The Time of Transference', 'The Time of the Transference') == {}


def test_f2392_number_far_above_the_volumes():
    def go(num, title='Butter Cookies and Demon Claws', known=('1', '2', '3', '4', '5', '5.5')):
        rec = [{'id': str(i), 'lib': 'L', 'title': f'V{i}', 'path': f'P/The Demon Cycle/{q} - V{i}', 'tags': set(), 'series': [{'name': 'The Demon Cycle', 'sequence': q}]} for i, q in enumerate(known)]
        rec.append({'id': 'x', 'lib': 'L', 'title': title, 'path': f'P/The Demon Cycle/{num} - {title}', 'tags': set(), 'series': [{'name': 'The Demon Cycle', 'sequence': None}]}); w = []
        S.fill_folder_numbers({'abs_update': lambda i, k, t, up, *a, **q: w.append(up['series'][0]['sequence']) or True, 'dry_run': False}, rec); return w
    assert go('33') == [] and go('33', 'Demon Cycle 33') == ['33'] and go('6') == ['6'] and go('12') == ['12'] and go('16', known=('1', '2')) == []


def test_f2393_backup_is_tried_again(monkeypatch, tmp_path):
    waits, posts = [], []; monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'backup_progress804', lambda *a: None); monkeypatch.setattr(A.time, 'sleep', waits.append)
    def go(*answers):
        waits.clear(); posts.clear(); it = iter(answers)
        class Ses:
            def get(s, *a, **k): return R({'backups': []})
            def post(s, *a, **k):
                posts.append(1); a_ = next(it)
                if isinstance(a_, Exception): raise a_
                return R(code=a_)
        monkeypatch.setattr(A, 'abs_session', Ses()); return A.create_abs_backup(), len(posts), waits[:]
    assert go(500, 200) == (True, 2, [60]) and go(requests.ConnectionError(), 502, 200) == (True, 3, [60, 240]) and go(500, 500, 500) == (False, 3, [60, 240])
    assert go(403) == (False, 1, []) and go(requests.exceptions.ReadTimeout()) == (False, 1, []) and go(requests.exceptions.ConnectTimeout()) == (False, 1, [])


def test_f2393_never_a_second_one_beside_a_running_backup(monkeypatch, tmp_path):
    posts, now = [], [1e9]; monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'backup_progress804', lambda *a: None); monkeypatch.setattr(A.time, 'sleep', lambda s: now.__setitem__(0, now[0] + s)); monkeypatch.setattr(A.time, 'time', lambda: now[0])
    def go(answer, took=0, there=None):
        posts.clear(); now[0] = 1e9
        class Ses:
            def get(s, *a, **k): return R({'backups': [{'createdAt': there * 1000, 'fileSize': 1}] if there and posts else []})
            def post(s, *a, **k):
                posts.append(1); now[0] += took
                if len(posts) > 1: return R(code=200)
                if isinstance(answer, Exception): raise answer
                return R(code=answer)
        monkeypatch.setattr(A, 'abs_session', Ses()); return A.create_abs_backup(), len(posts)
    assert go(504) == (False, 1) and go(requests.ConnectionError('Remote end closed connection'), took=200) == (False, 1) and go(requests.ConnectionError(), took=1) == (True, 2)
    assert go(502, there=1e9 + 40) == (True, 1) and go(502, there=1e9 - 9e5) == (True, 2)  # it is there after all; an old one is no answer


def test_f2394_spread():
    from datetime import datetime, timedelta, timezone
    d = [SST.spread2394(f'L_{i}', 100) for i in range(2000)]; assert min(d) == 80 and max(d) == 100 and max(d.count(x) for x in set(d)) < 140 and SST.spread2394('L_1', 100) == d[1] and SST.spread2394('L_1', 14) == 14
    now = datetime.now(timezone.utc); st = {k: {'audible': {'st': 'found', 'ts': (now - timedelta(days=SST.spread2394(k, 100), minutes=1)).isoformat()}} for k in ('L_1', 'L_2', 'L_7')}
    assert all(SST.due_sources(st, k, ['audible'], 100) == ['audible'] for k in st) and SST.due_sources({'L_1': {'audible': {'st': 'found', 'ts': (now - timedelta(days=79)).isoformat()}}}, 'L_1', ['audible'], 100) == []  # the book and its sources on the same day


def test_f2395_weekly_check_names_the_stopped(monkeypatch, tmp_path):
    t = time.time(); e = lambda **k: {'title': 'T', 'field': 'publisher', 'a': 'Tor', 'by': 'r1', 'b': 'Orbit', 'wants': 'r2', 'since': t, 't': t, 'n': 3, **k}
    (tmp_path / 'swings.json').write_text(json.dumps({'_version': {'fp': 'x', 't': 1}, 'L_1|publisher': e(), 'L_2|title': e(**{'only noted': True}), 'L_3|genres': e(t=t - 9 * 86400)})); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path))
    assert W.stopped2395(A, t - 7 * 86400) == [['L_1', 'T', 'publisher', 'Tor', 'r1', 'Orbit', 'r2', 3]]; (tmp_path / 'swings.json').unlink(); assert W.stopped2395(A, 0) == []
