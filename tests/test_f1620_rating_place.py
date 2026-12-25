"""F1620 ff. (user 2026-12-25): the rating block at the end of the description - reading, moving there and back, the traps, the job, its undo, the web UI."""
import json, os, re, sys, tempfile, types
os.environ['CONFIG_DIR'] = __import__('tempfile').mkdtemp()  # the web UI writes its key at the first import; /config is read-only in the gate
os.environ.setdefault('DATA_DIR', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import pytest
import abs_ratings as A, abs_series as S, brake as BR, ebook_meta as E, rating_block as RB

E.A = A
AUD = {'count': 120, 'overall': 4.6, 'performance': 4.8, 'story': 4.5, 'asin': 'B00TEST001', 'domain': 'www.audible.com'}
LINES = ('─── Ratings &amp; Infos ───<br />Audible (120):<br /><a href="https://www.audible.com/pd/B00TEST001" target="_blank">🏆</a> ⭐⭐⭐⭐✨ 4.6 / 5 - Overall<br />🎙️ ⭐⭐⭐⭐⭐ 4.8 / 5 - Performance<br />'
         'Goodreads (5):<br />🏆 ⭐⭐⭐⭐ 4.1 / 5 - Rating')
END = '<br />' + '─' * 15
OPEN = LINES  # the closing line taken off by hand
LINES += END
TOP = LINES + '<br />'
BR2, BR1 = '<br /><br />', '<br />'


@pytest.fixture(autouse=True)
def _set(monkeypatch):
    for k, v in (('RATING_POSITION', 'bottom'), ('RATING_LABELS', 'en'), ('RATING_ICONS', 'yellow_stars'), ('RATING_ORDER', ['Audible', 'Goodreads', 'Hardcover']), ('RATING_MIN_COUNT', 0), ('RATING_LINKS', True)): monkeypatch.setattr(A, k, v)


def seen(html):
    """The lines a browser shows: ABS's sanitizer (only its tags), <br> and the ends of p / ul / ol / li."""
    t = re.sub(r'(?i)</?(?!(?:p|ol|ul|li|a|strong|em|del|br|b|i)\b)[a-z0-9]+[^<>]*>', '', html); t = re.sub(r'\n', ' ', t)
    out, cur = [], ''
    for x in re.split(r'(?i)(<br\s*/?>|</?(?:p|ul|ol|li)\b[^<>]*>)', t):
        if re.match(r'(?i)<br', x): out.append(cur); cur = ''
        elif re.match(r'(?i)</?(?:p|ul|ol|li)\b', x):
            if cur.strip(' '): out.append(cur)  # a last <br> in a paragraph makes no line of its own
            cur = ''
        else: cur += re.sub(r'<[^<>]*>', '', x)
    return [x.strip(' ') for x in [*out, cur]]


ENDS = [('Plain text.', BR2), ('A line.<br />', BR2), ('A line.<br /><br />', BR2), ('<p>One.</p>', BR1), ('<p>One.</p> ', BR1), ('<p>One.</p><p>Two.</p><p></p>', BR1), ('<p>One.<br /></p>', BR1), ('<p>One.<br /><br /></p>', ''),
        ('<b>Bold <i>end.</i></b>', BR2), ('<p><b>Bold end.</b></p>', BR1), ('<i>One.<br /></i>', BR1), ('Books:<ul><li>One</li><li>Two</li></ul>', BR1), ('<ol><li><i>One</i></li></ol>', BR1),
        ('<div>One.</div>', BR2), ('<blockquote>One.</blockquote>', BR2), ('One line.\nThe next.\n', BR2), ('One.</p>', BR1), ('<p>One.</p><p>\xa0</p>', '')]


@pytest.mark.parametrize('text,gap', ENDS)
def test_one_empty_line_behind_every_kind_of_ending(text, gap):
    new, why = RB.move(TOP + text, 'bottom')
    assert why == '' and new.endswith(gap + LINES) and new.startswith(re.sub(r'(?:\s|<br />)+$', '', text)), new
    s = seen(new); i = next(k for k, x in enumerate(s) if x.startswith('───'))
    assert i and [x for x in s[:i] if x.strip('\xa0')] and s[i - 1].strip('\xa0') == '' and s[i - 2].strip('\xa0'), s
    assert s[i + 1] == 'Audible (120):' and len(s[i:]) == 7 and s[-1] == '─' * 15, s
    assert RB.move(new, 'bottom') == (None, 'right')
    back, _ = RB.move(new, 'top')
    assert back == TOP + re.sub(r'(?:\s|<br />)+$', '', text)
    assert RB.move(back, 'top') == (None, 'right') and RB.move(back, 'bottom')[0] == new


def test_open_tags_are_closed_in_front_of_the_block():
    for t, e in (('<p>One <b>two', '<p>One <b>two</b></p>'), ('<p>One.<p>Two.', '<p>One.<p>Two.</p>'), ('<i>One.', '<i>One.</i>')):
        new = RB.move(TOP + t, 'bottom')[0]
        assert new == e + (BR1 if e.endswith('</p>') else BR2) + LINES, new
        assert RB.move(new, 'bottom') == (None, 'right')


def test_empty_description_block_alone():
    for d in (TOP, LINES, TOP + '<p></p>'):  # alone it is at the top and at the bottom
        assert RB.move(d, 'bottom') == RB.move(d, 'top') == (None, 'right')
    assert RB.move(OPEN, 'top') == (TOP, '') and RB.move(OPEN, 'bottom') == (LINES, '') and RB.join('<p></p>', LINES, 'bottom') == LINES
    assert set(A.parse_rating_block(LINES)) == {'Audible', 'Goodreads'} and A.strip_rating_block(LINES) == ''
    assert A.build_description(LINES, {}, A.parse_rating_block(LINES)).startswith('─── Ratings')


def test_the_preview_books_are_right_already():
    d = '<p>Text.</p><br /><br />' + LINES
    assert RB.move(d, 'bottom') == (None, 'right') and A.build_description(d, {}, A.parse_rating_block(d)) == d
    new = A.build_description(d, {'Audible': {**AUD, 'count': 121}}, A.parse_rating_block(d)); assert new.startswith('<p>Text.</p><br>─── R') and 'Audible (121)' in new
    assert RB.move('<p>Text.</p><br /><br />' + OPEN, 'bottom') == ('<p>Text.</p><br />' + LINES, '')  # the line comes back


def test_own_dashes_and_the_word_ratings():
    own = '<p>Ratings do not matter.</p><p>───────────────<br />⭐ Ratings of the critics<br />Five of five.<br />─────</p><p>The end. Audible (the shop) says so.</p>'
    d = TOP + own
    assert RB.RE_BLOCK.findall(d) == [TOP] and RB.without(d) == own  # never to the end of the text
    new = RB.move(d, 'bottom')[0]
    assert new == own + BR1 + LINES and RB.without(new) == own and RB.move(new, 'top')[0] == d
    assert RB.move(own, 'bottom') == (None, 'none') and A.parse_rating_block(own) == {}


def test_damaged_and_double_blocks_are_left_alone():
    assert RB.move(OPEN + '<br />The text.<br />───────────────<br />More.', 'bottom') == (None, 'damaged')
    assert RB.move('─── Ratings &amp; Infos ───<br />The text of the book.', 'bottom') == (None, 'damaged')
    assert RB.move(TOP + 'Text' + BR2 + LINES, 'bottom') == (None, 'two')
    assert 'The text.' in A.strip_rating_block(OPEN + '<br />The text.')


@pytest.mark.parametrize('pos', ['bottom', 'top'])
def test_saved_in_the_web_editor_of_abs(pos, monkeypatch):
    """A description edited by hand in ABS comes back in paragraphs, the block in one of them, '</p>' right behind its last line ('Nightmares', 2026-12-25)."""
    monkeypatch.setattr(A, 'RATING_POSITION', pos); text = '<p><strong>Bleak.</strong></p><p>The end.</p>'
    for d, t in ((text + '<p><br /><br />' + OPEN + '</p>', text), ('<p>One.<br /><br />Two.' + BR2 + OPEN + '</p>', '<p>One.<br /><br />Two.</p>'), ('<p>' + OPEN + '</p>', ''), (text + '<p>' + LINES + '</p>', text), ('<p>' + LINES + '</p>' + text, text), ('<p>' + TOP + 'One.</p>', '<p>One.</p>')):
        new, why = RB.move(d, pos); want_ = (t + (BR1 if t else '') + LINES) if pos == 'bottom' else TOP + t
        assert why == ('' if new else 'right') and new in (None, want_) and (new or OPEN not in d or LINES in d) and RB.move(new or d, pos) == (None, 'right'), d
        assert set(A.parse_rating_block(d)) == {'Audible', 'Goodreads'} and A.strip_rating_block(d) == A.strip_rating_block(t)
        for x in (d, want_):  # the ordinary step: one block with its line, and nothing left to do after it
            once = A.build_description(x, {}, A.parse_rating_block(x)); assert LINES.count('<br') and len(RB.RE_BLOCK.findall(once)) == 1 and RB.RE_CLOSED.search(RB.cut(once)[1]), once
            assert A.normalize_desc(A.build_description(once, {}, A.parse_rating_block(once))) == A.normalize_desc(once) and (once == x or A.normalize_desc(once) == A.normalize_desc(want_)), once


def test_text_you_wrote_behind_the_block():
    new = RB.move('Text.' + BR2 + LINES + '<br />My note.', 'bottom')[0]
    assert new == 'Text.<br><br>My note.' + BR2 + LINES and RB.move(new, 'bottom') == (None, 'right')


@pytest.mark.parametrize('text', [t for t, _ in ENDS if t.strip()])
def test_the_ordinary_step_finds_nothing_after_the_job(text, monkeypatch):
    """What the ordinary step makes of a moved book is what stands there - unless it would have changed the text at the old place, too."""
    for pos in ('top', 'bottom'):
        monkeypatch.setattr(A, 'RATING_POSITION', pos)
        d = RB.move(TOP + text, pos)[0] or TOP + text
        for tidy in (True, False):
            once = A.build_description(d, {}, A.parse_rating_block(d), tidy=tidy)
            if '\n' not in text: assert A.normalize_desc(once) == A.normalize_desc(d), (pos, once)
            assert A.build_description(once, {}, A.parse_rating_block(once), tidy=tidy) == once and len(RB.RE_BLOCK.findall(once)) == 1
            assert RB.move(once, pos) == (None, 'right')


def test_new_ratings_replace_the_block_at_the_bottom():
    d = A.build_description('<p>Text.</p>', {'Audible': AUD}, {})
    assert d.startswith('<p>Text.</p><br>─── Ratings') and d.endswith('Story<br>───────────────')
    d2 = A.build_description(d, {'Audible': {**AUD, 'count': 121}, 'Goodreads': {'count': 5, 'val': '4.1'}}, A.parse_rating_block(d))
    assert d2.count('─── Ratings') == 1 and 'Audible (121)' in d2 and 'Goodreads (5)' in d2


def test_other_readers_of_the_block(monkeypatch):
    # F1623: sentences about the recording in front of the block
    text = '<p>A long story about a ship and its crew, far away from every harbour they know.</p><p>Narrated by Full Cast.</p>'
    d = RB.move(TOP + text, 'bottom')[0]; monkeypatch.setattr(E, 'RE_AUDIO_TEXT', re.compile('Narrated')); monkeypatch.setattr(E, 'RE_REC_SENTENCE752', re.compile(r'<p>Narrated by[^<]*</p>'))
    new = E.ebook_description752(d)
    assert new == '<p>A long story about a ship and its crew, far away from every harbour they know.</p>' + BR1 + LINES
    assert E.ebook_description752(TOP + text) == TOP + '<p>A long story about a ship and its crew, far away from every harbour they know.</p>'
    # two volumes with one text: the block is no part of it, wherever it stands
    long_ = '<p>' + 'The same text of two books, long enough to be compared. ' * 4 + '</p>'
    recs = [{'lib': 'l', 'id': str(i), 'asin': f'A{i}', 'title': 't', 'description': x} for i, x in enumerate((TOP + long_, RB.move(TOP.replace('120', '9') + long_, 'bottom')[0]))]
    assert S.shared_descriptions({'dry_run': True}, recs) == ['l_0', 'l_1']


def test_web_keeps_the_block_where_it_is(monkeypatch):
    from webui import core
    monkeypatch.setattr(core, 'load_settings', lambda: {'RATING_POSITION': 'bottom'})
    assert core.keep_rating_block('Short.' + BR2 + LINES, '<p>New.</p>') == '<p>New.</p>' + BR1 + LINES  # F1624: 'Short.' is less than half of it
    assert core.keep_rating_block(TOP + 'Short.', 'New.') == TOP + 'New.' and core.keep_rating_block(TOP, 'New.') == 'New.' + BR2 + LINES
    assert core.keep_rating_block('Text', 'New.') == 'New.' and core.RE_RATING_BLOCK_W is A.RE_RATING_BLOCK


class Abs:
    """ABS: listing, batch/get, PATCH (its sanitizer writes <br />)."""
    def __init__(s, books): s.b = {b['id']: b for b in books}; s.patched = []; s.t = 5000
    def R(s, d, c=200): return types.SimpleNamespace(status_code=c, json=lambda: json.loads(json.dumps(d)), text='', headers={})
    def get(s, u, **k):
        if u.endswith('/api/tasks'): return s.R({'tasks': []})
        if '/api/libraries/' in u: return s.R({'results': [b for b in s.b.values() if b['libraryId'] == u.split('/')[-2]]})
        return s.R(s.b[u.split('/')[-1]])
    def post(s, u, json=None, **k): assert u.endswith('/items/batch/get'); return s.R({'libraryItems': [s.b[i] for i in json['libraryItemIds'] if i in s.b]})
    def patch(s, u, json=None, **k):
        i = u.split('/')[-2]; assert list(json) == ['metadata'] and list(json['metadata']) == ['description']; s.t += 1
        s.b[i]['media']['metadata']['description'] = json['metadata']['description'].replace('<br>', '<br />'); s.b[i]['updatedAt'] = s.t; s.patched.append(i); return s.R({})


def bk(i, desc, lib='aud', tags=()): return {'id': i, 'libraryId': lib, 'updatedAt': 1000, 'path': '/x/' + i, 'media': {'tags': list(tags), 'coverPath': '/c', 'metadata': {'title': 'T' + i, 'description': desc}}}


@pytest.fixture
def job(monkeypatch, tmp_path):
    abs_ = Abs([*(bk(f'a{i}', TOP + f'<p>Text {i}.</p>') for i in range(230)), bk('e1', TOP + 'E-book.', 'eb'), bk('lk', TOP + 'Locked.', tags=['lock_description']), bk('la', TOP + 'Locked.', tags=['lock_all']), bk('no', 'No ratings.'), bk('nd', None),
                bk('dm', OPEN + '<br />Damaged.'), bk('ok', 'There.' + BR2 + LINES)])
    for k, v in (('abs_session', abs_), ('ABS_URL', 'http://abs'), ('LIBRARY_IDS', ['aud']), ('EBOOK_LIBRARY_IDS', ['eb']), ('ONLY_ITEMS', []), ('DRY_RUN', False), ('SCRIPT_DIR', str(tmp_path)), ('CHANGES_FILE', str(tmp_path / 'changes.jsonl')),
                 ('PLANNED_FILE', str(tmp_path / 'planned.jsonl')), ('RUN_ID', 'r1'), ('_JOURNAL_LAST', {}), ('_UNDONE_VAL', {}), ('_OWN_TS', {}), ('_BLOCK_KEYS', {}), ('OUR_WRITTEN', set()), ('LAST_WRITTEN', {})): monkeypatch.setattr(A, k, v)
    (tmp_path / 'ebook_state.json').write_text(json.dumps({'e1': {'t': 2000}, 'e2': {'t': 1}}))
    (tmp_path / 'cover_text.json').write_text(json.dumps({'x': {}, 'i': {'a1': ['1000|/c|7|x', 'md5'], 'a2': ['900|/c|7|x', 'md5']}}))
    (tmp_path / 'audio_cover_state.json').write_text(json.dumps({'a1': {'sig': '1000|/c'}, 'a3': {'a': 'tok'}}))
    monkeypatch.setattr(BR, 'RUN', BR._Run()); monkeypatch.setattr(BR.RUN, 'libs', {'aud': 236}, raising=False)
    return abs_, tmp_path


def texts(a): return {i: b['media']['metadata']['description'] for i, b in a.b.items()}


def test_the_job(job, monkeypatch, caplog):
    a, d = job; before = texts(a); caplog.set_level('INFO')
    A.move_ratings_pass()
    after = texts(a); assert len(a.patched) == 231 == len(set(a.patched)), 'more than the brake allows, none held'
    assert after['a7'] == '<p>Text 7.</p>' + BR1 + LINES and after['e1'] == 'E-book.' + BR2 + LINES
    assert {i for i in after if after[i] == before[i]} == {'lk', 'la', 'no', 'nd', 'dm', 'ok'}
    log = caplog.text; assert "Left alone: 'Tdm'" in log and 'locked 2' in log and '(231/231) [ETA:' in log and 'moved in 231' in log
    st = json.loads((d / 'ebook_state.json').read_text()); assert st['e1']['t'] >= a.b['e1']['updatedAt'] and st['e2'] == {'t': 1}
    c = json.loads((d / 'cover_text.json').read_text())['i']; assert c['a1'][0] == f"{a.b['a1']['updatedAt']}|/c|7|x" and c['a2'][0].startswith('900|')
    assert json.loads((d / 'audio_cover_state.json').read_text())['a1']['sig'] == f"{a.b['a1']['updatedAt']}|/c"
    j = [json.loads(l) for l in open(d / 'changes.jsonl', encoding='utf-8')]; assert len(j) == 231 and {(e['source'], e['field'], e['run']) for e in j} == {('rating_position', 'description', 'r1')} and not any(e.get('counted') for e in j)
    a.patched.clear(); A.move_ratings_pass(); assert not a.patched  # a second start writes nothing
    monkeypatch.setattr(A, 'RATING_POSITION', 'top'); A.move_ratings_pass(); assert {i: t for i, t in texts(a).items() if i != 'ok'} == {i: t for i, t in before.items() if i != 'ok'} and texts(a)['ok'] == TOP + 'There.'


def test_the_job_dry_and_single_books(job, monkeypatch):
    a, d = job; monkeypatch.setattr(A, 'DRY_RUN', True); A.move_ratings_pass()
    assert not a.patched and len(open(d / 'planned.jsonl', encoding='utf-8').readlines()) == 231 and not (d / 'changes.jsonl').exists()
    monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'ONLY_ITEMS', ['aud_a3', 'eb_e1']); A.move_ratings_pass(); assert sorted(a.patched) == ['a3', 'e1']


