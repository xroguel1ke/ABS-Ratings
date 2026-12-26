"""F1650 - F1653 (2026-12-25): what was still open in the stock, solved as kinds. F1650 the reader who was heard against the record of an edition the search had left open; F1651 a kept position 0 of Hardcover from
before F1414; F1652 the editor from the book's own pages when Hardcover names nobody; F1653 white or cream strips above and below a cover."""
import io, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import abs_ratings as A, anthologies as AN, ebook_meta as E, spoken_narrators as SN
from PIL import Image, ImageDraw
from test_f957_spoken_narrators import lib, KAFKA  # noqa: F401 (the fixture)
from test_f1200_spoken_proof import cat  # noqa: F401
from test_f896_side_bars import world, LIB, EB  # noqa: F401
E.A = A


# ---------------------------------------------------------------------------------------------- F1650
def book(cat, monkeypatch, tmp_path, status='open', evidence=('author', 'runtime'), **aud):
    """'Die Verwandlung' as it lies there: heard 'Martin Schliederer', no source knows the name, B0B1QKF5ZX open on the review list."""
    k = cat.add('k', 'Die Verwandlung', ['Franz Kafka']); cat.its['k']['media']['duration'] = 8120; cat.its['k']['media']['metadata']['language'] = 'German'
    cat.say('k', KAFKA, '', ['Martin Schliederer'], language='de', duration=8120)
    d = {'asin': 'B0B1QKF5ZX', 'title_raw': 'Kafka.Die Verwandlung', 'authors_raw': ['Franz Kafka'], 'narrators_raw': ['Martin Schlieder'], 'runtime_sec': 8100, 'meta_raw': {'language': 'german'}, **aud}; got = []
    f = tmp_path / 'rq.json'; f.write_text(json.dumps([{'key': k, 'kind': 'asin', 'candidate': 'B0B1QKF5ZX', 'evidence': list(evidence), 'status': status}, {'key': k, 'kind': 'chapters', 'candidate': 'no chapters', 'status': 'open'}, None]))
    monkeypatch.setattr(A, 'REVIEW_FILE', str(f)); monkeypatch.setattr(A, 'get_audible_data', lambda a, l, skip=(): got.append((a, l)) or (d if d.get('title_raw') else None)); return k, got


def test_the_record_of_the_open_edition_spells_the_heard_reader(cat, monkeypatch, tmp_path):
    k, got = book(cat, monkeypatch, tmp_path, narrators_raw=['Martin Schliederer']); assert cat.run() == {k: ['Martin Schliederer']} and got == [('B0B1QKF5ZX', 'German')] and cat.out[0][3] == SN.SOURCE
    assert 'asin' not in {f for _, f, *_ in cat.out}  # the ASIN stays on the list: a reader and a length are no proof of the product


def test_a_hearing_mistake_in_the_last_name(cat, monkeypatch, tmp_path):
    k, _ = book(cat, monkeypatch, tmp_path, narrators_raw=['Martin Schlieterer']); assert cat.run() == {k: ['Martin Schlieterer']}


@pytest.mark.parametrize('aud', [
    dict(narrators_raw=['Sven Görtz']), dict(narrators_raw=['Matthias Schliederer']), dict(narrators_raw=[]), dict(narrators_raw=['Martin Schliederer', 'Nina Petri']),  # another reader, first name, nobody, one more
    dict(narrators_raw=['Martin Schliederer'], runtime_sec=8300), dict(narrators_raw=['Martin Schliederer'], runtime_sec=0), dict(narrators_raw=['Martin Schliederer'], authors_raw=['Max Brod']),
    dict(narrators_raw=['Martin Schliederer'], title_raw='Das Urteil'), dict(narrators_raw=['Martin Schliederer'], meta_raw={'language': 'english'}), dict(narrators_raw=['Martin Schliederer'], meta_raw={})])
def test_a_record_that_does_not_fit_proves_nothing(cat, monkeypatch, tmp_path, aud):
    _, got = book(cat, monkeypatch, tmp_path, **aud); assert cat.run() == {} and len(got) == 1 and cat.run() == {} and len(got) == 1  # the answer is kept


