"""F1360: the older 'incomplete' orders (book step: chapters and Audible's runtime longer than the file; chapter check: unusable chapters, Audible's last chapters missing; a review entry
that opens again) came at the first reading of a length. Now they wait for a second one on the notes of F1340. No ABS, audio or network."""
import json, os, sys, tempfile, time
os.environ.setdefault('CONFIG_DIR', tempfile.mkdtemp()); os.environ.setdefault('DATA_DIR', tempfile.mkdtemp(prefix='f1360_'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__))
import pytest
import abs_ratings as A
import settle as RL
import test_behaviour_r74 as R
import test_f1340_short_files as F
import test_shadow_p1 as P
from test_f1340_short_files import lab, item, state, age, check, K, ASIN, CUT, OFF  # noqa: F401
from test_f1111_settled_reviews import w, q, it  # noqa: F401
from test_f1120_review_corrections import _web

CORE = 82980.0


def first(d, miss=188, core=CORE, **k): return A.short_order1360(K, d, miss, f"the file is {miss} min shorter than Audible's edition and its own chapters", core, ASIN, **k)


@pytest.fixture
def cut(lab, monkeypatch):
    """A new import whose narrators were copied from Audible: F1340's own proof of the recording fails for it."""
    A.FILLED_NARR.add(K); A.SOURCE_STATE[K] = state(1195); return lab


def test_a_cut_off_import_is_ordered_at_the_second_reading(cut):
    assert first(item(), review='188 min short') == 'noted' and cut.orders() == {} and not os.path.exists(A.REVIEW_FILE)  # nothing for the chain, nothing for you
    assert cut.run() == 0 and cut.asked == []  # too early
    assert first(item(), review='188 min short') == 'noted'; age(3000); assert first(item()) == 'noted'; age(700)  # read again by the book step or the chapter check: the hour runs on
    assert cut.run() == 1 and cut.asked == ['t'] and cut.notes() == {}
    o = cut.orders()[K]; assert o['kind'] == 'incomplete' and o['missing_min'] == 188 and o['asin'] == ASIN and 'f1340' not in o
    x, = A.rw_json(A.REVIEW_FILE); assert (x['kind'], x['candidate'], x['reason'], x['status']) == ('incomplete', '188', '188 min short', 'open')
    assert cut.run() == 0 and cut.asked == []  # once


def test_a_half_finished_copy(cut):
    d = item(20000.0); m = round((CORE - 20000) / 60); assert first(d, m, review=f'{m} min short') == 'noted'; age()
    cut.items[0] = item(50000.0); assert cut.run() == 0 and cut.asked == [] and cut.orders() == {}  # still growing
    n = cut.notes()[K]; assert n['dur'] == 50000.0 and n['miss'] == 550 and '550 min' in n['why'] and n['review'] == '550 min short' and time.time() - n['ts'] < 60
    age(3000); assert cut.run() == 0; age(700); assert cut.run() == 1 and cut.orders()[K]['missing_min'] == 550  # it stayed there: cut off, without any run over the book itself
    os.remove(A.REDOWNLOAD_FILE); first(d, m); age(); cut.items[0] = item(82900.0); assert cut.run() == 0 and cut.orders() == {} and cut.notes() == {}  # whole


@pytest.mark.parametrize('gone', [dict(isMissing=True), dict(isInvalid=True), 0])
def test_not_there_says_nothing(cut, gone):
    first(item()); age(); cut.items[0] = dict(item(), **gone) if gone else item(0); assert cut.run() == 0 and K in cut.notes()
    cut.items[0] = item(); assert cut.run() == 1


def test_a_test_run_writes_nothing(cut, monkeypatch, caplog):
    caplog.set_level('INFO'); monkeypatch.setattr(A, 'DRY_RUN', True); assert first(item(), review='r') == 'noted' and cut.notes() == {} and 'would be handed' in caplog.text
    monkeypatch.setattr(A, 'DRY_RUN', False); first(item()); age(); n = cut.notes(); monkeypatch.setattr(A, 'DRY_RUN', True); A.forget_short1360(K)
    assert cut.run() == 1 and cut.orders() == {} and cut.notes() == n; cut.items[0] = item(50000.0); assert cut.run() == 0 and cut.notes() == n


