"""F1565: the title, series and label rules of a new program version reach the finished e-books by themselves: once per version, newest first, in portions, without a request to Hardcover or a shop."""
import logging, os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abs_ratings as A, ebook_content as C, ebook_meta as E
from test_f828_review_package13 import _World, _it, _state

FIELDS, SERIES = E.fields_step733, E.series_step732


@pytest.fixture
def w(monkeypatch, tmp_path):
    its = [_it(i, f'Book {i}', 'Jane Doe') for i in 'abc']
    for n, (_, i) in enumerate(its): i['addedAt'] = n; i['media']['metadata'].update(language='English', genres=['Fantasy'], publishedYear='2000')
    W = _World(monkeypatch, tmp_path, its, {}); _state(tmp_path, 'abc'); monkeypatch.setattr(A, 'ONLY_ITEMS', None); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(C, 'MODE', 'off'); monkeypatch.setattr(C, 'night', lambda now=None: False)
    monkeypatch.setattr(E, '_PROGRAM1291', {'fp': 'one'}); monkeypatch.setattr(E, 'text_due829', lambda *a: False); monkeypatch.setattr(E, 'twins_waiting1092', lambda *a: False); monkeypatch.setattr(E, 'texts_pass940', lambda *a, **k: None); monkeypatch.setattr(A, 'embed_waits1330', lambda: False)
    monkeypatch.setattr(E, 'apple_raw1310', lambda *a, **k: None)  # the descriptions' own step, no shop is asked here
    W.seen = []; monkeypatch.setattr(E, 'fields_step733', lambda l, i, dry, st: W.seen.append(i['id'])); W.state = lambda: A.rw_json(str(tmp_path / 'state.json')); W.mp = monkeypatch
    W.go = lambda **k: (W.seen.clear(), W.run(**k))[0] or list(W.seen); return W


def test_once_per_program_version_the_newest_first(w):
    assert w.go() == ['c', 'b', 'a'] and not w.done and {s['rv'] for s in w.state().values()} == {'one'} and w.go() == []  # done: nobody asked Hardcover for them
    w.mp.setitem(E._PROGRAM1291, 'fp', 'two'); assert w.go() == ['c', 'b', 'a'] and w.go() == []


def test_not_in_quick_mode_not_for_one_book_not_unreadable(w):
    assert w.go(new_only=True) == []; w.mp.setattr(A, 'ONLY_ITEMS', ['L_a']); assert w.go() == []; w.mp.setattr(A, 'ONLY_ITEMS', None); w.mp.setitem(E._PROGRAM1291, 'fp', ''); assert w.go() == []


def test_a_test_run_notes_nothing(w): assert w.go(dry=True) == ['c', 'b', 'a'] and w.go() == ['c', 'b', 'a']


def test_a_book_of_this_run_is_not_judged_twice(w):
    s = w.state(); s['b']['t'] = 1; s['a']['sv'] = 1; A.rw_json(str(w.tmp / 'state.json'), s); w.its['b']['updatedAt'] = 5  # b is due, a in the sweep
    assert sorted(w.go()) == ['a', 'b', 'c'] and {x['rv'] for x in w.state().values()} == {'one'} and w.go() == []


def test_it_goes_on_where_it_stopped(w):
    w.mp.setattr(E, 'SECS1565', -1); assert w.go() == [] and not any('rv' in s for s in w.state().values()); w.mp.setattr(E, 'SECS1565', 60)
    w.mp.setattr(E, 'fields_step733', lambda l, i, dry, st: w.seen.append(i['id']) or (1 / 0 if i['id'] == 'b' else None)); assert w.go() == ['c', 'b', 'a'] and w.go() == ['b']  # only the one that failed
    w.mp.setattr(E, 'fields_step733', lambda l, i, dry, st: w.seen.append(i['id'])); assert w.go() == ['b'] and w.go() == []  # also when nothing else is due any more


def test_new_audiobooks_go_first(w):
    s = {str(n): {'t': 1} for n in range(120)}; rows = [_it(str(n), f'T{n}') for n in range(120)]; w.mp.setattr(E, 'audio_waiting799', lambda: True); E.A = A; assert E.rules_pass1565(rows, s, {}, False, {}) == 50 and sum('rv' in x for x in s.values()) == 50


