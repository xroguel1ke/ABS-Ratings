"""F1690 - F1699: what the shape and the lettering of a cover tell (imprint, children's edition, manga, box, white frame), the further sources. The pictures are drawn here, the letterings are the ones read from the real covers (2026-12-25)."""
import base64, json, os, sys, zlib
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw
import abs_ratings as A
import ebook_meta as E
from test_f1180_cover_text import CT, clean, book, rows, item, jpg, page, picture  # noqa: F401
from test_f1120_review_corrections import IT, cov  # noqa: F401
from test_f1180_review import audio, entry, png, world  # noqa: F401


# ---- F1690
def printed(k, im, x=0, y=8):
    """The imprint in its own letters and width at the upper edge of a cover 333 wide."""
    x0, x1, _, a, b, t = CT.IMPRINT[k]; v = zlib.decompress(base64.b85decode(t)); s = Image.new('L', (b, a))
    s.putdata([max(0, min(255, 120 + 14 * (q - 256 if q > 127 else q))) for q in v]); im.paste(s.convert('RGB'), (x0 + 2 + x, y)); return im


@pytest.mark.parametrize('k', [0, 1])
def test_the_imprint_in_its_place(k):
    pytest.importorskip('numpy')  # not in the test image
    im = printed(k, picture(3, (333, 500))); assert CT.imprint1690(im) and CT.shapes1690(im) == {'g': CT.SHAPES, 'k': 1}
    assert CT.verdict(jpg(im, 97), book('Small Favor'))[0] == 'TECH' and 'TECH' in CT.SAME_DESIGN  # the same cover without it is what is wanted
    assert not CT.imprint1690(printed(k, picture(3, (333, 500)), x=25)) and not CT.imprint1690(printed(k, picture(3, (333, 500)), y=200))


def test_no_imprint():
    pytest.importorskip('numpy')  # not in the test image
    for n in range(12): assert not CT.imprint1690(picture(n)) and not CT.imprint1690(picture(n, (333, 500)))
    assert not CT.imprint1690(page(('A NOVEL OF THE WAR', 6, 20), ('SMALL FAVOR', 300, 90), size=(333, 500))) and not CT.imprint1690(printed(0, picture(3, (500, 500))))  # audiobooks are square


# ---- F1691 - F1693
@pytest.mark.parametrize('t, line', [('Unbroken', 'Adapted for Young Adults'), ('The Code Breaker', 'ADAPTED FOR YOUNG READERS'), ('True Grit', 'Young Readers Edition')])
def test_the_edition_for_children(t, line):
    x = rows((t.upper(), 300, 90), (line, 800, 25)); assert CT.judge(x, book(t))[0] == 'adaptation' and CT.CODE['adaptation'] == 'WRONG'
    assert CT.judge(x, book(f'{t} ({line})')) is None and CT.judge(rows((t.upper(), 300, 90), ('The bestseller for young readers', 800, 25)), book(t)) is None


def test_its_name_in_the_shop():
    for n in ('Unbroken (The Young Adult Adaptation)', 'Unbroken (Young Readers Edition)', 'Unbroken: Adapted for Young Readers'): assert E.comic_of778('Unbroken', n) and not E.comic_of778('Unbroken: Young Readers Edition', n)
    assert not E.comic_of778('Unbroken', 'Unbroken') and not E.comic_of778('Young Adult', 'Young Adult Novel')


def test_a_manga_and_its_novel():
    t = 'That Time I Got Reincarnated as a Slime, Vol. 4'; f = [('SLIME', 300, 120), ('Orlglinal Story:', 900, 22)]
    assert CT.judge(rows(*f, ('Character Design:', 940, 22)), book(t))[0] == 'adaptation'
    assert CT.judge(rows(*f), book(t)) is None and CT.judge(rows(*f, ('Character Design:', 940, 22)), book(t + ' (Manga)')) is None  # 'Your Name.' names only the original story


def test_delphis_form():
    f = ('DORIAN GRAY', 300, 90); b = book('Dorian Gray'); assert CT.judge(rows(f, ('Parts Edition', 965, 25)), b) == ('shop', 'Parts Edition')
    assert CT.judge(rows(f, ('Parts Edition', 500, 25)), b) is None and CT.judge(rows(f, ('In Three Parts Edition', 965, 25)), b) is None


