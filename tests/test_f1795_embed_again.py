"""F1795 ('The Dragon's Blade' 1 - 3, 2026-12-25: embedded at 16:30 / 16:36 with wrong titles, corrected in ABS in the evening - the files would have kept them for ever): a recently imported book is
embedded again when title, subtitle, authors, narrators, series, genres or chapters are other ones than its file has, the files are proven to lie on the cache pool and the value has settled."""
import copy, json, os, time
from datetime import datetime, timezone
import pytest
import test_embed_new as T
import abs_ratings as A, chapter_audio as CA, embed_new as EN
from webui import core

cfg, KEY, IID = T.cfg, T.KEY, T.IID
AT = datetime.now(timezone.utc).isoformat(timespec='seconds')  # an embed just now: the time of the fixture's file
NEW = ('embedded_values.json', 'changes.jsonl', 'undone.jsonl', 'pending_items.json', 'merge_review.json', 'redownload.json', 'cache/pool_full1795')
CH = [{'start': 0, 'end': 645.329, 'title': 'Chapter 39'}, {'start': 645.329, 'end': 3600, 'title': 'Chapter 40'}]


def book(hours=5, title="The Dragon's Blade, Vol. 1", **md):
    it = T.item(hours=hours); it['updatedAt'] = 1; it['path'] = '/data/media/books/audiobooks/M/01'
    it['media']['audioFiles'] = [{'ino': '1', 'metadata': {'path': it['path'] + '/a.m4b', 'size': 7, 'mtimeMs': 1}}]
    it['media']['chapters'] = copy.deepcopy(CH)
    it['media']['metadata'].update({'title': title, 'subtitle': 'The Reborn King', 'authors': [{'id': 'x', 'name': 'Michael R. Miller'}], 'narrators': ['Dave Cruse'],
                                    'series': [{'id': 's', 'name': "Dragon's Blade", 'sequence': '1'}], 'genres': ['Fantasy', 'Epic Fantasy'], 'description': 'old', 'publisher': 'P', 'publishedYear': '2015', **md})
    return it


def clean():
    for f in NEW:
        if os.path.exists(os.path.join(cfg, f)): os.remove(os.path.join(cfg, f))
    A._JOURNAL_LAST.clear(); A._UNDONE_VAL.clear(); A.EMBED_MOVED1795.clear()


@pytest.fixture
def env(monkeypatch, tmp_path):
    """env(item) = ABS with this book, embedded by the first run, its file on the cache pool; then env.run() = another quick run."""
    clean(); pool = tmp_path / 'pool'; (pool / 'audiobooks/M/01').mkdir(parents=True); (pool / 'audiobooks/M/01/a.m4b').write_bytes(b'1234567')
    monkeypatch.setattr(CA, 'CACHE_BOOKS_ROOT', str(pool)); monkeypatch.setattr(CA, 'DATA_BOOKS_ROOT', '/data/media/books')
    monkeypatch.setattr(EN, 'mover_time1795', lambda now=None: False); monkeypatch.setattr(A, 'CHANGES_FILE', os.path.join(cfg, 'changes.jsonl'))
    monkeypatch.setattr(EN, 'pool_share1795', lambda: (50, 10 ** 12))
    class Env: pass
    e = Env(); e.sessions, e.progress = [], []; e.pool, e.file = pool, pool / 'audiobooks/M/01/a.m4b'
    def who(url):
        if url.endswith('/api/sessions/open'): return {'sessions': e.sessions, 'shareSessions': []}
        if url.endswith('/api/users'): return {'users': [{'id': 'u1'}, {'id': 'u2'}]}
        if '/api/users/' in url: return {'mediaProgress': e.progress if url.endswith('u2') else []}
    e.who = who
    def start(it=None, first=True, **k):
        e.abs, e.journal, _ = T.setup(monkeypatch, it=it or book(), **k); e.md = e.abs.it['media']['metadata']
        monkeypatch.setattr(A.abs_session, 'get', lambda url, *x, **y: T.R(js=copy.deepcopy(e.who(url) or e.abs.get(url, *x, **y).json())))
        if first: e.run(); assert e.n() == 1
        return e
    def run(): A.EMBED_MOVED1795.clear(); again()
    def again():
        e.abs.embedded = False
        for f in e.abs.it['media']['audioFiles']: f['metadata']['mtimeMs'] = 1  # the fake sets 2 at an embed
        A.embed_new_books()
    e.start, e.run, e.same_run, e.n = start, run, again, lambda: len(T.embeds(e.abs))
    yield e
    clean()


