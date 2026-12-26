"""F1990 ff. (owner 2026-12-25): the year of an audiobook - first publication or release of the recording: kept both, switched both ways, e-books untouched."""
import copy, json, os, re, sys, time

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import abs_undo
import audio_year as AY
import brake as BR

AU, EB = 'AU', 'EB'


class R:
    def __init__(self, d, code=200): self.d, self.status_code, self.text, self.content = d, code, '', json.dumps(d).encode()
    def json(self): return json.loads(self.content)


class World:
    """A small ABS behind requests: abs_session and abs_undo go through it."""
    def __init__(self): self.books, self.patched, self.down, self.asked = {}, [], False, []
    def add(self, i, title, year, asin='', release='', text='', lib=AU, tags=(), reader='Dick Hill', dur=36000.0):
        self.books[i] = {'id': i, 'libraryId': lib, 'addedAt': 1, 'updatedAt': 5, 'path': f'/b/{i}', 'media': {'duration': dur if lib == AU else None, 'tags': list(tags), 'coverPath': '', 'metadata': {
            'title': title, 'authors': [{'name': 'Ann Author'}], 'authorName': 'Ann Author', 'narrators': [reader], 'narratorName': reader, 'publishedYear': year, 'asin': asin, 'description': text, 'seriesName': '', 'genres': []}}}
        if release: A.SOURCE_STATE[f'{lib}_{i}'] = {'aud': {'asin': asin, 'title_raw': title, 'narrators_raw': [reader], 'runtime_sec': int(dur), 'release': release}}
    def y(self, i): return self.books[i]['media']['metadata']['publishedYear']
    def all(self): return {i: self.y(i) for i in self.books}
    def request(self, method, url, **kw):
        self.asked.append((method, url)); assert url.startswith('http://abs/'), url  # nobody but ABS
        if self.down: raise A.requests.ConnectionError('down')
        if m := re.search(r'/libraries/(\w+)/items$', url): return R({'results': [b for b in self.books.values() if b['libraryId'] == m[1]]})
        if url.endswith('/batch/get'): return R({'libraryItems': [self.books[i] for i in kw['json']['libraryItemIds'] if i in self.books]})
        if url.endswith('/api/tasks'): return R({'tasks': []})
        m = re.search(r'/items/(\w+)(/media)?$', url); b = self.books[m[1]]
        if method.upper() == 'PATCH': self.patched.append((m[1], kw['json'])); b['media']['metadata'].update(kw['json'].get('metadata') or {})
        return R(b)


@pytest.fixture
def w(tmp_path, monkeypatch):
    f, W = str(tmp_path), World(); AY._S.clear(); AY.PLANNED.clear(); A.lists_forget951()
    for n, v in dict(SCRIPT_DIR=f, REPORT_DIR=f + '/reports', CHANGES_FILE=f + '/changes.jsonl', PLANNED_FILE=f + '/planned.jsonl', LAST_WRITTEN_FILE=f + '/last_written.json', ABS_URL='http://abs', LIBRARY_IDS=[AU], EBOOK_LIBRARY_IDS=[EB], DRY_RUN=False,
                     ONLY_ITEMS=[], AUDIOBOOK_YEAR='audio', RUN_ID='r1', SOURCE_STATE={}, LAST_WRITTEN={}, MANUAL_FIELDS={}, RUN_YEAR1866={}, OUR_WRITTEN=set(), RESTART_WAIT1049=(), scan_gate=lambda: None, wait_for_abs_scan=lambda *a, **k: None,
                     refresh_own_fingerprints=lambda: None, _YEAR_WRITES666={'_': True}).items(): monkeypatch.setattr(A, n, v)
    journal(monkeypatch, {})
    monkeypatch.setattr(A.requests.Session, 'request', lambda self, method, url, **kw: W.request(method, url, **kw)); monkeypatch.setattr(BR, 'hold', lambda *a: False)
    for n, v in dict(SCRIPT_DIR=f, CHANGES_FILE=f + '/changes.jsonl', UNDONE_FILE=f + '/undone.jsonl', LAST_WRITTEN_FILE=f + '/last_written.json').items(): monkeypatch.setattr(abs_undo, n, v)
    monkeypatch.setenv('ABS_URL', 'http://abs'); monkeypatch.setenv('API_TOKEN', 't'); W.dir = f; W.mp = monkeypatch
    W.add('dragon', 'The White Dragon', '1978', 'B1', '2008-06-17', '<p>Text.</p><p>© 1978 by Anne McCaffrey. ℗ 1993 Brilliance Audio, all rights reserved.</p>')
    W.add('plain', 'Plain', '1999', 'B2', '2015-03-01'); W.add('same', 'Same', '2020', 'B3', '2020-05-05'); W.add('noproof', 'No Proof', '1950')
    W.add('future', 'Future', '2016', 'B4', '2200-01-01'); W.add('early', 'Drama', '2021', 'B5', '2020-07-21'); W.add('locked', 'Locked', '1990', 'B6', '2010-01-01', tags=['lock_year'])
    W.add('ebook', 'Plain', '1999', lib=EB); return W