def test_a_text_changed_after_the_listing_is_not_overwritten(job, monkeypatch):
    a, _ = job; monkeypatch.setattr(A, 'ONLY_ITEMS', ['aud_a3']); p = a.post
    def post(u, json=None, **k): a.b['a3']['media']['metadata']['description'] = TOP + 'Yours.'; return p(u, json=json, **k)
    a.post = post; A.move_ratings_pass(); assert texts(a)['a3'] == 'Yours.' + BR2 + LINES


def test_notes_of_the_chapter_look_and_a_book_changed_again(job):
    # F1627: ABS's new stamp made the quick mode look at the audio of every moved book (1000 a look: a file swapped by the chain waited behind them); a book changed again AFTER our write keeps its old notes
    a, d = job; (d / 'cache').mkdir(); f = d / 'cache' / 'chapter_files_seen.json'; f.write_text(json.dumps({'aud_a1': 1000, 'aud_a2': 900, 'aud_a3': [1000], 'aud_a5': 1000})); real = a.patch
    def patch(u, **k):
        r = real(u, **k)
        if u.split('/')[-2] == 'a5': a.b['a5']['updatedAt'] = int(__import__('time').time() * 1000) + 60000
        return r
    a.patch = patch; A.move_ratings_pass(); s = json.loads(f.read_text())
    assert s == {'aud_a1': a.b['a1']['updatedAt'], 'aud_a2': 900, 'aud_a3': [a.b['a3']['updatedAt']], 'aud_a5': 1000}