def write(name, x):
    with open(os.path.join(cfg, name), 'w', encoding='utf-8') as f: f.write(x if isinstance(x, str) else json.dumps(x))


def values(): return json.load(open(os.path.join(cfg, 'embedded_values.json')))[KEY]


def test_corrected_title_is_embedded_once_more(env, caplog):
    caplog.set_level('INFO'); env.start(); assert values()['n'] == 0 and values()['values']['title'] == "The Dragon's Blade, Vol. 1"
    env.run(); assert env.n() == 1  # nothing changed
    env.md['title'] = 'The Reborn King'; env.run(); assert env.n() == 2 and env.abs.posts[-2][1] == {'forceEmbedChapters': '1', 'backup': '0'}
    new = env.journal[-1][5]; assert env.journal[-1][3] == 'file_tags' and new['again'] == 1 and new['changed'] == {'title': ["The Dragon's Blade, Vol. 1", 'The Reborn King']}
    assert 'title changed after embedding' in caplog.text and values()['n'] == 1 and values()['at'] == json.load(open(os.path.join(cfg, 'embedded.json')))[KEY]
    env.run(); assert env.n() == 2


@pytest.mark.parametrize('field,value', [('title', 'X'), ('subtitle', None), ('authors', [{'name': 'Other'}]), ('narrators', ['Dave Cruse', 'B']), ('genres', ['Fantasy']),
                                         ('series', [{'name': "Dragon's Blade", 'sequence': '2'}])])
def test_every_field_the_file_gives_back(env, field, value):
    env.start(); env.md[field] = value; env.run(); assert env.n() == 2 and list(env.journal[-1][5]['changed']) == [field]


def test_chapters(env):
    env.start(); env.abs.it['media']['chapters'][1]['start'] = 645.6; env.run(); assert env.n() == 1  # 0.3 s
    env.abs.it['media']['chapters'][1]['title'] = 'Darnuir'; env.run(); assert env.n() == 2 and env.journal[-1][5]['changed'] == {'chapters': ['2 chapters', '2 chapters']}


@pytest.mark.parametrize('field,value', [('description', 'new, with a rating block'), ('publisher', 'Q'), ('publishedYear', '2017'), ('language', 'German'), ('genres', ['Epic Fantasy', 'Fantasy'])])
def test_other_fields_and_the_order_never(env, field, value):
    env.start(); env.md[field] = value; env.run(); assert env.n() == 1


def test_only_from_the_cache_pool(env, monkeypatch, caplog):
    caplog.set_level('INFO'); env.start(); env.md['title'] = 'X'
    env.file.write_bytes(b'another size'); env.run(); assert env.n() == 1
    env.file.unlink(); env.run(); assert env.n() == 1 and 'not (all) on the cache disk' in caplog.text  # the mover has carried it to the hard disks
    env.file.write_bytes(b'1234567'); root = CA.CACHE_BOOKS_ROOT
    monkeypatch.setattr(CA, 'CACHE_BOOKS_ROOT', '/not/mounted'); env.run(); assert env.n() == 1
    monkeypatch.setattr(CA, 'CACHE_BOOKS_ROOT', root); monkeypatch.setattr(EN, 'mover_time1795', lambda now=None: True); env.run(); assert env.n() == 1
    monkeypatch.setattr(EN, 'mover_time1795', lambda now=None: False)
    env.abs.it['media']['audioFiles'].append({'metadata': {'path': '/data/media/books/audiobooks/M/01/b.m4b', 'size': 7}}); env.run(); assert env.n() == 1  # one of two files
    env.abs.it['media']['audioFiles'].pop(); env.run(); assert env.n() == 2


