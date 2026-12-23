"""F1130: entries of books whose folder is gone. An ABS in memory; every guard has its own test: when in doubt no DELETE is sent."""
import copy, json, os, sys, time, unicodedata
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import pytest
import abs_ratings as A, ebook_meta as E, empty_entries as X

NOTE = X.Run.note
ROOT = {'AU': '/b/audiobooks', 'EB': '/b/ebooks', 'MA': '/b/manga'}


class Abs:
    """Library folders, entries, users; answers like ABS 3.0.1 (the item scan empties the file list of a book whose folder is gone)."""
    def __init__(self): self.items, self.disk, self.log, self.fail, self.refuse, self.lists = {}, set(), [], {}, set(), {'collections': [], 'playlists': []}; self.users = {'root': [], 'eva': []}; self.marks = {}
    def add(self, lid, i, title, path=None, disk=True, **m):
        p = f'{ROOT[lid]}/{path or "Ann Author/" + title}'
        self.items[i] = {'id': i, 'libraryId': lid, 'path': p, 'mediaType': 'book', 'isFile': False, 'isMissing': False, 'size': 9, 'addedAt': 1, 'mtimeMs': 1, 'libraryFiles': [{'ino': '1'}],
                         'media': {'id': 'm' + i, 'duration': 3600.0, 'tags': m.pop('tags', []), 'coverPath': None, 'chapters': [],
                                   'metadata': {'title': title, 'authorName': 'Ann Author', 'authors': [{'name': 'Ann Author'}], 'narratorName': 'Ned Reader', 'narrators': ['Ned Reader'], 'seriesName': '', 'series': [], 'genres': [], 'language': 'English', **m}}}
        if disk: self.disk.add(p)
        return self.items[i]
    def request(self, method, url, params=None, json=None, timeout=None, **kw):
        path = url.replace('http://abs', ''); self.params = params; self.log.append((method, path)); s, d = self.answer(method, path, json)
        class R: status_code, text, content = s, '', b'x'
        R.json = lambda self: copy.deepcopy(d)
        return R()
    def on_disk(self, p): return any((d + '/').startswith(p + '/') for d in self.disk)
    def answer(self, method, path, js):
        for (m, p), s in self.fail.items():
            if m == method and p in path:
                if s == 'dead': raise A.requests.ConnectionError('no answer')
                return (s, {}) if isinstance(s, int) else (200, s)
        w = path.strip('/').split('/')[1:]
        if w == ['libraries']: return 200, {'libraries': [{'id': l, 'name': {'AU': 'Audiobooks', 'EB': 'E-Books', 'MA': 'Manga'}[l], 'mediaType': 'book', 'folders': [{'fullPath': p}]} for l, p in ROOT.items()]}
        if w[0] == 'libraries': its = [i for i in self.items.values() if i['libraryId'] == w[1]]; return 200, {'results': its, 'total': len(its)}
        if w == ['tasks']: return 200, {'tasks': []}
        if w == ['filesystem', 'pathexists']: return 200, {'exists': self.on_disk(f"{js['folderPath']}/{js['directory']}")}
        if w[0] == 'filesystem': p = self.params['path'] + '/'; return 200, {'directories': [{'dirname': n, 'path': p + n, 'level': 0} for n in sorted({d[len(p):].split('/')[0] for d in self.disk if d.startswith(p)})]}
        if w == ['users']: return 200, {'users': [{'id': u, 'username': u, 'type': 'root' if u == 'root' else 'user'} for u in self.users]}
        if w[0] == 'users': return 200, {'id': w[1], 'username': w[1], 'mediaProgress': self.users[w[1]], 'bookmarks': self.marks.get(w[1], [])}
        if w[0] in self.lists: return 200, {w[0]: self.lists[w[0]]}
        if w[0] == 'items':
            it = self.items.get(w[1])
            if not it: return 404, {}
            if method == 'DELETE': assert '?' not in path; self.items.pop(w[1]); return 200, {}
            if w[2:] == ['scan']:
                it['isMissing'] = it['path'] not in self.disk; self.after_scan()
                if it['isMissing']: it['libraryFiles'] = []; it['media']['duration'] = 0
                return 200, {'result': 'UPDATED'}
            if method == 'PATCH':
                if w[1] in self.refuse: return 500, {}
                m = it['media']; m['metadata'].update(js.get('metadata') or {}); m['tags'] = js.get('tags', m['tags']); return 200, {}
            return 200, it
        raise AssertionError((method, path))
    get, post, patch, delete = (lambda self, u, _m=m, **k: self.request(_m, u, **k) for m in ('GET', 'POST', 'PATCH', 'DELETE'))
    def lists_forget(self): pass
    def after_scan(self): pass
    def sent(self, method, part=''): return [p for m, p in self.log if m == method and part in p]