# ---- F1694
def test_a_printed_book_at_an_angle():
    pytest.importorskip('numpy')  # not in the test image
    im = Image.new('RGB', (400, 600), (245, 245, 245)); d = ImageDraw.Draw(im); d.polygon([(60, 90), (300, 50), (345, 90), (345, 520), (300, 560), (60, 510)], fill=(40, 60, 90)); assert CT.box1694(im)
    v = CT.verdict(jpg(im), book('Small Favor')); assert v[0] == 'PHOTO' and 'PHOTO' in CT.SAME_DESIGN
    d.text((150, 575), 'Joe Example', fill=(0, 0, 0)); d.rectangle((40, 5, 360, 30), fill=(0, 0, 0)); assert not CT.box1694(im)  # lettering beside it: designed
    up = Image.new('RGB', (400, 600), (245, 245, 245)); ImageDraw.Draw(up).rectangle((60, 60, 340, 540), fill=(40, 60, 90)); assert not CT.box1694(up)  # upright
    col = Image.new('RGB', (400, 600), (200, 40, 40)); ImageDraw.Draw(col).polygon([(60, 90), (300, 50), (345, 90), (345, 520), (300, 560), (60, 510)], fill=(40, 60, 90)); assert not CT.box1694(col)  # 'I Am Malala': a coloured ground


# ---- F1695
def framed(l=20, t=20, r=20, b=20, im=None):
    im = im or picture(5, (560, 860)); o = Image.new('RGB', (im.width + l + r, im.height + t + b), (255, 255, 255)); o.paste(im, (l, t)); return o


def test_white_round_a_cover_is_cut_off():
    pytest.importorskip('numpy')  # not in the test image
    im = E._img750(jpg(framed())); box = CT.frame1695(im); assert all(abs(a - b) <= 3 for a, b in zip(box, (20, 20, 580, 880))) and box[0] >= 20 and box[3] <= 880
    out = E.cut1695(jpg(framed())); assert E.image_size742(out) == (box[2] - box[0], box[3] - box[1]) and E.cut1695(out) is None and E.cut1695(b'x') is None
    assert CT.verdict(jpg(im), book('Small Favor')) == ('FRAME', 'white all round it') and CT.verdict(jpg(im), book('Small Favor', audio=True)) is None
    assert CT.gate({'title': 'Small Favor', 'authors': [{'name': 'Ann Example'}], 'language': 'English'}, None, lambda d: False, strict=False)(jpg(im)) is False  # taken, then cut


def test_a_design_keeps_its_white():
    assert CT.frame1695(picture(5)) is None and CT.frame1695(framed(0, 20, 0, 0)) is None and CT.frame1695(page(('SMALL', 200, 90), ('FAVOR', 500, 90), ground=(255, 255, 255), ink=(0, 0, 0))) is None
    line = Image.new('RGB', (600, 900), (255, 255, 255)); d = ImageDraw.Draw(line); d.rectangle((20, 20, 579, 879), outline=(0, 0, 0), width=5); d.ellipse((150, 300, 450, 600), fill=(200, 0, 0)); assert CT.frame1695(line) is None  # 'Who Ate the First Oyster?': white behind the drawn line
    cream = Image.new('RGB', (600, 900), (250, 240, 215)); cream.paste(picture(5, (560, 860)), (20, 20)); assert CT.frame1695(cream) is None


def test_the_frame_goes_without_a_search(cov, monkeypatch):
    now = jpg(framed()); cov['now'] = now; monkeypatch.setattr(E, 'best_cover765', lambda *a, **k: pytest.fail('asked')); st = {}
    E._COVERLIST763['d'] = {'l_i': {'code': 'FRAME', 'why': 'white all round it', 'by': 'F1180', 'h': CT.md5(now)}}; monkeypatch.setattr(CT, 'able', lambda: True)
    assert E.cover_check763('l', IT(), False, st) is True and cov['calls'] == [('SET', E.cut1695(now))] and st['cover_cut'] == 1 and not E._COVERLIST763['d']


