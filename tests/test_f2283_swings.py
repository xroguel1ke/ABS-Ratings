"""F2283: two own rules that write one field against each other are stopped after three turns; everything that is no swing goes on."""
import json, os, sys, time
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, brake as B, ebook_meta as E, swings as S
K = 'lib_a'
N0, N1 = [{'name': 'Pern', 'sequence': None}], [{'name': 'Pern', 'sequence': '0'}]


class Sess:
    def __init__(self): self.writes = []
    def patch(self, url, json=None, **k): self.writes.append(json); return type('R', (), {'status_code': 200, 'text': ''})()
    def get(self, *a, **k): raise A.requests.exceptions.ConnectionError()


@pytest.fixture
def w(monkeypatch, tmp_path):
    class W: pass
    W = W(); W.s = Sess(); W.n = 0; W.md = {'title': 'Rescue Run', 'authors': [{'name': 'Anne McCaffrey'}], 'series': N0, 'publishedYear': '1991', 'genres': ['Fantasy'], 'language': 'English'}; mp = W.mp = monkeypatch
    for n, f in (('CHANGES_FILE', 'changes.jsonl'), ('PLANNED_FILE', 'planned.jsonl'), ('REVIEW_FILE', 'q.json')): mp.setattr(A, n, str(tmp_path / f))
    mp.setattr(A, 'SCRIPT_DIR', str(tmp_path)); mp.setattr(A, 'LIBRARY_IDS', ['other']); mp.setattr(A, 'spell_map790', lambda: {}); mp.setattr(A, 'abs_session', W.s); mp.setattr(A, 'DRY_RUN', False); mp.setattr(A, 'ONLY_ITEMS', []); mp.setattr(B, 'ON', False)
    W.dir = tmp_path; mp.setattr(E, '_PROGRAM1291', {'fp': 'one'})
    def run():
        """A new process: everything it knows comes from the files."""
        W.n += 1; mp.setattr(A, 'RUN_ID', f'r{W.n}')
        for n, e in (('_JOURNAL_LAST', {}), ('_UNDONE_VAL', {}), ('LAST_WRITTEN', {}), ('OUR_WRITTEN', set())): mp.setattr(A, n, e)
        S.reset(); B.RUN.reset()
    def go(source, new_run=True, **up):
        if new_run: run()
        n = len(W.s.writes); old = {f: W.md.get(f) for f in up}
        ok = A.abs_update('a', K, W.md['title'], up, {**W.md}, source)
        if len(W.s.writes) > n: W.md.update(W.s.writes[-1]['metadata']); return True
        assert not ok and {f: W.md.get(f) for f in up} == old; return False
    W.go, W.run = go, run; W.file = lambda: json.load(open(tmp_path / 'swings.json')) if (tmp_path / 'swings.json').exists() else {}
    yield W; S.reset()


def test_a_main_field_is_written_and_noted_and_only_the_seventh_turn_stops(w):
    for i in range(6): assert w.go(('folder_number', 'ebook_series732')[i % 2], series=(N1, N0)[i % 2])
    e = w.file()[f'{K}|series']; assert e['only noted'] and e['n'] == 3 and not B.held(K, 'ebook_series732')
    assert not w.go('folder_number', series=N1) and not w.go('folder_number', series=N1) and w.md['series'] == N0 and B.held(K, 'folder_number') and not (w.dir / 'q.json').exists()   # the present value stays
    e = w.file()[f'{K}|series']; assert not e.get('only noted') and e['by'] == 'ebook_series732' and e['wants'] == 'folder_number'
    assert w.go('series_fixed860', series=N1)   # a third rule is no part of it

def test_after_six_turns_the_better_proven_value_writes_once_more(w):
    """'Shatterpoint': the sub-series of franchise692 against the folder's."""
    for i in range(6): assert w.go(('series_merge', 'ebook_twin725')[i % 2], series=(N1, N0)[i % 2])
    assert w.go('series_merge', series=N1) and not w.go('ebook_twin725', series=N0) and w.md['series'] == N1


def test_a_new_version_forgets_everything(w):
    for i in range(6): w.go(('folder_number', 'ebook_series732')[i % 2], series=(N1, N0)[i % 2])
    for g, s in ((['War'], 'audible_meta'), (['Fantasy'], 'genre_series'), (['War'], 'audible_meta')): w.go(s, genres=g)
    assert not w.go('folder_number', series=N1) and not w.go('genre_series', genres=['Fantasy'])
    time.sleep(2.1); w.mp.setitem(E._PROGRAM1291, 'fp', 'two'); assert w.go('folder_number', series=N1) and list(w.file()) == ['_version'] and w.go('genre_series', genres=['Fantasy'])


def test_three_main_turns_go_on_whatever_the_proof(w):
    """'Lies Sleeping' 2016 / 2018, 'Elfenkönigin' #4 / #5: the newer rule was right."""
    for s, y in (('hardcover_meta', '2016'), ('year_origin851', '1991'), ('hardcover_meta', '2016'), ('year_origin851', '1991')): assert w.go(s, publishedYear=y)