@pytest.fixture
def w(monkeypatch, tmp_path):
    for n in ('REVIEW_FILE', 'REDOWNLOAD_FILE', 'OVERRIDES_FILE', 'MANUAL_FIELDS_FILE', 'USER_DROPS_FILE', 'CHANGES_FILE', 'RESULTS_FILE', 'REDOWNLOAD_STATUS_FILE', 'EBOOK_FAULTS_FILE'): monkeypatch.setattr(A, n, str(tmp_path / os.path.basename(getattr(A, n))))
    for n in ('OVERRIDES', 'MANUAL_FIELDS', 'USER_DROPS', '_JOURNAL_LAST', '_UNDONE_VAL', 'LAST_WRITTEN', 'RESULTS'): monkeypatch.setattr(A, n, {})
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'ABS_URL', 'http://abs'); monkeypatch.setattr(A, 'LIBRARY_IDS', ['AU']); monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', ['EB', 'MA']); monkeypatch.setattr(A, 'DRY_RUN', False)
    a = Abs(); monkeypatch.setattr(A, 'abs_session', a); clock = [1_800_000_000.0]; monkeypatch.setattr(X.time, 'time', lambda: clock[0])
    for i in range(12): a.add('AU', f'a{i}', f'Standing {i}', asin=f'B0STAND{i:03}'); a.add('EB', f'e{i}', f'Paper {i}')
    a.gone = a.add('AU', 'old', 'Lost Harbour', 'Ann Author/Lost Harbour (old)', disk=False, asin='B0LOST0001'); a.gone['isMissing'] = True
    class W: pass
    W = W(); W.abs, W.tmp, W.mp = a, tmp_path, monkeypatch
    def go(hours=0): clock[0] += hours * 3600; a.log.clear(); return X.run(A)
    W.go = go; W.json = lambda n: A.rw_json(str(tmp_path / n)) or {}
    W.review = lambda: {(x['key'], x['candidate']): x['reason'] for x in (A.rw_json(A.REVIEW_FILE) or []) if x['status'] == 'open'}
    W.move = lambda **m: a.add('AU', 'new', 'Lost Harbour', 'Ann Author/Harbour/Lost Harbour', asin='B0LOST0001', **m)
    return W


def test_removed_at_the_second_check_kept_and_journaled_then_nothing_more(w):
    assert w.go() == 0 and not w.abs.sent('DELETE') and not w.abs.sent('POST', '/scan')                  # the item scan would empty the file list
    k = w.json('empty_entries/old.json'); assert k['item']['media']['duration'] == 3600 and k['item']['libraryFiles']
    assert w.go(3) == 0 and not w.abs.sent('POST', 'pathexists') and w.go(1) == 0
    assert w.go(2.1) == 1 and w.abs.sent('DELETE') == ['/api/items/old'] and 'old' not in w.abs.items and not w.review()
    k = w.json('empty_entries/old.json'); assert k['item']['media']['duration'] == 3600 and k['deleted']
    e = [json.loads(x) for x in open(A.CHANGES_FILE)]; assert len(e) == 1 and (e[0]['field'], e[0]['source'], e[0]['new'], e[0]['old']['kept']) == ('entry', X.SOURCE, None, 'empty_entries/old.json')
    before = {f: open(w.tmp / f).read() for f in ('changes.jsonl', 'empty_entries/old.json')}
    for h in (0, 7, 30): assert w.go(h) == 0 and not [m for m, p in w.abs.log if m in ('DELETE', 'PATCH') or p.endswith('/scan')]
    assert before == {f: open(w.tmp / f).read() for f in before}