def journal(mp, last): mp.setattr(A, 'journal_last', lambda key, field: last.get((key, field)))


def again(w):
    """The next process: nothing in memory."""
    AY._S.clear(); A.lists_forget951()


def undo(w, *a): w.mp.setattr(sys, 'argv', ['abs_undo.py', *a, '--apply']); again(w); r = abs_undo.main(); again(w); return r


def lines(w): return [json.loads(x) for x in open(w.dir + '/changes.jsonl', encoding='utf-8')]


def test_both_ways_and_back(w):
    was = w.all(); assert AY.switch(A) is None
    assert w.all() == {**was, 'dragon': '1993', 'plain': '2015', 'locked': '2010'}  # the (P) year before the shop's date; no year to come, none before the book, e-books stay
    assert {(e['field'], e['source']) for e in lines(w)} == {('year_shown', 'year_switch')} and all(list(p['metadata']) == ['publishedYear'] for _, p in w.patched)
    n = len(w.patched); again(w); AY.switch(A); assert len(w.patched) == n  # twice: nothing
    A.AUDIOBOOK_YEAR = 'book'; again(w); AY.switch(A); assert w.all() == was; n = len(w.patched); again(w); AY.switch(A); assert len(w.patched) == n
    A.AUDIOBOOK_YEAR = 'audio'; again(w); AY.switch(A); assert w.y('dragon') == '1993' and w.y('plain') == '2015'
    rep = open(w.dir + '/reports/year_audio.tsv', encoding='utf-8').read(); assert all(x in rep for x in ('No Proof', 'still to come', 'before the first publication'))
    assert not [u for m, u in w.asked if 'abs/' not in u]


def test_rules_and_twin_see_the_book_year(w):
    import ebook_meta as E
    AY.switch(A); again(w); w.mp.setattr(E, 'A', A)
    it = {i['id']: i for i in A.abs_session.get('http://abs/api/libraries/AU/items').json()['results']}; assert it['plain']['media']['metadata']['publishedYear'] == '1999' and AY.raw_year(it['plain']) == '2015'
    assert A.abs_session.get('http://abs/api/items/plain', params={'expanded': 1}).json()['media']['metadata']['publishedYear'] == '1999'
    assert A.abs_session.post('http://abs/api/items/batch/get', json={'libraryItemIds': ['dragon']}).json()['libraryItems'][0]['media']['metadata']['publishedYear'] == '1978'
    au, eb = (E.items(l) for l in (AU, EB)); assert {i['media']['metadata']['publishedYear'] for i in au + eb if i['media']['metadata']['title'] == 'Plain'} == {'1999'}  # the pair does not differ


def test_first_publication_is_improved_behind_it(w):
    AY.switch(A); again(w); it = A.abs_session.get('http://abs/api/items/plain').json()
    assert A.abs_update('plain', 'AU_plain', 'Plain', {'publishedYear': '1998'}, it['media']['metadata'], 'year_wikidata')
    e = [x for x in lines(w) if x['field'] == 'publishedYear'][-1]; assert (e['old'], e['new']) == ('1999', '1998') and w.y('plain') == '2015'
    again(w); assert AY.years(w.dir, 'AU_plain')['book'] == '1998'; A.AUDIOBOOK_YEAR = 'book'; AY.switch(A); assert w.y('plain') == '1998'


def test_failed_write_changes_nothing(w):
    AY.switch(A); it = A.abs_session.get('http://abs/api/items/plain').json(); real = w.request
    w.request = lambda m, u, **k: R({}, 500) if m.upper() == 'PATCH' else real(m, u, **k)
    assert not A.abs_update('plain', 'AU_plain', 'Plain', {'publishedYear': '1998'}, it['media']['metadata'], 'year_wikidata'); again(w); assert AY.years(w.dir, 'AU_plain')['book'] == '1999'