def test_audible_silent_is_no_no_and_the_other_catalogue_is_asked_all_the_same(cat, monkeypatch, tmp_path):
    k, got = book(cat, monkeypatch, tmp_path, title_raw=''); assert cat.run() == {} and len(got) == 1 and [s for s, _ in cat.queries] == ['dnb'] and not any(q.startswith('audible') for q in SN.CAT)
    t = time.time; monkeypatch.setattr(time, 'time', lambda: t() + SN.BAD_AGAIN + 9); cat.run(); assert len(got) == 2


@pytest.mark.parametrize('kw', [dict(status='rejected'), dict(status='resolved'), dict(evidence=('title', 'author'))])
def test_only_open_entries_with_our_length(cat, monkeypatch, tmp_path, kw):
    _, got = book(cat, monkeypatch, tmp_path, narrators_raw=['Martin Schliederer'], **kw); assert cat.run() == {} and not got


def test_no_credit_no_question(cat, monkeypatch, tmp_path):
    """'Carrie': the edition is found by its length, but the recording names only the reader of the next book in an advertisement."""
    _, got = book(cat, monkeypatch, tmp_path, narrators_raw=['Campbell Scott']); cat.say('k', 'Als Gregor Samsa erwachte', "Coming soon Stephen King's The Shining, read by Campbell Scott.", ['Campbell Scott'], duration=8120)
    assert cat.run() == {} and not got


# ---------------------------------------------------------------------------------------------- F1651
def kept_answers(monkeypatch, kept, live):
    n = []; monkeypatch.setattr(E, 'answer_get855', kept.get); monkeypatch.setattr(E, 'answer_put855', lambda k, d, spread=None: kept.__setitem__(k, d))
    monkeypatch.setattr(E, '_hc_live855', lambda q, v: n.append(v['i']) or (live and {'books': [{'id': i, **live[i]} for i in v['i'] if i in live]})); return n


FS = lambda name, pos, details: {'cached_featured_series': {'position': pos, 'details': details, 'featured': True, 'series': {'name': name}}}


def test_a_position_0_from_before_is_asked_once_more(monkeypatch):
    kept = {E.key863(1): {'b': ['Regia Occulta', 'Eisenhorn #0']}, E.key863(2): {'b': ['New Spring', 'The Wheel of Time #0']}, E.key863(3): {'b': ['Xenos', 'Eisenhorn #1']}, E.key863(4): {'b': ['X', 'Y #10']}}
    n = kept_answers(monkeypatch, kept, {1: {'title': 'Regia Occulta', **FS('Eisenhorn', 0, '')}, 2: {'title': 'New Spring', **FS('The Wheel of Time', 0, '0')}})
    r, all_ = E.hc_series863([1, 2, 3, 4]); assert all_ and n == [[1, 2]] and r == {1: ('Regia Occulta', 'Eisenhorn'), 2: ('New Spring', 'The Wheel of Time #0'), 3: ('Xenos', 'Eisenhorn #1'), 4: ('X', 'Y #10')}
    assert E.hc_series863([1, 2, 3, 4])[0] == r and len(n) == 1


def test_a_silent_hardcover_leaves_the_old_answer(monkeypatch):
    kept = {E.key863(1): {'b': ['Regia Occulta', 'Eisenhorn #0']}}; n = kept_answers(monkeypatch, kept, None)
    assert E.hc_series863([1]) == ({1: ('Regia Occulta', 'Eisenhorn #0')}, True) and 'z' not in kept[E.key863(1)] and E.hc_series863([1, 9])[1] is False and len(n) == 2