def test_the_folder_comes_back(w):
    w.go(); w.abs.disk.add(w.abs.gone['path']); assert w.go(7) == 0 and not w.abs.sent('DELETE') and not w.json(X.FILE)['open'] and not os.path.exists(w.tmp / 'empty_entries/old.json')
    w.go(7); assert w.abs.sent('POST', '/scan') == ['/api/items/old/scan'] and not w.abs.gone['isMissing']  # only marked missing: ABS looks again
    w.go(7); assert not w.abs.sent('POST', '/scan')


def test_abs_has_noticed_the_move_itself(w): w.go(); w.abs.gone.update(path='/b/audiobooks/Else', isMissing=False); w.abs.disk.add('/b/audiobooks/Else'); assert w.go(7) == 0 and not w.json(X.FILE)['open'] and not w.abs.sent('DELETE')


# ---- a disk is away
def test_disk_away_nothing_is_deleted(w):
    w.go(); everything = set(w.abs.disk); w.abs.disk.clear()
    for h in (7, 7, 7, 7): assert w.go(h) == 0 and not w.abs.sent('DELETE') and not w.abs.sent('POST', '/scan')
    w.abs.disk |= everything; assert w.go(7) + w.go(7) == 1 and 'old' not in w.abs.items and len(w.abs.items) == 24


def test_one_book_beside_it_is_gone_too_is_no_proof(w):
    w.go(); w.mp.setattr(X, 'SAMPLE', 12); w.abs.disk.discard('/b/audiobooks/Ann Author/Standing 7')
    assert w.go(7) == 0 and not w.abs.sent('POST', '/scan'); w.go(0.1); assert set(w.json(X.FILE)['open']) == {'AU_old', 'AU_a7'}   # it is a candidate itself now
    assert w.go(7) == 2


def test_many_missing_and_nowhere_else_are_a_disk(w):
    for i in range(X.MASS + 3): w.abs.add('AU', f'g{i}', f'Gone {i}', disk=False)['isMissing'] = True
    w.go(); assert w.go(7) == 0 and not w.abs.sent('DELETE') and [c for _, c in w.review()] == ['mass']
    for i in range(X.MASS + 3): w.abs.add('AU', f'h{i}', f'Gone {i}', f'Moved/Gone {i}')                              # all of them were moved: no disk
    w.go(7); assert w.go(7) == X.PER_RUN and not any(c == 'mass' for _, c in w.review())


def test_too_small_a_library_proves_nothing(w):
    for i in range(1, 12): w.abs.items.pop(f'a{i}')
    w.go(); assert w.go(7) == 0 and not w.abs.sent('DELETE')


# ---- answers that failed
@pytest.mark.parametrize('call', [('GET', '/api/libraries'), ('GET', '/api/libraries/EB/items'), ('POST', 'pathexists'), ('GET', '/api/items/old'), ('GET', '/api/users'), ('GET', '/api/users/eva'), ('GET', '/api/collections'), ('GET', '/api/playlists'), ('GET', '/api/filesystem'), ('POST', '/scan')])
@pytest.mark.parametrize('how', ['dead', 500, 403, 404, {}])
def test_an_answer_that_failed_deletes_nothing(w, call, how):
    w.go(); w.abs.fail = {call: how}; assert w.go(7) == 0 and not w.abs.sent('DELETE') and 'old' in w.abs.items
    w.abs.fail = {}; assert w.go(7) == 1