def test_new_book_at_import(w):
    AY.run(A); assert not w.patched  # the stock is only noted
    w.add('new', 'New', '2001', 'B9', '2012-02-02'); w.add('late', 'Late', '2001'); again(w); AY.run(A, ['AU_new', 'AU_late']); assert w.y('new') == '2012' and w.y('late') == '2001' and w.y('plain') == '1999'
    A.SOURCE_STATE['AU_late'] = {'aud': {'asin': 'B10', 'narrators_raw': ['Dick Hill'], 'runtime_sec': 36000, 'release': '2013-01-01'}}; w.books['late']['media']['metadata']['asin'] = 'B10'
    again(w); AY.run(A); assert w.y('late') == '2013' and w.y('plain') == '1999'; n = len(w.patched); again(w); AY.run(A); assert len(w.patched) == n  # its proof came a run later


def test_switch_on_book_is_as_before(w):
    A.AUDIOBOOK_YEAR = 'book'; AY.run(A); w.add('new', 'New', '2001', 'B9', '2012-02-02'); again(w); AY.run(A, ['AU_new']); AY.switch(A); assert not w.patched
    A.abs_update('plain', 'AU_plain', 'Plain', {'publishedYear': '1998'}, {'publishedYear': '1999'}, 'year_wikidata'); assert w.y('plain') == '1998'
    assert AY.years(w.dir, 'AU_plain')['audio'] == '2015'  # kept all the same


def test_hand_set_year_stays(w):
    AY.switch(A); w.books['plain']['media']['metadata']['publishedYear'] = '1987'; w.books['same']['media']['metadata']['publishedYear'] = '1986'
    again(w); it = A.abs_session.get('http://abs/api/items/plain').json(); assert it['media']['metadata']['publishedYear'] == '1987' and A.user_year666('AU_plain', '1987')
    A.abs_update('plain', 'AU_plain', 'Plain', {'publishedYear': '1998'}, it['media']['metadata'], 'year_wikidata'); assert w.y('plain') == '1987'
    for y in ('audio', 'book', 'audio'): A.AUDIOBOOK_YEAR = y; again(w); AY.run(A); AY.switch(A); assert w.y('plain') == '1987' and w.y('same') == '1986'
    assert AY.years(w.dir, 'AU_plain')['book'] == '1999'  # not lost


def test_hand_set_before_the_switch(w):
    """Owner 2026-12-25: a lock and a year set by hand up to now protect the first publication; the release is shown all the same."""
    A.MANUAL_FIELDS['AU_plain'] = {'publishedYear': {'value': '1999'}}; A._YEAR_WRITES666['dragon'] = [('2026-11-30', '1978', True)]; was = w.all()
    for _ in range(2):
        A.AUDIOBOOK_YEAR = 'audio'; again(w); AY.switch(A); assert (w.y('plain'), w.y('dragon'), w.y('locked')) == ('2015', '1993', '2010'); n = len(w.patched); again(w); AY.switch(A); AY.run(A); assert len(w.patched) == n
        it = A.abs_session.get('http://abs/api/items/dragon').json(); assert it['media']['metadata']['publishedYear'] == '1978' and A.user_year666('AU_dragon', '1978')  # the rules still see a year of yours
        A.AUDIOBOOK_YEAR = 'book'; again(w); AY.switch(A); assert w.all() == was; n = len(w.patched); again(w); AY.switch(A); AY.run(A); assert len(w.patched) == n
    assert w.books['locked']['media']['tags'] == ['lock_year']


def test_typed_in_abs_before_and_after_the_switch(w):
    A.AUDIOBOOK_YEAR = 'book'; AY.run(A); w.books['plain']['media']['metadata']['publishedYear'] = '1987'; again(w); A.AUDIOBOOK_YEAR = 'audio'; AY.switch(A); assert w.y('plain') == '2015'  # typed over the first publication
    w.books['plain']['media']['metadata']['publishedYear'] = '1988'; w.books['locked']['media']['metadata']['publishedYear'] = '1989'; again(w); AY.run(A)
    for y in ('book', 'audio'): A.AUDIOBOOK_YEAR = y; again(w); AY.switch(A); assert (w.y('plain'), w.y('locked')) == ('1988', '1989')
    e = AY._entry(w.dir, 'AU_plain'); assert (e['b'], e['h']) == ('1987', '1988')