# ---------------------------------------------------------------------------------------------- F1652
WRITERS = ['A. R. Morlan', 'Neil Gaiman', 'Kelly Link', 'Ray Vukcevich', 'Peter S. Beagle', 'Stephen King', 'Catherynne M. Valente', 'John Crowley']
STORIES = ''.join(f'<p>"Story {i}" by {n}. Copyright © {1978 + i} by {n}. First published in <i>Wizards</i>, edited by Jack Dann and Gardner Dozois.</p>' for i, n in enumerate(WRITERS))
HEAD = '<html><head><title>Cover</title></head><body><img alt="cover"/></body></html> <hr/> '; TITLE = '<h2><b>TAILS OF WONDER AND IMAGINATION</b><br/><b>edited by Ellen Datlow</b></h2>'
MADE = '<p>Tails of Wonder and Imagination © 2010 by Ellen Datlow<br/>© 2010 by Night Shade Books<br/>Cover illustration © 2010 by Catska Ench</p>'
T = lambda raw, ours='Stephen King', title='Tails of Wonder and Imagination': AN.titled1652(title, ours, raw, E.same_person889)


def test_the_book_names_its_editor():
    assert T(HEAD + TITLE + MADE + STORIES) == ['Ellen Datlow']
    assert T(HEAD + '<h1>Tails of Wonder\n and Imagination</h1><p>An Anthology</p><p>Edited by</p><p>Ellen <span>D</span>atlow</p><p>and Terri Windling</p>' + STORIES) == ['Ellen Datlow', 'Terri Windling']
    assert T('<p>Tails of Wonder and Imagination, edited by Ellen Datlow</p>' + STORIES) == ['Ellen Datlow']
    assert T('<p>TAILS OF WONDER AND IMAGINATION</p><p>EDITED BY ELLEN DATLOW</p>' + MADE + STORIES) == ['Ellen Datlow'] and T('<p>TAILS OF WONDER AND IMAGINATION</p><p>EDITED BY SEANAN MCGUIRE</p>' + STORIES) == []  # capitals only: McGuire or Mcguire?


def test_what_is_no_anthology_or_no_proof():
    one = ''.join(f'<p>"Story {i}" Copyright © {1970 + i} by Stephen King.</p>' for i in range(12)); made = '<p>Introduction © 2010 by Jane Doe</p><p>Cover design © 2010 by John Roe</p><p>Maps copyright © 2010 by Ann Poe</p><p>Translation © 2010 by Max Moe</p><p>© 2010 by Night Shade Books</p>'
    assert T(TITLE + one + made) == [] and T(TITLE + made) == [] and T(HEAD + STORIES + TITLE.replace('TAILS', 'TALES')) == []  # one author's stories, a book without its writers, another title
    assert T('<p>Stephen King</p>' + TITLE + STORIES) == [] and T(TITLE + '<p>Stephen King</p>' + STORIES) == [] and T(TITLE.replace('Ellen Datlow', 'Stephen King') + STORIES) == [] and T(TITLE.replace('Ellen Datlow', 'Owen King') + STORIES) == []  # our author on the title page, the editor himself, his son
    assert T(TITLE + STORIES, ours='Joe Hill') == []  # he has no story in it: the wrong file or another part
    assert T(TITLE.replace('edited by', 'by') + STORIES) == [] and T('<p>Legends</p><p>edited by Robert Silverberg</p>' + STORIES, title='Legends') == [] and T('') == [] and T(None) == []
    assert T(TITLE.replace('Ellen Datlow', 'the staff of Night Shade') + STORIES) == [] and T(TITLE.replace('Ellen Datlow', 'A Bc, D Ef, G Hi and J Kl') + STORIES) == []