def test_a_reprint_is_cut_and_stays_on_the_list(cov, monkeypatch):
    now = jpg(framed()); cov['now'] = now; E._COVERLIST763['d'] = {'l_i': {'code': 'REPRINT', 'why': CT.LISTED, 'by': 'F1180', 'h': CT.md5(now), 'ts': '2026-12-20T00:00:00+00:00'}}
    monkeypatch.setattr(CT, 'able', lambda: True); monkeypatch.setattr(E, 'more_covers1697', lambda *a, **k: (None, ''))
    assert E.cover_check763('l', IT(), False, {}) is False and cov['calls'] == [('SET', E.cut1695(now))] and E._COVERLIST763['d']['l_i']['h'] == CT.md5(E.cut1695(now))


# ---- the kept letterings
def test_a_kept_lettering_gets_its_shapes_once(monkeypatch):
    pytest.importorskip('numpy')  # not in the test image
    d = jpg(framed()); CT.store()['x'][CT.md5(d)] = {'x': [], 't': 1}; n = []; real = CT.examine
    monkeypatch.setattr(CT, 'examine', lambda data, im=None, shapes=False: n.append(shapes) or real(data, im, shapes))
    assert CT.lettering(d)['w'] == 1 and CT.lettering(d)['g'] == CT.SHAPES and n == [True]  # the lettering is not read again


# ---- F1696 / F1697
EM = {'title': 'Small Favor', 'language': 'English', 'authors': [{'name': 'Ann Example'}]}
ED = lambda isbn, **k: {'title': 'Small Favor', 'isbn_13': isbn, 'language': {'language': 'English'}, **k}


@pytest.fixture
def src(monkeypatch):
    s = {'gb': None, 'amz': {}, 'ol': None, 'eds': [], 'asked': []}
    monkeypatch.setattr(CT, 'able', lambda: True); monkeypatch.setattr(CT, 'gate', lambda em, hid, bad, **k: bad); monkeypatch.setattr(CT, 'shows', lambda d, m: d not in s.get('mute', ())); monkeypatch.setattr(CT, 'signed1696', lambda d, m: True)
    monkeypatch.setattr(CT, 'another_work', lambda *a: False); monkeypatch.setattr(E, '_EDS766', type('M', (), {'get': lambda self, h, d=None: {'editions': s['eds']}})()); E._PLAIN1696.clear()
    monkeypatch.setattr(E, 'apple_cover750', lambda t, a, l, bad=None, store='', **k: s['asked'].append(store) or (('u', s['gb']) if s['gb'] and not bad(s['gb']) else None))
    monkeypatch.setattr(E, '_amazon_picture1697', lambda i: s['asked'].append(i) or s['amz'].get(i)); monkeypatch.setattr(E, 'open_library853', lambda b: s['asked'].append('ol') or (True, s['ol']))
    return s


def test_the_further_sources_one_after_the_other(src):
    a, b, c = (jpg(picture(n, z)) for n, z in ((1, (600, 900)), (2, (800, 1240)), (3, (600, 900)))); bad = lambda d: False
    src['eds'] = [ED('9780451461896'), ED('9783442268566', language={'language': 'German'}), ED('9780451462008'), ED('9780451461001', audio_seconds=5)]; x, y = (E.isbn10_755(i) for i in ('9780451461896', '9780451462008'))
    assert E.more_covers1697(EM, 5, bad) == (None, '') and src['asked'] == ['gb', x, y, 'ol']  # never the German or the audio edition
    src['ol'] = c; assert E.more_covers1697(EM, 5, bad) == (c, 'Open Library')
    src['amz'] = {x: a, y: b}; assert E.more_covers1697(EM, 5, bad) == (b, 'print edition (Amazon)')  # the higher one
    src['mute'] = (b,); assert E.more_covers1697(EM, 5, bad)[0] == a; assert E.more_covers1697(EM, 5, lambda d: d == a)[0] == c  # the title is not on it; the present picture
    src['gb'] = c; src['asked'].clear(); assert E.more_covers1697(EM, 5, bad) == (c, 'Apple Books (gb)') and src['asked'] == ['gb']
    src['asked'].clear(); E.more_covers1697({**EM, 'language': 'German'}, None, bad); assert src['asked'] == ['ol']


