"""F1180 review (2026-12-23, before go-live): a right cover judged wrong never leaves the book without a picture; no to and fro; the reader in a process of its own; how much is asked."""
import json, os, sys, time
import pytest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_f1180_cover_text import CT, A, E, clean, book, rows, item, jpg, picture, page, entry, stock  # noqa: F401
from test_f1120_review_corrections import cov, IT  # noqa: F401
from test_f853_audiobook_cover import world, art, jpg as png  # noqa: F401
LET = {'code': 'WRONG', 'why': 'other book: Tehanu', 'by': 'F1180'}


def listed(cov, monkeypatch, **k):
    e = {**LET, 'h': CT.md5(cov['now']), **k}; monkeypatch.setattr(E, '_COVERLIST763', {'d': {'l_i': e}, 'changed': False}); return e


# ---- taken off only when somebody has looked at it
def test_lettering_alone_never_takes_a_cover_off(cov, monkeypatch):
    monkeypatch.setattr(CT, 'able', lambda: True); listed(cov, monkeypatch); st = {}
    assert E.cover_check763('l', IT(), False, st) is False and not cov['calls'] and not st.get('cover_off')
    assert 'l_i' in E._COVERLIST763['d'] and E._CVSTATE765['i']['cl'][1] == 1  # it stays listed and is searched after the usual waits
    cov['new'] = b'right'; assert E.cover_check763('l', IT(), False, {}) is True and cov['calls'] == [('SET', b'right')]


def test_only_the_very_picture_on_the_confirmed_list_is_taken_off(cov, monkeypatch):
    own = CT.scope('Earthsea', [], ''); listed(cov, monkeypatch, why=CT.LISTED)
    monkeypatch.setattr(E, 'dhash763', lambda d: 0)
    for bad in ([], [{'f': 'other', 'd': (1 << 40) - 1, 'n': 48, 'c': 'WRONG', 'b': own}], [{'f': CT.md5(b'pratchett'), 'd': None, 'c': 'WRONG', 'b': 'another book'}], [{'f': CT.md5(b'pratchett'), 'd': None, 'c': 'REPRINT', 'b': own}]):
        CT._REFUSED['d'] = bad; E.cover_check763('l', IT(), False, {}); assert not cov['calls']  # only alike, of another book, only ugly
    CT._REFUSED['d'] = [{'f': CT.md5(b'pratchett'), 'd': None, 'c': 'WRONG', 'b': own}]
    E.cover_check763('l', IT(), False, {}); assert cov['calls'][0] == 'DELETE'


def test_a_doubtful_cover_gives_way_only_to_one_with_the_title(cov, monkeypatch):
    monkeypatch.setattr(CT, 'able', lambda: True); listed(cov, monkeypatch); monkeypatch.setattr(E, '_file_cover763', lambda i: b'file'); monkeypatch.setattr(E, 'cover_bad750', lambda d: '')
    monkeypatch.setattr(E, 'cover_format765', lambda d: ''); monkeypatch.setattr(CT, 'gate', lambda m, h, bad, **k: bad)
    monkeypatch.setattr(CT, 'lettering', lambda d, im=None: {'x': []}); E.cover_check763('l', IT(), False, {}); assert not cov['calls']
    monkeypatch.setattr(CT, 'lettering', lambda d, im=None: {'x': rows(('EARTHSEA', 300, 90))}); assert E.cover_check763('l', IT(), False, {}) is True and cov['calls'] == [('SET', b'file')]


def test_without_the_reader_a_doubtful_cover_is_not_searched(cov, monkeypatch):
    monkeypatch.setattr(CT, 'able', lambda: False); listed(cov, monkeypatch); cov['new'] = b'right'
    assert E.cover_check763('l', IT(), False, {}) is False and not cov['calls']


