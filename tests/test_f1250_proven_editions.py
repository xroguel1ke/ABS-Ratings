"""F1250: the chain has proven that a file is a certain Audible edition (proven_editions.json) - real book step (process_queue) with a made-up ABS and catalogue."""
import json, os, sys, tempfile, time
os.environ.setdefault('CONFIG_DIR', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__))
import pytest, requests
import abs_ratings as A
import proven_editions as PE
import test_behaviour_r114 as R

ID, KEY, P = 'i-1', 'L114_i-1', "/data/media/books/audiobooks/Tamora Pierce/Circle of Magic/03 - Daja's Book {Trini Alvarado}"
ENTRY = {'abs_id': ID, 'path': P, 'asin': 'B002UZN5S2', 'similarity': 0.97, 'position': 4210.5, 'runtime_diff': 0.004, 'complete': True, 'duration': 19560.0, 'audio_bytes': 156000000, 'date': '2026-12-24'}
CAST = ['Tamora Pierce', 'the Full Cast Family']


@pytest.fixture
def run(monkeypatch, tmp_path):
    for n, v in (('SCRIPT_DIR', str(tmp_path)), ('GOODREADS_ENABLED', False), ('NEW_RULES_LIBRARY', True), ('HARDCOVER_ENABLED', False), ('LIBRARY_IDS', [R.LIB]), ('BASE_SLEEP', 0), ('SOURCE_DOWN', {}), ('ASIN_OWNERS', {}), ('MANUAL_FIELDS', {}),
                 ('_UNDONE_VAL', {}), ('journal_last', lambda *a: None), ('aud_prefetch', lambda i: None), ('hc_prefetch', lambda k: None), ('throttle', lambda *a, **k: None), ('OVERRIDES', {}), ('CH_WRITTEN1251', set()), ('scan_gate', lambda: None),
                 ('EMBED_JOBS', {})): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(time, 'sleep', lambda *a: None); monkeypatch.setattr(requests.sessions.Session, 'request', R._offline); monkeypatch.setattr(PE, 'STATE', {}); monkeypatch.setattr(A.SN, 'SET', {})
    for f in ('RESULTS_FILE', 'HISTORY_FILE', 'FAILED_FILE', 'RECHECK_FILE', 'REVIEW_FILE', 'CHANGES_FILE', 'LAST_WRITTEN_FILE', 'REDOWNLOAD_FILE'): monkeypatch.setattr(A, f, str(tmp_path / f))
    class X:
        dir = tmp_path
        def put(self, **k): (tmp_path / PE.FILE).write_text(k.pop('raw', None) or json.dumps({ID: {**ENTRY, **k}}))
        def state(self): return json.loads((tmp_path / PE.STATE_FILE).read_text()).get(KEY, {}) if (tmp_path / PE.STATE_FILE).exists() else {}
        def __init__(self):
            self.md = {'title': "Daja's Book", 'subtitle': None, 'authors': [{'name': 'Tamora Pierce'}], 'narrators': ['Trini Alvarado'], 'asin': None, 'genres': [], 'publisher': None, 'publishedYear': '1998', 'description': '', 'isbn': None,
                       'language': 'English', 'explicit': False, 'abridged': False, 'series': [{'id': 's', 'name': 'Circle of Magic', 'sequence': '3'}]}
            self.item = {'id': ID, 'libraryId': R.LIB, 'relPath': P.split('audiobooks/')[1], 'path': P, 'mediaType': 'book', 'tags': [], 'addedAt': (time.time() - 90 * 86400) * 1000,
                         'media': {'metadata': self.md, 'duration': 19560.0, 'tags': [], 'chapters': [], 'coverPath': None, 'audioFiles': [{'ino': '1', 'index': 1, 'duration': 19560.0, 'metadata': {'path': P + '/a.m4b', 'size': 156000000, 'mtimeMs': 1797000000000}}]}}
            self.product = R._product('B002UZN5S2', "Daja's Book", 'Circle of Magic #3', [('Circle of Magic', '3')], minutes=326, author='Tamora Pierce'); self.product.update(narrators=[{'name': n} for n in CAST], publisher_name='Full Cast Audio')
            self.answers = True
        def __call__(self, dry=False):
            calls = []; real = A.abs_update; me = self
            def rec(iid, key, t, up, old, src, *a, **k):
                w = k.setdefault('written', {}) if k.get('written') is None else k['written']; n = len(w); ok = real(iid, key, t, up, old, src, *a, **k)
                if ok and w: calls.append((src, dict(w)))
                return ok
            monkeypatch.setattr(A, 'abs_update', rec); monkeypatch.setattr(A, 'DRY_RUN', dry); monkeypatch.setattr(A, 'abs_session', R._FakeABS({ID: me.item}))
            monkeypatch.setattr(A, 'AUD_PREFETCH', {(h, 'B002UZN5S2'): me.product if h == R.HOST else {} for h in A.AUDIBLE_API_HOSTS.values()} if me.answers else {})
            A.CH_WRITTEN1251.clear(); A.process_queue([{'id': ID, '_lib': R.LIB, 'media': me.item['media']}], {KEY: '2026-12-01T00:00:00+00:00'}, {}, {}); monkeypatch.setattr(A, 'abs_update', real); return calls
    return X()