def test_at_most_four_print_editions(src):
    full = lambda c: c + str(-sum(int(x) * (3 if k % 2 else 1) for k, x in enumerate(c)) % 10); src['eds'] = [ED(full(f'978045146{n:03}')) for n in range(9)]; E.more_covers1697(EM, 5, lambda d: False); assert len(src['asked']) == 2 + E.PRINTS1697


def test_the_publishers_plain_design_only_for_something_worse(src):
    dark = jpg(page(('SMALL FAVOR', 300, 80), size=(1200, 1800), ground=(10, 10, 20))); light = jpg(page(('SMALL FAVOR', 300, 80), size=(1200, 1800), ground=(255, 255, 255), ink=(0, 0, 0)))
    E._PLAIN1696[:] = [(light, 'Apple Books'), (dark, 'Apple Books')]; no = lambda d: False
    assert E.more_covers1697(EM, None, no, worse=True) == (dark, 'Apple Books (plain design)') and E.more_covers1697(EM, None, no) == (None, '')  # the same design in a bad copy: it stays
    E._PLAIN1696[:] = [(jpg(page(('SMALL FAVOR', 200, 60), size=(500, 750), ground=(10, 10, 20))), 'Apple Books')]; assert E.more_covers1697(EM, None, no, worse=True) == (None, '')


# ---- F1698 / F1699
def test_the_new_entries_of_the_list():
    CT._REFUSED['d'] = None; L = CT.refused_list(); assert len(L) > 200 and all(e['c'] in {*CT.CODE.values(), *CT.SAME_DESIGN, 'READER', 'VOLUME', 'LANGUAGE', 'DEFAULT', 'PLAIN'} for e in L)
    assert 40 <= sum(e['c'] == 'BARS' for e in L) <= 60 and all(e.get('b') for e in L if e['c'] in ('BARS', 'TECH'))  # for its own book only; review: what bars1699 sees and 33 covers drawn that way for the audiobook are off the list