def test_new_e_book_is_judged_and_repaired_in_its_first_run(cov, monkeypatch):
    monkeypatch.setattr(E, '_COVERLIST763', {'d': {}, 'changed': False}); monkeypatch.setattr(CT, 'able', lambda: True)
    monkeypatch.setattr(CT, 'lettering', lambda d, im=None: {'x': rows(('Read by Max Muster', 800, 30)) if d == b'pratchett' else []})
    assert E.cover_check763('l', IT(), False, {}) is None and not cov['calls']; assert E.cover_check763('l', IT(), False, {}, new=True) is False and E._COVERLIST763['d']['l_i']['code'] == 'AUDIO' and not cov['calls']
    cov['new'] = b'right'; assert E.cover_check763('l', IT(), False, {}) is True and cov['calls'] == [('SET', b'right')] and not E._COVERLIST763['d']


# ---- false hits
def test_words_that_stand_on_right_covers():
    j = lambda b, *l, conf=97: CT.judge(rows(*l, conf=conf), b); t = ('THE LONG ROAD', 300, 90); b = book('The Long Road'); g = book('Der lange Weg', lang='german')
    assert j(b, t, ('COMPLETE AND UNABRIDGED', 800, 30)) is None and j(b, t, ('UNABRIDGED EDITION', 800, 30)) is None and j(b, t, ('READ BY MILLIONS', 800, 30)) is None
    assert j(b, t, ('Read by Max Muster', 800, 30))[0] == 'audio'
    assert j(book('A Time of Dread'), ('A TIME OF DREAD', 300, 90), ('BY ANN EXAMPLE', 500, 60)) is None and j(b, t, ('AN UNABRIDGED PRODUCTION', 800, 30))[0] == 'audio'
    assert j(b, t, ('AN INVITATION TO DIE FOR', 700, 30), ('A PSYCHOLOGICAL THRILLER', 800, 30)) is None
    assert j(g, ('DER LANGE WEG', 300, 90), ('New York Times Bestseller', 100, 30)) is None and j(g, ('THE LONG ROAD', 300, 90), ('by the author of The Hill', 100, 30))[0] == 'foreign'
    assert j(b, t, ('Andre Deutsch', 900, 25)) is None and j(b, t, ('Includes a study guide', 900, 25)) is None


def test_ornaments_are_no_japanese():
    b = book('Ariadne'); assert CT.judge(rows(('尚尚尚', 100, 40), ('尚尚', 900, 40)), b) is None and CT.judge(rows(('君の膵臓をたべたい', 100, 40)), b)[0] == 'foreign'
    assert CT.judge(rows(('支倉凍砂狼香南料', 100, 40)), book('86')) is None  # a title without a longer word cannot be missed


def test_bands_are_no_drawing_of_calibre():
    pytest.importorskip('numpy'); from PIL import ImageDraw
    im = page(('BILL BRYSON', 900, 60), size=(900, 1200), ground=(140, 130, 90)); assert CT.drawn(im)
    ImageDraw.Draw(im).rectangle((0, 0, 900, 600), fill=(30, 30, 100)); assert not CT.drawn(im)


def test_the_right_volume_in_the_design_of_a_refused_one(monkeypatch):
    im = picture(53); b = book('Half a King'); own = CT.scope(b['t'], b['a'], b['lang']); CT._REFUSED['d'] = [entry(im, 'WRONG', b=own)]; m = item('1', 'Half a King')['media']['metadata']
    d, near = jpg(im), jpg(im, 80); t = {'x': rows(('HALF', 300, 90), ('A KING', 420, 90))}; monkeypatch.setattr(CT, 'lettering', lambda data, im=None: t)
    assert CT.verdict(near, b) is None and not CT.confirmed(near, m) and CT.verdict(d, b)[0] == 'WRONG' and CT.confirmed(d, m)  # the very file: somebody looked at it
    t['x'] = rows(('HALF', 300, 90), ('THE WORLD', 420, 90)); assert CT.verdict(near, b) == ('WRONG', CT.LISTED) and CT.confirmed(near, m)


