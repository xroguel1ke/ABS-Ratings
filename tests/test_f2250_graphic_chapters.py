"""F2250: chapters of the library Graphic Audio from Audible's list of the proven production. Lists and lengths are the real ones of 2026-12-26."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import abs_ratings as A, abs_undo, chapter_audio as CA, graphic_audio as G
from test_f1970_graphic_audio import w, GA, item, prod, R  # noqa: F401 (w: fixture)
K = f'{GA}_a'
SAINT = [3435.9, 3784.1, 3628.3, 3613.9, 3552.5]; NAMES = [f'Chapter {i}' for i in range(1, 6)]
DESERT = [('Opening Credits', 27.9), ('The Desert Prince: Part One', 42.0), ('Part 1', 3559.2), ('Part 2', 3940.8), ('Part 3', 4995.2), ('Part 4', 3683.5), ('Part 5', 4035.3), ('Part 6', 4716.0), ('The Desert Prince: Part Two', 42.0), ('Part 1', 47466.5), ('End Credits', 212.5)]
STEEL = [('Opening Credits', 40.0), ('Part 1', 73.0), ('Chapter 1', 3522.6), ('Chapter 2', 4209.6), ('Chapter 3', 3874.1), ('Chapter 4', 35436.3), ('End Credits', 115.1), ('Preview', 547.4)]


def audnex(rows):
    t, out = 0.0, []
    for n, l in rows: out.append({'title': n, 'startOffsetMs': round(t * 1000), 'lengthMs': round(l * 1000)}); t += l
    return {'chapters': out, 'brandIntroDurationMs': 3924, 'brandOutroDurationMs': 4945}


def marks(*x, end=0.0): return [{'id': i, 'start': s, 'end': (x[i + 1][0] if i + 1 < len(x) else end), 'title': t} for i, (s, t) in enumerate(x)]


@pytest.fixture
def g(w, monkeypatch):
    w.sent, w.code, w.jl = [], 200, {}
    def book(secs, rows, chs=(), asin='1648809715', title='The Armored Saint', **k):
        w.prods = [prod(asin, f'{title} [Dramatized Adaptation]', round(secs / 60), ('Myke Cole',))]; w.chs = {asin: audnex(rows)} if rows else {}
        w.its['a'] = item('a', f'{title} [Dramatized Adaptation]', secs / 60, ('Myke Cole',), meta={'asin': asin, **k.pop('meta', {})}, **k); w.its['a']['media'].update(duration=secs, chapters=list(chs), audioFiles=[{**(w.its['a']['media'].get('audioFiles') or [{}])[0], 'index': 1, 'duration': secs, 'chapters': list(chs)}])
    def post(s, url, json=None, **k):
        assert url == 'http://abs/api/items/a/chapters'; w.sent.append(json['chapters'])
        if w.code == 200: w.its['a']['media']['chapters'] = json['chapters']
        return R(code=w.code)
    monkeypatch.setattr(type(A.abs_session), 'post', post, raising=False); monkeypatch.setattr(A, 'journal_last', lambda k, f: w.jl.get((k, f)))
    monkeypatch.setattr(A, 'journal_change', lambda iid, key, title, f, old, new, source, *a, **k: w.jl.__setitem__((key, f), {'field': f, 'old': old, 'new': new, 'source': source})); monkeypatch.setattr(A, 'CH_BOOK1251', {}); monkeypatch.setattr(CA, 'audio_window_open', lambda now=None: False)  # never the clock of the test machine
    w.book, w.asks = book, lambda: sum('audnex' in u for u in w.asked); w.chapters = lambda: [(round(c['start'], 1), c['title']) for c in w.its['a']['media']['chapters']]; return w


def saint(g, **k): g.book(18005.498, list(zip(NAMES, SAINT)), **k)


def test_a_file_without_marks_gets_audibles_chapters_in_its_first_run(g):
    saint(g); g.run(only_new=True)  # the quick run after an import
    assert g.chapters() == [(0.0, 'Chapter 1'), (3432.0, 'Chapter 2'), (7216.1, 'Chapter 3'), (10844.4, 'Chapter 4'), (14458.3, 'Chapter 5')]  # without Audible's 3.9 s intro; the pauses of the real file end at 3432, 7217, 10845, 14458
    assert g.its['a']['media']['chapters'][-1]['end'] == 18005.498 and g.jl[(K, 'chapters')]['source'] == G.SRC
    g.run(); g.run(only_new=True); assert len(g.sent) == 1 and g.asks() == 1


def test_a_book_known_before_the_rule_is_done_without_being_due(g):
    saint(g); g.chs, keep = {}, g.chs; g.run(); assert not g.sent and g.state()['books'][K]['ch']['n'] == 0
    s = g.state(); s['books'][K].pop('ch'); A.rw_json(os.path.join(A.SCRIPT_DIR, G.FILE), s); g.chs = keep; g.run(); assert len(g.sent) == 1


def test_only_marks_hours_apart_go(g):
    many = marks((0, 'a'), (6000, 'b'), end=18005.498); saint(g, chs=many); g.run(); assert not g.sent and g.asks() == 0  # 2.5 h apart: the file's own chapters
    rows = [(f'Chapter {i}', 3600.0) for i in range(1, 13)]; g.its.clear(); g.book(43200.0, rows, chs=marks((0, 'x-1'), (14400, 'x-2'), (28800, 'x-3'), end=43200.0)); g.run(); assert len(g.sent) == 1 and len(g.chapters()) == 12
    g.its.clear(); g.jl.clear(); g.sent.clear(); os.remove(os.path.join(A.SCRIPT_DIR, G.FILE)); g.book(43200.0, [(f'Chapter {i}', 8640.0) for i in range(1, 6)], chs=marks((0, 'x-1'), (14400, 'x-2'), (28800, 'x-3'), end=43200.0)); g.run(); assert not g.sent  # 5 for 3: not clearly more


def test_one_long_chapter_and_credits_are_no_gain(g):
    g.book(30525.9, [('Opening Credits', 38.7), ('Pale Fallen Angel', 30150.4), ('End Credits', 129.0), ('Bonus Preview', 217.0)]); g.run(); assert not g.sent


def test_the_length_decides_and_the_loose_rule_does_not_count(g):
    g.book(47341.4, STEEL, asin='B09H8JGW86', title='Storm and Steel'); g.run(); assert not g.sent and 'length differs' in g.state()['books'][K]['ch']['why']  # Audible 8 min longer: another preview, other pauses between
    g.its.clear(); g.book(72685.6, DESERT, asin='B0BZ5JC2JJ', title='The Desert Prince'); g.run(); assert not g.sent and 'not exact enough' in g.state()['books'][K]['ch']['why']  # -35 s: every mark would be 28 s late


@pytest.mark.parametrize('how', ['lock_chapters', 'lock_all', 'ignore', 'other asin', 'yours', 'switched off', 'listed twice'])
def test_yours_and_locks(g, monkeypatch, how):
    saint(g, tags=[how] if how.startswith('lock') else ())
    if how == 'ignore': monkeypatch.setattr(A, 'OVERRIDES', {K: {'ignore': True}})
    if how == 'other asin': g.its['a']['media']['tags'] = ['lock_asin']; g.its['a']['media']['metadata']['asin'] = 'B0YOURS000'
    if how == 'yours': g.jl[(K, 'chapters')] = {'field': 'chapters', 'source': 'manual', 'old': [], 'new': []}
    if how == 'switched off': monkeypatch.setattr(A, 'MATCH_CHAPTERS', False)
    if how == 'listed twice': g.its['a']['media']['audioFiles'] = [{'ino': '1', 'metaTags': {}}] * 2
    g.run(); assert not g.sent and g.asks() == 0


def test_removed_or_changed_by_you_stays(g):
    saint(g); g.run(); g.its['a']['media']['chapters'] = []; g.run(); assert len(g.sent) == 1 and not g.its['a']['media']['chapters']
    os.remove(os.path.join(A.SCRIPT_DIR, G.FILE)); g.run(); assert len(g.sent) == 1  # also when the state is lost


def test_undone_is_not_written_again(g, monkeypatch):
    saint(g); monkeypatch.setattr(A, 'undone_chapters1251', lambda k, new: True); g.run(); g.run(); assert not g.sent and g.asks() == 1


def test_a_replaced_file_gets_its_own_times(g):
    saint(g); g.run(); g.its['a']['media']['duration'] = 18014.4; g.run()  # Audible's own file now, ABS still has the times of the old one
    assert len(g.sent) == 2 and g.chapters()[1] == (3435.9, 'Chapter 2'); g.run(); assert len(g.sent) == 2
    g.its['a']['media']['duration'] = 18100.0; g.run(); n = g.asks(); g.run(); assert len(g.sent) == 3 and g.asks() == n and g.chapters() == [(0.0, 'The Armored Saint')]  # nothing fits: the old times go; not asked every run
    g.its['a']['path'] = g.its['a']['relPath'] = 'renamed'; g.run(); assert len(g.sent) == 3
    g.its['a']['media']['duration'] = 18014.4; g.run(); assert len(g.sent) == 4 and g.chapters()[1] == (3435.9, 'Chapter 2')


def test_the_new_files_own_marks_when_audibles_do_not_fit(g):
    saint(g); g.run(); me = g.its['a']['media']; me['duration'] = 18100.0; me['audioFiles'][0].update(duration=18100.0, chapters=marks((0, 'One'), (9000, 'Two'), end=18100.0)); g.run()
    assert g.chapters() == [(0.0, 'One'), (9000, 'Two')]; n = g.asks(); g.run(); assert len(g.sent) == 2 and g.asks() == n


def test_a_replaced_file_without_proof_or_state(g):
    saint(g); g.run(); os.remove(os.path.join(A.SCRIPT_DIR, G.FILE)); g.its['a']['media']['duration'] = 18014.4; g.run(); assert len(g.sent) == 2 and g.chapters()[1] == (3435.9, 'Chapter 2')  # the state is lost: our list ends where the old file did
    g.prods = []; g.its['a']['media']['duration'] = 9000.0; g.its['a']['media']['metadata']['asin'] = ''; g.run(); assert g.state()['books'][K]['kind'] == 'none' and g.chapters() == [(0.0, g.its['a']['media']['metadata']['title'])]


def test_marks_the_file_does_not_have_are_yours(g):
    rows = [(f'Chapter {i}', 3600.0) for i in range(1, 13)]; g.book(43200.0, rows, chs=marks((0, 'x-1'), (14400, 'x-2'), (28800, 'x-3'), end=43200.0)); g.its['a']['media']['chapters'] = marks((0, 'Book One'), (13000, 'Book Two'), (30000, 'Book Three'), end=43200.0)
    g.run(); assert not g.sent and g.asks() == 0


def test_no_answer_and_a_refusal_come_again_soon(g, monkeypatch):
    saint(g); keep, g.chs = g.chs, {}; g.run(); g.run(); assert g.asks() == 1; t = time.time(); monkeypatch.setattr(G.time, 'time', lambda: t + 2.1 * 86400); g.chs = keep; g.code = 500; g.run(); assert len(g.sent) == 1 and not g.its['a']['media']['chapters']
    g.code = 200; g.run(); assert len(g.sent) == 2 and len(g.chapters()) == 5


def test_a_preview_run_writes_nothing(g, monkeypatch):
    saint(g); monkeypatch.setattr(A, 'DRY_RUN', True); r = []; g.run(report=r); assert not g.sent and "Audible's intro" in r[0]['ch']