def test_a_standing_order(cut):
    """Its own file: only renewed, as before (the chain opens a 'replaced' order again by its 'updated'). A file of another length: read twice, the order stays meanwhile."""
    o = {'kind': 'incomplete', 'reason': 'x', 'since': '2026-11-29 09:06', 'updated': '2026-11-29 09:06', 'duration_min': 1195, 'f1340': True, 'was_min': 1384}
    cut.put('REDOWNLOAD_FILE', {K: o}); assert first(item()) == 'ordered' and cut.notes() == {}
    n = cut.orders()[K]; assert n['since'] == o['since'] and n['updated'] > o['updated'] and n['f1340'] and n['was_min'] == 1384
    o['duration_min'] = 900; cut.put('REDOWNLOAD_FILE', {K: o}); assert first(item()) == 'noted' and cut.orders() == {K: o}
    age(); assert cut.run() == 1 and cut.orders()[K]['duration_min'] == 1195 and cut.orders()[K]['since'] == o['since'] and len(cut.orders()) == 1
    cut.put('REDOWNLOAD_FILE', {K: {'kind': 'chapters', 'since': 's', 'duration_min': 1195}}); assert first(item()) == 'noted' and cut.orders()[K]['kind'] == 'chapters'
    age(); assert cut.run() == 1 and cut.orders()[K]['kind'] == 'incomplete' and cut.orders()[K]['since'] == 's'


@pytest.mark.parametrize('when', ['before', 'meanwhile'])
@pytest.mark.parametrize('what, stop', [('d188', 1), ('d186', 1), ('d150', 0), ('c71729', 1), ('c71900', 1), ('c', 1), ('c72300', 0), ('c50000', 0), ('not_better', 0)])
def test_your_no_and_the_chains_proof(cut, when, what, stop):
    def say():
        if what[0] == 'd': json.dump({f'incomplete|{K}|{what[1:]}': {'action': 'reject'}}, open(os.path.join(A.SCRIPT_DIR, 'review_decisions.json'), 'w'))
        else: cut.put('REDOWNLOAD_STATUS_FILE', {K: {'status': 'complete', **({'dur': float(what[1:])} if what[1:] else {})} if what[0] == 'c' else {'status': what}})
    if when == 'before': say()
    assert first(item(), review='r') == ('noted' if when == 'meanwhile' or not stop else False)
    if when == 'meanwhile': say()
    age(); assert cut.run() == (not stop) and bool(cut.orders()) == (not stop) and cut.notes() == {} and os.path.exists(A.REVIEW_FILE) == (not stop)
    A.FILLED_NARR.clear(); os.path.exists(A.REDOWNLOAD_FILE) and os.remove(A.REDOWNLOAD_FILE); A.SOURCE_STATE[K] = state(); assert cut.order() == (not stop)  # F1340's own way: the same answer


def test_a_chain_answer_is_about_one_file():
    c = {'status': 'complete', 'dur': 92883.7}
    assert RL.whole_text(c, 92884) and RL.whole_text(c, 93300) and not RL.whole_text(c, 93400) and not RL.whole_text(c, 92300) and not RL.whole_text(c, 0) and RL.whole_text({'status': 'complete'}, 5)
    assert not RL.whole_text({'status': 'searching', 'dur': 5}, 5) and not RL.whole_text(None, 5) and RL.whole_text({'status': 'complete', 'dur': None}, 5)
    e = {'kind': 'incomplete'}; assert RL.proven_complete(e, 92884, c) == 92884 and RL.proven_complete(e, 60000, c) is None and RL.proven_complete(e, 60000, c, [60001]) == 60001


def test_the_web_ui_shows_the_order_of_another_file(tmp_path, monkeypatch):
    o = lambda m: {'title': 'T', 'kind': 'incomplete', 'updated': '2026-01-01 00:00', 'duration_min': m}; c = {'status': 'complete', 'ts': 1, 'dur': 92883.7}
    _, busy, _ = _web(tmp_path, monkeypatch, {k: c for k in 'abc'}, rd={'a': o(1548), 'b': o(900), 'c': o(1555)}).chain_split([]); assert [e['key'] for e in busy] == ['b']