def test_the_whole_book_locked(w):
    w.books['plain']['media']['tags'] = ['lock_all']; w.mp.setattr(A, 'OVERRIDES', {'AU_dragon': {'ignore': True}}); was = w.all(); AY.switch(A); assert w.all() == {**was, 'locked': '2010'}


def replaced(w, i, asin, year, dur, release=''):
    """The chain put another recording under the same entry; ABS read the year of its tags."""
    b = w.books[i]['media']; b['duration'] = dur; b['metadata'].update(publishedYear=year, asin=asin)
    if release: A.SOURCE_STATE[f'AU_{i}'] = {'aud': {'asin': asin, 'title_raw': b['metadata']['title'], 'narrators_raw': ['Dick Hill'], 'runtime_sec': int(dur), 'release': release}}
    again(w)


@pytest.mark.parametrize('i', ['plain', 'locked', 'same'])
def test_a_replaced_file_brings_no_typed_year(w, i):
    AY.switch(A); b = AY.years(w.dir, f'AU_{i}')['book']; replaced(w, i, 'C1', '2006', 30000.0)  # not matched yet
    if i != 'same': assert A.abs_session.get(f'http://abs/api/items/{i}').json()['media']['metadata']['publishedYear'] == b  # no rule sees the tag
    AY.run(A); assert not AY.years(w.dir, f'AU_{i}')['hand'] and w.y(i) == (b if i != 'same' else '2006')
    replaced(w, i, 'C1', w.y(i), 30000.0, '2022-01-01'); AY.run(A); assert w.y(i) == '2022'; n = len(w.patched); again(w); AY.run(A); assert len(w.patched) == n


def test_replaced_before_the_stock_was_changed(w):
    AY.run(A); w.add('new', 'New', '2001', 'B9', '2012-02-02'); again(w); AY.run(A, ['AU_new']); assert w.y('new') == '2012'
    replaced(w, 'new', 'C1', '2003', 30000.0); AY.run(A); assert w.y('new') == '2001'; replaced(w, 'new', 'C1', '2001', 30000.0, '2020-01-01'); AY.run(A); assert w.y('new') == '2020' and w.y('plain') == '1999'


def test_typed_year_survives_a_replaced_file(w):
    AY.switch(A); w.books['plain']['media']['metadata']['publishedYear'] = '1987'; again(w); AY.run(A); replaced(w, 'plain', 'C1', '2006', 30000.0); AY.run(A); assert w.y('plain') == '1987' and AY.years(w.dir, 'AU_plain')['book'] == '1999'


def test_an_embed_is_no_replaced_file(w):
    AY.switch(A); w.books['plain']['media'].update(size=5); w.books['plain']['media']['metadata']['publishedYear'] = '1987'; again(w); AY.run(A); assert w.y('plain') == '1987'


def test_a_year_shown_before_is_none_of_yours(w):
    AY.switch(A); A.SOURCE_STATE['AU_plain']['aud']['release'] = '2014-01-01'; again(w); AY.run(A); assert w.y('plain') == '2014'  # Audible corrected its date
    w.books['plain']['media']['metadata']['publishedYear'] = '2015'; again(w); AY.run(A); assert w.y('plain') == '2014'  # a scan read the embedded file


def test_file_embedded_with_the_release_after_switching_back(w):
    AY.switch(A); A.AUDIOBOOK_YEAR = 'book'; again(w); AY.switch(A); w.books['plain']['media']['metadata']['publishedYear'] = '2015'; again(w)
    assert {i['media']['metadata']['publishedYear'] for i in A.abs_session.get('http://abs/api/libraries/AU/items').json()['results'] if i['id'] == 'plain'} == {'1999'}  # else the e-book takes it over
    AY.run(A); assert w.y('plain') == '1999'


def test_undo_of_a_year_typed_on_the_book_page(w):
    AY.switch(A); A.RUN_ID = 'r3'; again(w); old = AY.hand(w.dir, 'AU_plain', '1987'); assert old and A.abs_update('plain', 'AU_plain', 'Plain', {'publishedYear': '1987'}, {'publishedYear': '1999'}, 'applied:book-1') and w.y('plain') == '1987'
    assert undo(w, '--run', 'r3') == 0; AY.run(A); assert w.y('plain') == '2015' and AY.years(w.dir, 'AU_plain')['book'] == '1999'