def test_stop_saves_the_notes_and_the_rest_goes_on(job, monkeypatch):
    import signal
    a, d = job; real, n, old = a.patch, [], signal.getsignal(signal.SIGTERM); monkeypatch.setattr(A, 'LIBRARY_IDS', []); a.b['e1']['updatedAt'] = 1000
    for i in range(150): a.b[f'b{i}'] = bk(f'b{i}', TOP + 'E-book.', 'eb')
    (d / 'ebook_state.json').write_text(json.dumps({i: {'t': 2000} for i, b in a.b.items() if b['libraryId'] == 'eb'}))
    def patch(u, **k):
        n.append(u)
        if len(n) == 30: os.kill(os.getpid(), signal.SIGTERM)
        return real(u, **k)
    a.patch = patch; assert A.move_ratings_pass() == 'stopped' and signal.getsignal(signal.SIGTERM) == old
    assert 30 <= len(a.patched) <= 100 and len(a.patched) == len(open(d / 'changes.jsonl', encoding='utf-8').readlines())
    st = json.loads((d / 'ebook_state.json').read_text()); assert {i for i, s in st.items() if s['t'] > 2000} == set(a.patched)
    a.patch = real; assert A.move_ratings_pass() is None and len(a.patched) == 151 == len(set(a.patched))
    # while it only waits for ABS: at once
    monkeypatch.setattr(A, 'RATING_POSITION', 'top'); a.post = lambda *x, **k: os.kill(os.getpid(), signal.SIGTERM) or a.R({}); a.patched.clear(); assert A.move_ratings_pass() == 'stopped' and not a.patched