def test_old_book_of_the_library_never(env):
    env.start(); env.md['title'] = 'X'; env.abs.it['addedAt'] = T.NOW_MS(24 * 7 + 1); env.run(); assert env.n() == 1
    env.abs.it['addedAt'] = T.NOW_MS(24 * 6); env.run(); assert env.n() == 2  # beyond the 24 h of the first embed


def test_settled_only(env, monkeypatch):
    env.start(); env.md['title'] = 'X'
    A.EMBED_MOVED1795.add(KEY); env.same_run(); assert env.n() == 1  # written in this very run
    env.run(); assert env.n() == 2


def test_journal_marks_the_books_of_this_run(tmp_path, monkeypatch):
    clean(); monkeypatch.setattr(A, 'CHANGES_FILE', str(tmp_path / 'c.jsonl')); monkeypatch.setattr(A, 'DRY_RUN', False)
    A.journal_change('i', 'lib_d', 'T', 'description', 'a', 'b', 'x'); assert not A.EMBED_MOVED1795
    A.journal_change('i', 'lib_t', 'T', 'title', 'a', 'b', 'x'); assert A.EMBED_MOVED1795 == {'lib_t'}; clean()


def test_the_conditions_of_the_first_embed(env, monkeypatch):
    env.start(); env.md['title'] = 'X'
    write('review_queue.json', [{'key': KEY, 'kind': 'title', 'status': 'open'}]); env.run(); assert env.n() == 1
    write('review_queue.json', []); write('lock', ''); env.run(); os.remove(os.path.join(cfg, 'lock')); assert env.n() == 1
    env.abs.tasks = {'tasks': [{'action': 'scan', 'isFinished': False}]}; env.run(); assert env.n() == 1; env.abs.tasks = None
    write('pending_items.json', [{'kw': {'only_items': [KEY]}}]); env.run(); assert env.n() == 1; write('pending_items.json', [])
    A.EMBED_JOBS[KEY] = {'kept_subtitle': True}; env.run(); assert env.n() == 1; A.EMBED_JOBS.clear()
    A.embed_step1330(False); assert env.n() == 1  # the series & library task did not finish
    env.md['asin'] = ''; env.run(); assert env.n() == 1; env.md['asin'] = 'B000000001'
    env.run(); assert env.n() == 2


def test_undone_values(env):
    env.start(); env.md['title'] = 'X'; env.md['title'] = "The Dragon's Blade, Vol. 1"; env.run(); assert env.n() == 1  # corrected and undone: the file is right
    e = {'run': 'r', 'ts': '2026-12-25T10:00:00+00:00', 'item': IID, 'key': KEY, 'title': 'T', 'field': 'title', 'old': 'A', 'new': 'Wrong', 'source': 'x', 'dry_run': False}
    write('changes.jsonl', json.dumps(e) + '\n'); write('undone.jsonl', json.dumps({'id': f"r|{IID}|title|{e['ts']}"}) + '\n'); A._JOURNAL_LAST.clear(); A._UNDONE_VAL.clear()
    env.md['title'] = 'Wrong'; env.run(); assert env.n() == 1  # a value the user undid is never written into the file
    env.md['title'] = 'Right'; env.run(); assert env.n() == 2


def test_two_repeats_at_most_and_failures_as_before(env):
    env.start()
    for i in range(4): env.md['title'] = f'T{i}'; env.run()
    assert env.n() == 1 + EN.MAX_AGAIN
    env.start(book()); clean_tries = os.path.join(cfg, 'cache', 'embed_tries.json'); env.md['title'] = 'X'; env.abs.task_failed = True; at = values()
    for _ in range(5): env.run()
    assert env.n() == 1 + EN.MAX_TRIES and values() == at and json.load(open(clean_tries))[KEY]['n'] == EN.MAX_TRIES


def test_a_handful_per_run(env, monkeypatch):
    env.start(); env.md['title'] = 'X'; monkeypatch.setattr(EN, 'AGAIN_RUN', 0); env.run(); assert env.n() == 1