def test_dajas_book(run):
    assert not any('asin' in u or 'narrators' in u for _, u in run())  # as it was: 'narrator differs'
    run.put(); c = run(); assert c[0] == (PE.SOURCE, {'asin': 'B002UZN5S2', 'narrators': CAST})
    assert run.md['asin'] == 'B002UZN5S2' and run.md['narrators'] == CAST and R.last(c, 'publisher') == 'Full Cast Audio' and run.state()['v'] == 'taken'
    assert not [u for _, u in run() if {'asin', 'narrators', 'publisher'} & set(u)] and A.folder_narrators(run.item) == [] and PE.due(A, [KEY]) == []  # second pass; the folder still says {Trini Alvarado}


def test_dry_run_decides_nothing(run): run.put(); assert run(dry=True)[0][0] == PE.SOURCE and run.state() == {} and PE.due(A, [KEY]) == [KEY] and PE.due(A, ['other_' + ID]) == []


@pytest.mark.parametrize('k', [{'path': P + ' 2'}, {'duration': 19600.0}, {'audio_bytes': 156000001}])
def test_another_file_or_folder(run, k):
    run.put(**k); assert not any(s == PE.SOURCE for s, _ in run()) and run.state()['v'] == 'open' and run.md['asin'] is None  # ABS may not have scanned the new file yet
    run.put(date='2026-12-25'); assert run()[0][0] == PE.SOURCE  # a new proof of the chain


def test_a_replaced_file_is_not_locked(run):
    run.put(); run(); assert PE.take(A, KEY, run.item, set()); run.item['media']['duration'] = 18000.0; assert not PE.take(A, KEY, run.item, set()) and A.folder_narrators(run.item) == ['Trini Alvarado']


def test_size_changed_by_our_own_embed_only(run):
    run.put(audio_bytes=155990000); (run.dir / 'embedded.json').write_text(json.dumps({KEY: '2026-12-24T12:00:00+00:00'}))
    run.item['media']['audioFiles'][0]['metadata']['mtimeMs'] = 1798113500000; assert PE.same_file(A, KEY, run.item, {**ENTRY, 'audio_bytes': 150000000}) == '' and 'size' in PE.same_file(A, KEY, run.item, {**ENTRY, 'audio_bytes': 100000000})  # tags and cover, never another encoding
    run.item['media']['audioFiles'][0]['metadata']['mtimeMs'] = 1798213500000; assert 'size' in PE.same_file(A, KEY, run.item, {**ENTRY, 'audio_bytes': 150000000})


def test_abs_scans_the_new_file_after_the_proof(run):
    run.put(audio_bytes=99000000); assert not any(s == PE.SOURCE for s, _ in run()) and run.state()['v'] == 'open' and PE.due(A, [KEY]) == []
    def later(s, back=0): PE.STATE[KEY]['ts'] -= s; PE.STATE[KEY]['since'] -= back; A.rw_json(str(run.dir / PE.STATE_FILE), dict(PE.STATE))
    later(90000); assert PE.due(A, [KEY]) == [KEY]; run(); assert run.state()['v'] == 'open'
    later(90000, PE.WAIT); run(); assert run.state()['v'] == 'refused' and PE.due(A, [KEY]) == []  # an old entry is not asked for ever
    PE.STATE.clear(); A.rw_json(str(run.dir / PE.STATE_FILE), {}); run(); later(90000); run.item['media']['audioFiles'][0]['metadata']['size'] = 99000000; assert run()[0][0] == PE.SOURCE