def test_abs_that_does_not_answer_ends_the_job(job, monkeypatch):
    a, d = job; waits = []; monkeypatch.setattr(A.time, 'sleep', waits.append); monkeypatch.setattr(A, 'TASK_FAILED', set()); monkeypatch.setitem(A.stats, 'failed', 0); real, post = a.patch, a.post; n = []
    def patch(u, **k): n.append(u); raise A.requests.exceptions.ReadTimeout('slow')
    a.patch = patch; A.move_ratings_pass(); assert 12 <= len(n) <= 16 and A.TASK_FAILED and not a.patched and not (d / 'changes.jsonl').exists()  # not 231 x 30 s
    a.patch = real; A.TASK_FAILED.clear(); a.post = lambda *x, **k: a.R('busy', 503); waits.clear(); A.move_ratings_pass(); assert waits == [3, 7, 15, 30] and A.TASK_FAILED and not a.patched
    k = []; a.post = lambda *x, **y: post(*x, **y) if len(k) > 1 else k.append(1) or a.R('busy', 503); A.TASK_FAILED.clear(); A.move_ratings_pass(); assert len(a.patched) == 231 and not A.TASK_FAILED  # a restart of ABS is waited for


def test_a_slow_abs_the_text_is_read_again(job, monkeypatch):
    a, _ = job; monkeypatch.setattr(A, 'ONLY_ITEMS', ['aud_a3']); p = a.post; t = [0.0]
    def post(u, json=None, **k): r = p(u, json=json, **k); return types.SimpleNamespace(json=lambda x=r.json(): a.b['a3']['media']['metadata'].update(description=TOP + 'Yours.') or x)
    a.post = post; real = A.time.monotonic; monkeypatch.setattr(A.time, 'monotonic', lambda: t.__setitem__(0, t[0] + 21) or real() + t[0])
    A.move_ratings_pass(); assert texts(a)['a3'] == 'Yours.' + BR2 + LINES