def test_changed_while_waiting(env, monkeypatch):
    env.start(); env.md['title'] = 'X'
    monkeypatch.setattr(A, 'wait_for_abs_scan', lambda w: env.md.update(title='from the file')); env.run(); assert env.n() == 1


# ------------------------------------------------------------------ books embedded before F1795, damaged files: the journal
def line(field, old, new, source='x', **k):
    return json.dumps({'run': 'r', 'ts': '2026-12-25T15:30:35+00:00', 'item': IID, 'key': KEY, 'title': 'T', 'field': field, 'old': old, 'new': new, 'source': source, 'dry_run': False, **k}) + '\n'


# title before the import run, embedded title, subtitle, corrected title (F1790)
REAL = [("The Dragon's Blade: The Reborn King", "The Dragon's Blade, Vol. 1", 'The Reborn King'), ("The Dragon's Blade: Veiled Intentions", "The Dragon's Blade, Vol. 2", 'Veiled Intentions'),
        ("The Dragon's Blade: The Last Guardian", "The Dragon's Blade", 'The Last Guardian')]


REAL_T = datetime.fromisoformat('2026-12-25T15:30:20+00:00').timestamp()


@pytest.mark.parametrize('raw,wrong,right', REAL)
def test_the_three_real_books_from_the_journal(env, raw, wrong, right):
    """Old state: only the time in embedded.json, the values stand in the journal."""
    env.start(book(title=right, subtitle=None), first=False); write('embedded.json', {KEY: '2026-12-25T15:30:35+00:00'}); os.utime(env.file, (REAL_T, REAL_T))
    base = line('title', raw, "The Dragon's Blade", 'audible_meta') + line('title', "The Dragon's Blade", wrong, 'shared_title_number') + line('file_tags', None, {'asin': 'B'}, 'embed')
    write('changes.jsonl', base + line('description', 'a', 'b')); env.run(); assert env.n() == 0  # no write since: nothing known, nothing done
    write('changes.jsonl', base + line('title', 'dry', 'z', dry_run=True) + 'torn{"key": "' + KEY + '"\n' + line('title', wrong, 'between') + line('title', 'between', right)); env.run()
    assert env.n() == 1 and env.journal[-1][5]['changed'] == {'title': [wrong, right]} and values()['n'] == 1 and values()['values']['title'] == right
    env.run(); assert env.n() == 1


def test_journal_forms_and_count(env):
    env.start(book(), first=False); write('embedded.json', {KEY: AT})
    same = line('series', "Dragon's Blade #1", 'x') + line('authors', [{'name': 'Michael R. Miller'}], []) + line('narrators', None, ['x']) + line('chapters', CH, []) + line('subtitle', 'The Reborn King', '')
    write('changes.jsonl', line('file_tags', None, {}, 'embed') + same); env.run(); assert env.n() == 0  # all of them back at the embedded value
    write('changes.jsonl', line('file_tags', None, {}, 'embed') * 3 + line('title', 'W', 'x')); env.run(); assert env.n() == 0  # two repeats already
    write('changes.jsonl', line('file_tags', None, {}, 'embed') * 2 + line('title', 'W', 'x')); env.run(); assert env.n() == 1 and values()['n'] == 2


@pytest.mark.parametrize('bad', ['{"lib_i1": {"at": ', '[]', '{"lib_i1": 5}', '{"lib_i1": {"at": "t", "n": "x", "values": {"title": "Z"}}}', '{"lib_i1": {"at": "other", "n": 0, "values": {"title": "Z"}}}',
                                 '{"lib_i1": {"at": "t", "n": 0, "values": {"title": 5, "genres": "x", "chapters": [1, 2]}}}'])
def test_damaged_values_file(env, bad):
    env.start(book(), first=False); write('embedded.json', {KEY: AT}); write('embedded_values.json', bad.replace('"at": "t"', f'"at": "{AT}"')); env.run(); assert env.n() == 0
    if '"title": 5' in bad: return
    write('changes.jsonl', line('file_tags', None, {}, 'embed') + line('title', 'W', 'x')); env.run(); assert env.n() == 1 and values()['n'] == 1