def test_another_asin_meanwhile(cut):
    first(item()); age(); d = lambda a: item(asin=a)
    cut.items[0] = d('B0NEW'); assert cut.run() == 0 and K in cut.notes() and cut.asked == []  # nothing known about it yet
    A._AUDCH698[0]['B0NEW'] = {'aud': [[[0, 80000, 'Chapter 1']], None, None]}; assert cut.run() == 0; n = cut.notes()[K]; assert n['asins'] == ['B0NEW'] and n['miss'] == 138 and n['core'] == 80000
    age(); assert cut.run() == 1 and cut.orders()[K]['asin'] == 'B0NEW' and cut.orders()[K]['missing_min'] == 138
    os.remove(A.REDOWNLOAD_FILE); cut.items[0] = item(); first(item()); age(); cut.items[0] = d('B0SHORT'); A._AUDCH698[0]['B0SHORT'] = {'aud': [[[0, 71800, 'Chapter 1']], None, None]}
    assert cut.run() == 0 and cut.notes() == {} and cut.orders() == {}  # the right edition is as long as the file


def test_the_waiting_order_goes_with_the_reason(cut):
    first(item()); A.redownload_clear(K, {'chapters'}); A.forget_short1360(K, 'B0OTHER'); assert K in cut.notes()
    A.forget_short1360(K, ASIN); assert cut.notes() == {}  # spoken_check: compared with another reader's edition
    first(item()); A.redownload_clear(K); assert cut.notes() == {}  # the chapter check: as long as the edition
    A.note_short1340(K, item(), 188, 'its chapters fit'); A.redownload_clear(K); assert K in cut.notes()  # F1340's own notes are judged at their second reading


def test_both_rules_share_one_note(cut):
    A.SOURCE_STATE[K] = state(); assert cut.run() == 0 and cut.notes()[K]['was'] == 1384; age(3000)
    assert first(item()) == 'noted'; n = cut.notes()[K]; assert n['core'] == CORE and n['was'] == 1384 and time.time() - n['ts'] > 2900  # the hour runs on
    A.SOURCE_STATE[K] = state(1195); assert not A.order_shrunk1340(K, item()) and cut.notes()[K] == n; age(700); assert cut.run() == 1 and len(cut.orders()) == 1
    os.remove(A.REDOWNLOAD_FILE); first(item(80000.0), 50); A.SOURCE_STATE[K] = state(); assert A.order_shrunk1340(K, item()) and cut.notes()[K]['core'] == CORE  # shorter after the embed: the proof stays
    lab_ = cut; lab_.prints({K: '12|83011'}); age(-1); assert lab_.run() == 0 and lab_.notes()[K]['swapped'] and first(item()) == 'noted' and not lab_.notes()[K].get('swapped')


def test_old_books_share_the_limit_of_f1340(cut):
    """Up to 44 old short books would be ordered at once if their chapters became unusable (a changed rule): five in 24 h, with F1340's; a new or changed file never waits for that."""
    cut.items[:] = [item(i=f'b{i}') for i in range(9)]
    for i, d in enumerate(cut.items): assert A.short_order1360(f"L_{d['id']}", d, 188, 'the file is 188 min short', CORE, ASIN, old=i < 7) == 'noted'
    A.short_order1360('L_b8', cut.items[8], 188, 'the file is 188 min short', CORE, ASIN, old=True); assert 'old' not in cut.notes()['L_b8']  # read again when its print is stored: still the new import
    age(); assert cut.run() == 5 + 2 and len(cut.notes()) == 2 and cut.run() == 0; d = A.rw_json(A.short_file1340()); assert len(d['_old']) == 5
    n = {k: v for k, v in cut.notes().items()}; k = sorted(n)[0]; i = next(i for i, x in enumerate(cut.items) if f"L_{x['id']}" == k)
    cut.items[i] = item(60000.0, i=k[2:]); assert cut.run() == 0 and 'old' not in cut.notes()[k]; age(); assert cut.run() == 1 and k in cut.orders()  # its file changed: no old book any more
    d = A.rw_json(A.short_file1340()); d['_old'] = [t - 86401 for t in d['_old']]; A.rw_json(A.short_file1340(), d); assert cut.run() == 1 and cut.notes() == {} and len(cut.orders()) == 9


