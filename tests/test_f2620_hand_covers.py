"""F2620 (covers put into Audiobookshelf itself stay), F2621 (a line in the log at least every 30 seconds), F2622 (whose text is a description)."""
import json, logging, os, sys, time
from email.utils import formatdate
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
import graphic_audio as GA
import manga_meta as MM
import hand_covers as H
import pulse as PU

NOW = time.time(); DAY = 86400


class R:
    def __init__(s, j=None, code=200, t=None, content=b'old'): s.status_code, s.j, s.content, s.headers, s.text = code, j, content, {'Last-Modified': formatdate(t, usegmt=True)} if t else {}, ''
    def json(s): return s.j


@pytest.fixture
def abs_(monkeypatch, tmp_path):
    """An ABS with books: i -> added, updated, time of the cover's file, last scan; and our journal."""
    w = {'books': {}, 'asked': [], 'posts': [], 'answer': True}
    def item(i): b = w['books'][i]; return {'id': i, 'libraryId': 'l', 'mediaType': 'book', 'addedAt': b['add'] * 1000, 'updatedAt': b.get('up', b['t']) * 1000, 'lastScan': b.get('scan', 0) * 1000, 'media': {'coverPath': f'/metadata/items/{i}/cover.jpg', 'metadata': {'title': i}, **b.get('media', {'numAudioFiles': 1})}}
    class S:
        def get(s, u, **k):
            w['asked'].append(u); i = u.split('/items/')[-1].split('/')[0]
            return R({'results': [item(x) for x in w['books']]}) if u.endswith('/items') else R(t=w['books'][i]['t']) if u.endswith('/cover') else R(item(i))
        def head(s, u, **k): w['asked'].append('HEAD ' + u); return R(t=w['books'][u.split('/')[-2]]['t'])
        def post(s, u, **k): w['posts'].append(u); return R({'success': w['answer']}, 200 if w['answer'] else 500)
        def delete(s, u, **k): return R({})
    monkeypatch.setattr(A, 'abs_session', S()); monkeypatch.setattr(A, 'ABS_URL', 'http://abs'); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'CHANGES_FILE', str(tmp_path / 'changes.jsonl')); monkeypatch.setattr(A, 'DRY_RUN', False)
    monkeypatch.setattr(A, 'RUN_ID', 'r1'); monkeypatch.setattr(A, 'brake922', lambda *a: False); monkeypatch.setattr(A, 'cover_cut2277', lambda *a, **k: False); monkeypatch.setattr(A, 'cover_upload_self640', lambda *a: False); monkeypatch.setattr(E, 'A', A)
    monkeypatch.setitem(E._COVERLIST763, 'd', {}); H._C['run'] = None
    w['ours'] = lambda i, t, **k: open(A.CHANGES_FILE, 'a').write(json.dumps({'run': 'r0', 'ts': time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(t)), 'item': i, 'key': 'l_' + i, 'field': 'cover', 'new': 'x', 'source': 'audible_cover', 'dry_run': False, **k}) + '\n')
    w['ours']('other', NOW - 30 * DAY)   # the journal goes back that far
    yield w; H._C['run'] = None


def one(w, i='a', **k): w['books'][i] = {'add': NOW - 10 * DAY, 't': NOW - DAY, **k}


# ---- F2620: what is yours
def test_yours_is_a_file_nobody_else_wrote(abs_):
    one(abs_); abs_['ours']('a', NOW - 9 * DAY); one(abs_, 'b', t=NOW - 9 * DAY); abs_['ours']('b', NOW - 9 * DAY + 2)
    one(abs_, 'c', t=NOW - 10 * DAY + 60); one(abs_, 'd'); one(abs_, 'e', scan=NOW - DAY + 5)
    assert H.look(A, ['l']) == 2 and set(H.state(A)['yours']) == {'a', 'd'} and H.state(A)['not']['e'][1] == 'scan'
    assert H.yours(A, 'a') and not H.yours(A, 'b') and not H.yours(A, 'c')
    n = len(abs_['asked']); H._C['run'] = None; assert H.look(A, ['l']) == 0 and len(abs_['asked']) == n + 1 and H.yours(A, 'a')   # only the listing: nothing has changed since