def test_the_pass_reads_one_file_and_keeps_the_answer(monkeypatch):
    kept, wrote, n = {}, [], []; md = {'title': 'Tails of Wonder and Imagination', 'authorName': 'Stephen King', 'description': '', 'genres': [], 'language': 'English'}; it = {'id': '1', 'size': 7, 'path': '/x/a', 'media': {'tags': [], 'metadata': md}}
    page = [None]; rec = {'t': md['title'], 's': '', 'd': '', 'c': []}
    for k, v in dict(HC_CACHE={'E_1': {'id': 1}}, MANUAL_FIELDS={}, OVERRIDES={}, DRY_RUN=False, _UNDONE_VAL={}, USER_DROPS={}, journal_last=lambda k, f: None, abs_update=lambda i, k, t, up, em, src: wrote.append(([a['name'] for a in up['authors']], src)) or True).items(): monkeypatch.setattr(A, k, v)
    for k, v in dict(full=lambda i: {'media': {**it['media'], 'metadata': {**md, 'authors': [{'name': 'Stephen King'}]}}}, answer_get855=kept.get, answer_put855=lambda k, d, spread=None: kept.__setitem__(k, d), kept_roles1351=lambda i: ([], None), lib_series_names732=lambda l: set(), hc_twin834=lambda k, m: None,
                     _same_twin=lambda m, *a: (None, ''), epub_text889=lambda i: n.append(i) or page[0], fresh1190=lambda i: False, night1190=lambda: False).items(): monkeypatch.setattr(E, k, v)
    monkeypatch.setattr(AN, 'ask', lambda A_, E_, ids: ({1: rec}, 0)); run = lambda: AN.run(A, E, [('E', it)], False, {})
    run(); assert not n and not wrote  # by day no book of the stock is opened
    monkeypatch.setattr(E, 'night1190', lambda: True); run(); assert n == ['1'] and not kept and not wrote  # ABS gave no file: no answer
    page[0] = TITLE + MADE + STORIES + E.DESC889 + 'x'; rec['c'] = [['Jane Doe', 'translator']]; run(); assert not wrote and len(n) == 1  # Hardcover does name somebody: its record decides
    rec['c'] = []; monkeypatch.setattr(A, 'MANUAL_FIELDS', {'E_1': {'authors': {}}}); run(); assert not wrote
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); run(); assert wrote == [(['Ellen Datlow'], 'anthology1351')] and len(n) == 2 and md['authorName'] == 'Ellen Datlow'
    md['authorName'] = 'Stephen King'; run(); assert len(n) == 2 and len(wrote) == 2


def test_long_pages_are_fast():
    t0 = time.time(); T('\n' * 60000 + '<p> </p>' * 20000 + 'Tails of Wonder ' * 5000 + 'Copyright © 1999, ' * 9000 + '© 2001 by A. B. ' * 9000); assert time.time() - t0 < 3


# ---------------------------------------------------------------------------------------------- F1653
def cover(top=60, bottom=60, bg='white', side=0, size=1000, frame=None):
    im = Image.new('RGB', (size, size), bg); d = ImageDraw.Draw(im); d.rectangle([side, top, size - 1 - side, size - 1 - bottom], fill=(20, 30, 90))
    for i in range(9): d.ellipse([100 + i * 90, 250 + i * 30, 180 + i * 90, 420 + i * 30], fill=(200, 40 + 20 * i, 30))
    if frame: d.rectangle(frame[0], fill=frame[1])
    return im


def jpg(im): b = io.BytesIO(); im.save(b, 'JPEG', quality=92); return b.getvalue()