@pytest.mark.parametrize('call, how', [(('GET', '/api/users'), {'users': []}), (('GET', '/api/users'), {'users': [{'id': 'eva', 'type': 'user'}]}), (('GET', '/api/users/eva'), {'id': 'eva', 'username': 'eva'}), (('GET', '/api/libraries/AU/items'), {'results': [], 'total': 0}),
                                       (('GET', '/api/libraries/AU/items'), {'results': [{'id': 'old', 'path': '/b/audiobooks/x'}], 'total': 9}), (('POST', 'pathexists'), {'exists': None})])
def test_an_answer_nobody_can_trust(w, call, how): w.go(); w.abs.fail = {call: how}; assert w.go(7) == 0 and not w.abs.sent('DELETE')


def test_no_admin_goes_on_the_review_list(w):
    w.go(); w.abs.fail = {('GET', '/api/users'): 403}
    for _ in range(3): assert w.go(7) == 0
    assert list(w.review()) == [('AU_old', 'users')]; w.abs.fail = {}; assert w.go(7) == 1 and not w.review()


def test_delete_refused(w): w.go(); w.abs.fail = {('DELETE', '/api/items'): 403}; assert w.go(7) == 0 and list(w.review()) == [('AU_old', 'refused')]; w.go(7); assert not w.abs.sent('DELETE'); w.abs.fail = {}; assert w.go(24) == 1 and not w.review()
def test_abs_itself_finds_files(w): w.go(); w.abs.fail = {('POST', '/scan'): {'result': 'UPTODATE'}}; w.abs.gone['isMissing'] = False; assert w.go(7) == 0 and not w.abs.sent('DELETE') and list(w.review()) == [('AU_old', 'folder')]
def test_a_state_that_cannot_be_read_stops(w): w.go(); open(w.tmp / X.FILE, 'w').write('{"open": '); assert w.go(7) == 0 and not w.abs.sent('DELETE')
def test_a_kept_entry_that_cannot_be_read_stops(w): w.go(); open(w.tmp / 'empty_entries/old.json', 'w').write('{'); assert w.go(7) == 0 and not w.abs.sent('DELETE')


# ---- progress of any user
@pytest.mark.parametrize('rec', [{'mediaItemId': 'mold', 'libraryItemId': None, 'progress': 0.4}, {'mediaItemId': 'x', 'libraryItemId': 'old', 'progress': 0}, {'mediaItemId': 'mold', 'ebookProgress': 0.1}, {'mediaItemId': 'mold', 'isFinished': True, 'progress': 1}])
def test_progress_of_another_user_stays(w, rec):
    w.abs.users['eva'] = [rec]; w.go(); assert w.go(7) == 0 and not w.abs.sent('DELETE') and not w.abs.sent('POST', '/scan') and 'eva' in w.review()[('AU_old', 'progress')]
    w.move(); w.go(7); assert not w.abs.sent('DELETE') and 'Harbour/Lost Harbour' in w.review()[('AU_old', 'progress')]
    w.abs.users['root'] = [{**rec, 'mediaItemId': 'mnew', 'libraryItemId': 'new'}]; w.go(7); assert not w.abs.sent('DELETE')           # another user's does not count
    w.abs.users['eva'].append({**rec, 'mediaItemId': 'mnew', 'libraryItemId': 'new'}); assert w.go(7) == 1 and not w.review()             # nothing is lost any more


def test_less_progress_at_the_new_place(w):
    w.move(); w.abs.users['eva'] = [{'mediaItemId': 'mold', 'progress': 0.9}, {'mediaItemId': 'mnew', 'progress': 0.1}]; w.go(); assert w.go(7) == 0
    w.abs.users['eva'][1]['isFinished'] = True; assert w.go(7) == 1