def test_soon_after_the_import_but_after_our_own_write(abs_):
    one(abs_, t=NOW - 10 * DAY + 960); abs_['ours']('a', NOW - 10 * DAY + 120); assert H.look(A, ['l']) == 1   # 'The Way of Shadows': picked 17 minutes after the import


def test_what_was_before_our_journal_is_not_known(abs_):
    one(abs_, add=NOW - 90 * DAY, t=NOW - 40 * DAY); assert H.look(A, ['l']) == 0; os.remove(A.CHANGES_FILE); one(abs_, 'b'); H._C['run'] = None; assert H.look(A, ['l']) == 0


def test_many_at_once_are_a_move(abs_):
    for n in range(H.MASS + 1): one(abs_, f'b{n}', t=NOW - DAY + n)
    assert H.look(A, ['l']) == 0 and not H.state(A)['yours']
    one(abs_, 'x', t=NOW - 60); assert H.look(A, ['l']) == 1


def test_asking_for_the_time_is_no_write(monkeypatch):
    w = []; monkeypatch.setattr(A, 'list_written1045', w.append); monkeypatch.setattr(A.requests.Session, 'request', lambda s, m, u, *a, **k: R(t=NOW))
    s = type(A.abs_session)(); s.head('http://abs/api/items/a/cover', params={'raw': 1}); assert w == []; s.post('http://abs/api/items/a/cover'); assert len(w) == 2


def test_half_a_look_judges_nothing(abs_, monkeypatch):
    one(abs_); one(abs_, 'b'); n = []; head = A.abs_session.head
    def once(u, **k):
        n.append(u)
        if len(n) == 2: raise OSError('down')
        return head(u, **k)
    monkeypatch.setattr(A.abs_session, 'head', once); assert H.look(A, ['l']) == 0 and not H.state(A)['yours'] and not H.state(A)['seen']; assert H.look(A, ['l']) == 2


def test_the_picture_of_the_ebook_file_is_no_choice(abs_, monkeypatch):
    one(abs_, media={'ebookFile': {'x': 1}}); monkeypatch.setattr(E, '_abs_cover763', lambda i: b'p'); monkeypatch.setattr(E, '_file_cover763', lambda i: b'p')
    assert H.look(A, ['l']) == 0 and H.state(A)['not']['a'][1] == 'file'
    def away(i): raise OSError('x')
    one(abs_, 'b', t=NOW - 60, media={'ebookFile': {'x': 1}}); monkeypatch.setattr(E, '_file_cover763', away); assert H.look(A, ['l']) == 0
    monkeypatch.setattr(E, 'same_picture763', lambda a, b, *c: False); monkeypatch.setattr(E, '_file_cover763', lambda i: b'other'); assert H.look(A, ['l']) == 1   # asked again: no answer was no judgement


def test_an_upload_without_an_answer_is_ours(abs_):
    one(abs_); abs_['ours']('a', NOW - 9 * DAY); abs_['books']['a']['t'] = NOW - 9 * DAY; abs_['answer'] = False
    assert not E.set_cover_bytes750('a', 'l_a', 'T', b'new', 'ebook_cover742', True) and abs_['posts']; abs_['books']['a']['t'] = NOW + 1; H._C['run'] = None
    assert H.look(A, ['l']) == 0