def test_what_an_old_book_is(cut):
    d = dict(item(), addedAt=1000); cut.prints({K: '9|71729'}); assert A.unchanged1360(K, d)
    assert not A.unchanged1360(K, dict(d, addedAt=(time.time() - 86400) * 1000))  # a new import
    cut.prints({K: '12|83011'}); assert not A.unchanged1360(K, d); cut.prints({K: '9|71729'})  # another file
    A.SOURCE_STATE[K]['file_min'] = 1384; assert not A.unchanged1360(K, d); A.SOURCE_STATE.clear(); cut.prints({}); assert A.unchanged1360(K, d)


def test_a_clock_that_ran_ahead(cut):
    """The server started with a wrong time: a note from next month would have waited until then."""
    first(item()); d = A.rw_json(A.short_file1340()); d[K]['ts'] += 30 * 86400; A.rw_json(A.short_file1340(), d)
    assert cut.run() == 0 and abs(cut.notes()[K]['ts'] - time.time()) < 60; age(); assert cut.run() == 1


def test_notes_of_books_that_are_gone(cut):
    first(item()); A.short_order1360('N_x', item(), 188, 'y', CORE, ASIN); cut.items[:] = [item(82990.0, i='other')]; age(20 * 86400); cut.run(); assert set(cut.notes()) == {K, 'N_x'}
    age(11 * 86400); cut.run(); assert set(cut.notes()) == {'N_x'}  # another library is not looked at


def test_files_abs_had_not_seen_do_not_block_for_good(cut):
    """12 books noted while a disk was away, all whole again: their notes counted as 'files missing for ABS' in every later run, no import was ever ordered again."""
    n = A.SHRUNK1340_MAX + 2; cut.items[:] = [item(i=f'b{i}') for i in range(n)]
    for d in cut.items: assert A.note_short1340(f"L_{d['id']}", d, 188, 'short', was=1195)
    d = A.rw_json(A.short_file1340()); assert len(d) == n
    age(); cut.items.append(item()); first(item()); age(); assert cut.run() == 0 and len(cut.notes()) == n + 1  # still away: nothing at all
    cut.items[:n] = [item(82990.0, i=f'b{i}') for i in range(n)]; assert cut.run() == 1 and list(cut.orders()) == [K] and cut.notes() == {}


# --- the runs that read a second time
def test_a_run_for_new_ebooks_only(cut, monkeypatch):
    monkeypatch.setattr(A, 'REVIEW_EXPORT_FILE', os.path.join(A.SCRIPT_DIR, 'review.json')); monkeypatch.setattr(A, 'LIBRARY_IDS', ['L', 'N']); asked = []; plain = A.abs_session.get
    class S:
        def get(self, url, **k): asked.append(url); return R._Resp({'results': cut.items}) if url.endswith('/items') else plain(url, **k)
    monkeypatch.setattr(A, 'abs_session', S()); A.second_look1360(); assert asked == []  # nothing waits: no request
    first(item()); A.second_look1360(); assert asked == [] and cut.orders() == {}
    age(); A.second_look1360(); assert len(asked) == 2 and K in cut.orders()  # one listing of this library, one book
    assert A.rw_json(A.REVIEW_EXPORT_FILE)[K]['fix'] == 'download'  # for the chain at once, whatever happens to the rest of this run
    os.remove(A.REDOWNLOAD_FILE); asked.clear(); A.short_order1360(K, item(), 188, 'x', CORE, ASIN, old=True); age(); A.second_look1360(); assert asked == []  # an old book waits for the complete runs
    first(item()); A.rw_json(A.short_file1340(), {}); first(item()); age(); A.second_look1360(done={'L'}); assert asked == []; A.second_look1360(done={'N'}); assert len(asked) == 2  # a run for a book of another library
    src = open(A.__file__, encoding='utf-8').read(); i = src.index('    if EBOOK_ONLY:  # F744'); assert 0 < src.index('second_look1360()', i) - i < 300 and src.index('export_review()', i) > src.index('second_look1360()', i)