def test_book_page_with_the_switch_on_book(w):
    A.AUDIOBOOK_YEAR = 'book'; AY.run(A); again(w); AY.hand(w.dir, 'AU_plain', '1998', False); A.abs_update('plain', 'AU_plain', 'Plain', {'publishedYear': '1998'}, {'publishedYear': '1999'}, 'applied:book-1'); again(w); AY.run(A)
    A.AUDIOBOOK_YEAR = 'audio'; AY.switch(A); assert w.y('plain') == '2015'; A.AUDIOBOOK_YEAR = 'book'; again(w); AY.switch(A); assert w.y('plain') == '1998'


def test_a_scan_of_abs_brings_the_file_year_back(w):
    A.LAST_WRITTEN['AU_plain'] = {'publishedYear': {'ours': '1999', 'old': '2003'}}; AY.switch(A)
    A.abs_update('plain', 'AU_plain', 'Plain', {'publishedYear': '1998'}, {'publishedYear': '1999'}, 'year_wikidata')
    for y in ('1998', '1999', '2003', ''): w.books['plain']['media']['metadata']['publishedYear'] = y; again(w); AY.run(A); assert w.y('plain') == '2015', y


def test_undo(w):
    was = w.all(); AY.switch(A); assert undo(w, '--run', 'r1') == 0 and w.all() == was
    AY.run(A); assert w.all() == was; A.RUN_ID = 'r2'; AY.switch(A); assert w.y('plain') == '2015'  # a whole run undone: pressed again it works
    assert undo(w, '--item', 'plain') in (0, 2) and w.y('plain') == '1999'; AY.switch(A); assert w.y('plain') == '1999' and w.y('dragon') == '1993'  # one book undone: decided


def test_undo_of_the_book_year(w):
    AY.switch(A); A.RUN_ID = 'r2'; again(w); A.abs_update('plain', 'AU_plain', 'Plain', {'publishedYear': '1998'}, {'publishedYear': '1999'}, 'year_wikidata')
    assert undo(w, '--run', 'r2') == 0 and w.y('plain') == '2015' and AY.years(w.dir, 'AU_plain')['book'] == '1999'


@pytest.mark.parametrize('kind', ['main', 'both', 'broken', 'all broken'])
def test_store_lost(w, kind):
    was = w.all(); AY.switch(A); shown = w.all()
    for p in AY._paths(w.dir)[:2 if kind in ('both', 'all broken') else 1]: open(p, 'w').write('{"AU_pl') if 'broken' in kind else os.remove(p)
    again(w); assert A.abs_session.get('http://abs/api/items/plain').json()['media']['metadata']['publishedYear'] == '1999'
    AY.run(A); assert w.all() == shown; A.AUDIOBOOK_YEAR = 'book'; again(w); AY.switch(A); assert w.all() == was


def test_outage_and_restart(w):
    was = w.all(); w.down = True; AY.switch(A); assert 'a library could not be read' in A.TASK_FAILED and w.all() == was; A.TASK_FAILED.clear()
    w.down, real = False, w.request
    def dies(m, u, **k):  # ABS goes away after the first write
        if m.upper() == 'PATCH' and w.patched: raise A.requests.ConnectionError('x')
        return real(m, u, **k)
    w.request = dies; again(w); AY.switch(A); assert sum(w.all()[i] != was[i] for i in was) == 1
    w.request = real; again(w); assert {i['media']['metadata']['publishedYear'] for i in A.abs_session.get('http://abs/api/libraries/AU/items').json()['results'] if i['id'] in ('plain', 'dragon')} == {'1999', '1978'}
    AY.switch(A); assert w.y('plain') == '2015' and w.y('dragon') == '1993'


def test_answer_of_audible_gone(w):
    AY.switch(A); A.SOURCE_STATE.clear(); again(w); AY.run(A); AY.switch(A); assert w.y('plain') == '2015'


def test_killed_between_store_and_abs(w):
    """The store says 'shown', ABS has the book year still."""
    AY.collect(A, AY._listing(A)[0], True); AY._entry(w.dir, 'AU_plain')['s'] = '2015'; AY.save(w.dir); again(w)
    assert A.abs_session.get('http://abs/api/items/plain').json()['media']['metadata']['publishedYear'] == '1999'; AY.run(A); assert w.y('plain') == '2015'