def test_old_values_go(env):
    write('embedded_values.json', {'lib_old': {'at': '2026-01-01T00:00:00+00:00', 'n': 0, 'values': {}}, 'lib_bad': 3}); env.start(); assert list(json.load(open(os.path.join(cfg, 'embedded_values.json')))) == [KEY]


# ------------------------------------------------------------------ web UI: quick mode starts the run
@pytest.fixture
def poll(env, monkeypatch):
    env.start(); started, asked = [], []
    class Run:
        def running(self): return False
        def start(self, kind, **kw): started.append((kind, kw.get('only_items'), kw.get('trigger'))); return 'id', None
    def get(s, path, timeout=10): return T.R(js=env.who(path) or {'tasks': []} if path == '/api/tasks' or env.who(path) else {'results': [{k: v for k, v in env.abs.it.items()}]})
    def post(url, json=None, **k): asked.append(json['libraryItemIds']); return T.R(js={'libraryItems': [env.abs.it]})
    write('rating_history.json', {KEY: 'x'}); monkeypatch.setattr(core, 'RUNNER', Run()); monkeypatch.setattr(core, 'abs_get', get); monkeypatch.setattr(core.requests, 'post', post)
    for n, v in (('embed', {}), ('again_seen', {}), ('embed_wait', set())): monkeypatch.setitem(core._quick, n, v)
    env.started, env.asked = started, asked
    def go(**x): core._quick['t'] = 0; core.quick_poll({'QUICK_MODE_MINUTES': 5, 'LIBRARY_IDS': 'lib', 'DRY_RUN': False, 'EMBED_NEW_BOOKS': True, 'MATCH_CHAPTERS': False, 'ABS_URL': 'http://x', 'API_TOKEN': 't', **x}); return len(started)
    env.poll = go
    return env


def test_quick_mode_starts_a_run_for_a_corrected_book(poll):
    assert poll.poll() == 0 and len(poll.asked) == 1; poll.poll(); assert len(poll.asked) == 1  # unchanged: not asked again
    poll.md['title'] = 'X'; assert poll.poll() == 0 and len(poll.asked) == 1
    poll.abs.it['updatedAt'] = 2; assert poll.poll() == 1 and poll.started == [('full', [KEY], 'quick')]
    for _ in range(5): poll.poll()
    assert len(poll.started) == EN.MAX_TRIES  # the runs do not get to the embed: never a run at every poll
    poll.abs.it['updatedAt'] = 3; poll.md['title'] = 'Y'; assert poll.poll() == EN.MAX_TRIES + 1  # another value
    poll.run(); assert poll.n() == 2 and poll.poll() == EN.MAX_TRIES + 1


def test_quick_mode_leaves_the_others_alone(poll, monkeypatch):
    poll.md['title'] = 'X'; write('review_queue.json', [{'key': KEY, 'kind': 'title', 'status': 'open'}]); assert poll.poll() == 0
    write('review_queue.json', []); assert poll.poll(EMBED_NEW_BOOKS=False) == 0 and poll.poll(DRY_RUN=True) == 0
    n = len(poll.asked); poll.abs.it['addedAt'] = T.NOW_MS(24 * 8); assert poll.poll() == 0; poll.abs.it['addedAt'] = T.NOW_MS(30)
    poll.file.unlink(); poll.file.parent.rmdir(); assert poll.poll() == 0 and len(poll.asked) == n  # on the hard disks: not even asked
    poll.file.parent.mkdir(); poll.file.write_bytes(b'1234567')
    monkeypatch.setattr(EN, 'mover_time1795', lambda now=None: True); assert poll.poll() == 0
    monkeypatch.setattr(EN, 'mover_time1795', lambda now=None: False); assert poll.poll() == 1


# ------------------------------------------------------------------ second review 2026-12-25
def corrected(env, **k): env.start(**k); env.md['title'] = 'X'; return env