# ---- no to and fro
def test_the_volume_of_a_story_as_a_stopgap_is_not_judged():
    """F1174 puts 'Four Past Midnight' on 'The Library Policeman': judged 'other book' it would be replaced and set again for ever."""
    it = item('i', 'The Library Policeman'); d = jpg(picture(50)); CT.store()['x'][CT.md5(d)] = {'x': rows(('FOUR PAST MIDNIGHT', 300, 110)), 't': 1}
    CT._S['works'] = {('example', 'a'): {'Four Past Midnight': {'9'}}}
    assert CT.one('l_i', it, d, {}, False, {'i': {'cv': [1, 1, 'artwork']}}) is None and CT.one('l_i', it, d, {}, False, {})['code'] == 'WRONG'


def test_what_you_undid_stays(monkeypatch):
    stock(monkeypatch, {'1': jpg(picture(51))}); monkeypatch.setattr(CT, 'read', lambda im: rows(('Read by Max Muster', 800, 30)))
    monkeypatch.setattr(A, 'cover_undone', lambda k: True); assert CT.look([('l', item('1', 'The Long Road'))], {}) == {}


# ---- the kept letterings
def test_one_audiobook_alone_forgets_no_other(monkeypatch):
    s = CT.store(); s['i'].update({f'a{n}': ['x', 'y'] for n in range(100)}); s['i']['gone'] = ['x', 'y']
    CT.begin(A, E, [('l', item(f'e{n}', f'Title {n}')) for n in range(60)]); assert len(s['i']) == 101
    CT.begin(A, E, [('l', item(f'a{n}', f'Title {n}')) for n in range(100)]); assert len(s['i']) == 100 and 'gone' not in s['i']


def test_two_processes_keep_what_the_other_has_written(tmp_path):
    s = CT.store(); s['x']['a'] = {'x': [], 't': 1}; s['i']['1'] = ['s', 'a']; CT._S['seen'].add('1'); s['i']['2'] = ['old', 'b']; CT._S['gone'].add('3'); CT._S['new'] = 1
    (tmp_path / CT.STORE).write_text(json.dumps({'x': {'b': {'x': '[]', 't': 1}}, 'i': {'1': ['old', 'z'], '2': ['new', 'b'], '3': ['old', 'c'], '4': ['new', 'b']}}))
    CT.save(); d = json.loads((tmp_path / CT.STORE).read_text()); assert set(d['x']) == {'a', 'b'} and d['i'] == {'1': ['s', 'a'], '2': ['new', 'b'], '4': ['new', 'b']}


def test_looked_at_without_the_reader_is_looked_at_again_with_it(monkeypatch):
    n = []; p = {'1': jpg(picture(52))}; stock(monkeypatch, p); monkeypatch.setattr(E, '_abs_cover763', lambda i: n.append(i) or p[i]); r = [('l', item('1', 'The Long Road'))]
    monkeypatch.setattr(CT, 'engine', lambda: False); assert CT.look(r, {}) == {} and len(n) == 1 and CT.look(r, {}) == {} and len(n) == 1  # without it: once
    monkeypatch.setattr(CT, 'engine', lambda: True); monkeypatch.setattr(CT, 'read', lambda im: rows(('Read by Max Muster', 800, 30)))
    assert len(CT.look(r, {})) == 1 and len(n) == 2 and CT.look(r, {}) == {} and len(n) == 2


# ---- the reader's own process
FAKE = '''import os, sys, json, struct, signal
def say(d): b = json.dumps(d).encode(); os.write(1, struct.pack('>I', len(b)) + b)
def take(n):
    b = b''
    while len(b) < n:
        d = os.read(0, n - len(b))
        if not d: sys.exit()
        b += d
    return b
open(LOG, 'a').write('s')
START
say({'ok': 1})
while 1:
    d = take(struct.unpack('>I', take(4))[0])
    if d.startswith(b'bad'): os.kill(os.getpid(), signal.SIGILL)
    say({'x': [[d.decode(), 99, 1, 1, 50]]})
    if d == b'last': sys.exit()
'''


