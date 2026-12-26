"""F2260 - F2263: the library Graphic Audio: failed covers again, own figures of the self-check (with Manga), the pauses of the file at night, the report file."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import abs_ratings as A, chapter_audio as CA, graphic_audio as G, new_books as NB
from webui import core
from test_f1970_graphic_audio import w, soul, pic, item, prod, GA, R  # noqa: F401 (w: fixture)
from test_f2250_graphic_chapters import g, audnex, STEEL, DESERT, K  # noqa: F401 (g: fixture)
import test_f900_new_books as F9
from test_f900_new_books import T0, H
KA = f'{GA}_a'
E_ = lambda w: w.state()['books'][KA]
DAY = 86400


@pytest.fixture
def clock(monkeypatch):
    c = {'t': time.time()}; monkeypatch.setattr(G.time, 'time', lambda: c['t']); return c


# ---------------------------------------------------------------- F2260: covers
def test_a_failed_download_is_tried_in_the_next_runs(w, clock):
    soul(w); w.cover['a'] = pic(5); w.down.add('media-amazon'); w.run(); assert not w.covers and E_(w)['cr'] | {'ts': 0} | {'pic': ''} == {'n': 1, 'ts': 0, 'replace': True, 'cover': '/c', 'pic': ''}
    n = len(w.wrote); clock['t'] += 3600; w.run(only_new=True); assert E_(w)['cr']['n'] == 2  # the quick run of the web UI takes it, too
    w.down.clear(); clock['t'] += 3600; w.run(only_new=True); assert w.covers == [('a', 'https://m.media-amazon.com/1645419134.jpg', True)] and 'cr' not in E_(w) and len(w.wrote) == n
    w.run(); assert len(w.covers) == 1


def test_abs_did_not_take_it(w, clock, monkeypatch):
    soul(w); w.its['a']['media']['coverPath'] = None; ok = {'v': False}; tries = []; monkeypatch.setattr(A, 'abs_set_cover', lambda *a, **k: tries.append(1) or ok['v']); w.run(); assert E_(w)['cr']['replace'] is False
    for _ in range(9): clock['t'] += 3600; w.run()
    assert len(tries) == 8; clock['t'] += DAY; w.run(); assert len(tries) == 9  # without any cover: then once a day
    ok['v'] = True; clock['t'] += DAY; w.run(); assert 'cr' not in E_(w) and E_(w)['cover']


@pytest.mark.parametrize('how', ['another cover', 'undone', 'a day later', 'eight times', 'held by the brake', 'no good picture', 'test run'])
def test_the_brakes(w, clock, monkeypatch, how):
    soul(w); w.cover['a'] = pic(5)
    if how == 'held by the brake': monkeypatch.setattr(__import__('brake'), 'held', lambda k, s: True)
    if how == 'test run': w.run(); w.covers.clear(); os.remove(os.path.join(A.SCRIPT_DIR, G.FILE)); monkeypatch.setattr(A, 'DRY_RUN', True)
    if how == 'no good picture': w.new = pic(1, (300, 300))
    else: w.down.add('media-amazon')
    w.run()
    if how in ('held by the brake', 'no good picture'): assert 'cr' not in E_(w); return
    if how == 'test run': assert not os.path.exists(os.path.join(A.SCRIPT_DIR, G.FILE)); return
    if how == 'eight times':
        for _ in range(8): clock['t'] += 3600; w.run()
        assert 'cr' not in E_(w)
    if how == 'another cover': w.its['a']['media']['coverPath'] = '/mine'
    if how == 'undone': monkeypatch.setattr(A, 'cover_undone', lambda k: True)
    w.down.clear(); clock['t'] += DAY + 60 if how == 'a day later' else 3600; w.run(); assert not w.covers and 'cr' not in E_(w)


def test_your_picture_under_the_same_path_stays(w, clock):
    soul(w); w.cover['a'] = pic(5); w.down.add('media-amazon'); w.run(); assert E_(w)['cr']['pic']
    w.cover['a'] = pic(7); w.down.clear(); clock['t'] += 3600; w.run(); assert not w.covers and 'cr' not in E_(w)
    clock['t'] += 400 * DAY; w.run(); assert not w.covers


@pytest.mark.parametrize('tag', ['lock_cover', 'lock_all'])
def test_a_lock_ends_the_tries(w, clock, tag):
    soul(w); w.cover['a'] = pic(5); w.down.add('media-amazon'); w.run(); assert E_(w)['cr']; w.its['a']['media']['tags'] = [tag]; w.down.clear(); clock['t'] += 3600; w.run(); assert not w.covers and 'cr' not in E_(w)


def test_the_web_ui_starts_the_run_after_the_waits_of_the_audiobooks(monkeypatch, tmp_path):
    started = []; monkeypatch.setattr(core, 'CONFIG_DIR', str(tmp_path)); monkeypatch.setattr(core, '_quick', {**core._quick, 't': 0, 'cover': {}}); monkeypatch.setattr(core.RUNNER, 'running', lambda: False); monkeypatch.setattr(core, '_quick_state', lambda *a, **k: None)
    monkeypatch.setattr(core.RUNNER, 'start', lambda kind, **k: started.append((kind, k['label']))); monkeypatch.setattr(core, 'abs_get', lambda s, p, **k: R({'results': [{'id': 'a', 'media': {'coverPath': None, 'tags': []}}]} if 'ga-lib' in p else {'results': []}))
    def state(sec): (tmp_path / 'graphic_audio1970.json').write_text(json.dumps({'books': {'ga-lib_a': {'cr': {'n': 1, 'replace': False, 'cover': '', 'ts': time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(time.time() - sec))}}}}))
    s = {'QUICK_MODE_MINUTES': 5, 'LIBRARY_IDS': 'au-lib', 'GRAPHIC_AUDIO_LIBRARY_IDS': 'ga-lib', 'ABS_URL': 'x', 'API_TOKEN': 'x'}; poll = lambda: (core._quick.update(t=0), core.quick_poll(s))
    state(60); poll(); assert not started; state(700); poll(); assert started == [('graphic', 'Quick mode: cover retry for 1 Graphic Audio book(s)')]; poll(); assert len(started) == 1


# ---------------------------------------------------------------- F2261: the self-check
@pytest.fixture
def nb(tmp_path, monkeypatch):
    monkeypatch.setattr(NB, 'LATE_DAYS', 36500); monkeypatch.setattr(A, 'GRAPHIC_AUDIO_LIBRARY_IDS', ['G']); monkeypatch.setattr(A, 'MANGA_LIBRARY_IDS', ['M']); x = F9.World(tmp_path, monkeypatch)
    def side(t, ga=(), mg=(), writes=(), **k):
        x.save('graphic_audio1970.json', {'books': {f"G_{i['id']}": {} for i in ga if i['id'] != 'waits'}}); x.save('manga_meta.json', {'items': {i['id']: {'n': 1} if i['id'] != 'unknown' else {'s': 'x'} for i in mg}}); old = NB.begin
        with monkeypatch.context() as m: m.setattr(NB, 'begin', lambda A_, t_: (old(A_, t_), NB.note('G', list(ga)), NB.note('M', list(mg)))); x.run(t, writes=writes, **k)
    x.side = side; side(T0, [F9.item('old', T0 - 999)], [F9.item('oldm', T0 - 999, ebook=True)]); yield x; NB.RUN.reset(); A._UNDONE_VAL.clear()


def test_own_figures_that_do_not_mix(nb):
    ga, mg = F9.item('g1', title='Mist'), F9.item('m1', ebook=True, title='Ink 1'); nb.side(T0 + 2 * H, [F9.item('old', T0 - 999), ga, F9.item('waits')], [mg, F9.item('unknown', ebook=True)], audio=[F9.item()])
    assert {k: v.get('kind') for k, v in NB.clean(nb.state())['books'].items()} == {'A_1': None, 'G_g1': 'g', 'M_m1': 'm'}
    nb.side(T0 + 9 * H, [F9.item('g1', title='Fog')], [mg], audio=[F9.item()], writes=[('G_g1', 'title', 'Mist', 'Fog', 'graphic_audio1970')]); s = NB.summary(nb.state(), T0 + 10 * H); d = nb.state()
    assert set(d['books']) == {'A_1'} and all(set(v) == {'a'} for v in d['weeks'].values()) and set(d['side']['books']) == {'G_g1', 'M_m1'}  # a version before F2261 reads its own books and weeks only
    assert (s['week']['n'], s['week']['ok'], s['last']['n']) == (1, 1, 1) and [(k['kind'], k['last']['n'], k['last']['wrong']) for k in s['kinds']] == [('a', 1, 0), ('e', 0, 0), ('g', 1, 1), ('m', 1, 0)] and [(x['kind'], x['after']) for x in s['list']] == [('g', 'Fog')]
    assert set(next(iter(NB.clean(nb.state())['weeks'].values()))) == {'a', 'g', 'm'} and NB.clean(nb.state())['from'].keys() == {'g', 'm'}


def test_what_was_there_before_the_figure_is_stock(nb):
    d = nb.state(); d.pop('side'); nb.save(NB.FILE, d); nb.side(T0 + 5 * H, [F9.item('g1', T0 + 2 * H)]); assert not NB.clean(nb.state())['books']
    nb.side(T0 + 7 * H, [F9.item('g1', T0 + 2 * H), F9.item('g2', T0 + 6 * H)]); assert list(NB.clean(nb.state())['books']) == ['G_g2']


def test_a_mass_import_of_manga_pushes_nothing_out(nb, monkeypatch):
    monkeypatch.setattr(NB, 'MAX_BOOKS', 3); monkeypatch.setattr(NB, 'MAX_SIDE', 2); mg = [F9.item(f'm{i}', T0 + i * 60, ebook=True, title=f'Ink {i}') for i in range(6)]; au = F9.item('1', T0 + 30)
    for h in (2, 4): nb.side(T0 + h * H, mg=mg, audio=[au]); s = NB.clean(nb.state()); assert set(s['books']) == {'A_1', 'M_m4', 'M_m5'} and s['since'] <= T0 * 1000 + 1 and 'cut' not in s and [v['m']['n'] for v in s['weeks'].values()] == [6]


def test_damaged_figures_of_them_cost_the_others_nothing(nb):
    nb.side(T0 + 2 * H, [F9.item('g1', title='Mist')], audio=[F9.item()]); d = nb.state(); w_ = next(iter(d['weeks']))
    for bad in ('x', [], {'books': [], 'weeks': 3, 'from': 'x', 'told': None}, {'books': {'G_g1': 5}, 'weeks': {w_: {'g': 7}}, 'from': {'g': 'x'}}): c = NB.clean({**d, 'side': bad}); assert set(c['books']) == {'A_1'} and set(c['weeks'][w_]) == {'a'} and NB.summary({**d, 'side': bad}, T0 + 3 * H)['last']['n'] == 1


def test_the_quick_run_before_counts_as_the_first_result(nb, monkeypatch):
    t = T0 + 2 * H; ts = lambda s: __import__('datetime').datetime.fromtimestamp(s, __import__('datetime').timezone.utc).isoformat()
    with open(A.CHANGES_FILE, 'a') as f:
        for run, at, old, new in (('q', t, 'raw', 'Mist'), ('r', t + 60, 'Mist', 'Fog')): f.write(json.dumps({'run': run, 'ts': ts(at), 'item': 'g1', 'key': 'G_g1', 'field': 'title', 'old': old, 'new': new, 'source': 'graphic_audio1970', 'dry_run': False}) + '\n')
    nb.side(t + H, [F9.item('g1', title='Fog')]); b = NB.clean(nb.state())['books']['G_g1']; assert b['first']['title'] == 'Mist' and b['fix']['title']['lv'] == 'content'


def test_empty_fields_of_them_never_go_to_the_review_list(nb):
    nb.side(T0 + 2 * H, [F9.item('g1', narratorName='', coverPath=None)], [F9.item('m1', ebook=True, authorName='')]); nb.side(T0 + 40 * H, [F9.item('g1', narratorName='', coverPath=None)], [F9.item('m1', ebook=True, authorName='')])
    assert not nb.reviews() and not os.path.exists(nb.tmp / 'ebook_review.json') and NB.clean(nb.state())['books']['G_g1']['open'] == ['narrators', 'cover']


def test_the_steps_note_their_listing(w, monkeypatch):
    seen = []; monkeypatch.setattr(NB, 'note', lambda l, its: seen.append((l, len(its)))); soul(w); w.run(); assert (GA, 1) in seen


# ---------------------------------------------------------------- F2262: the pauses at night
@pytest.fixture
def n(g, monkeypatch):
    g.night, g.reads, g.sil = True, [], [(3611.0, 3614.0)]; g.dec = ([{'id': i, 'start': i * 3600.0, 'end': i * 3600.0 + 3600, 'title': f'Chapter {i + 1}'} for i in range(13)], '14/16 chapter starts on the pauses')
    monkeypatch.setattr(CA, 'audio_window_open', lambda now=None: g.night); monkeypatch.setattr(CA, 'available', lambda: True); monkeypatch.setattr(CA, 'CACHE_ONLY', False); monkeypatch.setattr(CA, 'book_silences', lambda it, d: g.reads.append(it['id']) or g.sil)
    monkeypatch.setattr(CA, 'decide', lambda *a: g.dec); monkeypatch.setattr(A, 'CHAPTER_AUDIO', True); g.steel = lambda: g.book(47341.4, STEEL, asin='B09H8JGW86', title='Storm and Steel'); return g


def test_refused_by_day_read_at_night_once(n):
    n.night = False; n.steel(); n.run(); n.run(); assert not n.reads and not n.sent and n.asks() == 1 and n.state()['books'][K]['ch']['wait'] == 1
    n.night = True; n.run(); assert n.reads == ['a'] and len(n.sent) == 1 and len(n.chapters()) == 13 and 'wait' not in n.state()['books'][K]['ch']; n.run(); assert len(n.reads) == 1 and len(n.sent) == 1


def test_without_proof_nothing_and_never_again_for_this_file(n, clock):
    n.dec = (None, 'the starts do not line up'); n.book(72685.6, DESERT, asin='B0BZ5JC2JJ', title='The Desert Prince'); n.run(); n.run(); clock['t'] += 200 * DAY; n.run(); assert len(n.reads) == 1 and not n.sent and 'pauses' in n.state()['books'][K]['ch']['why']
    n.its['a']['media']['duration'] = 72600.0; n.run(); assert len(n.reads) == 2  # another file


def test_a_file_that_can_never_be_read_ends_after_three_nights(n, monkeypatch):
    monkeypatch.setattr(CA, 'audio_files', lambda it: [('x.m4b', 1.0)]); n.sil = None; n.steel()
    for _ in range(6): n.run()
    assert len(n.reads) == 3 and not n.sent


def test_a_replaced_file_waits_with_its_own_marks_for_the_night(n):
    n.night = False; n.book(47818.5, STEEL, asin='B09H8JGW86', title='Storm and Steel'); n.run(); assert len(n.sent) == 1; n.its['a']['media']['duration'] = 47341.4; n.run(); n.run(); assert len(n.sent) == 2 and len(n.chapters()) == 1
    n.night = True; n.run(); n.run(); assert len(n.sent) == 3 and len(n.chapters()) == 13 and len(n.reads) == 1 and not {'own', 'wait'} & set(n.state()['books'][K]['ch'])


def test_a_file_that_could_not_be_read_comes_again(n):
    n.sil = None; n.steel(); n.run(); n.sil = [(1, 2)]; n.run(); assert len(n.reads) == 2 and len(n.sent) == 1


@pytest.mark.parametrize('how', ['length fits', 'one chapter', 'switched off', 'cache only', 'test run', 'enough for this night', 'locked'])
def test_when_no_file_is_read(n, monkeypatch, how):
    n.steel()
    if how == 'length fits': n.book(47818.5, STEEL, asin='B09H8JGW86', title='Storm and Steel')
    if how == 'one chapter': n.book(47341.4, [('Opening Credits', 40.0), ('Storm', 47000.0)], asin='B09H8JGW86', title='Storm and Steel')
    if how == 'switched off': monkeypatch.setattr(A, 'CHAPTER_AUDIO', False)
    if how == 'cache only': monkeypatch.setattr(CA, 'CACHE_ONLY', True)
    if how == 'test run': monkeypatch.setattr(A, 'DRY_RUN', True)
    if how == 'enough for this night': monkeypatch.setattr(G, 'NIGHT2262', 0)
    if how == 'locked': n.its['a']['media']['tags'] = ['lock_chapters']
    n.run(); assert not n.reads


# ---------------------------------------------------------------- F2263: the report
def test_the_report_and_no_order(w, monkeypatch):
    rep = lambda: json.load(open(os.path.join(A.SCRIPT_DIR, G.REPORT2263))) if os.path.exists(os.path.join(A.SCRIPT_DIR, G.REPORT2263)) else {}
    for f in ('add_review', 'redownload_flag'): monkeypatch.setattr(A, f, lambda *a, **k: pytest.fail('no order, no review list'))
    monkeypatch.setattr(A, 'settled1360', lambda *a, **k: False); soul(w, mins=236); w.run(); r = rep()[KA]; assert (r['kind'], r['min'], r['audible_min'], r['item_id']) == ('unproven', 236, 0, 'a')
    soul(w, mins=190, meta={'asin': '1645419134'}); w.run(); r = rep()[KA]; assert (r['kind'], r['min'], r['audible_min'], r['asin']) == ('short', 190, 211, '1645419134')
    monkeypatch.setattr(A, 'settled1360', lambda k, sec, miss: (sec, miss) == (11400, 21)); w.run(); assert rep() == {}  # the chain has read the whole text of this file
    monkeypatch.setattr(A, 'settled1360', lambda *a, **k: False); w.run(); assert rep(); soul(w); w.run(); assert rep() == {}  # a full file came


# ---------------------------------------------------------------- F2264: better rules look again at once
@pytest.mark.parametrize('kept', [None, 0])
def test_better_rules_look_once_at_the_books_without_proof(w, monkeypatch, kept):
    soul(w); find = G.find; calls = []; ok = {'v': False}
    monkeypatch.setattr(G, 'find', lambda A_, b, st: calls.append(b['title']) or (find(A_, b, st) if ok['v'] else {'kind': 'none', 'why': 'old rules'})); w.run(); assert E_(w)['kind'] == 'none' and not w.wrote
    s = w.state(); s['books'][KA].pop('rules'); s['books'][KA].update({} if kept is None else {'rules': kept}); A.rw_json(os.path.join(A.SCRIPT_DIR, G.FILE), s)  # as the version before left it
    ok['v'] = True; w.run(only_new=True); assert len(calls) == 1  # not in a quick run
    w.run(); assert len(calls) == 2 and E_(w)['kind'] == 'ga' and 'rules' not in E_(w) and w.wrote
    n, m = len(w.wrote), len(w.asked); w.run(); assert (len(w.wrote), len(w.asked), len(calls)) == (n, m, 2)


def test_still_without_proof_waits_as_before_and_proven_ones_are_not_asked(w, monkeypatch):
    soul(w); w.run(); find, calls = G.find, []; monkeypatch.setattr(G, 'find', lambda *a: calls.append(1) or find(*a)); monkeypatch.setattr(G, 'RULES2264', 99); w.run(); assert not calls  # proven: its answers stay
    s = w.state(); s['books'][KA].update(kind='none', hit={'kind': 'none', 'why': 'x'}); A.rw_json(os.path.join(A.SCRIPT_DIR, G.FILE), s); monkeypatch.setattr(G, 'find', lambda *a: calls.append(1) or {'kind': 'none', 'why': 'x'})
    w.run(); w.run(); w.run(); assert len(calls) == 1 and E_(w)['rules'] == 99