# ---- review: bars1699 in place of half of the list
def barred(side, im=None, w=600):
    from PIL import ImageFilter, ImageOps
    im = (im or picture(5, (600, 900))).resize((w, 900)); o = Image.new('RGB', (900, 900), side if isinstance(side, tuple) else (0, 0, 0)); b = (900 - w) // 2
    if side == 'blur': o.paste(im.resize((900, 1350)).crop((0, 225, 900, 1125)).filter(ImageFilter.GaussianBlur(40)).point(lambda v: v // 3), (0, 0))
    if side == 'mirror': m = ImageOps.mirror(im).filter(ImageFilter.GaussianBlur(25)).point(lambda v: v // 3); o.paste(m.crop((w - b, 0, w, 900)), (0, 0)); o.paste(m.crop((0, 0, b, 900)), (b + w, 0))
    o.paste(im, (b, 0)); return o


@pytest.mark.parametrize('side', [(5, 5, 8), (250, 248, 240), 'blur', 'mirror'])
def test_a_book_cover_between_two_bars(side):
    pytest.importorskip('numpy')  # not in the test image
    im = barred(side); assert CT.bars1699(im) and CT.shapes1690(im)['r'] == 1
    assert E.cover_verdict896(jpg(im)) in ('side bars', 'white bars') and CT.verdict(jpg(im), book('Small Favor', audio=True)) is None  # not on the list of bad covers: a cover set by hand stays


def test_no_bars():
    for n in range(12): assert not CT.bars1699(picture(n, (900, 900))) and not CT.bars1699(picture(n))
    line = Image.new('RGB', (900, 900), (5, 5, 5)); d = ImageDraw.Draw(line); d.ellipse((300, 250, 600, 700), fill=(200, 90, 0))
    for x in (120, 150, 749, 779): d.line((x, 0, x, 900), fill=(200, 170, 90), width=3)
    assert not CT.bars1699(line)  # 'Foundryside'
    assert not CT.bars1699(barred((5, 5, 8), w=800)) and not CT.bars1699(barred((5, 5, 8), w=350))  # no book's shape
    panel = Image.new('RGB', (900, 900), (120, 10, 10)); panel.paste(picture(4, (560, 560)), (170, 250)); assert not CT.bars1699(panel)  # a picture set into a ground


def test_a_barred_cover_gives_way_only_to_a_real_one(audio, monkeypatch):
    W = audio; im = picture(5, (600, 900)); cur = png(barred((5, 5, 8), im)); W['add']('m', 'Stalingrad', cur); CT._REFUSED['d'] = [entry(barred((5, 5, 8), im), 'BARS', b=CT.scope('Stalingrad', ['Antony Beevor'], 'english'))]
    W['shop']('audiobook', 'Stalingrad', barred((250, 250, 250), im).resize((2000, 2000))); assert not W['run']().get('set')  # Apple's 'A Fire Upon the Deep': the same with white bars
    W['age']('m', 8); W['apple']['audiobook'].clear(); W['shop']('audiobook', 'Stalingrad', barred('blur', picture(8)).resize((2000, 2000))); assert not W['run']().get('set')
    W['age']('m', 31); W['apple']['audiobook'].clear(); W['shop']('audiobook', 'Stalingrad', page(('STALINGRAD', 300, 60), size=(1500, 1500))); assert not W['run']().get('set')  # mere lettering
    W['age']('m', 91); W['apple']['audiobook'].clear(); d = W['shop']('audiobook', 'Stalingrad', picture(9, (1500, 1500))); assert W['run']()['set'] == 1 and W['cov']['m'] == d


# ---- review: the search
def test_a_text_archives_form():
    x = rows(('White Fang', 300, 60), ('Jack London', 600, 50), ('University of Oxford', 850, 30), ('Text Archive', 890, 30)); assert CT.judge(x, book('White Fang', 'Jack London'))[0] == 'shop' and CT.judge(x[:3], book('White Fang', 'Jack London')) is None


def test_a_publishers_picture_before_a_reprinters(monkeypatch):
    P = 'https://x/image/thumb/P/v4/'; e = lambda n: {'artistName': 'Ann Example', 'artworkUrl100': f'{P}{n}/100x100bb.jpg'}; hits = [e('a/cover.png'), e('b/ChatGPT_Image_Mar_29.png'), e('c/9780141959207.jpg')]; asked = []; good = jpg(picture(1, (800, 1200)))
    monkeypatch.setattr(E, 'apple_hits770', lambda *a: hits); monkeypatch.setattr(E, '_get750', lambda u, *a: asked.append(u) or type('R', (), {'content': good})()); ask = lambda **k: E.apple_cover750('Small Favor', ['Ann Example'], 'english', **k)
    assert '9780141959207' in ask()[0] and E.isbn_art1697(E._ART1697['url']); asked.clear(); ask(bad=lambda d: True); assert len(asked) == 2 and not any('ChatGPT' in u for u in asked)
    del hits[2]; assert ask()[0].endswith('a/cover.png/3000x3000bb.jpg') and ask(isbn=True) is None


def test_a_small_find_does_not_end_the_search(src):
    small, big, own = jpg(picture(1, (330, 500))), jpg(picture(2, (1400, 2100))), jpg(picture(3, (700, 1000))); no = lambda d: False; src['eds'] = [ED('9780451461896')]; x = E.isbn10_755('9780451461896')
    assert E.better1697(EM, 5, no, small, 'Hardcover edition') == (small, 'Hardcover edition'); src['amz'] = {x: big}; assert E.better1697(EM, 5, no, small, 'Hardcover edition') == (big, 'print edition (Amazon)')  # 'Ahsoka'
    src['asked'].clear(); assert E.better1697(EM, 5, no, own, 'Hardcover edition')[0] == own and not src['asked']  # large enough: nobody is asked


def test_a_reprint_gives_way_to_the_publisher_in_the_british_shop(src, monkeypatch):
    re_, pub = jpg(picture(1, (1400, 2100))), jpg(picture(2, (1400, 2100))); src['gb'] = pub; no = lambda d: False; n = [1, 2]; seen = []
    monkeypatch.setattr(E, 'apple_hits770', lambda *a: n); real = E.apple_cover750; monkeypatch.setattr(E, 'apple_cover750', lambda *a, isbn=False, **k: seen.append(isbn) or real(*a, **k)); monkeypatch.setitem(E._ART1697, 'url', 'https://x/cover.png/3000x3000bb.jpg')
    assert E.better1697(EM, 5, no, re_, 'Apple Books') == (pub, 'Apple Books (gb)') and seen == [True]  # 'Lord Hornblower'
    src['gb'] = jpg(picture(3, (400, 600))); assert E.better1697(EM, 5, no, re_, 'Apple Books')[0] == re_  # not for a smaller one
    seen.clear(); n.pop(); E.better1697(EM, 5, no, re_, 'Apple Books'); n.append(2); monkeypatch.setitem(E._ART1697, 'url', 'https://x/9780141959207.jpg/3000x3000bb.jpg'); E.better1697(EM, 5, no, re_, 'Apple Books'); assert not seen


def test_the_right_cover_with_a_flaw_stays_before_a_smaller_one(cov, monkeypatch):
    now, new = jpg(picture(1, (1000, 1500))), jpg(picture(2, (330, 500))); cov['now'], cov['new'] = now, new; monkeypatch.setattr(CT, 'able', lambda: True); monkeypatch.setattr(E, 'more_covers1697', lambda *a, **k: (None, ''))
    ent = lambda c: E._COVERLIST763.update(d={'l_i': {'code': c, 'why': CT.LISTED, 'by': 'F1180', 'h': CT.md5(now), 'ts': '2026-12-20T00:00:00+00:00'}})
    ent('TECH'); assert E.cover_check763('l', IT(), False, {}) is False and not cov['calls']
    ent('REPRINT'); assert E.cover_check763('l', IT(), False, {}) is True and cov['calls'] == [('SET', new)]


def test_a_plain_design_only_in_place_of_a_wrong_picture(cov, monkeypatch):
    now = jpg(picture(1, (1000, 1500))); cov['now'] = now; w = []; monkeypatch.setattr(CT, 'able', lambda: True); monkeypatch.setattr(E, 'more_covers1697', lambda *a, worse=False, **k: w.append(worse) or (None, ''))
    for c in ('LANGUAGE', 'TECH', 'REPRINT', 'SQUARE', 'READER'): E._COVERLIST763['d'] = {'l_i': {'code': c, 'why': CT.LISTED, 'by': 'F1180', 'h': CT.md5(now), 'ts': '2026-12-20T00:00:00+00:00'}}; E.cover_check763('l', IT(), False, {})
    assert w == [True, False, True, False, False]


def test_our_edition_with_the_drawing_of_the_foreign_one(monkeypatch):
    m = {'title': 'Mushoku Tensei: Jobless Reincarnation, Vol. 4', 'language': 'English', 'authors': [{'name': 'Rifujin na Magonote'}]}; t = {b'en': rows(('Mushoku', 100, 90), ('eNsei', 200, 90), ('jobless reincarnation', 300, 30)), b'jp': rows(('4', 100, 90)), b'x': rows(('Homo Deus', 100, 90))}
    monkeypatch.setattr(CT, 'lettering', lambda d, im=None: {'x': t[d]}); assert CT.ours1697(b'en', b'jp', m) and not CT.ours1697(b'jp', b'jp', m) and not CT.ours1697(b'en', b'en', m)
    h = {'title': 'Homo Deus', 'language': 'English', 'authors': [{'name': 'Yuval Harari'}]}; assert not CT.ours1697(b'x', b'x', h)  # the Slovene picture shows our title, too


def test_covers_in_the_book_folders_are_read_again_only_at_night(monkeypatch):
    import time as T
    a, b = item('a', 'Small Favor'), item('b', 'Turn Coat'); b['media']['coverPath'] = '/books/x/cover.jpg'; seen = []; hour = [14]; real = T.localtime
    monkeypatch.setattr(E, '_abs_cover763', lambda i: seen.append(i) or None); monkeypatch.setattr(CT.time, 'localtime', lambda *x: T.struct_time((2026, 12, 25, hour[0], 0, 0, 4, 359, 0)) if not x else real(*x))
    CT.store()['i'].update({k: ['1|%s|0|old' % i['media']['coverPath'], 'h'] for k, i in (('a', a), ('b', b))}); CT.look([('l', a), ('l', b)], {}); assert seen == ['a']
    seen.clear(); hour[0] = 3; CT.look([('l', a), ('l', b)], {}); assert set(seen) == {'a', 'b'}
    seen.clear(); hour[0] = 14; CT.store()['i'].pop('b'); CT.look([('l', b)], {}); assert seen == ['b']  # a new book at once


@pytest.mark.parametrize('audible', [True, False])
def test_a_barred_cover_seen_before_the_rule_is_looked_at_once_more(audio, monkeypatch, audible):
    W = audio; cur = png(barred('mirror')); W['add']('m', 'Stalingrad', cur); it = W['items'][0]; s = {'w': 2, 'ts': 1, 'cp': 2, 'tb': E.TB2270}  # tb: F1653 has seen it, too
    if audible: it['media']['metadata']['asin'] = 'B1'; monkeypatch.setattr(A, 'COVER_STATE', {'m': 'B1@orig'}); s['a'] = 'B1@orig'
    else: s.update(v='', h=CT.md5(cur), sig=f"{it['updatedAt']}|{it['media']['coverPath']}")
    json.dump({'m': s}, open(W['tmp'] / E.STATE853, 'w')); W['shop']('audiobook', 'Stalingrad', barred((250, 250, 250)).resize((2000, 2000)))
    assert W['run']() == {} and not W['asked']; monkeypatch.setattr(CT, 'barred1699', lambda i: True)
    assert W['run']() == {'not found': 1} and W['state']()['m']['b9'] == 1 and W['cov']['m'] == cur; assert W['run']() == {} and not W['asked']  # Apple's has white bars; not asked again at once
    W['age']('m', 8); W['apple']['audiobook'].clear(); W['shop']('audiobook', 'Stalingrad', page(('STALINGRAD', 300, 60), size=(1500, 1500))); assert W['run']() == {'not found': 1}  # mere lettering
    W['age']('m', 31); W['apple']['audiobook'].clear(); d = W['shop']('audiobook', 'Stalingrad', picture(9, (1500, 1500))); assert W['run']() == {'set': 1} and W['cov']['m'] == d


def test_barred1699():
    CT.store()['x']['h'] = {'x': [], 'r': 1}; CT.store()['x']['g'] = {'x': []}; CT.store()['i'].update(a=['s', 'h'], b=['s', 'g'], c=['s', 'gone']); assert [CT.barred1699(i) for i in 'abcd'] == [True, False, False, False]


def test_no_small_picture_of_another_edition_for_a_small_one(cov, monkeypatch):
    now, new = jpg(picture(1, (330, 500))), jpg(picture(2, (330, 500))); cov['now'], cov['new'] = now, new; monkeypatch.setattr(CT, 'able', lambda: True); monkeypatch.setattr(E, 'more_covers1697', lambda *a, **k: (None, ''))
    def run(): E._COVERLIST763['d'] = {'l_i': {'code': 'TECH', 'why': CT.LISTED, 'by': 'F1180', 'h': CT.md5(now), 'ts': '2026-12-20T00:00:00+00:00'}}; return E.cover_check763('l', IT(), False, {})
    assert run() is False and not cov['calls']; monkeypatch.setattr(E, 'same_picture763', lambda a, b, limit=48: True); assert run() is True  # the same design in a clean copy
    monkeypatch.setattr(E, 'same_picture763', lambda a, b, limit=48: a == b); cov['calls'].clear(); cov['new'] = jpg(picture(2, (660, 1000))); assert run() is True


def test_a_photo_is_a_photo_in_every_size():
    im = picture(3, (330, 500)); s = CT.scope('Effi Briest', ['Theodor Fontane'], 'german'); big = jpg(im.resize((660, 1000)))
    for h, bad in ((99999, 'PHOTO'), (500, None)): CT._REFUSED['d'] = [{**entry(im, 'PHOTO', b=s), 'h': h}]; assert CT.refused(big, {s}) == bad
    CT._REFUSED['d'] = None; assert [e['h'] for e in CT.refused_list() if e.get('b') == s] == [99999]


def test_without_the_readers_packages_the_bar_rule_is_silent(monkeypatch):
    monkeypatch.setitem(__import__('sys').modules, 'numpy', None); assert CT.bars1699(barred((5, 5, 8))) is False