def reader(monkeypatch, tmp_path, start=''):
    log = tmp_path / 'starts'; f = tmp_path / 'fake.py'; f.write_text(FAKE.replace('LOG', repr(str(log))).replace('START', start))
    monkeypatch.setattr(CT, '_READER', {'proc': None, 'inside': False, 'off': None, 'bad': 0}); monkeypatch.setattr(CT, '__file__', str(f)); monkeypatch.setattr('importlib.util.find_spec', lambda n, *a: object())
    monkeypatch.setattr(E, '_img750', lambda d: object()); return lambda: len(log.read_text())


def test_a_picture_that_ends_the_reader_does_not_end_the_run(monkeypatch, tmp_path):
    n = reader(monkeypatch, tmp_path)
    assert CT.lettering(b'one')['x'][0][0] == 'one' and CT.lettering(b'two')['x'] and n() == 1
    r = CT.lettering(b'bad1'); assert r['x'] == [] and r['c'] and CT.lettering(b'bad1') is r and n() == 2  # tried twice, then kept as not readable
    assert CT.lettering(b'three')['x'][0][0] == 'three' and n() == 3 and CT._S['new'] == 4
    r['c'] -= 31; assert CT.lettering(b'bad1') is not r  # after 30 days once more
    CT.lettering(b'bad3'); assert CT.lettering(b'four') is None and CT._READER['off']  # three of them: it is the machine, not the picture
    CT.stop()


def test_the_reader_ends_when_idle_and_comes_back(monkeypatch, tmp_path):
    n = reader(monkeypatch, tmp_path); CT.lettering(b'last'); CT._READER['proc'].wait(10); assert CT.lettering(b'next')['x'] and n() == 2 and not CT._READER['bad']; CT.stop()


def test_a_machine_that_cannot_run_it_is_asked_three_times(monkeypatch, tmp_path):  # F2364: once more at once, once more after some minutes
    n = reader(monkeypatch, tmp_path, 'os.kill(os.getpid(), signal.SIGILL)'); assert CT.lettering(b'one') is None and CT.lettering(b'two') is None and n() == 2 and not CT._READER['off'] and CT.shut() and CT.unread() == 2
    CT._READER['next'] = 0; assert CT.lettering(b'one') is None and n() == 3 and 'ended' in CT._READER['off'] and CT.shut(); CT._READER['next'] = 0; assert CT.lettering(b'one') is None and n() == 3


def test_a_reader_that_hangs(monkeypatch, tmp_path):
    reader(monkeypatch, tmp_path, 'import time; time.sleep(60)'); monkeypatch.setattr(CT, 'WAIT', 0.5); t = time.time(); assert CT.lettering(b'one') is None and time.time() - t < 8


def test_not_installed_starts_nothing(monkeypatch):
    monkeypatch.setattr(CT, '_READER', {'proc': None, 'inside': False, 'off': None, 'bad': 0}); monkeypatch.setattr('importlib.util.find_spec', lambda n, *a: None)
    monkeypatch.setattr('subprocess.Popen', lambda *a, **k: 1 / 0); assert not CT.able() and 'not installed' in CT._READER['off'] and not CT.shut() and CT.lettering(b'x') is None and CT.unread() == 0


def test_the_real_reader(monkeypatch):
    monkeypatch.setattr(CT, '_READER', {'proc': None, 'inside': False, 'off': None, 'bad': 0})
    if not CT.able(): pytest.skip('no reader here')
    x = CT.lettering(jpg(page(('ANN EXAMPLE', 60, 50), ('HARBOUR LIGHTS', 380, 70)))); assert 'harbour' in ' '.join(CT.fold(r[0]) for r in x['x'])
    assert CT.lettering(b'no picture') is None and CT.shows(jpg(page(('HARBOUR LIGHTS', 380, 70))), {'title': 'Harbour Lights', 'authors': [], 'series': []}); CT.stop()