def test_equal_proof_the_present_value_stays(w):
    for s, t in (('own', 'B'), ('audible_meta', 'Fantasy'), ('own', 'B')): assert w.go(s, publisher=t)
    assert not w.go('audible_meta', publisher='Fantasy') and w.md['publisher'] == 'B' and w.go('audible_meta', publisher='C')   # a value nobody wrote before is no swing


def test_the_later_step_of_one_run_has_the_last_word(w):
    a, b = ['Fantasy'], ['Fantasy', 'War']
    assert w.go('genre_series', genres=b) and w.go('audible_meta', genres=a) and w.go('genre_series', False, genres=b) and not w.go('audible_meta', genres=a) and w.md['genres'] == b
    S.reset(); w.run(); w.md['genres'] = a; A.CHANGES_FILE = str(w.dir / 'c2.jsonl')
    assert w.go('audible_meta', genres=b) and w.go('genre_series', genres=a) and w.go('audible_meta', genres=b) and w.go('genre_series', False, genres=a)   # the same run: written


@pytest.mark.parametrize('source, up', [('manual', {}), ('applied:x', {}), ('reapply:audible_meta', {}), ('user_decision:x', {})])
def test_yours_always_goes_and_begins_anew(w, source, up):
    for s, t in (('own', 'B'), ('audible_meta', 'Fantasy'), ('own', 'B')): w.go(s, publisher=t)
    assert w.go(source, publisher='Fantasy') and w.go('own', publisher='B')


def test_another_recording_is_a_new_reason(w):
    for s, t in (('own', 'B'), ('audible_meta', 'Fantasy'), ('own', 'B')): w.go(s, publisher=t)
    time.sleep(1.1); assert w.go('asin_search', asin='B000000001') and w.go('audible_meta', publisher='Fantasy')


def test_a_held_value_is_tried_again_after_a_week(w):
    for s, t in (('own', 'B'), ('audible_meta', 'Fantasy'), ('own', 'B')): w.go(s, publisher=t)
    assert not w.go('audible_meta', publisher='Fantasy'); d = w.file(); d[f'{K}|publisher']['since'] -= 8 * 86400; json.dump(d, open(w.dir / 'swings.json', 'w'))
    assert w.go('audible_meta', publisher='Fantasy') and w.file()[f'{K}|publisher']['tries'] == 1 and not w.go('own', publisher='B')   # the other rule still objects: the days begin again


def test_one_rule_that_changes_its_mind_and_old_turns_are_free(w):
    for t in ('B', 'Fantasy', 'B', 'Fantasy', 'B'): assert w.go('audible_meta', publisher=t)
    S.reset(); h = S.HIST; now = time.time()
    for i, (s, o, n) in enumerate((('x', 'a', 'b'), ('y', 'b', 'a'), ('x', 'a', 'b'))): S.note(A, K, 'publisher', s, o, n, now - 40 * 86400 + i, f'r{i}')
    assert not S.swing(A, K, 'publisher', 'y', 'b', 'a', now) and S.swing(A, K, 'publisher', 'y', 'b', 'a', now - 39 * 86400)


def test_title_and_subtitle_go_together_the_rest_is_written(w):
    for i in range(6): w.go(('own_title852', 'audible_meta')[i % 2], title=('B', 'Rescue Run')[i % 2])
    assert w.go('own_title852', title='B', subtitle='A Story of Pern Told Again', publisher='Macmillan') and w.md['title'] == 'Rescue Run' and not w.md.get('subtitle') and w.md['publisher'] == 'Macmillan'


def test_a_dry_run_says_the_same_and_keeps_nothing(w):
    for s, t in (('own', 'B'), ('audible_meta', 'Fantasy'), ('own', 'B')): w.go(s, publisher=t)
    w.run(); w.mp.setattr(A, 'DRY_RUN', True); assert not A.abs_update('a', K, 'B', {'publisher': 'Fantasy'}, dict(w.md), 'audible_meta') and list(w.file()) == ['_version']


def test_damaged_files_stop_nothing(w):
    (w.dir / 'swings.json').write_text('[1]'); (w.dir / 'changes.jsonl').write_text('{"field": "title", "key": "lib_a", "ts": "x"}\n{"field": "series", "key": "lib_a", "ts": "2026-12-01T00:00:00+00:00", "old": 3, "new": [4], "source": null}\n')
    assert w.go('own', publisher='B')
    w.mp.setattr(S, 'swing', lambda *a: 1 / 0); assert w.go('audible_meta', publisher='C')


def test_one_stopped_one_noted_in_the_same_write(w):
    for i in range(3): assert w.go(('ebook_series732', 'folder_number')[i % 2], series=(N1, N0)[i % 2], genres=(['War'], ['Fantasy'])[i % 2])
    w.md['genres'], w.md['series'] = ['War'], N1; w.run(); assert A.abs_update('a', K, 'Rescue Run', {'genres': ['Fantasy'], 'series': N0}, {**w.md}, 'folder_number')
    f = w.file(); assert f[f'{K}|series']['only noted'] and f[f'{K}|genres']['a'] == 'war' and w.s.writes[-1]['metadata'] == {'series': N0}   # both stand in the list