@pytest.mark.parametrize('s', [0.9, 0.948, 1])
def test_f1281_similarity(run, s): run.put(similarity=s); assert run()[0][0] == PE.SOURCE  # the importer's limit; different recordings reach 0.28


def test_an_undone_asin_ends_the_proof(run):
    run.put(); run(); assert PE.proven(run.item); run.md['asin'] = None; assert PE.proven(run.item) is None and A.folder_narrators(run.item) == ['Trini Alvarado'] and not PE.take(A, KEY, run.item, set())


@pytest.mark.parametrize('p', [{'title': "Tris's Book"}, {'authors': [{'name': 'Somebody Else'}]}, {'runtime_length_min': 400}, {'language': 'german'}, {'runtime_length_min': 0}, {'title': "Daja's Book, Vol. 4"}])
def test_doubtful_record(run, p):
    if 'Vol' in p.get('title', ''): run.md['title'] = "Daja's Book, Vol. 3"
    run.product.update(p); run.put(); assert not any(s == PE.SOURCE for s, _ in run()) and run.state()['v'] == 'refused' and run.md['narrators'] == ['Trini Alvarado']


def test_no_answer_is_asked_again(run):
    run.put(); run.answers = False; assert not any(s == PE.SOURCE for s, _ in run()) and run.state()['v'] == 'open' and PE.due(A, [KEY]) == []
    PE.STATE[KEY]['ts'] -= 90000; A.rw_json(str(run.dir / PE.STATE_FILE), PE.STATE); assert PE.due(A, [KEY]) == [KEY]; run.answers = True; assert run()[0][0] == PE.SOURCE


def test_locks_your_values_and_other_owners(run, monkeypatch):
    T = lambda tags=(), **k: PE.take(A, KEY, run.item, set(tags), **k)
    run.put(); run.item['media']['tags'] = ['lock_asin']; assert not any(s == PE.SOURCE for s, _ in run()); PE.STATE.clear()
    run.item['media']['tags'] = ['lock_narrators']; assert run()[0] == (PE.SOURCE, {'asin': 'B002UZN5S2'}) and run.md['narrators'] == ['Trini Alvarado']; PE.STATE.clear(); run.md['asin'] = None
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {KEY: {'asin': {}}}); assert not T(); PE.STATE.clear(); monkeypatch.setattr(A, 'MANUAL_FIELDS', {})
    assert not T(own_asin='B000000000') and not PE.STATE
    monkeypatch.setattr(A, 'ASIN_OWNERS', {'B002UZN5S2': {'L114_x'}}); assert not T(); PE.STATE.clear(); monkeypatch.setattr(A, 'ASIN_OWNERS', {})
    monkeypatch.setattr(A, '_UNDONE_VAL', {(KEY, 'asin'): {A.listing_value('asin', 'B002UZN5S2')}}); assert not T() and 'undid' in PE.STATE[KEY]['why']; PE.STATE.clear(); monkeypatch.setattr(A, '_UNDONE_VAL', {})
    run.md['asin'] = 'B0OTHER001'; assert not T() and run.md['asin'] == 'B0OTHER001'


def test_heard_name_that_contradicts(run):
    run.md['narrators'] = A.SN.Heard(['Trini Alvarado']); run.put(); assert PE.doubt(A, KEY, run.md, set(), ENTRY, {'title_raw': "Daja's Book", 'authors_raw': ['Tamora Pierce'], 'narrators_raw': CAST, 'runtime_sec': 19560, 'meta_raw': {'language': 'english'}}, 19560.0)


@pytest.mark.parametrize('k', [{'raw': '{"i-1": {"abs'}, {'raw': '[]'}, {'raw': '{"i-1": 3}'}, {'similarity': 0.89}, {'similarity': '0.99'}, {'runtime_diff': -0.09}, {'complete': False}, {'complete': None}, {'position': 20000}, {'asin': '9781234567897'}, {'abs_id': 'x'}, {'duration': None}, {'path': ''}, {'date': 1}])
def test_unsound_entry_has_no_effect(run, k): run.put(**k); assert PE.read(A) == {} and not any(s == PE.SOURCE for s, _ in run()) and run.state() == {} and PE.due(A, [KEY]) == []


def test_shipped():
    r = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); assert all(' proven_editions.py ' in open(os.path.join(r, f)).read() for f in ('Dockerfile', '.github/workflows/docker.yml'))
