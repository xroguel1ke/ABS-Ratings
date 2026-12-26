"""F1180 - F1183: what the lettering of a cover tells, refused pictures, where wrong pictures came from, the pirate mark. All pictures are drawn here."""
import io, json, os, sys, types
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw, ImageFont
import abs_ratings as A
import cover_text as CT
import ebook_meta as E

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(autouse=True)
def clean(tmp_path, monkeypatch):
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'HC_CACHE', {})
    monkeypatch.setattr(CT, '_S', {'d': None, 'works': {}, 'own': {}, 'new': 0, 'said': False, 'read': 0, 'gone': set(), 'seen': set()}); monkeypatch.setitem(CT._READER, 'inside', True); monkeypatch.setattr(CT, '_REFUSED', {'d': []})
    monkeypatch.setattr(CT, 'A', A); monkeypatch.setattr(CT, 'E', E); monkeypatch.setattr(E, 'A', A, raising=False)
    yield


def jpg(im, q=92):
    f = io.BytesIO(); im.convert('RGB').save(f, 'JPEG', quality=q); return f.getvalue()


def page(*lines, size=(600, 900), ground=(30, 40, 90), ink=(240, 230, 210)):
    """A cover with big lettering: [(text, y, size)]"""
    im = Image.new('RGB', size, ground); d = ImageDraw.Draw(im)
    for t, y, s in lines: d.text((size[0] // 2, y), t, font=ImageFont.load_default(s), fill=ink, anchor='mt')
    return im


def picture(seed, size=(600, 900)):
    """Shapes without lettering, another picture for each number."""
    import random
    r = random.Random(seed); im = Image.new('RGB', size, tuple(r.randrange(60, 200) for _ in range(3))); d = ImageDraw.Draw(im)
    for _ in range(25):
        x, y, a, b = r.randrange(size[0]), r.randrange(size[1]), r.randrange(40, 260), r.randrange(40, 260); d.ellipse((x - a, y - b, x + a, y + b), fill=tuple(r.randrange(256) for _ in range(3)))
    return im


def rows(*lines, conf=97):
    """Lettering as the reader gives it: (text, y, height)"""
    return [[t, conf, 100, y, h] for t, y, h in lines]


def book(t, a='Ann Example', **k): return {'t': t, 'sub': None, 'a': [a], 's': [], 'n': [], 'lang': 'english', 'pub': None, 'hid': '', 'audio': False, **k}


def item(iid, title, author='Ann Example', at=1, **m):
    return {'id': iid, 'updatedAt': at, 'addedAt': 5, 'media': {'coverPath': f'/metadata/items/{iid}/cover.jpg', 'tags': [], 'metadata': {'title': title, 'authorName': author, 'language': 'English', **m}}}


# ---- F1180: the judge
def test_another_book_of_the_author():
    b = book('Half a King', 'Joe Example')
    assert CT.judge(rows(('JOE EXAMPLE', 60, 60), ('HALF', 300, 110), ('THE WORLD', 430, 110)), b, ['Half the World'])[0] == 'other book'
    assert CT.judge(rows(('JOE EXAMPLE', 60, 60), ('HALF', 300, 110), ('A KING', 430, 110)), b, ['Half the World']) is None
    # its name in a line of praise
    assert CT.judge(rows(('JOE EXAMPLE', 60, 60), ('BESTSELLING AUTHOR OF', 700, 20), ('HALF THE WORLD', 725, 22)), b, ['Half the World']) is None


def test_a_longer_name_of_the_same_work_is_no_other_book():
    x = rows(('TOM EXAMPLE', 60, 60), ('POWER AND EMPIRE', 400, 80)); b = book('Power and Empire')
    assert CT.judge(x, b, ['Tom Example Power and Empire']) is None
    y = rows(('RETURN OF', 300, 80), ('THE THIEF', 400, 90))
    assert CT.judge(y, book('The Thief'), ['Return of the Thief']) is None
    assert CT.judge(y, book('The Thief', sure={'Return of the Thief'}), ['Return of the Thief'])[0] == 'other book'


def test_foreign_lettering():
    assert CT.judge(rows(('DROBNA PRZYSLUGA', 300, 80), ('WYDAWNICTWO MAG', 900, 25)), book('Small Favor'))[0] == 'foreign'
    assert CT.judge(rows(('Ein Roman aus der Welt', 300, 40), ('ubersetzt von Max Muster', 900, 25)), book('Small Favor'))[0] == 'foreign'
    assert CT.judge(rows(('Small Favor', 300, 80), ('A NOVEL', 900, 25)), book('Small Favor')) is None
    assert CT.judge(rows(('Las Vegas', 300, 80)), book('Las Vegas')) is None


def test_audio_proof_program_page():
    b = book('The Long Road'); t = ('THE LONG ROAD', 300, 90)
    assert CT.judge(rows(t, ('Read by Max Muster', 800, 30)), b)[0] == 'audio'
    assert CT.judge(rows(t, ('Read by Max Muster', 800, 30)), {**b, 'audio': True}) is None
    assert CT.judge(rows(t, ('UNCORRECTED PROOF', 800, 30)), b)[0] == 'proof'
    assert CT.judge(rows(('No cover available', 400, 40)), b)[0] == 'program'
    assert CT.judge(rows(t, ('ANN EXAMPLE', 60, 60)), b) is None


def test_unreadable_is_no_verdict():
    assert CT.judge([], book('The Long Road')) is None
    assert CT.judge(rows(('Rcad by Mox', 800, 30), ('TH LNG', 300, 90), conf=40), book('The Long Road')) is None


def test_nameless_is_only_for_offers():
    x = rows(('DROBNA LASKAVOST', 300, 90), ('NASTAVNA', 420, 80))
    assert CT.nameless(x, book('Small Favor')) and CT.judge(x, book('Small Favor')) is None
    assert not CT.nameless(rows(('SMALL FAVOR', 300, 90)), book('Small Favor'))


# ---- F1180: the pictures
def test_reader_or_nothing():
    if not CT.engine(): pytest.skip('no reader here')
    x = CT.read(page(('ANN EXAMPLE', 60, 50), ('HARBOUR LIGHTS', 380, 70)))
    assert 'harbour' in ' '.join(CT.fold(r[0]) for r in x) and 'example' in ' '.join(CT.fold(r[0]) for r in x)


def test_without_the_reader_the_tool_runs_and_says_so_once(monkeypatch, caplog):
    monkeypatch.setattr(CT, '_ENGINE', {'state': False, 'why': 'ModuleNotFoundError: onnxruntime'}); caplog.set_level('INFO')
    d = jpg(picture(1)); b = book('The Long Road')
    assert CT.verdict(d, b) is None and CT.verdict(jpg(picture(2)), b) is None
    assert sum('is not read' in r.getMessage() for r in caplog.records) == 1
    CT._REFUSED['d'] = [{'f': CT.md5(d), 'd': None, 'c': 'WRONG'}]
    assert CT.verdict(d, b)[0] == 'WRONG'  # the list needs no reader


def mark_on(im, x, y, fill, outline):
    import base64, zlib
    a, b, t = CT.MARK; bits = ''.join(f'{v:08b}' for v in zlib.decompress(base64.b85decode(t)))[:a * b]; p = im.load(); on = [(i % b, i // b) for i, c in enumerate(bits) if c == '1']
    for r, c in ((4, outline), (0, fill)):
        for i, j in on:
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1): p[x + i + dx, y + j + dy] = c
    return im


def test_pirate_mark():
    pytest.importorskip('numpy')
    assert CT.mark(picture(3)) < 0.8 and CT.mark(page(('EE ee EE', 400, 70), ('eeeeee', 500, 40))) < 0.8
    for fill, out, x, y in (((255, 255, 255), (20, 20, 20), 500, 820), ((90, 20, 20), (230, 230, 220), 40, 30)):
        assert CT.mark(Image.open(io.BytesIO(jpg(mark_on(picture(3), x, y, fill, out))))) >= 0.8


def test_covers_drawn_by_a_program():
    pytest.importorskip('numpy')
    assert CT.drawn(page(('The Long Road', 100, 60), ('Ann Example', 1000, 50), size=(900, 1200), ground=(120, 160, 200)))
    assert not CT.drawn(picture(4, (900, 1200))) and not CT.drawn(page(('The Long Road', 100, 60), size=(600, 900)))


# ---- F1182
def entry(im, code, **k): d = jpg(im); return {'f': CT.md5(d), 'd': E.dhash763(d), 'n': 16, 'h': im.size[1], 'c': code, **k}


def test_refused_in_every_size_but_only_on_its_book():
    im = picture(5); own = CT.scope('The Long Road', ['Ann Example'], 'english')
    CT._REFUSED['d'] = [entry(im, 'WRONG', b=own)]
    assert CT.refused(jpg(im), {own}) == 'WRONG' and CT.refused(jpg(im.resize((400, 600)), 60), {own}) == 'WRONG'
    assert CT.refused(jpg(im), {CT.scope('The Short Road', ['Ann Example'], 'english')}) is None
    assert CT.refused(jpg(picture(6)), {own}) is None
    assert own == CT.scope('The Long Road', ['Example, Ann'], 'English')


def test_refused_design_is_welcome_in_a_better_picture():
    im = picture(7); CT._REFUSED['d'] = [entry(im, 'PHOTO')]
    assert CT.refused(jpg(im.resize((580, 870)), 70), set()) == 'PHOTO' and CT.refused(jpg(im.resize((1000, 1500))), set()) is None
    CT._REFUSED['d'] = [entry(im, 'DEFAULT')]
    assert CT.refused(jpg(im.resize((1000, 1500))), set()) == 'DEFAULT'


def test_an_artwork_refused_on_the_e_book_is_right_on_the_audiobook(monkeypatch):
    monkeypatch.setattr(CT, 'lettering', lambda d, im=None: None); im = picture(8, (600, 600)); CT._REFUSED['d'] = [entry(im, 'AUDIO')]
    assert CT.verdict(jpg(im), book('X'))[0] == 'AUDIO' and CT.verdict(jpg(im), book('X', audio=True)) is None


def test_the_list_holds_only_fingerprints_and_yours_is_added(tmp_path):
    d = json.load(open(os.path.join(ROOT, CT.REFUSED), encoding='utf-8'))
    assert len(d['refused']) > 100 and all(set(e) <= {'f', 'd', 'n', 'c', 'h', 'b', 'cut'} and len(e['f']) == 16 for e in d['refused'])
    (tmp_path / CT.REFUSED).write_text(json.dumps({'refused': [{'f': '0' * 16, 'c': 'WRONG'}, {'c': 'x'}, 3]})); CT._REFUSED['d'] = None
    assert len(CT.refused_list()) == len(d['refused']) + 1
    (tmp_path / CT.REFUSED).write_text('{broken'); CT._REFUSED['d'] = None
    assert len(CT.refused_list()) == len(d['refused'])


# ---- F1181
def test_offers_go_through_the_reader(monkeypatch):
    read = {}; monkeypatch.setattr(CT, 'lettering', lambda d, im=None: read[CT.md5(d)])
    good, alien, other = jpg(picture(9)), jpg(picture(10)), jpg(picture(11))
    read.update({CT.md5(good): {'x': rows(('SMALL FAVOR', 300, 90))}, CT.md5(alien): {'x': rows(('DROBNA LASKAVOST', 300, 90))}, CT.md5(other): {'x': [], 'm': 1}})
    no = CT.gate(item('a', 'Small Favor')['media']['metadata'], None, lambda d: False)
    assert not no(good) and no(alien) and no(other)
    assert not CT.gate(item('a', 'Small Favor')['media']['metadata'], None, lambda d: False, strict=False)(alien)
    assert CT.gate(item('a', 'Small Favor')['media']['metadata'], None, lambda d: True)(good)


def test_titles_of_other_works(monkeypatch):
    monkeypatch.setattr(A, 'HC_CACHE', {'l_1': {'id': 1}, 'l_2': {'id': 2}, 'l_3': {'id': 3}, 'l_4': {'id': 3}, 'l_5': {'id': 5}})
    CT.begin(A, E, [('l', item('1', 'The Thief')), ('l', item('2', 'Return of the Thief')), ('l', item('3', 'Power and Empire')), ('l', item('4', 'Tom Example Power and Empire')), ('l', item('5', 'The Queen'))])
    w = lambda n, t, h='': CT.another_work(n, t, ['Ann Example'], h)
    assert w('Return of the Thief', 'The Thief') == 'Return of the Thief' and w('The Queen', 'The Thief', 1) == 'The Queen'
    assert w('Tom Example Power and Empire', 'Power and Empire') is None and w('The Thief', 'The Thief') is None and w('The Thief: A Novel', 'The Thief') is None


def test_apple_titles_and_foreign_isbn():
    c = E.core_title
    assert not E.front1181('Return of the Thief', c('Return of the Thief'), c('The Thief')) or c('Return of the Thief') == c('The Thief')
    assert E.front1181('Artemis Example - The Arctic Trip', 'artemis example the arctic trip', c('The Arctic Trip')) or not 'artemis example the arctic trip'.endswith(' ' + c('The Arctic Trip'))
    assert E.foreign_art1181('https://x/a/9788835708483.jpg/100x100bb.jpg', 'english') and not E.foreign_art1181('https://x/a/9780316769488.jpg/100x100bb.jpg', 'english')
    assert not E.foreign_art1181('https://x/a/cover.jpg/100x100bb.jpg', 'english')


# ---- the stock
def stock(monkeypatch, pictures):
    monkeypatch.setattr(E, '_abs_cover763', lambda iid: pictures.get(iid)); monkeypatch.setattr(E, 'cover_writes853', lambda: ({}, set(), {}))
    monkeypatch.setattr(CT, 'engine', lambda: True); monkeypatch.setattr(CT, 'mark', lambda im: 0.0); monkeypatch.setattr(CT, 'drawn', lambda im: False)


def test_stock_once_then_nothing(monkeypatch, tmp_path):
    p = {'1': jpg(picture(12)), '2': jpg(picture(13))}; stock(monkeypatch, p); n = []
    def read(im): n.append(1); return rows(('THE LONG ROAD', 300, 90), ('Read by Max Muster', 800, 30))
    monkeypatch.setattr(CT, 'read', read); r = [('l', item('1', 'The Long Road')), ('l', item('2', 'The Long Road'))]; CT._REFUSED['d'] = [entry(picture(13), 'WRONG')]
    listed = {}; out = CT.look(r, listed)
    assert {k: v['code'] for k, v in out.items()} == {'l_1': 'AUDIO', 'l_2': 'WRONG'} and listed == out and len(n) == 1
    assert CT.look(r, listed) == {} and len(n) == 1
    CT._S['d'] = None  # the next run: from the file
    assert CT.look(r, listed) == {} and len(n) == 1 and CT.store()['x'][CT.md5(p['1'])]['x'][0][0] == 'THE LONG ROAD'
    p['1'] = jpg(picture(14)); r[0][1]['updatedAt'] = 2; CT.look(r, listed); assert len(n) == 2  # only the new picture is read


def test_stock_locks_undo_own_entries_and_time(monkeypatch):
    stock(monkeypatch, {str(i): jpg(picture(20 + i)) for i in range(5)}); monkeypatch.setattr(CT, 'read', lambda im: rows(('Read by Max Muster', 800, 30)))
    r = [('l', item(str(i), 'The Long Road')) for i in range(5)]; r[0][1]['media']['tags'] = ['lock_cover']; r[1][1]['isMissing'] = True
    monkeypatch.setattr(E, 'cover_writes853', lambda: ({}, {'2'}, {})); listed = {'l_3': {'code': 'WRONG', 'why': 'yours'}}
    assert set(CT.look(r, listed)) == {'l_4'} and listed['l_3'] == {'code': 'WRONG', 'why': 'yours'}
    CT._S['d'] = None; assert CT.look(r, {}, seconds=-1) == {}


def test_entry_is_through_when_another_picture_stands_there():
    d = jpg(picture(30)); e = {'code': 'AUDIO', 'by': 'F1180', 'h': CT.md5(d)}
    assert not CT.answered(e, d) and CT.answered(e, jpg(picture(31))) and not CT.answered({'code': 'WRONG'}, d)


def test_shipped():
    d = open(os.path.join(ROOT, 'Dockerfile'), encoding='utf-8').read()
    assert 'cover_text.py' in d and CT.REFUSED in d and '--require-hashes' in d
    assert open(os.path.join(ROOT, 'requirements-cover.txt'), encoding='utf-8').read().count('--hash=sha256:') == 3
    p = os.path.join(ROOT, '.github', 'workflows', 'docker.yml')
    if os.path.exists(p): assert 'cover_text.py' in open(p, encoding='utf-8').read()


def test_works_outside_a_run(monkeypatch):
    """A single book is handled without begin() (found by merging with F1174)."""
    monkeypatch.setattr(CT, 'A', None); monkeypatch.setattr(CT, 'E', None); monkeypatch.setattr(CT, '_ENGINE', {'state': False, 'why': 'x'}); d = jpg(picture(40)); i = item('1', 'The Long Road')
    assert CT.gate(i['media']['metadata'], None, lambda x: False)(d) is False and CT.E is E
    monkeypatch.setattr(CT, 'A', None); monkeypatch.setattr(CT, 'E', None); assert CT.at_book('l_1', i, i['media']['metadata'], d, {}, True) is None


def test_polish_homo_deus():
    assert CT.judge(rows(('WYDANIEZPRZEDMOWAAUTORA', 100, 30), ('HOMO', 300, 90), ('DEUS', 420, 90), ('Krotka historia jutra', 600, 40)), book('Homo Deus'))[0] == 'foreign'


def test_f1220_small_name_of_another_volume_below_the_series_name():
    """2026-12-23: Apple Books gave 'Die Seiten der Welt' (volume 1) the cover of volume 2: 'Nachtland' stands on it in a third of the height of the title (58 of 180)."""
    b = lambda **k: book('Die Seiten der Welt', 'Kai Meyer', s=[('Die Seiten der Welt', '1')], lang='german', **k)
    x = rows(('MEYER', 122, 86), ('DIE', 376, 69), ('SEITEN', 468, 102), ('DER', 561, 70), ('WELT', 691, 180), ('NACHTLAND', 838, 58), ('FJB', 945, 51))
    assert CT.judge(x, b(sure={'Nachtland'}), ['Nachtland'])[0] == 'other book'
    assert CT.judge(x, b(), ['Nachtland']) is None  # not in the library as a book of its own: not certain
    small = rows(('DIE', 376, 69), ('SEITEN', 468, 102), ('WELT', 691, 180), ('NACHTLAND', 838, 30))
    assert CT.judge(small, b(sure={'Nachtland'}), ['Nachtland']) is None  # a line about the author's other books


def test_f1220_omnibus_and_list_of_volumes():
    b = lambda q, *s: book('Die Seiten der Welt', 'Kai Meyer', s=[('Die Seiten der Welt', q)], lang='german', sure=set(s)); two = ['Nachtland', 'Blutbuch']
    x = rows(('DIE SEITEN DER WELT', 300, 180), ('NACHTLAND', 700, 58), ('BLUTBUCH', 800, 58))
    assert CT.judge(x, b('1', *two), two) is None and CT.judge(x[:2], b('1-3', *two), two) is None  # several volumes named; one book of three
    v = ['Nachtland', 'Die Seiten der Welt: Nachtland', 'Blutbuch']; assert CT.judge(x[:2], b('1', *v), v)[0] == 'other book'  # one volume under two titles is one


def test_f1221_film_poster_and_empty_form_of_the_publisher():
    b = book('Gray Matter', 'Stephen King')
    assert CT.judge(rows(('RED CLARK PRESENTS', 772, 37), ('GRAY MATTER', 856, 143), ('BASED ON A STORY BY', 948, 34), ('STEPHEN KING', 948, 37)), b)[0] == 'adaptation'
    assert CT.judge(rows(('STEPHEN KING', 72, 80), ('GRAY MATTER', 856, 143)), b) is None
    x = [['LARFSSEAROCTENNSGSH', 69, 430, 57, 36], ['IETH MARTIN', 76, 831, 57, 26], ['RED CLARK PRESENTS', 96, 502, 765, 34], ['GRAY MATTER', 94, 504, 846, 132], ['ASEDU', 80, 364, 933, 24]]
    assert CT.judge(x, b)[0] == 'adaptation' and CT.judge(x, {**b, 'audio': True}) is None  # the same poster in another file, its small type not read
    assert CT.judge(rows(('LUCASFILM PRESENTS', 50, 30), ('THE FORCE UNLEASHED', 300, 120), ('BASED ON A STORY BY HADEN BLACKMAN', 500, 30), ('SEAN WILLIAMS', 800, 70)), book('The Force Unleashed', 'Sean Williams')) is None  # the novel
    assert CT.judge(rows(('RICHARD KADREY', 72, 80), ('HARPER VOYAGER PRESENTS', 200, 30), ('PRETTY KILLER', 500, 90)), book('Pretty Killer', 'Richard Kadrey')) is None
    c = book('The Curious Incident of the Dog in the Night-Time', 'Mark Haddon'); x = rows(('VINTAGE', 40, 40), ('eBooks', 100, 25), ('THE CURIOUS INCIDENT OF', 510, 30), ('THE DOG IN THE NIGHT-TIME', 540, 30), ('MARK HADDON', 900, 30))
    assert CT.judge(x, c)[0] == 'page'
    assert CT.judge(rows(('THE CURIOUS INCIDENT', 300, 140), ('MARK HADDON', 800, 80), ('VINTAGE eBOOKS', 950, 18)), c) is None  # a cover with the mark in small type
    assert CT.judge(rows(('VINTAGE', 940, 20), ('THE CURIOUS INCIDENT', 510, 90), ('MARK HADDON', 900, 30)), c) is None
    x = [['INTAGE', 97, 500, 40, 44], ['eBooks', 97, 500, 100, 33], ['THECURIOUSINCIDENT OF', 97, 500, 360, 33], ['THE DOGIN THENIGHT-TIME', 97, 500, 385, 36], ['MARKHADDON', 97, 500, 630, 36]]  # as the reader gives the real picture
    assert CT.judge(x, c)[0] == 'page'