@pytest.mark.parametrize('kw', [{}, dict(bg=(247, 246, 225)), dict(top=20, bottom=20), dict(top=200, bottom=200), dict(size=2400, top=150, bottom=152)])
def test_strips_above_and_below_become_dark(kw):
    raw = jpg(cover(**kw)); assert E.cover_verdict896(raw) == 'white bars'; out = Image.open(io.BytesIO(E.dark_bars896(raw))).convert('RGB'); w, h = out.size
    assert w == h and all(max(out.getpixel((x, y))) < 110 for x in (5, w // 2, w - 6) for y in (2, h - 3)) and E.cover_verdict896(jpg(out)) == '' and E.dark_bars896(jpg(out)) is None


@pytest.mark.parametrize('im', [cover(side=60), cover(top=60, bottom=0), cover(top=60, bottom=120), cover(bg='black'), cover(bg=(120, 160, 90)), cover(top=5, bottom=5), cover(frame=([300, 20, 700, 40], 'black')), cover(frame=([300, 965, 340, 985], (180, 30, 30))),
                                cover(frame=([0, 60, 200, 300], 'white')), Image.new('RGB', (900, 900), 'white'), cover().resize((700, 1000))])
def test_designs_and_frames_stay(im): assert E.light_bands1653(im) is None


def test_a_light_picture_between_cream_strips():
    """'The Universe in a Nutshell': the picture begins light grey, only its lower edge is dark."""
    im = cover(90, 90, bg=(247, 246, 225)); ImageDraw.Draw(im).rectangle([0, 90, 999, 200], fill=(228, 228, 228)); assert E.light_bands1653(im)
    ImageDraw.Draw(im).rectangle([0, 800, 999, 909], fill=(228, 228, 228)); assert not E.light_bands1653(im)  # light at both edges: may be a design


def test_audibles_own_cover_is_opened_once_more_and_stays_dark(world, monkeypatch):
    """A cover looked at before this rule ('w' 2 without 'tb') is opened once; Audible's own picture does not come back."""
    raw = jpg(cover(bg=(247, 246, 225))); world['add']('i1', 'Life 3.0', raw, author='Max Tegmark', asin='B0742K1G4Q', narratorName='Rob Shapiro'); world['add']('i2', 'Dune', jpg(cover(0, 0)), author='Frank Herbert', asin='B000000002', narratorName='X Y')
    A.COVER_STATE.update(i1=A.cover_token('B0742K1G4Q'), i2=A.cover_token('B000000002')); f = os.path.join(A.SCRIPT_DIR, E.STATE853)
    with open(f, 'w') as h: json.dump({i: {'a': A.COVER_STATE[i], 'w': 2, 'ts': 1} for i in ('i1', 'i2')}, h)
    run = lambda: E.audio_covers853(A, [LIB], [EB]); run(); assert world['posts'] == ['i1'] and E.cover_verdict896(world['cov']['i1']) == '' and A.COVER_STATE['i1'] == A.cover_token('B0742K1G4Q')
    st = json.load(open(f)); assert st['i2']['tb'] == E.TB2270; run(); run(); assert world['posts'] == ['i1']


# ---------------------------------------------------------------------------------------------- second review
def test_f1650_a_gone_or_silent_product_does_not_hide_the_other(monkeypatch):
    good = {'title_raw': 'Die Verwandlung', 'authors_raw': ['Franz Kafka'], 'narrators_raw': ['Martin Schliederer'], 'runtime_sec': 8100, 'meta_raw': {'language': 'german'}}; ask = lambda: SN.audible1650(A, ['B000000001', 'B000000002'], 'Die Verwandlung', ['Franz Kafka'], [], 'German', 135)
    monkeypatch.setattr(A, 'get_audible_data', lambda a, l, skip=(): good if a == 'B000000002' else None); assert [r['w'] for r in ask()] == ['B000000002']
    monkeypatch.setattr(A, 'get_audible_data', lambda a, l, skip=(): {**good, 'runtime_sec': 9999} if a == 'B000000002' else None); assert ask() is None  # one is still unknown: no 'no'
    n = []
    def limit(a, l, skip=()): n.append(a); raise A.RateLimitException('429')
    monkeypatch.setattr(A, 'get_audible_data', limit); assert ask() is None and n == ['B000000001']  # too many questions: no second one


def test_f1650_rate_limit_is_kept_as_a_pause(cat, monkeypatch, tmp_path):
    _, got = book(cat, monkeypatch, tmp_path); n = []
    def limit(a, l, skip=()): n.append(a); raise A.RateLimitException('429')
    monkeypatch.setattr(A, 'get_audible_data', limit); cat.run(); cat.run(); assert len(n) == 1 and [s for s, _ in cat.queries] == ['dnb']  # the National Library is asked all the same


def test_f1652_no_editor_is_lost_and_our_author_is_seen():
    two = lambda x: TITLE.replace('Ellen Datlow', x)
    assert T(two('Ellen Datlow and<br/>Terri Windling') + STORIES) == ['Ellen Datlow', 'Terri Windling'] == T(two('Ellen Datlow,<br/>Terri Windling') + STORIES)
    assert T(two('Ellen Datlow<br/>Terri Windling') + STORIES) == [] and T(two('Ellen Datlow<br/>Night Shade Books') + STORIES) == ['Ellen Datlow']  # one more editor? not half of them
    assert T('<p>Stephen King</p>' + '<div> </div>' * 300 + TITLE + STORIES) == [] == T(TITLE + '<div> </div>' * 300 + '<p>Stephen King</p>' + STORIES)
    assert T(two('Ellen DATLOW') + STORIES) == [] and T(two('Ellen DATLOW') + MADE + STORIES) == ['Ellen Datlow'] and T(two('J.R.R. Tolkien') + STORIES) == ['J.R.R. Tolkien']
    assert T(TITLE.replace('edited by', 'edited and with an introduction by') + STORIES) == [] and T(two('Ellen Datlow with an introduction by Joe Hill') + STORIES) == []


def test_f1653_a_picture_higher_than_wide_is_not_cut():
    im = Image.new('RGB', (1000, 1090), 'white'); ImageDraw.Draw(im).rectangle([0, 20, 999, 1069], fill=(20, 30, 90)); assert E.light_bands1653(im) is None


def state_file(d):
    with open(os.path.join(A.SCRIPT_DIR, E.STATE853), 'w') as h: json.dump(d, h)


def test_f1653_a_known_fault_keeps_its_searches(world, monkeypatch):
    """'another reader' (no fault of the picture itself) was forgotten when the cover was opened once more; 66 'side bars' would have been opened for nothing."""
    world['add']('i1', 'Dune', jpg(cover(0, 0)), author='Frank Herbert', asin='B000000002', narratorName='X Y'); tok = A.COVER_STATE['i1'] = A.cover_token('B000000002')
    state_file({'i1': {'a': tok, 'w': 2, 'v': 'another reader', 'h': 'x', 't': int(time.time()), 'n': 1, 'ts': 1}}); E.audio_covers853(A, [LIB], [EB])
    s = world['state']()['i1'] if 'state' in world else json.load(open(os.path.join(A.SCRIPT_DIR, E.STATE853)))['i1']; assert s['v'] == 'another reader' and s['n'] == 1 and s['tb'] == E.TB2270 and not world['posts']


@pytest.mark.parametrize('hand', [False, True])
def test_f1653_a_cover_that_is_not_audibles_is_seen_too_but_not_yours(world, hand):
    """'The Boy in the Striped Pajamas' has no ASIN and was judged good before the rule."""
    raw = jpg(cover(20, 20, bg=(247, 246, 225))); world['add']('i1', 'The Boy in the Striped Pajamas', raw, author='John Boyne', narratorName='Michael Maloney')
    if hand: world['lm']['i1'] = time.time() + 90000
    it = world['items'][0]; state_file({'i1': {'was': None, 'h': __import__('hashlib').md5(raw).hexdigest()[:16], 'v': '', 'w': 2, 'ts': 1, 'sig': f"{it['updatedAt']}|{it['media']['coverPath']}"}})
    run = lambda: E.audio_covers853(A, [LIB], [EB]); run(); assert world['posts'] == ([] if hand else ['i1']); run(); run(); assert len(world['posts']) == (not hand)


def test_f1653_a_new_cover_never_waits_behind_the_second_look(world, monkeypatch):
    for i in ('i1', 'i2'): world['add'](i, 'Dune ' + i, jpg(cover(0, 0)), author='Frank Herbert', asin='B00000000' + i[1], narratorName='X Y'); A.COVER_STATE[i] = A.cover_token('B00000000' + i[1])
    state_file({'i1': {'a': A.COVER_STATE['i1'], 'w': 2, 'ts': 1}, 'i2': {'a': 'B0OLDOLD00@orig', 'w': 2, 'tb': E.TB2270, 'ts': 5}}); monkeypatch.setattr(E, 'BROKEN853', 1); E.audio_covers853(A, [LIB], [EB])
    st = json.load(open(os.path.join(A.SCRIPT_DIR, E.STATE853))); assert st['i2']['a'] == A.COVER_STATE['i2'] and 'tb' not in st['i1']
