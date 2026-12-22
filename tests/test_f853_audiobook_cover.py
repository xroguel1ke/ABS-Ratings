"""F853: audiobooks without an Audible edition get a real cover of the work - missing / wrong pictures replaced, poor ones only by better ones;
locks, undone and hand-set covers stay; a second run changes nothing; a silent source is no 'nothing found'."""
import io, os, sys, json, tempfile, time, email.utils
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PIL = pytest.importorskip('PIL')
from PIL import Image, ImageDraw
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
import abs_ratings as A, ebook_meta as E

LIB, EB = 'AUD', 'EBK'


def jpg(im):
    o = io.BytesIO(); im.save(o, 'PNG'); return o.getvalue()


def art(w, h, seed=0):
    """A colourful 'real' cover."""
    im = Image.new('RGB', (w, h)); d = ImageDraw.Draw(im)
    for i in range(12):
        for j in range(12): d.rectangle([i * w // 12, j * h // 12, (i + 1) * w // 12, (j + 1) * h // 12], fill=((i * 37 + seed * 91) % 256, (j * 53 + i * 11) % 256, (i * j * 17 + seed * 40) % 256))
    return im


def page(w=600, h=850):
    im = Image.new('RGB', (w, h), 'white'); d = ImageDraw.Draw(im)
    for y in range(100, 400, 40): d.rectangle([w // 4, y, 3 * w // 4, y + 8], fill='black')
    return im


def calibre():
    im = Image.new('RGB', (590, 750), 'white'); d = ImageDraw.Draw(im)
    for x, c in ((80, (0, 110, 220)), (200, (240, 160, 0)), (320, (30, 200, 20)), (430, (200, 0, 200))): d.rectangle([x, 210, x + 90, 540], fill=c)
    return im


def framed():
    im = Image.new('RGB', (500, 500), 'white'); im.paste(art(300, 480), (100, 10)); return im


def test_verdicts():
    v = lambda im: E.cover_verdict853(jpg(im))
    assert v(art(400, 278)) == 'landscape' and v(page()) == 'page of text' and v(calibre()) == 'calibre placeholder'
    assert v(framed()) == 'white borders' and v(art(245, 400)) == '' and v(art(185, 273)) == 'tiny' and v(art(200, 200)) == 'tiny' and E.cover_verdict853(b'<html>') == 'broken'
    # real covers: square from 300 px, portrait from 400 px high, a white one with a spot of colour, a plain square one
    assert not v(art(300, 300)) and not v(art(333, 500)) and not v(art(589, 640))
    im = page(); ImageDraw.Draw(im).rectangle([200, 500, 400, 700], fill=(200, 30, 30)); assert not v(im)
    assert not v(page(600, 600))


B = lambda t, au='Antony Beevor', sub=None, ser=(), lang='english': {'title': t, 'sub': sub, 'authors': [au], 'series': list(ser), 'lang': lang}


def test_same_work():
    ok = E.same_work853
    assert ok(B('Stalingrad'), 'Stalingrad (Unabridged)', 'Antony Beevor') and ok(B('Stalingrad'), 'Stalingrad: A Novel', 'Antony Beevor & Someone Else')
    assert ok(B('The Demon Spirit', 'R.A. Salvatore', ser=[('DemonWars', '2')]), 'The Demon Spirit: DemonWars, Book 2 (Unabridged)', 'R. A. Salvatore')
    assert ok(B('White Gold Wielder', 'Stephen R. Donaldson'), 'White Gold Wielder', 'Stephen Donaldson')
    assert ok(B('The Bacta War', 'Michael A. Stackpole', ser=[('X-Wing', '4')]), 'The Bacta War: Star Wars Legends (X-Wing)', 'Michael A. Stackpole')
    assert ok(B('Orphans of the Sky', 'Robert A. Heinlein'), 'Orphans of the Sky (The Future History Series)', 'Robert A. Heinlein')
    assert not ok(B('Stalingrad'), 'Stalingrad', 'Vasily Grossman')                                     # another author
    assert not ok(B('Stalingrad'), 'Stalingrad', 'James Beevor')                                        # only the surname
    assert not ok(B('Genghis', 'Conn Iggulden'), 'Genghis: Lords of the Bow', 'Conn Iggulden')          # another volume
    assert not ok(B('Dual Class', ser=[('Dual Class', '1')]), 'Dual Class: Book Two', 'Antony Beevor')
    assert not ok(B('Mortalis'), 'Mortalis (Dramatized Adaptation)', 'Antony Beevor') and not ok(B('Carrie'), 'Carries', 'Antony Beevor')
    assert not ok(B('The Book of Lost Tales, Part I'), 'The Book of Lost Tales, Part II', 'Antony Beevor')


class R:
    def __init__(self, c=b'', code=200, h=None, j=None): self.content, self.status_code, self.headers, self._j = c, code, h or {}, j
    def json(self): return self._j


ENG = 'This is the story of the man who was in the city and that he had with him all of the things for the war, but not his own life.'


@pytest.fixture
def world(monkeypatch, tmp_path):
    """One library in memory: ABS answers, Apple / Open Library answers, the state files in tmp_path."""
    W = {'items': [], 'ebooks': [], 'cov': {}, 'lm': {}, 'apple': {'audiobook': [], 'ebook': []}, 'ol': [], 'img': {}, 'asked': [], 'posts': [], 'silent': set()}
    now = time.time()
    def add(iid, title, cover, author='Antony Beevor', lib='items', path=None, tags=(), added=now - 600, **md):
        W[lib].append({'id': iid, 'path': path or f'/data/audiobooks/{author}/{title}', 'addedAt': added * 1000, 'updatedAt': 1,
                       'media': {'coverPath': f'/metadata/items/{iid}/cover.jpg' if cover else None, 'tags': list(tags), 'metadata': {'title': title, 'authorName': author, 'seriesName': '', 'language': 'English', **md}}})
        if cover: W['cov'][iid] = cover; W['lm'][iid] = added + 60
    W['add'] = add
    class S:
        def get(self, url, **k):
            iid = url.split('/items/')[1].split('/')[0]
            return R(W['cov'][iid], 200, {'Last-Modified': email.utils.formatdate(W['lm'][iid], usegmt=True)}) if iid in W['cov'] else R(code=404)
        def post(self, url, files=None, **k):
            iid = url.split('/items/')[1].split('/')[0]; data = files['cover'][1]
            W['posts'].append(iid); W['cov'][iid] = data; W['lm'][iid] = time.time()
            for i in W['items']:
                if i['id'] == iid: i['media']['coverPath'] = f'/metadata/items/{iid}/cover.jpg'; i['updatedAt'] += 1
            return R(j={'success': True})
    import requests
    def get(url, params=None, **k):
        W['asked'].append(url)
        if 'itunes' in url:
            if 'apple' in W['silent']: raise requests.ConnectionError('down')
            return R(j={'results': W['apple'][params['entity']]})
        if 'search.json' in url: return R(j={'docs': W['ol']}, code=503 if 'ol' in W['silent'] else 200)
        return R(W['img'][url]) if url in W['img'] else R(code=404)
    monkeypatch.setattr(requests, 'get', get)
    E.A = A
    for n, v in (('abs_session', S()), ('SCRIPT_DIR', str(tmp_path)), ('CHANGES_FILE', str(tmp_path / 'changes.jsonl')), ('DRY_RUN', False), ('COVER_STATE', {}), ('COVER_STATE_FILE', str(tmp_path / 'cover_state.json')),
                 ('COVER_RETRY', {}), ('COVERS_SET', set()), ('LIB_SERIES_NAMES', {LIB: set(), EB: set()}), ('_UNDONE_VAL', {}), ('RUN_ID', 'r1')): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(A, '_undone_ids', lambda: W.get('undone', set()))
    monkeypatch.setattr(E, 'items', lambda l: W['items'] if l == LIB else W['ebooks'])
    monkeypatch.setattr(E, '_IMG853', {'live': 0, 'last': 0.0, 'stopped': None}); monkeypatch.setattr(E, 'APPLE_GAP', 0); monkeypatch.setattr(E, 'OL_GAP', 0); monkeypatch.setattr(E, '_APPLE853', {})
    monkeypatch.setattr(E, '_APPLE750', {'live': 0, 'last': 0.0, 'stopped': None}); monkeypatch.setattr(E, '_OL734', {'live': 0, 'last': 0.0, 'stopped': None, 'cache': None})
    def shop(kind, title, im, author='Antony Beevor', desc=ENG):
        n = len(W['img']); u = f'https://is1.mzstatic.com/{n}/'
        W['img'][u + '2400x2400bb.jpg'] = jpg(im)
        W['apple'][kind].append({'collectionName' if kind == 'audiobook' else 'trackName': title, 'artistName': author, 'description': desc, 'artworkUrl100': u + '100x100bb.jpg'})
        return W['img'][u + '2400x2400bb.jpg']
    W['shop'] = shop
    def run(again=False, dry=False, only=()):
        W['asked'].clear(); W['posts'].clear(); E._APPLE853.clear(); A._UNDONE_VAL.clear()
        return E.audio_covers853(A, [LIB], [EB], dry, only)
    W['run'] = run
    W['state'] = lambda: json.load(open(tmp_path / E.STATE853))
    W['age'] = lambda iid, days: (lambda s: (s[iid].update(t=s[iid]['t'] - days * 86400), json.dump(s, open(tmp_path / E.STATE853, 'w'))))(W['state']())
    W['tmp'] = tmp_path
    return W


def test_missing_and_wrong_replaced_once(world):
    W = world
    W['add']('m', 'Stalingrad', None); W['add']('w', 'Berlin', jpg(art(320, 240)), added=time.time() - 900); W['add']('ok', 'Crete', jpg(art(400, 600, 5)))
    a = W['shop']('audiobook', 'Stalingrad (Unabridged)', art(1000, 1000, 1)); b = W['shop']('audiobook', 'Berlin', art(1000, 1000, 2))
    assert W['run']()['set'] == 2 and W['cov']['m'] == a and W['cov']['w'] == b
    assert [f for f in os.listdir(W['tmp'] / 'cover_backup')] == ['w_r1.jpg'] or os.listdir(W['tmp'] / 'cover_backup')[0].startswith('w_r1')   # the old one is kept for undo
    ch = [json.loads(l) for l in open(A.CHANGES_FILE)]; assert {(c['item'], c['source'], bool(c['old'])) for c in ch} == {('m', 'audio_cover853', False), ('w', 'audio_cover853', True)}
    assert W['run']() == {} and not W['posts'] and not W['asked']       # the second run changes and asks nothing
    assert W['run']() == {} and not W['posts'] and not W['asked']


def test_portrait_when_no_audiobook(world):
    W = world; W['add']('m', 'Stalingrad', None)
    W['shop']('audiobook', 'Stalingrad', art(900, 900), author='Vasily Grossman'); d = W['shop']('ebook', 'Stalingrad', art(1000, 1500, 3))
    assert W['run']()['set'] == 1 and W['cov']['m'] == d


def test_other_language_or_unknown_is_no_match(world):
    W = world; W['add']('m', 'Stalingrad', None)
    W['shop']('audiobook', 'Stalingrad', art(900, 900), desc='Das ist die Geschichte von dem Mann, der in der Stadt war und nicht mit den anderen ging.'); W['shop']('ebook', 'Stalingrad', art(1000, 1500), desc='')
    assert W['run']() == {'not found': 1} and 'm' not in W['cov']


def test_twin_only_when_good(world):
    W = world; p = '/data/{}/Antony Beevor/01 - Stalingrad'
    W['add']('m', 'Stalingrad', None, path=p.format('audiobooks')); W['add']('e', 'Stalingrad', jpg(page()), lib='ebooks', path=p.format('ebooks'))
    assert W['run']() == {'not found': 1}
    W['cov']['e'] = jpg(art(600, 900, 4)); W['age']('m', 8)
    assert W['run']()['set'] == 1 and W['cov']['m'] == W['cov']['e']


def test_open_library(world):
    W = world; W['add']('m', 'Stalingrad', None); im = jpg(art(333, 500, 6)); W['img']['https://covers.openlibrary.org/b/id/7-L.jpg'] = im
    W['ol'] = [{'author_name': ['Antony Beevor'], 'editions': {'docs': [{'title': 'Stalingrado', 'language': ['eng'], 'cover_i': 6}]}}, {'author_name': ['Antony Beevor'], 'editions': {'docs': [{'title': 'Stalingrad', 'language': ['eng'], 'cover_i': 7}]}}]
    assert W['run']()['set'] == 1 and W['cov']['m'] == im


def test_poor_cover_needs_a_better_one(world):
    W = world; W['add']('t', 'Stalingrad', jpg(art(245, 395))); W['shop']('ebook', 'Stalingrad', art(330, 510, 2))
    assert W['run']() == {'not found': 1}                                  # 510 px is no gain over 395
    W['shop']('ebook', 'Stalingrad', art(1000, 1500, 2)); W['age']('t', 8)
    assert W['run']()['set'] == 1


def test_bars_only_as_the_last_resort(world):
    W = world; b = Image.new('RGB', (1000, 1000), 'black'); b.paste(art(560, 1000, 3), (220, 0))
    W['add']('t', 'Stalingrad', jpg(art(245, 395))); W['add']('m', 'Stalingrad', None); d = W['shop']('audiobook', 'Stalingrad', b)
    assert W['run']() == {'set': 1, 'not found': 1} and W['cov']['m'] == d      # better than nothing, no better than a small real one


def test_searched_again_later_and_silence_does_not_count(world):
    W = world; W['add']('m', 'Stalingrad', None); W['silent'].add('apple')
    assert W['run']() == {'no answer': 1} and not W['state']()['m'].get('n')
    W['silent'].clear(); W['silent'].add('ol')
    assert W['run']() == {'no answer': 1}                                  # asked again at once
    W['silent'].clear(); assert W['run']() == {'not found': 1}
    assert W['run']() == {} and not W['asked']                             # 7 days pause
    W['age']('m', 8); assert W['run']() == {'not found': 1} and W['asked']
    W['age']('m', 8); W['run'](); assert not W['asked']                    # then 30 days


def test_locks_undone_and_hand_set_stay(world):
    W = world; bad = jpg(art(320, 240)); W['shop']('audiobook', 'Stalingrad', art(1000, 1000, 1)); now = time.time()
    W['add']('l1', 'Stalingrad', bad, tags=['lock_cover']); W['add']('l2', 'Stalingrad', None, tags=['lock_all']); W['add']('u', 'Stalingrad', bad); W['add']('h', 'Stalingrad', bad, added=now - 9 * 86400)
    W['lm']['h'] = now - 86400                                             # a file eight days younger than the import, no write of ours
    e = {'run': 'r0', 'ts': '2026-12-01T10:00:00+00:00', 'item': 'u', 'key': f'{LIB}_u', 'title': 'x', 'field': 'cover', 'old': None, 'new': 'y', 'source': 'audio_cover853', 'dry_run': False}
    open(A.CHANGES_FILE, 'w').write(json.dumps(e) + '\n'); W['undone'] = {'r0|u|cover|2026-12-01T10:00:00+00:00'}
    assert W['run']() == {'by hand': 1} and not W['posts'] and not W['asked']
    assert W['run']() == {} and not W['posts']
    # the same late file written by us (copied out of the book folder) is no hand-set one
    W['add']('c', 'Stalingrad', bad, added=now - 9 * 86400); W['lm']['c'] = now - 86400
    open(A.CHANGES_FILE, 'a').write(json.dumps({**e, 'item': 'c', 'key': f'{LIB}_c', 'source': 'cover_to_metadata', 'ts': time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(now - 86390))}) + '\n')
    assert W['run']()['set'] == 1 and W['posts'] == ['c']


def test_changed_after_our_look_is_yours(world):
    W = world; W['add']('x', 'Stalingrad', jpg(art(400, 600))); W['run'](); W['shop']('audiobook', 'Stalingrad', art(1000, 1000, 1))
    W['cov']['x'] = jpg(art(320, 240)); W['items'][0]['updatedAt'] = 2
    assert W['run']() == {'by hand': 1} and not W['posts']


def test_audible_cover_stays_unless_broken(world):
    W = world; W['shop']('audiobook', 'Stalingrad', art(1000, 1000, 1))
    W['add']('a', 'Stalingrad', jpg(art(320, 240)), asin='B0A'); W['add']('b', 'Stalingrad', b'no picture', asin='B0B'); A.COVER_STATE.update(a='B0A@orig', b='B0B@orig')
    assert W['run']()['set'] == 1 and W['posts'] == ['b'] and A.COVER_STATE == {'a': 'B0A@orig'}
    assert W['run']() == {} and not W['posts']


def test_visual_check_list(world):
    W = world; W['add']('k', 'Stalingrad', jpg(art(510, 765, 9))); d = W['shop']('audiobook', 'Stalingrad', art(1000, 1000, 1))
    json.dump({f'{LIB}_k': {'code': 'WRONG', 'why': 'a magazine page'}, f'{EB}_z': {'code': 'WRONG', 'why': 'e-book'}}, open(W['tmp'] / E.COVER_CHECK763, 'w'))
    assert W['run']()['set'] == 1 and W['cov']['k'] == d
    assert list(json.load(open(W['tmp'] / E.COVER_CHECK763))) == [f'{EB}_z']   # the handled entry goes, the e-book's stays
    assert W['run']() == {}


def test_dry_run_writes_nothing(world, monkeypatch):
    W = world; W['add']('m', 'Stalingrad', None); W['shop']('audiobook', 'Stalingrad', art(1000, 1000, 1)); monkeypatch.setattr(A, 'DRY_RUN', True)
    assert W['run'](dry=True)['set'] == 1 and not W['posts'] and not os.path.exists(W['tmp'] / E.STATE853)


def test_portions_new_books_first(world, monkeypatch):
    W = world; monkeypatch.setattr(E, 'LOOK853', 2); monkeypatch.setattr(E, 'SEARCH853', 1); now = time.time()
    for i in range(4): W['add'](f'i{i}', 'Stalingrad', jpg(art(600, 600, i)), added=now - 9 * 86400 + i)
    W['run'](); assert set(W['state']()) == {'i2', 'i3'}
    W['run'](); assert len(W['state']()) == 4
    W['add']('n1', 'Stalingrad', None); W['add']('n2', 'Stalingrad', None); assert W['run']() == {'later': 1, 'not found': 1}


# ---- review of package 22

def test_another_book_behind_the_series_name():
    ok = E.same_work853
    assert not ok(B('Dune', 'Frank Herbert', ser=[('Dune', '1')]), 'Dune: Dune Messiah', 'Frank Herbert')
    assert not ok(B('Foundation', 'Isaac Asimov', ser=[('Foundation', '1')]), 'Foundation: Foundation and Empire', 'Isaac Asimov')
    assert not ok(B('Carrie', ser=[('It', '1')]), 'Carrie: Another Edit of Kit', 'Antony Beevor')          # 'it' inside a word
    assert ok(B('Dune', 'Frank Herbert', ser=[('Dune', '1')]), 'Dune: The Dune Chronicles, Book 1', 'Frank Herbert')


def test_titles_without_latin_letters():
    ok = E.same_work853
    assert not ok(B('進撃の巨人'), '東京喰種', 'Antony Beevor') and not ok(B('進撃の巨人 1'), '東京喰種 1', 'Antony Beevor') and ok(B('進撃の巨人'), '進撃の巨人', 'Antony Beevor')
    assert not ok(B('The'), 'A', 'Antony Beevor') and not ok(B(''), '', 'Antony Beevor')


def test_open_library_comic_is_no_match(world):
    W = world; W['add']('m', 'Stalingrad', None); W['img']['https://covers.openlibrary.org/b/id/7-L.jpg'] = jpg(art(333, 500, 6))
    W['ol'] = [{'author_name': ['Antony Beevor'], 'editions': {'docs': [{'title': 'Stalingrad', 'subtitle': 'The Graphic Novel', 'language': ['eng'], 'cover_i': 7}]}}]
    assert W['run']() == {'not found': 1}


def test_dead_source_is_asked_twice_only(world):
    W = world; W['silent'].add('apple')
    for i in range(5): W['add'](f'm{i}', f'Stalingrad {"abcde"[i]}', None)
    assert W['run']() == {'no answer': 5} and sum('itunes' in u for u in W['asked']) == 2


def test_missing_artwork_is_an_answer(world):
    W = world; W['add']('m', 'Stalingrad', None); W['shop']('audiobook', 'Stalingrad', art(900, 900)); W['img'].clear()
    assert W['run']() == {'not found': 1} and W['run']() == {} and not W['asked']


def test_file_gone_no_error_page_as_backup(world):
    W = world; d = W['shop']('audiobook', 'Stalingrad', art(1000, 1000, 1))
    W['add']('g', 'Stalingrad', jpg(art(400, 600))); del W['cov']['g']
    W['add']('a', 'Stalingrad', jpg(art(400, 600)), asin='B0A'); del W['cov']['a']; A.COVER_STATE.update(a='B0A@orig')
    assert W['run']()['set'] == 2 and W['cov']['g'] == d and not os.path.exists(W['tmp'] / 'cover_backup')
    assert all(json.loads(l)['old'] is None for l in open(A.CHANGES_FILE))


def test_no_backup_no_replacement(world, monkeypatch):
    W = world; W['add']('x', 'Stalingrad', b'x'); s = A.abs_session
    monkeypatch.setattr(s, 'get', lambda url, **k: R(b'oops', 500), raising=False)
    assert E.set_cover_bytes750('x', f'{LIB}_x', 't', jpg(art(400, 600)), 'x', True) is False and not W['posts']


def test_cover_chosen_in_the_web_ui_stays(world):
    W = world; W['add']('x', 'Stalingrad', jpg(art(320, 240))); W['shop']('audiobook', 'Stalingrad', art(1000, 1000, 1))   # set within the first hour after the import
    e = {'run': 'r0', 'ts': '2026-12-01T10:00:00+00:00', 'item': 'x', 'key': f'{LIB}_x', 'title': 'x', 'field': 'cover', 'old': None, 'new': 'y', 'source': 'applied:r9', 'dry_run': False}
    mv = {**e, 'source': 'cover_to_metadata', 'cover_move': True, 'ts': '2026-12-01T10:01:00+00:00'}
    open(A.CHANGES_FILE, 'w').write(json.dumps(e) + '\n' + json.dumps(mv) + '\n')
    assert W['run']() == {'by hand': 1} and not W['posts']


def test_list_entry_is_about_one_picture(world):
    """Listed, nothing found; then you set a cover: the old entry must not replace yours."""
    W = world; W['add']('k', 'Stalingrad', jpg(art(510, 765, 9)))
    json.dump({f'{LIB}_k': {'code': 'WRONG', 'why': 'a magazine page'}}, open(W['tmp'] / E.COVER_CHECK763, 'w'))
    assert W['run']() == {'not found': 1}
    W['cov']['k'] = jpg(art(600, 900, 3)); W['items'][0]['updatedAt'] = 2; W['shop']('audiobook', 'Stalingrad', art(1000, 1000, 1)); W['age']('k', 8)
    assert W['run']() == {'by hand': 1} and not W['posts'] and json.load(open(W['tmp'] / E.COVER_CHECK763)) == {}


def test_changed_while_we_searched(world):
    W = world; W['add']('x', 'Stalingrad', jpg(art(320, 240))); assert W['run']() == {'not found': 1}
    W['cov']['x'] = jpg(art(600, 900, 3)); W['shop']('audiobook', 'Stalingrad', art(1000, 1000, 1)); W['age']('x', 8)   # same updatedAt
    assert W['run']() == {} and W['run']() == {'by hand': 1} and W['run']() == {} and not W['posts'] and W['state']()['x']['v'] == 'portrait'


def test_white_borders_not_for_a_much_smaller_one(world):
    W = world; im = Image.new('RGB', (1500, 1500), 'white'); im.paste(art(900, 1440), (300, 30)); W['add']('t', 'Stalingrad', jpg(im)); W['shop']('ebook', 'Stalingrad', art(333, 510, 2))
    W['run'](); sz = Image.open(io.BytesIO(W['cov']['t'])).size; assert sz[0] == sz[1] >= 1400   # F896: its own picture with dark bars, not the small one


@pytest.mark.parametrize('text', ['[1, 2]', '{"m": 5, "x": null}', '{"m": {"v"'])
def test_damaged_state_file(world, text):
    W = world; W['add']('m', 'Stalingrad', None); d = W['shop']('audiobook', 'Stalingrad', art(1000, 1000, 1)); open(W['tmp'] / E.STATE853, 'w').write(text)
    assert W['run']()['set'] == 1 and W['cov']['m'] == d


def test_single_book_run(world, monkeypatch):
    W = world; W['add']('m', 'Stalingrad', None); W['add']('o', 'Stalingrad', None); W['shop']('audiobook', 'Stalingrad', art(1000, 1000, 1))
    def full(i): return next(x for x in W['items'] if x['id'] == i)      # raises for a deleted book
    monkeypatch.setattr(E, 'full', full)
    assert W['run'](only=[f'{LIB}_gone', f'{EB}_e', f'{LIB}_m'])['set'] == 1 and W['posts'] == ['m']


def test_nothing_in_record_and_replay(world, monkeypatch):
    W = world; W['add']('m', 'Stalingrad', None)
    monkeypatch.setattr(A.recorder, 'REPLAY_DIR', '/x'); assert W['run']() == {} and not W['asked']
    monkeypatch.setattr(A.recorder, 'REPLAY_DIR', ''); monkeypatch.setattr(A.recorder, 'RECORD_DIR', '/x'); assert W['run']() == {} and not W['asked']


def test_without_pillow_no_cover_is_broken(world, monkeypatch):
    W = world; W['add']('x', 'Stalingrad', jpg(art(400, 600))); monkeypatch.setattr(E, '_img750', lambda d: None)
    assert W['run']() == {} and not W['asked'] and not os.path.exists(W['tmp'] / E.STATE853)


def test_huge_picture_is_not_broken():
    d = bytearray(jpg(art(30, 40))); d[16:24] = (20000).to_bytes(4, 'big') + (30000).to_bytes(4, 'big'); assert E.cover_verdict853(bytes(d)) == ''


def test_cover_file_abs_cannot_show_is_missing(world):
    W = world; W['add']('m', 'Stalingrad', b'<html>'); W['items'][0]['media']['coverPath'] = '/metadata/items/m/cover.xhtml'; d = W['shop']('audiobook', 'Stalingrad', art(1000, 1000, 1))
    assert W['run']()['set'] == 1 and W['cov']['m'] == d