def test_a_run_with_nothing_due(cut, monkeypatch, tmp_path):
    """build_queue looks before it knows what is due; an import run looks at the library of its book."""
    first(item()); age(); d = dict(item(), mediaType='book', addedAt=1, updatedAt=1); seen = []
    for f in ('META_FP_FILE', 'ITEM_PATHS_FILE'): monkeypatch.setattr(A, f, str(tmp_path / f))
    class S:
        def get(self, url, **k): return R._Resp({'results': [d], 'total': 1} if url.endswith('/items') else d)
    monkeypatch.setattr(A, 'abs_session', S()); monkeypatch.setattr(A, 'load_series_names', lambda *a: None); monkeypatch.setattr(A, 'watch_changes', lambda *a: None); monkeypatch.setattr(A, 'block_lost', lambda *a: False)
    r = R._Resp; monkeypatch.setattr(r, 'status_code', 200, raising=False); monkeypatch.setattr(r, 'text', '', raising=False)
    from datetime import datetime, timezone; monkeypatch.setattr(A.SST, 'due_sources', lambda *a, **k: [])
    monkeypatch.setattr(A, 'LIBRARY_IDS', ['L']); assert A.build_queue('L', {K: datetime.now(timezone.utc).isoformat()}, {}) == [] and K in cut.orders()
    os.remove(A.REDOWNLOAD_FILE); first(item()); age(); monkeypatch.setattr(A, 'ONLY_ITEMS', ['L_other']); monkeypatch.setattr(A, 'process_queue', lambda b, *a: seen.append(b)); A.run_libraries({}, {}, {}); assert seen and K in cut.orders()


# --- the places
def test_the_book_step(monkeypatch, tmp_path):
    """'The Long Way': chapters and Audible's runtime 78 min longer than the file."""
    for f in ('REDOWNLOAD_FILE', 'REDOWNLOAD_STATUS_FILE', 'REVIEW_FILE'): monkeypatch.setattr(A, f, str(tmp_path / f))
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'MATCH_CHAPTERS', True); monkeypatch.setattr(A, 'core_runtime', lambda a, d: 900 * 60.0); got, real, fake = [], A.short_order1360, P._FakeABS
    def order(key, d, *a, **k):
        A.DRY_RUN = False
        try: got.append((key, d, real(key, d, *a, **k)))
        finally: A.DRY_RUN = True
        return got[-1][2]
    def abs_(items):
        for d in items.values(): d['media']['chapters'] = [{'id': i, 'start': i * 6000.0, 'end': (i + 1) * 6000.0, 'title': f'Name {i}'} for i in range(9)]
        return fake(items)
    monkeypatch.setattr(A, 'short_order1360', order); monkeypatch.setattr(P, '_FakeABS', abs_); p = P._product('B0F1360001', 'The Long Way', ['Jane Doe'], ['Nick Reader'], 900)
    P.run_book('Jane Doe/The Long Way {Nick Reader}', {'title': 'The Long Way', 'authors': [{'name': 'Jane Doe'}], 'narrators': ['Nick Reader'], 'asin': p['asin']}, p, minutes=822)
    (key, d, r), = got; assert r == 'noted' and not A.rw_json(A.REDOWNLOAD_FILE) and not A.rw_json(A.REVIEW_FILE) and not [x for x in A.DRY_REVIEW if x['key'] == key and x['kind'] == 'incomplete']
    age(); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'abs_session', type('S', (), {'get': lambda s, u, **k: R._Resp(d)})()); assert A.shrunk_files1340('L', [d]) == 1
    o = A.rw_json(A.REDOWNLOAD_FILE)[key]; x, = A.rw_json(A.REVIEW_FILE); assert o['missing_min'] == 78 and 'its own chapters' in o['reason'] and x['candidate'] == '78'


PLACES = {'no usable chapters': dict(sil=OFF), 'they run past the end, at its pauses': dict(sil=F.AT), "Audible's last chapter is missing": dict(chs=[dict(c, title=str(i)) for i, c in enumerate(CUT)], decide=(R._chs(1500.0)[:9], 'aligned'), sil=OFF)}