def test_apply_of_the_test_run_makes_no_book_due(job, monkeypatch):
    import abs_apply as AP
    a, d = job; monkeypatch.setattr(A, 'DRY_RUN', True); A.move_ratings_pass(); os.replace(d / 'planned.jsonl', d / 'planned_changes_dry.jsonl')
    for k, v in (('REPORT_DIR', str(d)), ('RUN_ID', 'r2'), ('ABS_BACKUP', False), ('setup_logging', lambda: None), ('LAST_WRITTEN_FILE', str(d / 'last_written.json'))): monkeypatch.setattr(A, k, v)
    monkeypatch.setattr(sys, 'argv', ['abs_apply.py', '--run', 'dry', '--apply']); assert AP.main() == 0 and len(a.patched) == 231
    assert json.loads((d / 'ebook_state.json').read_text())['e1']['t'] >= a.b['e1']['updatedAt'] and json.loads((d / 'audio_cover_state.json').read_text())['a1']['sig'] == f"{a.b['a1']['updatedAt']}|/c"


def test_undo_of_the_run(job, monkeypatch):
    import abs_undo as U
    a, d = job; before = texts(a); A.move_ratings_pass()
    for k, v in (('SCRIPT_DIR', str(d)), ('CHANGES_FILE', str(d / 'changes.jsonl')), ('UNDONE_FILE', str(d / 'undone.jsonl')), ('LAST_WRITTEN_FILE', str(d / 'last_written.json'))): monkeypatch.setattr(U, k, v)
    a.headers = {}; monkeypatch.setattr(U.requests, 'Session', lambda: a); monkeypatch.setenv('ABS_URL', 'http://abs'); monkeypatch.setenv('API_TOKEN', 'x')
    monkeypatch.setattr(sys, 'argv', ['abs_undo.py', '--run', 'r1', '--apply']); assert not U.main() and texts(a) == before
    assert json.loads((d / 'ebook_state.json').read_text())['e1']['t'] >= a.b['e1']['updatedAt']
    for x in (A._JOURNAL_LAST, A._UNDONE_VAL, A._OWN_TS): x.clear()
    A.journal_last('aud_a3', 'asin'); assert 'aud_a3' in A._OWN_TS and not A.undone_before('aud_a3', 'description', TOP + '<p>Text 3.</p>')  # no text of yours was undone
    a.patched.clear(); A.move_ratings_pass(); assert len(a.patched) == 231  # and the button works again