def test_test_run_writes_nothing_and_can_be_applied(w):
    A.DRY_RUN = True; AY.switch(A); assert not w.patched and not os.path.exists(w.dir + '/' + AY.FILE)
    plan = [json.loads(x) for x in open(w.dir + '/planned.jsonl', encoding='utf-8')]; assert {(e['item'], e['old'], e['new']) for e in plan} == {('plain', '1999', '2015'), ('dragon', '1978', '1993'), ('locked', '1990', '2010')}
    A.DRY_RUN = False; again(w)
    for e in plan: assert AY.apply(A, e['key'], A.abs_session.get(f"http://abs/api/items/{e['item']}").json(), e, 'applied:r1') == 'applied'
    assert w.y('plain') == '2015'; again(w); assert AY.apply(A, plan[0]['key'], A.abs_session.get(f"http://abs/api/items/{plan[0]['item']}").json(), plan[0], 'applied:r1') == 'conflict'


def test_brake_lets_exactly_this_through(monkeypatch):
    seen = []; monkeypatch.setattr(BR, 'begin', lambda A_: seen.append(1)); monkeypatch.setattr(A, 'journal_last', lambda *a: {}); monkeypatch.setattr(BR, 'ON', True); monkeypatch.setattr(BR, '_new', lambda k: False)
    assert not BR.hold(A, 'AU_x', 't', {'year_shown': ('1999', '2015')}, 'year_switch') and not seen
    BR.hold(A, 'AU_x', 't', {'year_shown': ('1999', '2015'), 'title': ('a', 'b')}, 'year_switch'); assert len(seen) == 1  # anything else is counted
    BR.hold(A, 'AU_x', 't', {'year_shown': ('1999', '2015')}, 'year_audio'); assert len(seen) == 2


@pytest.mark.parametrize('text, release, book, want', [('(P)2003 Penguin Audiobooks', '2012-06-14', '1982', ('2003', 'recording')), ('℗ 1993 Brilliance', '2008-01-01', '1978', ('1993', 'recording')), ('Produktion: Hessischer Rundfunk 2005', '2023-01-01', '2004', ('2005', 'recording')),
    ('Read by William Dufris (p) 2006 Tantor', '2014-11-27', '2005', ('2014', 'audible')), ('©2023 Wizards', '2009-10-07', '2009', ('2009', 'audible')), ('(P)2016 A (P)2018 B', '2020-01-01', '2000', ('2020', 'audible')), ('(P)2019', '2012-01-01', '2000', ('2012', 'audible')),
    ('(P)1970', '2012-01-01', '1980', ('2012', 'audible')), ('', '1980-01-01', '1950', ('', '')), ('', '', '1950', ('', '')), ('', time.strftime('%Y') + '-12-32', '1950', ('', ''))])
def test_proof(w, text, release, book, want):
    w.add('x', 'X', book, 'B7', release, text); assert AY.proof(A, w.books['x'], (A.SOURCE_STATE.get('AU_x') or {}).get('aud'), book)[:2] == want


def test_proof_needs_this_recording(w):
    w.add('x', 'X', '1990', 'B7', '2012-01-01'); rec = A.SOURCE_STATE['AU_x']['aud']; it = w.books['x']; ok = lambda **k: AY.proof(A, it, {**rec, **k}, '1990')[0]
    assert ok() == '2012' and ok(narrators_raw=['Jo Other']) == '2012' and not ok(narrators_raw=['Jo Other'], runtime_sec=20000) and not ok(asin='B8')
    it['media']['metadata']['asin'] = ''; assert ok() == '2012' and not ok(runtime_sec=33000) and not ok(title_raw='Another') and not ok(narrators_raw=['Jo Other'])


def test_offer_of_another_source(w):
    AY.run(A); w.add('ga', 'Mistborn', '2006', 'B8', '2020-01-01'); assert not AY.offer(A, 'AU_ga', '2200') and not AY.offer(A, 'AU_ga', None) and AY.offer(A, 'AU_ga', 2014, 'graphicaudio.net')
    again(w); AY.run(A, ['AU_ga']); assert w.y('ga') == '2014'; again(w); AY.run(A); assert w.y('ga') == '2014' and AY.years(w.dir, 'AU_ga')['audio_source'] == AY.SOURCES['given']