@pytest.mark.parametrize('sessions,progress', [([{'libraryItemId': IID}], []), ([], [{'libraryItemId': IID, 'lastUpdate': T.NOW_MS(5)}]), ([], [{'libraryItemId': None, 'mediaItemId': 'm1', 'lastUpdate': T.NOW_MS(1)}]),
                                               ([{'mediaItemId': 'shared, not named'}], [])])
def test_nobody_is_listening(env, caplog, sessions, progress):
    caplog.set_level('INFO'); corrected(env); env.abs.it['media']['id'] = 'm1'; env.sessions, env.progress = sessions, progress; env.run(); assert env.n() == 1 and 'listening' in caplog.text
    env.sessions, env.progress = [{'libraryItemId': 'other'}], [{'libraryItemId': IID, 'lastUpdate': T.NOW_MS(7)}]; env.run(); assert env.n() == 2


def test_listening_not_known(env):
    corrected(env); who = env.who; env.who = lambda url: {'error': 'Forbidden'} if '/api/users' in url else who(url); env.run(); assert env.n() == 1
    env.who = lambda url: {'users': []} if url.endswith('/api/users') else who(url); env.run(); assert env.n() == 1


def test_quick_mode_waits_for_the_listener_and_does_not_count_it(poll):
    poll.md['title'] = 'X'; poll.sessions = [{'libraryItemId': IID}]
    for _ in range(5): assert poll.poll() == 0
    poll.sessions = []; assert poll.poll() == 1


def test_everything_is_looked_at_again_right_before_the_write(env, monkeypatch):
    corrected(env)
    for change in (lambda w: env.file.unlink(), lambda w: env.sessions.append({'libraryItemId': IID}), lambda w: monkeypatch.setattr(EN, 'pool_share1795', lambda: (79, 10 ** 12))):
        monkeypatch.setattr(A, 'wait_for_abs_scan', change); env.run(); assert env.n() == 1
        env.file.write_bytes(b'1234567'); env.sessions.clear()
    os.remove(os.path.join(cfg, 'cache/pool_full1795')); monkeypatch.setattr(EN, 'pool_share1795', lambda: (50, 10 ** 12)); monkeypatch.setattr(A, 'wait_for_abs_scan', lambda w: None); env.run(); assert env.n() == 2


def test_pool_nearly_full(env, monkeypatch):
    corrected(env)
    for share in ((78, 10 ** 12), None, (50, 10 ** 9)):
        monkeypatch.setattr(EN, 'pool_share1795', lambda: share); env.run(); assert env.n() == 1
    monkeypatch.setattr(EN, 'pool_share1795', lambda: (77, 10 ** 12)); env.run(); assert env.n() == 1  # it was at 78 % a moment ago: that mover may still run
    note = os.path.join(cfg, 'cache/pool_full1795'); os.utime(note, (time.time() - 13 * 3600,) * 2); env.run(); assert env.n() == 2


def test_pool_share_is_the_one_of_df(monkeypatch, tmp_path):
    from types import SimpleNamespace as N
    monkeypatch.setattr(CA, 'CACHE_BOOKS_ROOT', str(tmp_path)); monkeypatch.setattr(EN.os, 'statvfs', lambda p: N(f_blocks=976277438, f_bfree=237405906, f_bavail=237405906, f_frsize=4096)); assert EN.pool_share1795()[0] == 76
    monkeypatch.setattr(CA, 'CACHE_BOOKS_ROOT', str(tmp_path / 'no'))
    monkeypatch.undo(); monkeypatch.setattr(CA, 'CACHE_BOOKS_ROOT', str(tmp_path / 'no')); assert EN.pool_share1795() is None


@pytest.mark.parametrize('hour,busy', [(0, False), (1, True), (2, True), (5, True), (6, False), (17, False)])
def test_hours(hour, busy): assert EN.mover_time1795(datetime(2026, 12, 28, hour, 30)) is busy


def test_a_file_the_chain_replaced(env):
    """'Camelot', 'Helgoland', 'The Plains of Passage': another file since the embed - what we know of the old one says nothing about it."""
    corrected(env); t = time.time()
    os.utime(env.file, (t + 400, t + 400)); env.run(); assert env.n() == 1
    os.utime(env.file, (t - 9000, t - 9000)); env.run(); assert env.n() == 1  # an older file put in its place
    os.utime(env.file, (t, t)); env.run(); assert env.n() == 2