@pytest.mark.parametrize('p', PLACES)
def test_the_chapter_check(monkeypatch, tmp_path, p):
    k = dict(PLACES[p], narrators=['Bo Reed'])  # F1340's rule would not order: other narrators
    g = check(monkeypatch, tmp_path, **k); assert g['first'] is None and g['note']['core'] == R.DUR and 'old' not in g['note'] and g['order']['kind'] == 'incomplete' and g['order']['missing_min'] == 33 and bool(g['new']) == ('last' in p)
    assert not [x for x in A.rw_json(A.REVIEW_FILE) or [] if str(x['candidate']).startswith(RL.PAST_END)]  # while it waits: decided, no question for you (F1140)
    assert check(monkeypatch, tmp_path, **k, dry=True)['order'] is None
    assert check(monkeypatch, tmp_path, **k, status='complete')['order'] is None
    old = {'kind': 'chapters', 'reason': 'ours', 'since': 's'}; g = check(monkeypatch, tmp_path, **k, order=old); assert g['first'] == old and g['order']['kind'] == 'incomplete' and g['order']['since'] == 's'
    g = check(monkeypatch, tmp_path, **k, order={'kind': 'incomplete', 'since': 's', 'updated': 'x', 'duration_min': round(F.D / 60)}); assert g['note'] is None and g['first']['since'] == 's' and g['first']['updated'] != 'x'


def test_a_complete_file_with_bad_chapters_is_ordered_at_once(monkeypatch, tmp_path):
    g = check(monkeypatch, tmp_path, dur=R.DUR, chs=R._chs(last_end=R.DUR + 4000), sil=OFF); assert g['first'] and g['first']['kind'] == 'chapters' and g['note'] is None  # no question of the length


def test_a_review_entry_that_opens_again(w, monkeypatch):
    """The chain had read the whole text in a file of 36,000 s; now another one is there, half copied perhaps: review.json made an order of the entry at once."""
    A.RESULTS['lib_1'] = {'asin': 'B0AAAAAAAA', 'compare': {'Laufzeit': ['600 min', '627 min']}}; A.rw_json(A.RESULTS_FILE, A.RESULTS); monkeypatch.setattr(A, '_AUDCH698', [{}])
    monkeypatch.setattr(A, 'REDOWNLOAD_STATUS_FILE', str(w.tmp / 'st.json')); w.put(q('incomplete', '27', status='noted', proved=36000)); b = it(asin='B0AAAAAAAA', dur=20000)
    export = lambda: (A.export_review(), A.rw_json(A.REVIEW_EXPORT_FILE)['lib_1'])[1]['fix']
    assert w.go(b) == ['open'] and export() == 'user'; monkeypatch.setattr(A, 'abs_session', type('S', (), {'get': lambda s, u, **k: R._Resp(b)})()); A.shrunk_files1340('lib', [b]); assert export() == 'user'
    age(); assert A.shrunk_files1340('lib', [b]) == 1 and A.rw_json(A.REDOWNLOAD_FILE)['lib_1']['missing_min'] == 294 and export() == 'download'
    os.remove(A.REDOWNLOAD_FILE); w.put(q('incomplete', '27')); assert w.go(b) == ['open'] and export() == 'download'  # an entry that was open all the time is the order it was
    json.dump({'incomplete|lib_1|27': {'action': 'reject'}}, open(w.tmp / 'review_decisions.json', 'w')); assert export() == 'user'  # you discarded it: the entry stays 'open' in the file until its book is checked again


def test_an_entry_that_opens_again_without_a_known_length(w, monkeypatch):
    """Audible's length is not cached: nothing to note, so the entry itself waits for two equal readings before review.json makes an order of it."""
    A.RESULTS['lib_1'] = {'asin': 'B0AAAAAAAA'}; A.rw_json(A.RESULTS_FILE, A.RESULTS); monkeypatch.setattr(A, '_AUDCH698', [{}]); monkeypatch.setattr(A, 'REDOWNLOAD_STATUS_FILE', str(w.tmp / 'st.json'))
    w.put(q('incomplete', '27', status='noted', proved=36000)); b = lambda s: it(asin='B0AAAAAAAA', dur=s); export = lambda: (A.export_review(), A.rw_json(A.REVIEW_EXPORT_FILE)['lib_1'])[1]['fix']
    def older(s=3700): x = A.rw_json(A.REVIEW_FILE); x[0]['second1360']['ts'] -= s; A.rw_json(A.REVIEW_FILE, x)
    assert w.go(b(20000)) == ['open'] and export() == 'user' and not A.rw_json(A.short_file1340()); older(3000); w.go(b(20000)); assert export() == 'user'
    older(700); w.go(b(25000)); assert export() == 'user' and A.rw_json(A.REVIEW_FILE)[0]['second1360']['dur'] == 25000  # still growing
    older(); w.go(b(0)); assert export() == 'user'; w.go(b(25000)); assert export() == 'download' and 'second1360' not in A.rw_json(A.REVIEW_FILE)[0]