# ---- review of F2620: ours is never taken for yours
def test_a_run_that_dies_between_the_upload_and_its_line(abs_, monkeypatch):
    one(abs_, t=NOW - 9 * DAY); abs_['ours']('a', NOW - 9 * DAY); class_ = type('Stop', (BaseException,), {})
    def dies(*a, **k): raise class_()
    for put in (lambda: E.set_cover_bytes750('a', 'l_a', 'T', b'new', 'ebook_cover742', True), lambda: A.abs_set_cover('a', 'l_a', 'T', 'http://x/y.jpg', 'audible_cover', replace=True), lambda: A.cover_to_metadata('a', 'l_a', 'T', '/data/x/cover.jpg')):
        abs_['posts'].clear(); H._C['run'] = None; abs_['books']['a']['t'] = NOW - 9 * DAY
        with monkeypatch.context() as m:
            m.setattr(A, 'journal_change', dies); m.setattr(type(A.abs_session), 'post', lambda s, u, **k: abs_['posts'].append(u) or R({'success': True, 'cover': '/metadata/items/a/cover.jpg'}))
            with pytest.raises(class_): put()
        assert abs_['posts']; abs_['books']['a']['t'] = time.time(); H._C['run'] = None; os.path.exists(os.path.join(A.SCRIPT_DIR, H.FILE)) or pytest.fail('not kept')
        assert H.look(A, ['l']) == 0 and not H.refuses(A, 'a', 'T', {'Last-Modified': formatdate(time.time(), usegmt=True)}, 'ebook_cover742')
        os.remove(os.path.join(A.SCRIPT_DIR, H.FILE))


def test_a_good_upload_leaves_no_try(abs_):
    one(abs_); abs_['ours']('a', NOW - DAY + 1); assert E.set_cover_bytes750('a', 'l_a', 'T', b'new', 'ebook_cover742', True) and H.state(A)['tries'] == {}


def test_a_metadata_folder_from_a_backup_is_no_choice(abs_):
    for n in range(5): one(abs_, f'b{n}'); abs_['ours'](f'b{n}', NOW - 9 * DAY); abs_['books'][f'b{n}'].update(t=NOW - 60, up=NOW - 9 * DAY)   # all files new, ABS's entries old
    assert not H.refuses(A, 'b0', 'T', {'Last-Modified': formatdate(NOW - 60, usegmt=True)}, 'ebook_cover742') and H.state(A)['not']['b0'][1] == 'past ABS'
    abs_['books']['b1']['up'] = NOW - 10   # a value was written since: this file alone would look like a single choice
    assert H.look(A, ['l']) == 0 and H.state(A)['not']['b1'][1] == 'many at once' and not H.state(A)['yours']


def test_an_error_page_is_no_answer(abs_, monkeypatch):
    one(abs_); head = A.abs_session.head; monkeypatch.setattr(A.abs_session, 'head', lambda u, **k: R(code=500)); assert H.look(A, ['l']) == 0 and not H.state(A)['seen']
    monkeypatch.setattr(A.abs_session, 'head', head); assert H.look(A, ['l']) == 1


def test_an_empty_listing_forgets_nobody(abs_):
    one(abs_); assert H.look(A, ['l']) == 1; b = dict(abs_['books']); abs_['books'].clear(); H.look(A, ['l']); assert 'a' in H.state(A)['yours']
    one(abs_, 'z', t=NOW - 9.99 * DAY); H.look(A, ['l']); assert 'a' not in H.state(A)['yours']   # really gone


# ---- F2620: every way to replace a cover asks
@pytest.mark.parametrize('how', ['bytes', 'url'])
def test_no_step_replaces_yours(abs_, how, caplog):
    caplog.set_level(20); one(abs_); abs_['ours']('a', NOW - 9 * DAY)
    put = lambda src: E.set_cover_bytes750('a', 'l_a', 'T', b'new', src, True) if how == 'bytes' else A.abs_set_cover('a', 'l_a', 'T', 'http://x/y.jpg', src, replace=True)
    assert not put('ebook_cover742') and not abs_['posts'] and 'set by you in Audiobookshelf' in caplog.text and not H.yours(A, 'a')   # also without the look at the start
    assert put('applied:r9') and abs_['posts'] and not H.yours(A, 'a')   # you yourself
    abs_['books']['a']['t'] = time.time(); assert put('ebook_cover742')   # and now it is ours


def test_our_own_picture_costs_no_request(abs_):
    one(abs_); abs_['ours']('a', NOW - DAY + 1); assert E.set_cover_bytes750('a', 'l_a', 'T', b'new', 'ebook_cover742', True) and [u for u in abs_['asked'] if not u.endswith('/cover')] == []