def test_bookmarks_and_collections(w):
    w.abs.marks['eva'] = [{'libraryItemId': 'old', 'time': 3}]; w.go(); assert w.go(7) == 0 and list(w.review()) == [('AU_old', 'progress')]
    w.abs.marks.clear(); w.abs.lists['collections'] = [{'name': 'Sea', 'books': [{'id': 'old'}]}]; assert w.go(7) == 0 and list(w.review()) == [('AU_old', 'collection')]
    w.move(); w.abs.lists['collections'][0]['books'].append({'id': 'new'}); assert w.go(7) == 1


# ---- your own values
def test_moved_book_keeps_what_is_yours_and_nothing_else(w):
    g = w.abs.gone['media']; g['tags'] = ['lock_genres', 'Full Cast']; g['metadata'].update(genres=['Sea'], title='Lost Harbour', subtitle='My Subtitle', publisher='Old House', publishedYear='1999')
    for f, v, s in (('subtitle', 'My Subtitle', 'manual'), ('publisher', 'Old House', 'audible_meta'), ('publishedYear', '1998', 'manual')): A.journal_change('old', 'AU_old', 't', f, '', v, s)   # the year was changed since: not yours
    A.OVERRIDES['AU_old'] = {'hardcover': 'https://h/x', 'asin': 'B0LOST0001'}; A.MANUAL_FIELDS['AU_old'] = {'isbn': {'value': '1'}}; A.USER_DROPS['AU_old'] = {'genres': ['war']}; A.rw_json(A.OVERRIDES_FILE, {'AU_new': {'asin': 'B0MINE'}, 'AU_x': {'asin': 'y'}})
    n = w.move(tags=['Tie-In'], genres=['Fiction'], publisher='New House', publishedYear='2001')['media']; w.go(); assert n['tags'] == ['Tie-In'] and w.go(7) == 1
    m = n['metadata']; assert (m['genres'], m['subtitle'], m['publisher'], m['publishedYear'], n['tags']) == (['Sea'], 'My Subtitle', 'New House', '2001', ['Tie-In', 'lock_genres'])
    assert w.json('overrides.json') == {'AU_new': {'hardcover': 'https://h/x', 'asin': 'B0MINE'}, 'AU_x': {'asin': 'y'}} and w.json('manual_fields.json')['AU_new'] == {'isbn': {'value': '1'}} and A.USER_DROPS['AU_new'] == {'genres': ['war']}
    w.go(7); assert not w.abs.sent('PATCH')


def test_your_value_at_the_new_place_wins(w):
    w.abs.gone['media'].update(tags=['lock_genres']); w.abs.gone['media']['metadata']['genres'] = ['Sea']; n = w.move(tags=['lock_genres'], genres=['Mine'])['media']; w.go(); assert w.go(7) == 1 and n['metadata']['genres'] == ['Mine']


def test_values_not_written_no_deletion(w):
    w.abs.gone['media']['tags'] = ['lock_genres']; w.move(); w.abs.refuse = {'new'}; w.go(); assert w.go(7) == 0 and not w.abs.sent('DELETE') and list(w.review()) == [('AU_old', 'values')]
    w.abs.refuse = set(); assert w.go(7) == 1 and w.abs.items['new']['media']['tags'] == ['lock_genres']


def test_several_places(w):
    w.move(); w.abs.add('AU', 'n2', 'Lost Harbour', 'Z/Lost Harbour', asin='B0LOST0001'); w.abs.gone['media']['tags'] = ['lock_genres']; w.go(); assert w.go(7) == 0 and list(w.review()) == [('AU_old', 'several')]
    w.abs.gone['media']['tags'] = []; w.abs.items.pop('n2'); assert w.go(7) == 1


def test_the_book_comes_back_after_the_removal(w):
    w.abs.gone['media']['tags'] = ['lock_genres']; w.go(); assert w.go(7) == 1; w.go(1); assert w.json(X.FILE)['done']
    w.move(); w.go(24); assert w.abs.items['new']['media']['tags'] == ['lock_genres'] and not w.json(X.FILE)['done']; w.go(24); assert not w.abs.sent('PATCH')