def test_the_chain_looks_for_a_better_file(env):
    corrected(env); write('redownload.json', {KEY: {'kind': 'chapters'}}); env.run(); assert env.n() == 1
    write('redownload.json', {}); env.run(); assert env.n() == 2


@pytest.mark.parametrize('field,value', [('series', []), ('genres', []), ('narrators', []), ('series', [{'name': "Dragon's Blade", 'sequence': None}])])
def test_a_value_abs_cannot_take_out_of_the_file(env, field, value):
    """'The Harlequin Tea Set': ffmpeg keeps the old tag of a field ABS leaves out, the rescan would bring 'Hercule Poirot #46' back into ABS."""
    env.start(); env.md[field] = value; env.run(); assert env.n() == 1


def test_mp3_keeps_the_tags_abs_does_not_write(env):
    it = book(); p = it['media']['audioFiles'][0]['metadata']; p['path'] = p['path'].replace('.m4b', '.mp3'); env.file.rename(env.file.with_suffix('.mp3')); env.start(it)
    env.md['subtitle'] = ''; env.run(); assert env.n() == 1
    env.md['subtitle'] = 'S'; env.md['series'] = [{'name': 'Other', 'sequence': '1'}]; env.run(); assert env.n() == 1
    env.md['series'] = [{'name': "Dragon's Blade", 'sequence': '1'}]; env.run(); assert env.n() == 2


def test_a_value_that_swings(env):
    env.start(); emb = line('file_tags', None, {}, 'embed'); env.md['title'] = 'B'
    write('changes.jsonl', line('title', 'x', 'B') * 3 + emb + line('title', 'A', 'B') + line('title', 'B', 'A') + line('title', 'A', 'B')); env.run(); assert env.n() == 1
    write('changes.jsonl', line('title', 'x', 'B') * 3 + emb + line('title', 'A', 'B')); env.run(); assert env.n() == 2


@pytest.mark.parametrize('bad', ['duration', 'size', 'title', 'files', 'scan'])
def test_the_file_is_checked_afterwards(env, caplog, bad):
    corrected(env); m = env.abs.it['media']; post = env.abs.post
    def broken(url, **k):
        r = post(url, **k)
        if 'embed-metadata' in url:
            if bad == 'duration': m['duration'] = 3000.0
            if bad == 'size': m['audioFiles'][0]['metadata']['size'] = 3
            if bad == 'title': m['metadata']['title'] = 'the old tag'
            if bad == 'files': m['audioFiles'].append({'metadata': {'path': '/x', 'size': 7, 'mtimeMs': 1}})
            if bad == 'scan': env.abs.scan_code = 500
        return r
    A.abs_session.post = broken; env.run(); assert env.n() == 2 and values()['n'] == EN.MAX_AGAIN and 'not as expected' in caplog.text


def test_after_a_failure_no_repeat_in_this_run(env, monkeypatch):
    corrected(env); seen = []; monkeypatch.setattr(EN, 'embed_book', lambda *a: seen.append(1) or (False, 'x')); monkeypatch.setattr(A, 'ONLY_ITEMS', [KEY, KEY]); env.run(); assert len(seen) == 1


def test_never_over_the_only_whole_copy(tmp_path):
    """ABS writes '<name>.tmp.m4b', then copies it INTO the audio file: stopped in between, the audio file is cut off and the temp file is the whole one."""
    f = tmp_path / 'a.m4b'; f.write_bytes(b'cut'); (tmp_path / 'a.tmp.m4b').write_bytes(b'whole'); it = T.item(); it['media']['audioFiles'] = [{'metadata': {'path': str(f), 'size': 3, 'mtimeMs': 1}}]; abs_ = T.FakeABS(it)
    ok, why = EN.embed_book(abs_, 'http://x', IID, sleep=lambda s: None); assert not ok and 'only whole copy' in why and not T.embeds(abs_)