def test_a_complaint_after_your_choice_is_about_it(abs_):
    one(abs_); H.look(A, ['l']); assert E.chosen2568('l_a', {'code': 'WRONG', 'by': 'F1180'}) and E.chosen2568('l_a', {'code': 'WRONG', 'ts': '2026-01-01T00:00:00+00:00'})
    late = {'code': 'WRONG', 'ts': time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())}; assert not E.chosen2568('l_a', late)
    E._COVERLIST763['d']['l_a'] = late; assert E.set_cover_bytes750('a', 'l_a', 'T', b'new', 'ebook_cover763', True)


def test_the_other_libraries_ask_too(abs_, monkeypatch):
    one(abs_); H.look(A, ['l']); it = {'id': 'a', 'media': {'coverPath': '/metadata/items/a/cover.jpg', 'tags': [], 'metadata': {'title': 'a'}}}; monkeypatch.setattr(GA, 'cover_of', lambda h: 'http://x/y.jpg'); e = {}
    assert GA.put_cover(A, E, 'a', 'l_a', {'title': 'a'}, it, {}, e, set()) == '' and not MM.cover_step(A, E, 'l', it, 'http://x/y.jpg', {}, False) and not abs_['posts'] and 'a' in E.cover_writes853()[2]


@pytest.mark.parametrize('src, stays', [('applied:r9', True), ('review', True), ('audible_cover', False)])
def test_one_question_for_both_kinds_of_choice(abs_, monkeypatch, src, stays):
    """Package 277: chosen in the web UI (F2568, our journal) or in ABS itself (F2620, the time of the file): Graphic Audio, manga and the audiobook step asked only for the second."""
    one(abs_, t=NOW - DAY); abs_['ours']('a', NOW - DAY, source=src); H.look(A, ['l']); assert not H.yours(A, 'a'); monkeypatch.setattr(A, '_JOURNAL_LAST', {})
    it = {'id': 'a', 'media': {'coverPath': '/metadata/items/a/cover.jpg', 'tags': [], 'metadata': {'title': 'a'}}}; monkeypatch.setattr(GA, 'cover_of', lambda h: 'http://x/y.jpg'); abs_['asked'].clear()
    assert H.chosen(A, 'l_a') is E.chosen2568('l_a') is stays
    if stays: assert GA.put_cover(A, E, 'a', 'l_a', {'title': 'a'}, it, {}, {}, set()) == '' and not MM.cover_step(A, E, 'l', it, 'http://x/y.jpg', {}, False) and not abs_['asked'] and not abs_['posts']
    late = {'code': 'WRONG', 'ts': time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())}; assert not H.chosen(A, 'l_a', late)


def test_the_steps_ask_the_one_question():
    src = lambda m: open(m.__file__, encoding='utf-8').read()
    for m, n in ((A, 1), (GA, 1), (MM, 1), (E, 1)): assert src(m).count('HC2620.chosen(') == n, m.__name__
    assert not any('HC2620.yours(' in src(m) for m in (A, GA, MM))


# ---- F2621
@pytest.fixture
def clock(monkeypatch):
    c = {'t': 1000.0}; monkeypatch.setattr(PU.time, 'monotonic', lambda: c['t']); PU._S.update(last=1000.0, at='Authors', since=1000.0, loops=[]); return c


def test_a_line_when_nothing_was_said(clock, caplog):
    caplog.set_level(20); it = PU.each(range(40), 'further sources', 'people'); [next(it) for _ in range(13)]; clock['t'] += 24; assert not PU.look()
    clock['t'] += 1; assert PU.look() and caplog.messages[-1] == '   ⏳ further sources: 12 of 40 people, less than a minute left'
    clock['t'] += 95; assert PU.look() and '12 of 40 people, about 5 min left' in caplog.messages[-1]; assert not PU.look()
    it.close(); clock['t'] += 30; assert PU.look() and caplog.messages[-1] == '   ⏳ Authors: still at work (2:30 min)'


def test_no_time_without_a_measure(clock):
    it = PU.each(range(9), 'x'); next(it); next(it); clock['t'] += 60; assert PU.line() == '   ⏳ x: 1 of 9'; it.close(); assert not PU._S['loops']