# ---- who is asked at all
def test_never_manga_and_the_hidden_book(w):
    w.abs.add('MA', 'm1', 'Pictures', disk=False)['isMissing'] = True; w.abs.add('EB', 'host', 'Seiten', 'Kai/Seiten'); w.abs.add('EB', 'h', 'Nachtland', 'Kai/Seiten/02 - Nachtland', disk=False)['isMissing'] = True
    w.go(); w.go(7); assert set(w.abs.items) >= {'m1', 'h'} and 'old' not in w.abs.items and not w.abs.sent('GET', '/MA/') and list(w.review()) == [('EB_h', 'hidden')]
    w.abs.items['h']['isMissing'] = False; w.go(7); assert not w.review()


def test_single_file(w): w.abs.gone['isFile'] = True; w.go(); assert w.go(7) == 0 and not w.abs.sent('POST', '/scan') and list(w.review()) == [('AU_old', 'file')]


def test_candidates_abs_has_not_marked(w):
    w.abs.items.pop('old'); now = X.time.time() * 1000
    w.abs.add('AU', 'd1', 'Twice', 'A/Twice', disk=False); w.abs.add('AU', 'd2', 'Twice', 'B/Twice'); w.abs.add('AU', 'd3', 'Twice', 'C/Twice', narratorName='Someone Else')
    w.abs.add('EB', 'chain', 'Set Aside', disk=False); w.abs.add('EB', 'read', 'Not Delivered', disk=False); w.abs.add('EB', 'fresh', 'Fresh', disk=False)['addedAt'] = now; w.abs.add('EB', 'quiet', 'Quiet', disk=False)
    A.rw_json(str(w.tmp / 'redownload_status.json'), {'EB_chain': {'status': 'skipped', 'note': 'Bibliothek/Pfad nicht gefunden: x'}}); A.rw_json(str(w.tmp / 'ebook_content.json'), {'books': {'EB_read': {'f': 1}, 'EB_e1': {'v': 'right'}}})
    w.go(); assert set(w.json(X.FILE)['open']) == {'AU_d1', 'EB_chain', 'EB_read', 'EB_fresh'} and len(w.abs.sent('POST', 'pathexists')) == 5   # 'quiet': nothing speaks for it
    w.go(1); assert not w.abs.sent('POST', 'pathexists')                                                                                                 # nobody is asked again and again


def test_limits(w):
    for i in range(20): w.abs.add('EB', f'g{i}', f'Gone {i}', disk=False)['isMissing'] = True
    w.mp.setattr(X, 'PER_DAY', 7); w.mp.setattr(X.time, 'strftime', lambda f, *a: '2027-01-15'); w.go(); assert w.go(7) == 5 and w.go(7) == 2 and w.go(7) == 0
    w.mp.setattr(X.time, 'strftime', lambda f, *a: '2027-01-16'); assert w.go(7) == 5


def test_waiting_entries_do_not_block_the_others(w):
    for i in range(8): w.abs.add('EB', f'g{i}', f'Gone {i}', disk=False)['isMissing'] = True; w.abs.users['eva'].append({'mediaItemId': f'mg{i}', 'progress': 0.5})
    w.abs.add('EB', 'z', 'Zed', disk=False)['isMissing'] = True; w.go(); assert w.go(7) == 2 and not {'z', 'old'} & set(w.abs.items) and len(w.review()) == 8


def test_dry_run_changes_nothing(w):
    w.mp.setattr(A, 'DRY_RUN', True); w.go(); w.go(7); assert not [m for m, p in w.abs.log if m != 'GET' and 'pathexists' not in p] and not os.listdir(w.tmp)


def test_switch_and_clock(w):
    w.mp.setattr(X, 'ON', False); w.go(); assert not w.abs.log; w.mp.setattr(X, 'ON', True); w.go(); s = w.json(X.FILE); s['open']['AU_old'].update(first=9e9, last=9e9); A.rw_json(str(w.tmp / X.FILE), s); assert w.go(7) == 0 and w.go(7) == 1