def test_the_royal_ranger(w):
    """The finished book gets F1526's title; its number and the audiobook's work stay the passes' own. The series is judged from the listing, ABS is asked for the changed book alone."""
    w.its.clear(); asked = []
    for i, t, p in (('r', "Ranger's Apprentice 12: The Royal Ranger", '11 - The Royal Ranger - A New Beginning'), ('g', 'The Ruins of Gorlan', '01 - The Ruins of Gorlan')):
        x = _it(i, t, 'John Flanagan', path=f"/b/ebooks/John Flanagan/Ranger's Apprentice/{p}")[1]; x['media']['metadata'].update(language='English', genres=[], publishedYear='2013', seriesName=f"Ranger's Apprentice #{int(p[:2])}"); w.its[i] = x
    _state(w.tmp, 'rg'); full = lambda i: asked.append(i) or {'path': w.its[i]['path'], 'media': {'tags': [], 'metadata': {**w.its[i]['media']['metadata'], 'authors': [{'name': 'John Flanagan'}], 'series': [{'name': "Ranger's Apprentice", 'sequence': '11'}]}}}
    w.mp.setattr(E, 'full', full); w.mp.setattr(E, 'fields_step733', FIELDS); w.mp.setattr(E, 'series_step732', SERIES)
    for f in ('series_pass858', 'clean_titles_pass879', 'number_pass880', 'people_pass871', 'twin_pass1092', 'genre_pass985', 'fixed_series_pass860', 'own_titles852', 'year_pair_pass877', 'same_title_pass867'): w.mp.setattr(E, f, lambda *a, **k: None)
    w.mp.setattr(E.MF, 'run', lambda *a, **k: None); w.run(); up = [u for i, u in w.log if i == 'r' and 'title' in u]; assert [u['title'] for u in up] == ['The Royal Ranger: A New Beginning'] and 'g' not in asked and all(i == 'r' for i, _ in w.log)
    w.run(); assert not w.log


def test_the_look_at_the_series_asks_and_writes_nothing(w):
    w.mp.setattr(E, 'full', lambda i: 1 / 0); w.mp.setattr(E, 'series_fix732', lambda *a: ([('Good', '1')], ['x'])); E.A = A; it = _it('a', 'Emma', 'Jane Doe')[1]; it['media']['metadata']['seriesName'] = 'Goood #1'
    assert SERIES('L', it, {'by_title': {}, 'idx': {}, 'eb_counts': {}, 'only': ()}, False, {}, look=True) is True and not w.log


# ---- review
def lost(w, **md):
    """'The Lost Stories' in '11 - The Lost Stories', but #0.5 of its series: the folder's number is proposed at every look."""
    w.its.clear(); x = _it('s', 'The Lost Stories', 'John Flanagan', path="/b/ebooks/John Flanagan/Ranger's Apprentice/11 - The Lost Stories")[1]
    x['media']['metadata'].update({'language': 'English', 'genres': [], 'publishedYear': '2011', 'seriesName': "Ranger's Apprentice #0.5", **md}); w.its['s'] = x; E.A = A
    w.mp.setattr(E, 'full', lambda i: {'path': x['path'], 'media': {'tags': [], 'metadata': {**x['media']['metadata'], 'authors': [{'name': 'John Flanagan'}], 'series': [{'name': "Ranger's Apprentice", 'sequence': '0.5'}]}}})
    w.mp.setattr(E, 'fields_step733', FIELDS); w.mp.setattr(E, 'series_step732', SERIES); w.mp.setattr(E, '_AUDIO_BY750', {}); w.mp.setattr(A, 'MANUAL_FIELDS', {}); w.mp.setattr(A, 'OVERRIDES', {}); w.mp.setattr(A, 'USER_DROPS', {}); w.log = []
    go = lambda st: E.rules_pass1565([('L', x)], {'s': {'t': 1}}, {'by_title': {}, 'idx': {}, 'eb_counts': {}, 'only': ()}, False, st); return x['media']['metadata'], go


def test_a_refused_change_is_none(w, caplog):
    """abs_update answers True for what a guard took out: 'series number -> #11' stood in the log after every update, counted as a change, and the listing had the number."""
    caplog.set_level(logging.INFO); m, go = lost(w); st = {}; go(st); assert w.log and st == {'fields': 1, 'rules': 1} and m['seriesName'].endswith('#11') and "series number -> #11" in caplog.text  # written
    caplog.clear(); m, go = lost(w); st = {}; w.mp.setattr(A, 'abs_update', lambda *a, **k: True); go(st); assert not st and m['seriesName'].endswith('#0.5') and 'series number' not in caplog.text and ' 0 changed' in caplog.text