def test_a_file_is_not_written_again_for_the_year():
    import embed_new as EN
    assert 'publishedYear' not in EN.AGAIN_FIELDS and AY.FIELD not in EN.AGAIN_FIELDS


def test_settings_page_and_button(monkeypatch):
    os.environ.setdefault('CONFIG_DIR', '/tmp/f1990cfg')
    from webui import app as W, core
    started, saved, st = [], [], {'AUDIOBOOK_YEAR': 'book', 'ABS_URL': 'x', 'API_TOKEN': 'x'}
    monkeypatch.setattr(core, 'load_settings', lambda: dict(st)); monkeypatch.setattr(core, 'save_settings', lambda s, force=False: saved.append(s['AUDIOBOOK_YEAR']))
    monkeypatch.setattr(core.RUNNER, 'start', lambda *a, **k: started.append((a, k)) or ('r1', None)); monkeypatch.setattr(core.RUNNER, 'running', lambda: False)
    c = W.app.test_client()
    with c.session_transaction() as s: s['auth'] = True; s['csrf'] = 't'
    W.app.config['TESTING'] = True; h = {'X-CSRF-Token': 't', 'X-CSRF': 't'}
    assert core.DEFAULTS['AUDIOBOOK_YEAR'] == 'book' and 'AUDIOBOOK_YEAR' in core.RUN_OVERRIDABLE and 'AUDIOBOOK_YEAR' in core.SCRIPT_KEYS
    r = c.post('/years/change', data={'year': 'audio', 'csrf': 't', 'csrf_token': 't'}, headers=h); assert r.status_code == 302 and saved == ['audio'] and started[0][1]['run_settings'] == {'YEARS_NOW': True, 'AUDIOBOOK_YEAR': 'audio', 'ABS_BACKUP': False}
    c.post('/years/change', data={'year': 'audio', 'dry': 'on', 'csrf': 't', 'csrf_token': 't'}, headers=h); assert saved == ['audio'] and started[1][1]['dry_run'] is True
    c.post('/years/change', data={'year': 'x', 'csrf': 't', 'csrf_token': 't'}, headers=h); assert started[2][1]['run_settings']['AUDIOBOOK_YEAR'] == 'book'


def test_stop_button_in_the_middle(w):
    """SIGTERM while a write is under way: it ends, the store is saved, the next start does the rest."""
    import signal
    was, real = w.all(), w.request
    for i in range(130): w.add(f'z{i}', f'Z {i}', '1999', f'Z{i}', '2015-03-01')
    was = w.all()
    def stops(m, u, **k):
        if m.upper() == 'PATCH' and len(w.patched) == 20: os.kill(os.getpid(), signal.SIGTERM)
        return real(m, u, **k)
    before = signal.getsignal(signal.SIGTERM); w.request = stops; A.TASK_FAILED.clear(); assert AY.switch(A) == 'stopped' and not A.TASK_FAILED and signal.getsignal(signal.SIGTERM) == before
    n = sum(w.all()[i] != was[i] for i in was); assert 20 <= n < 130; w.request = real; again(w)
    assert {i['media']['metadata']['publishedYear'] for i in A.abs_session.get('http://abs/api/libraries/AU/items').json()['results'] if i['id'].startswith('z')} == {'1999'}
    AY.switch(A); assert sum(w.all()[i] != was[i] for i in was) == 133; A.AUDIOBOOK_YEAR = 'book'; again(w); AY.switch(A); assert w.all() == was


def test_first_publication_that_is_the_release_year(w):
    A.AUDIOBOOK_YEAR = 'book'; AY.run(A); w.books['plain']['media']['metadata']['publishedYear'] = '2015'; again(w); AY.run(A)  # typed in ABS while it showed the first publication
    A.AUDIOBOOK_YEAR = 'audio'; again(w); AY.switch(A); A.AUDIOBOOK_YEAR = 'book'; again(w); AY.switch(A); assert w.y('plain') == '2015'


def test_killed_after_a_rule_wrote(w):
    A.AUDIOBOOK_YEAR = 'book'; AY.run(A); again(w); A.LAST_WRITTEN['AU_plain'] = {}; w.books['plain']['media']['metadata']['publishedYear'] = '2003'; journal(w.mp, {('AU_plain', 'publishedYear'): {'source': 'year_wikidata', 'new': '2003'}})
    AY._entry(w.dir, 'AU_plain')['was'] = ['2003']; AY.run(A); assert AY.years(w.dir, 'AU_plain')['book'] == '2003'  # the journal is the truth, the store was not saved