def test_review_page_and_order_list(w):
    os.environ.setdefault('CONFIG_DIR', str(w.tmp)); from webui import app as W
    for c in X.REASON:
        with W.app.test_request_context(): t = W.explain_entry({'key': 'AU_old', 'title': 'T', 'kind': X.KIND, 'candidate': c, 'reason': 'r', 'ctx': {'x': ['one', 'two']}}, {}); assert t['what'] and t['why'] and t['why'] != 'r'
    w.abs.users['eva'] = [{'mediaItemId': 'mold'}]; w.go(); w.go(7); w.mp.setattr(A, 'REVIEW_EXPORT_FILE', str(w.tmp / 'review.json')); w.mp.setattr(A, 'EBOOK_FAULTS_FILE', str(w.tmp / 'f.json')); w.mp.setattr(A, 'BROKEN_AUDIO_FILE', str(w.tmp / 'b.tsv')); A.export_review(); assert w.json('review.json') == {}


# ---- second review (package 90): ways to a wrong deletion
@pytest.mark.parametrize('was, is_', [('Ann Author/Lost Harbour (old)', 'Ann Author/lost harbour (Old)'), ('Zoë Möwe/Süden', unicodedata.normalize('NFD', 'Zoë Möwe/Süden')), ('Zoë Möwe/Süden', unicodedata.normalize('NFD', 'Zoë Möwe') + '/Süden'), ('KAI WOLF/Sea/01 - Tide', 'Kai Wolf/Sea/01 - Tide'), ('Kai Wolf/Sea/01 - Tide', 'Kai Wolf/Sea/02 - Tide {Ned Reader}')])
def test_renamed_in_case_or_unicode_form_only(w, was, is_):
    w.abs.gone['path'] = '/b/audiobooks/' + was; w.abs.disk.add('/b/audiobooks/' + is_); w.go(); assert w.go(7) == 0 and not w.abs.sent('DELETE') and not w.abs.sent('POST', '/scan') and is_ in w.review()[('AU_old', 'folder')]
    w.abs.add('AU', 'own', 'Something Else', is_); assert w.go(7) == 1                                                       # that folder is another entry's book


def test_the_folder_comes_back_empty_in_the_last_second(w):  # a book just being replaced: ABS calls an empty folder missing, too
    w.go(); w.abs.after_scan = lambda: w.abs.disk.add(w.abs.gone['path']); w.mp.setattr(w.abs, 'on_disk', lambda p, f=w.abs.on_disk: f(p))
    f = w.abs.answer; w.mp.setattr(w.abs, 'answer', lambda m, p, j: (lambda a: (w.abs.gone.update(isMissing=True), a)[1] if p.endswith('/scan') else a)(f(m, p, j)))
    assert w.go(7) == 0 and w.abs.sent('POST', '/scan') and not w.abs.sent('DELETE') and not w.review()


def test_the_chain_is_at_work_on_the_book(w):
    A.rw_json(A.REDOWNLOAD_FILE, {'AU_old': {'kind': 'incomplete'}}); w.go(); assert w.go(7) == 0 and not w.abs.sent('DELETE') and w.json('redownload.json') and not w.review()
    A.rw_json(A.REDOWNLOAD_STATUS_FILE, {'AU_old': {'status': 'searching'}}); assert w.go(7) == 0
    A.rw_json(A.REDOWNLOAD_STATUS_FILE, {'AU_old': {'status': 'skipped', 'note': 'Pfad nicht gefunden'}}); assert w.go(7) == 1


def test_the_book_was_replaced_somewhere_else(w): w.move(); A.rw_json(A.REDOWNLOAD_FILE, {'AU_old': {'kind': 'incomplete'}}); w.go(); assert w.go(7) == 1