def test_a_discarded_too_long_is_no_order(w, monkeypatch):
    A.RESULTS['lib_1'] = {'asin': 'B0AAAAAAAA', 'status': 'ok'}; A.rw_json(A.RESULTS_FILE, A.RESULTS); monkeypatch.setattr(A, '_AUDCH698', [{}]); export = lambda: (A.export_review(), A.rw_json(A.REVIEW_EXPORT_FILE)['lib_1'])[1]['fix']
    w.put(dict(q('too_long', '23'), reason='22 min of audio are in the file twice')); assert export() == 'download'
    json.dump({'too_long|lib_1|23': {'action': 'reject'}}, open(w.tmp / 'review_decisions.json', 'w')); assert export() == 'user'


@pytest.mark.parametrize('what, n', [(None, 1), ({'status': 'complete', 'dur': 900 * 60.0}, 0), ({'status': 'complete', 'dur': 800 * 60.0}, 1), ('reject', 0)])
def test_too_long_and_answered(monkeypatch, tmp_path, what, n):
    """'Bog Standard Isekai 1': 22 min of audio twice. The chain's 'complete' for this file or your 'discarded' end that question like the one of a short file."""
    for f in ('REDOWNLOAD_FILE', 'REDOWNLOAD_STATUS_FILE', 'REVIEW_FILE'): monkeypatch.setattr(A, f, str(tmp_path / f))
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'MATCH_CHAPTERS', True); monkeypatch.setattr(A, 'CHAPTER_AUDIO', True)
    monkeypatch.setattr(A, 'repeated_audio', lambda *a: ((1000.0, 1300.0, 40, 1300.0), True)); got = []; monkeypatch.setattr(A, 'redownload_flag', lambda k, d, kind, *a, **x: got.append(kind)); real, key = A.settled1360, []
    def settled(k, *a):
        key.append(k)
        if isinstance(what, dict): json.dump({k: what}, open(A.REDOWNLOAD_STATUS_FILE, 'w'))
        elif what: json.dump({f'too_long|{k}|22': {'action': what}}, open(tmp_path / 'review_decisions.json', 'w'))
        return real(k, *a)
    fake = P._FakeABS
    def abs_(items):
        for d in items.values(): d['media']['chapters'] = [{'id': i, 'start': i * 6000.0, 'end': (i + 1) * 6000.0, 'title': f'Name {i}'} for i in range(9)]
        return fake(items)
    monkeypatch.setattr(P, '_FakeABS', abs_)
    monkeypatch.setattr(A, 'settled1360', settled); p = P._product('B0F1360002', 'Bog Standard Isekai', ['Jane Doe'], ['Nick Reader'], 878); A.DRY_REVIEW.clear()
    P.run_book('Jane Doe/Bog Standard Isekai {Nick Reader}', {'title': 'Bog Standard Isekai', 'authors': [{'name': 'Jane Doe'}], 'narrators': ['Nick Reader'], 'asin': p['asin']}, p, minutes=900)
    assert key and got == ['too_long'] * n and len([x for x in A.DRY_REVIEW if x['key'] == key[0] and x['kind'] == 'too_long']) == n


@pytest.mark.parametrize('s, kind', [(280, 'chapters'), (320, None)])
def test_five_minutes_are_five_minutes(monkeypatch, tmp_path, s, kind):
    """4.5 min counted as 5: an 'incomplete' order for a file every other rule calls whole (5 min) - given by one check and cleared by the next."""
    g = check(monkeypatch, tmp_path, dur=R.DUR - s, chs=R._chs(last_end=R.DUR + 4000), sil=OFF); assert (g['first'] or {}).get('kind') == kind and bool(g['note']) == (kind is None)


def test_no_other_place_orders_from_a_length():
    """Every 'incomplete' order is written by shrunk_files1340 or renewed by short_order1360."""
    here = os.path.dirname(A.__file__); n = {}
    for f in os.listdir(here):
        if f.endswith('.py'):
            for l in open(os.path.join(here, f), encoding='utf-8'):
                if ('redownload_flag(' in l or 'flag(key' in l) and "'incomplete'" in l: n[f] = n.get(f, 0) + 1
    assert n == {'abs_ratings.py': 3}, n