def test_brake_never_counts_the_place():
    assert not BR.loses(A, 'description', TOP + 'Text.', 'Text.' + BR2 + LINES) and 'rating_position' in BR.WHOLE


def test_remove_ratings_with_the_other_place_in_the_settings(monkeypatch):
    seen_ = []; monkeypatch.setattr(A, 'abs_update', lambda iid, key, t, up, *a, **k: seen_.append(up['description']) or True)
    for k, v in (('REMOVE_RATINGS', {'Goodreads'}), ('ONLY_ITEMS', []), ('LIBRARY_IDS', ['aud']), ('DRY_RUN', True), ('ABS_URL', 'http://abs'), ('abs_session', Abs([bk('1', TOP + 'Text.'), bk('2', 'Text.' + BR2 + LINES)]))): monkeypatch.setattr(A, k, v)
    A.remove_ratings_pass(); top, bottom = seen_
    assert top.endswith('───────────────<br>Text.') and bottom.startswith('Text.<br><br>─── R') and bottom.endswith('Performance<br>───────────────') and all(len(RB.RE_BLOCK.findall(x)) == 1 and 'Goodreads' not in x for x in seen_), seen_


def test_the_button(monkeypatch, tmp_path):
    from webui import app as W, core
    started, saved, st = [], [], {'RATING_POSITION': 'top', 'ABS_URL': 'x', 'API_TOKEN': 'x'}
    monkeypatch.setattr(core, 'load_settings', lambda: dict(st)); monkeypatch.setattr(core, 'save_settings', lambda s, force=False: saved.append(s['RATING_POSITION']))
    monkeypatch.setattr(core.RUNNER, 'running', lambda: False); monkeypatch.setattr(core.RUNNER, 'start', lambda *a, **k: started.append((a, k)) or ('rid', None))
    c = W.app.test_client()
    with c.session_transaction() as s: s['auth'] = True
    assert c.post('/ratings/move', data={'position': 'bottom'}).status_code == 302 and saved == ['bottom'] and started[0][1]['run_settings'] == {'MOVE_RATINGS': True, 'RATING_POSITION': 'bottom', 'ABS_BACKUP': False} and not started[0][1]['dry_run']
    c.post('/ratings/move', data={'position': 'bottom', 'dry': 'on'}); assert saved == ['bottom'] and started[1][1]['dry_run']
    c.post('/ratings/move', data={'position': 'middle'}); assert started[2][1]['run_settings']['RATING_POSITION'] == 'top' and 'RATING_POSITION' in core.RUN_OVERRIDABLE
    # another run is active: nothing saved, a message; without a login: nothing at all; the page in both languages
    n = len(started); monkeypatch.setattr(core.RUNNER, 'running', lambda: True); monkeypatch.setattr(core.RUNNER, 'start', lambda *a, **k: (None, 'A scan is already running.')); saved.clear()
    r = c.post('/ratings/move', data={'position': 'bottom'}); assert r.status_code == 302 and '/settings' in r.location and not saved
    r = W.app.test_client().post('/ratings/move', data={'position': 'bottom'}); assert '/login' in r.location and not saved and len(started) == n
    monkeypatch.setattr(core, 'abs_libraries', lambda *a, **k: []); monkeypatch.setattr(core, 'load_settings', lambda: {**{f[0]: f[3] for f in core.FIELDS}, **st, 'UI_LANGUAGE': st.get('l', 'en')})
    for l_, w_ in (('en', 'Change now'), ('de', 'Jetzt ändern')): st['l'] = l_; h = c.get('/settings').get_data(as_text=True); assert f'>{w_}</button>' in h and 'id="moverat"' in h and 'name="position" value="top"' in h
    from webui import i18n_de
    src = open(os.path.join(os.path.dirname(core.__file__), 'i18n_de.py'), encoding='utf-8').read()
    for t in (started[0][1]['label'], started[2][1]['label'], 'Change now'): assert f"'{t}'" in src, t