# ---- how much is asked
def test_searches_come_in_portions(monkeypatch):
    k = [f'l_{n}' for n in range(60)]; CT.store()['n'] = ['2000-01-01', 0, dict.fromkeys(k, int(time.time()) - 86400)]  # F2370: all were searched before
    assert CT.portion(k) == set(k[CT.PER_RUN:]) and CT.portion([]) == set()
    n = 1
    while len(CT.portion(k)) < 60: n += 1
    assert n * CT.PER_RUN >= CT.PER_DAY and CT.store()['n'][1] == CT.PER_DAY
    CT.store()['n'][0] = '2000-01-01'; assert len(CT.portion(k)) == 60 - CT.PER_RUN


def test_a_cover_that_waits_is_neither_due_nor_searched(cov, monkeypatch):
    listed(cov, monkeypatch); assert E.cover_list_due954({}, 'l_i', IT()); E._COVERLIST763['wait'] = {'l_i'}
    monkeypatch.setattr(E, 'full', lambda i: 1 / 0); assert not E.cover_list_due954({}, 'l_i', IT()) and E.cover_check763('l', IT(), False, {}) is None


# ---- audiobooks
@pytest.fixture
def audio(world, monkeypatch):
    CT._S['said'] = True; monkeypatch.setattr(CT, 'able', lambda: True); t = {}; monkeypatch.setattr(CT, 'lettering', lambda d, im=None: {'x': t.get(CT.md5(d), [])}); world['text'] = lambda d, *l: t.update({CT.md5(d): rows(*l)}); return world


def test_new_audiobook_is_read_and_repaired_in_its_first_run(audio, monkeypatch):
    W = audio; monkeypatch.setattr(E, 'full', lambda i: next(x for x in W['items'] if x['id'] == i)); cur = png(art(1000, 1000, 1)); W['add']('m', 'Stalingrad', cur); W['text'](cur, ('NOVELA', 100, 40), ('Stalingrado', 300, 90))
    d = W['shop']('audiobook', 'Stalingrad', art(1000, 1000, 2)); assert not W['run'](only=['AUD_m']).get('set')  # nothing of the title on it: the present one stays
    W['age']('m', 8); W['text'](d, ('STALINGRAD', 300, 90)); assert W['run'](only=['AUD_m'])['set'] == 1 and W['cov']['m'] == d
    assert W['run']() == {} and W['run']() == {} and not W['asked']


def test_the_same_audiobook_design_in_a_better_picture(audio):
    W = audio; im = art(1000, 1000, 1); cur = png(im); W['add']('m', 'Stalingrad', cur); CT._REFUSED['d'] = [entry(im, 'TECH', b=CT.scope('Stalingrad', ['Antony Beevor'], 'english'))]
    W['shop']('ebook', 'Stalingrad', art(1000, 1500, 3)); assert not W['run']().get('set')  # no book cover in place of a square one
    W['age']('m', 8); d = W['shop']('audiobook', 'Stalingrad', im.resize((2000, 2000))); assert W['run']()['set'] == 1 and W['cov']['m'] == d and W['run']() == {}


# ---- F2364
def flaky(monkeypatch, fails):
    import subprocess
    real, n = subprocess.Popen, []
    def start(*a, **k):
        n.append(1)
        if len(n) <= fails: raise OSError('no memory')
        return real(*a, **k)
    monkeypatch.setattr(subprocess, 'Popen', start); return n


def test_one_failed_start_is_no_run_without_a_reader(monkeypatch, tmp_path):
    reader(monkeypatch, tmp_path); n = flaky(monkeypatch, 1); assert CT.lettering(b'one')['x'] and len(n) == 2 and not CT.unread() and not CT._READER['fails']; CT.stop()


def test_two_failed_starts_and_some_minutes(monkeypatch, tmp_path):
    reader(monkeypatch, tmp_path); n = flaky(monkeypatch, 2); assert CT.lettering(b'one') is None and CT.lettering(b'two') is None and len(n) == 2 and 0 < CT._READER['next'] - time.monotonic() <= 300
    CT._READER['next'] = 0; assert CT.lettering(b'one')['x'] and len(n) == 3 and not CT.shut(); CT.stop()