@pytest.mark.parametrize('how', ['field', 'journal', 'ignore'])
def test_your_own_value_stays(w, how):
    """Asked about every 90 days before, now after every program change."""
    _, go = lost(w); s = [{'name': "Ranger's Apprentice", 'sequence': '0.5'}]
    if how == 'field': w.mp.setattr(A, 'MANUAL_FIELDS', {'L_s': {'series': {}}})
    if how == 'journal': w.mp.setattr(A, 'journal_last', lambda k, f: {'source': 'applied:book-1', 'new': s} if f == 'series' else None)
    if how == 'ignore': w.mp.setattr(A, 'OVERRIDES', {'L_s': {'ignore': True}})
    go({}); assert not w.log


def test_no_file_is_read(w):
    """A French book: language751 asks the text; after an update 5,300 finished books must not wake the disks."""
    _, go = lost(w, language='fre'); got = []; w.mp.setattr(E, '_LANG751', {}); w.mp.setattr(A, 'abs_session', type('S', (), {'get': lambda s, u, **k: got.append(u) if u.endswith('/ebook') else 1 / 0})()); go({}); assert not got and not E._LANG751 and not E._QUIET1565['on']
    assert E.text_language751('s') == '' and got  # any other step still may


def test_a_book_that_always_fails_is_left_alone(w):
    """Else all passes over the library ran in every hourly run because of it."""
    w.mp.setattr(E, 'fields_step733', lambda l, i, dry, st: w.seen.append(i['id']) or (1 / 0 if i['id'] == 'b' else None)); assert [len(w.go()) for _ in range(4)] == [3, 1, 1, 0] and 'rx' not in w.state()['b']
    w.mp.setitem(E._PROGRAM1291, 'fp', 'two'); assert len(w.go()) == 3 and w.state()['b']['rx'] == ['two', 1]


def test_abs_down_is_no_fault_of_the_book(w):
    s = {str(n): {'t': 1} for n in range(20)}; rows = [_it(str(n), f'T{n}') for n in range(20)]; E.A = A
    def no(*a): raise A.requests.exceptions.ConnectionError()
    w.mp.setattr(E, 'fields_step733', no); assert E.rules_pass1565(rows, s, {}, False, {}) == 5 and all(x == {'t': 1} for x in s.values())  # 60 s for each


def test_the_sweep_judges_the_whole_series_too(w):
    s = w.state(); s['a']['sv'] = 1; A.rw_json(str(w.tmp / 'state.json'), s); seen = []; w.mp.setattr(E, 'series_step732', lambda l, i, c, dry, st, look=False: seen.append((i['id'], look)) or i['id'] == 'a'); w.go()
    assert sorted(seen) == [('a', False), ('a', True), ('b', True), ('c', True)]  # before: 'a' only when series_fix732 had something to say, and noted as judged


def test_the_brake_stops_a_faulty_rule(w):
    """500 titles changed by a rule of the new version: the limit, then nothing more, also under the next version."""
    B = A.BR; B.RUN.reset(); w.mp.setattr(B, 'ON', True); w.mp.setattr(A, 'journal_last', lambda k, f: None); w.mp.setattr(E, 'folder_mismatch', lambda it: ''); w.mp.setattr(E, 'series_step732', lambda *a: False); w.mp.setattr(E, 'fields_step733', FIELDS); w.mp.setattr(E, '_AUDIO_BY750', {}); E.A = A
    rows = [_it(str(n), f'T{n}') for n in range(500)]; by = {i['id']: i for _, i in rows}; got = []; w.mp.setattr(E, '_fields_all733', lambda t, *a, **k: ({} if t.endswith('!') else {'title': t + '!'}, ['x'])); B.note('L', [i for _, i in rows])
    w.mp.setattr(E, 'full', lambda i: {'media': {'tags': [], 'metadata': {**by[i]['media']['metadata'], 'authors': [{'name': 'Jane Doe'}], 'series': []}}})
    def update(i, k, t, up, old, src, written=None, **kw):
        if B.hold(A, k, t, {f: (old.get(f), v) for f, v in up.items()}, src): return False
        got.append(i); written.update(up); return True
    w.mp.setattr(A, 'abs_update', update); s = {i: {'t': 1} for i in by}; st = {}
    try:
        E.rules_pass1565(rows, s, {}, False, st); n = len(got); assert n == B.limit('title') == st['rules'] == 40 and not by['499']['media']['metadata']['title'].endswith('!')
        w.mp.setitem(E._PROGRAM1291, 'fp', 'two'); E.rules_pass1565(E.rules_due1565(rows, s), s, {}, False, {}); assert len(got) == n
    finally: B.RUN.reset()