def test_library_this_server_does_not_have(w, caplog, monkeypatch):
    """A library in the settings that ABS does not know (404) is a warning like in the other steps, an outage stays an error; both times the run counts as not complete."""
    monkeypatch.setattr(A, 'LIBRARY_IDS', ['gone']); real = A.abs_session.get
    monkeypatch.setattr(A.abs_session, 'get', lambda u, **k: R({}, 404) if '/libraries/gone/' in u else real(u, **k), raising=False)
    A.TASK_FAILED.clear(); caplog.clear(); assert AY._listing(A) == ([], False)
    assert 'a library could not be read' in A.TASK_FAILED and [r.levelname for r in caplog.records if 'HTTP 404' in r.getMessage()] == ['WARNING']
    monkeypatch.setattr(A.abs_session, 'get', lambda u, **k: R({}, 500), raising=False); caplog.clear(); AY._listing(A)
    assert [r.levelname for r in caplog.records if 'HTTP 500' in r.getMessage()] == ['ERROR']; A.TASK_FAILED.clear()


def test_f2033_a_drama_before_the_printed_book(w, monkeypatch):
    """'Doctor Aphra' (recording 2020, script printed 2021): two or more editions of Hardcover in the recording's year lift the guard; one is a stray one, none a slip of the shop ('Der Augensammler')."""
    monkeypatch.setattr(A, 'HC_CACHE', {'AU_early': {'ey': [2020, 2021, 2021]}}, raising=False); AY.switch(A); assert w.y('early') == '2021'
    A.HC_CACHE['AU_early'] = {'ey': [2020, 2020, 2021]}; again(w); AY.run(A); again(w); AY.switch(A); assert w.y('early') == '2020'
    n = len(w.patched); again(w); AY.switch(A); AY.run(A); assert len(w.patched) == n
    A.HC_CACHE.clear(); again(w); AY.switch(A); assert w.y('early') == '2020' and len(w.patched) == n  # the kept answer is away: nothing goes back
    assert AY.years(w.dir, 'AU_early')['book'] == '2021'  # the first publication stays kept
    A.AUDIOBOOK_YEAR = 'book'; again(w); AY.switch(A); assert w.y('early') == '2021'


def test_f2033_what_is_no_proof(w, monkeypatch):
    """Second review: two shop editions with the slip's date beside more printed ones; a match for the rating only; a record that was another book."""
    monkeypatch.setattr(A, 'HC_CACHE', {'AU_early': {'id': 7, 'ey': [2020, 2020, 2021, 2021, 2021]}}, raising=False); monkeypatch.setattr(A, 'HC_WRONG849', {}, raising=False); show = lambda: (again(w), AY.switch(A), w.y('early'))[-1]
    good = {'id': 7, 'ey': [2020, 2020, 2021]}; assert show() == '2021'
    A.HC_CACHE['AU_early'] = {**good, 'ro': 1}; assert show() == '2021'
    A.HC_CACHE['AU_early'] = good; assert show() == '2020'
    A.HC_CACHE['AU_early'] = {'id': 8}; assert show() == '2021'  # another book, no years known
    A.HC_CACHE['AU_early'] = good; assert show() == '2020'; A.HC_CACHE.clear(); A.HC_WRONG849['AU_early'] = {'9': {}}; assert show() == '2020'  # another record was wrong, ours is only away
    A.HC_WRONG849['AU_early'] = {'7': {}}; assert show() == '2021'


def test_f2033_a_lost_store(w, monkeypatch):
    """Second review: the store is rebuilt from the journal while Hardcover's answer is away: nothing goes back, a write of the book year neither."""
    monkeypatch.setattr(A, 'HC_CACHE', {'AU_early': {'id': 7, 'ey': [2020, 2020, 2021]}}, raising=False); AY.switch(A); assert w.y('early') == '2020'; n = len(w.patched)
    [os.remove(p) for p in AY._paths(w.dir)]; A.HC_CACHE.clear(); again(w); assert AY.store(w.dir)['AU_early']['first'] == '2020'
    AY.switch(A); assert w.y('early') == '2020' and len(w.patched) == n