def test_a_book_kept_back_is_no_line(clock, monkeypatch):
    r = A._BookLogRouter([logging.NullHandler()]); rec = logging.LogRecord('x', 20, 'f', 1, 'm', (), None); clock['t'] += 40; monkeypatch.setattr(A._TL, 'logbuf', [], raising=False); r.emit(rec); assert PU._S['last'] == 1000
    r.flush_book(); assert PU._S['last'] == 1040


def test_no_line_after_the_end_and_a_new_run_begins_anew(clock, monkeypatch):
    PU._S['on'] = None; PU.stop(); clock['t'] += 500; assert not PU.look()
    monkeypatch.setattr(PU.threading, 'Thread', lambda **k: type('T', (), {'start': lambda s: None, 'is_alive': lambda s: True})()); PU.start(); clock['t'] += 30; assert PU.look(); PU._S['on'] = None
    s = open(A.__file__, encoding='utf-8').read(); assert "not (ONLY_ITEMS or EBOOK_ONLY): PU.start()" in s and 'PU.stop()' in s.split('def log_run_summary')[1][:400]


def test_a_loop_that_breaks_off_leaves_no_place_behind(clock):
    try:
        for x in PU.each(range(9), 'x'): raise ValueError
    except ValueError: pass
    import gc; gc.collect(); assert not PU._S['loops']


def test_the_web_ui_reads_no_step_out_of_it():
    from webui import core as C
    assert not C.RE_STEP805.search('2026-12-26 19:42:18,069 - INFO -    ⏳ Authors, further sources: 12 of 40 people, about 3 min left\n')


# ---- F2622
def test_whose_text_it_is(monkeypatch, tmp_path):
    f = tmp_path / 'changes.jsonl'; monkeypatch.setattr(A, 'CHANGES_FILE', str(f)); block = lambda n: A.build_block(n) if hasattr(A, 'build_block') else ''
    line = lambda k, old, new, src: json.dumps({'run': 'r0', 'ts': '2026-12-20T00:00:00+00:00', 'item': k, 'key': k, 'field': 'description', 'old': old, 'new': new, 'source': src, 'dry_run': False}) + '\n'
    monkeypatch.setattr(A, '_undo_sig', lambda f_, v: str(v or '').split('|')[-1])
    f.write_text(line('a', 'text', '4.5|text', 'ratings') + line('b', '', 'theirs', 'hardcover_meta') + line('c', 'x', 'y', 'desc_tidy940') + line('d', '', 'theirs', 'hardcover_meta') + line('d', 'theirs', 'yours', 'manual'))
    A._JOURNAL_LAST.clear(); A._TEXT_OURS2622.clear()
    try: assert [k for k in 'abcd' if A.text_ours2622(k)] == ['b'] and A.journal_last('b', 'description') is None
    finally: A._JOURNAL_LAST.clear(); A._TEXT_OURS2622.clear()


def test_the_real_rating_lines_do_not_make_a_text_ours(monkeypatch, tmp_path):
    pass
    f = tmp_path / 'changes.jsonl'; monkeypatch.setattr(A, 'CHANGES_FILE', str(f)); fr = '<p>Le roi est mort et la reine ne sait pas que le pays est perdu.</p>'
    block = '─── Ratings &amp; Infos ───<br />Hardcover (8):<br />⭐ 4.4 / 5 - Rating<br />───────────────<br />'; assert A.RE_RATING_BLOCK.search(block + fr)
    line = lambda k, old, new, src: json.dumps({'run': 'r0', 'ts': '2026-12-20T00:00:00+00:00', 'item': k, 'key': k, 'field': 'description', 'old': old, 'new': new, 'source': src, 'dry_run': False}) + '\n'
    f.write_text(line('a', fr, block + fr, 'ratings') + line('b', '', block, 'ratings') + line('c', '', block + fr, 'hardcover_meta')); A._JOURNAL_LAST.clear(); A._TEXT_OURS2622.clear()
    try: assert [k for k in 'abc' if A.text_ours2622(k)] == ['c']
    finally: A._JOURNAL_LAST.clear(); A._TEXT_OURS2622.clear()