def test_one_of_eight_disks_is_away_and_abs_has_marked_nothing(w):
    for i in range(400): w.abs.add('AU', f's{i}', f'Shelf {i}', f'Writer {i}/Shelf {i}', disk=i % 8 != 0)
    w.abs.gone['isMissing'] = False; w.abs.add('AU', 'twin', 'Lost Harbour', 'B/Lost Harbour', asin='B0LOST0001')
    for _ in range(12): assert w.go(6.5) == 0 and not w.abs.sent('DELETE')


def test_killed_right_after_the_delete(w):
    w.abs.gone['media']['tags'] = ['lock_genres']; w.go(); w.mp.setattr(X.Run, 'note', lambda *a: (_ for _ in ()).throw(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt): w.go(7)
    w.mp.setattr(X.Run, 'note', NOTE); assert 'old' not in w.abs.items and w.go(1) == 0 and not w.json(X.FILE)['open'] and w.json(X.FILE)['done']
    e = [json.loads(x) for x in open(A.CHANGES_FILE)]; assert [x['field'] for x in e] == ['entry'] and w.json('empty_entries/old.json')['deleted']
    w.move(); w.go(1); assert w.abs.items['new']['media']['tags'] == ['lock_genres']


def test_clock_from_1970_and_back(w):
    w.go(-400000); w.go(400000); assert not w.abs.sent('DELETE'); assert w.go(3) == 0 and w.go(4) == 1


def test_two_runs_at_once(w):
    w.go(); a, b = X.Run(A), X.Run(A); [r.load() for r in (a, b)]; t = X.time.time() + 7 * 3600; a.now = b.now = t; ra, rb = a.look(), b.look(); a.finish(ra); assert a.deleted == 1
    with pytest.raises(X.Stop): b.finish(rb)
    b.save(); assert b.deleted == 0 and w.go(8) == 0 and len(open(A.CHANGES_FILE).read().splitlines()) == 1


def test_set_by_you_between_the_two_checks(w):
    n = w.move()['media']; w.go(); w.abs.gone['media']['tags'] = ['lock_genres']; w.abs.gone['media']['metadata']['genres'] = ['Sea']; assert w.go(7) == 1 and n['tags'] == ['lock_genres'] and n['metadata']['genres'] == ['Sea']


def test_the_picture_is_kept(w): w.abs.gone['media']['coverPath'] = '/metadata/items/old/cover.jpg'; w.go(); assert w.go(7) == 1 and open(w.tmp / 'empty_entries/old.cover', 'rb').read() == b'x'
def test_graphic_audio_in_another_library(w): w.abs.gone['path'] = '/b/audiobooks/Ann Author/Lost Harbour {GraphicAudio}'; w.go(); assert w.go(7) == 0 and not w.abs.sent('POST', 'pathexists')


def test_a_token_without_rights_says_so(w, caplog):
    w.abs.fail = {('POST', 'pathexists'): 403}; caplog.set_level('INFO'); assert w.go() == 0 and w.go(7) == 0 and not w.abs.sent('DELETE'); x = [r.getMessage() for r in caplog.records if 'administrator' in r.getMessage()]; assert len(x) == 2   # one line a run


def test_the_review_entry_of_an_ebook_survives_the_check_of_the_audiobooks(w):  # F1114 closes what stands for e-books on this list
    w.abs.add('EB', 'z', 'Zed', disk=False)['isMissing'] = True; w.abs.users['eva'] = [{'mediaItemId': 'mz', 'progress': 0.5}]; w.go(); w.go(7); assert ('EB_z', 'progress') in w.review()
    q = A.rw_json(A.REVIEW_FILE); q.append({'key': 'EB_z', 'title': 'Zed', 'kind': 'asin', 'candidate': 'x', 'status': 'open'}); A.rw_json(A.REVIEW_FILE, q)
    A.review_revalidate698('AU', [copy.deepcopy(i) for i in w.abs.items.values() if i['libraryId'] == 'AU']); assert set(w.review()) == {('EB_z', 'progress')}
