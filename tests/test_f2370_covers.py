"""F2365 - F2370 (2026-12-26): known faulty covers that stayed: the queue, a woken stopgap, a file sharer's mark, the strip of the spine, thin lines, black-and-white copies, the shop's series before the title, audiobook covers cut or set on a dark ground."""
import json, os, sys, time
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw
import abs_ratings as A
import ebook_meta as E
from test_f1180_cover_text import CT, clean, book, rows, picture  # noqa: F401
from test_f1120_review_corrections import cov, IT  # noqa: F401
from test_f896_side_bars import art, jpg, world, LIB, EB  # noqa: F401
from test_f2270_covers import shops  # noqa: F401
np_ = lambda: pytest.importorskip('numpy')  # not in the test image
png = lambda im: (b := __import__('io').BytesIO(), im.save(b, 'PNG'))[0].getvalue()


# ---- F2370
def test_twice_as_many_as_long_as_one_was_never_searched():
    k = [f'l_{n:03}' for n in range(200)]; assert len(CT.portion(k)) == 200 - 2 * CT.PER_RUN; n = 1
    while CT.portion(k) and n < 60 and len(CT.portion(k)) < 200: n += 1
    assert CT.store()['n'][1] == 2 * CT.PER_DAY
    CT.store()['n'] = ['2000-01-01', 0, {x: int(time.time()) - 5 for x in k}]; assert len(CT.portion(k)) == 200 - CT.PER_RUN  # all of them searched before: as before


def test_a_stopgap_wakes_up_for_new_sources():
    now = int(time.time()); due = lambda *cv: E.cover_due765({'cv': list(cv)})
    assert due(now, 1, 'artwork') and due(now, 2, 'artwork', E.LOOKS1564 - 1) and not due(now, 1, 'artwork', E.LOOKS1564) and not due(now, 1) and not due(now, 0, 'artwork')
    assert not due(now, 1, 'artwork', 0) and due(now - 90000, 1, 'artwork', 0)  # a source was down: tomorrow, not in every run
    assert due(now - 8 * 86400, 1, 'artwork', E.LOOKS1564)


def test_a_source_that_is_down_is_no_search(monkeypatch):
    for d in (E._APPLE750, E._AMZ765): monkeypatch.setitem(d, 'stopped', None)
    monkeypatch.setitem(E._HCF760, 'failed', False); assert E.art2370() == ['artwork', E.LOOKS1564]
    monkeypatch.setitem(E._APPLE750, 'stopped', 'x'); assert E.art2370() == ['artwork', 0]


@pytest.mark.parametrize('tags', [['lock_cover'], ['lock_all']])
def test_a_locked_stopgap_is_not_woken_in_every_run(cov, monkeypatch, tags):
    w = [int(time.time()), 1, 'artwork']; E._CVSTATE765['i'] = {'cv': w}; f = E.full('i'); monkeypatch.setattr(E, 'full', lambda i: {**f, 'media': {**f['media'], 'tags': tags}}); it = IT(); it['media']['coverPath'] = None
    assert E.cover_due765({'cv': w}) and E.cover_step742('l', it, False, {}) is False and not E.cover_due765(E._CVSTATE765['i']) and E._CVSTATE765['i']['cv'][:3] == w


# ---- F2365
def ent(cov, code, **k): E._COVERLIST763['d'] = {'l_i': {'code': code, 'why': CT.LISTED, 'by': 'F1180', 'h': CT.md5(cov['now']), 'ts': '2026-12-20T00:00:00+00:00', **k}}


@pytest.fixture
def listed(cov, monkeypatch):
    monkeypatch.setattr(CT, 'able', lambda: True); monkeypatch.setattr(CT, 'at_book', lambda key, *a: E._COVERLIST763['d'].get(key)); monkeypatch.setattr(E, 'more_covers1697', lambda *a, **k: (None, '')); monkeypatch.setattr(E, 'twin_front1931', lambda *a, **k: None)
    monkeypatch.setattr(CT, 'gate', lambda em, hid, bad, **k: bad); monkeypatch.setattr(CT, 'other_volume2366', lambda *a: False); return cov


def test_a_file_sharers_mark_gives_way_to_a_smaller_cover_of_another_edition(listed):
    listed['now'] = jpg(picture(1, (1000, 1500))); listed['new'] = jpg(picture(9, (500, 760))); ent(listed, 'TECH'); assert E.cover_check763('l', IT(), False, {}) is False and not listed['calls']
    ent(listed, 'MARK'); assert E.cover_check763('l', IT(), False, {}) is True and listed['calls'] == [('SET', listed['new'])]


def test_most_words_of_a_long_title():
    t = "Rutherford and Fry's Complete Guide to Absolutely Everything"; m = {'title': t, 'authors': [{'name': 'Hannah Fry'}], 'language': 'English'}; d = b'x'; CT.store()['x'][CT.md5(d)] = {'x': rows(('RUTHERFORD AND FRYS', 100, 40), ('COMPLETE GUIDE TO', 200, 40), ('ABSOLUTELY', 300, 90)), 't': 1, 'g': CT.SHAPES}
    assert CT.mostly2365(d, m) and not CT.mostly2365(d, {**m, 'title': 'The Complete Guide'})


# ---- F2366
def strip(w=1000, h=1500, x=80, col=(30, 200, 220), side='r', seed=3):
    im = picture(seed, (w, h)); im.paste(col, (w - x, 0, w, h) if side == 'r' else (0, 0, x, h)); return im


def test_the_strip_of_the_spine():
    np_()
    for x in (25, 60, 140):
        r, l = CT.strip2366(strip(x=x)), CT.strip2366(strip(x=x, side='l')); assert r and l and r[:2] == (0, 0) and 1000 - x - 6 <= r[2] <= 1000 - x and x <= l[0] <= x + 6 and l[2:] == (1000, 1500)
    assert CT.verdict(jpg(strip()), book('X'))[0] == 'STRIP' and 'STRIP' in CT.SAME_DESIGN
    t = strip(); d = ImageDraw.Draw(t); [d.rectangle((950, y, 975, y + 14), fill='black') for y in range(300, 900, 30)]; assert CT.strip2366(t)  # 'A New York Times bestseller' in it


def test_no_strip():
    np_(); both = strip(); both.paste((30, 200, 220), (0, 0, 80, 1500)); assert CT.strip2366(both) is None  # 'Sleeping Giants'
    over = strip(); ImageDraw.Draw(over).rectangle((700, 600, 960, 690), fill='black'); assert CT.strip2366(over) is None  # 'Translation State': the title runs over it
    for n in range(8): assert CT.strip2366(picture(n)) is None and CT.strip2366(art(900, 1350, n)) is None
    assert CT.strip2366(strip(1500, 1500)) is None and CT.strip2366(strip(x=200)) is None  # audiobooks are square; too wide


def test_the_same_cover_without_it_first_else_cut(listed, monkeypatch):
    np_(); s = strip(); listed['now'] = jpg(s); cut = E.cut2366(listed['now']); assert E.image_size742(cut)[0] in range(912, 921)
    ent(listed, 'STRIP'); assert E.cover_check763('l', IT(), False, st := {}) is True and listed['calls'] == [('SET', cut)] and st['cover_cut'] == 1 and not E._COVERLIST763['d']
    listed['calls'].clear(); listed['new'] = jpg(s.crop((0, 0, 920, 1500)).resize((1000, 1630))); monkeypatch.setattr(E, 'look_alike776', lambda a, b: True); ent(listed, 'STRIP')
    assert E.cover_check763('l', IT(), False, {}) is True and listed['calls'] == [('SET', listed['new'])]
    listed['calls'].clear(); monkeypatch.setattr(CT, 'other_volume2366', lambda *a: True); ent(listed, 'STRIP'); assert E.cover_check763('l', IT(), False, {}) is True and listed['calls'] == [('SET', cut)]  # another volume is not the same motif


def test_every_e_book_cover_is_cut_before_it_is_set(monkeypatch):
    np_(); d = jpg(strip()); assert E.cut2366(d) and E.cut2366(jpg(art(1000, 1500))) is None and E.cut2366(jpg(strip(1500, 1500))) is None and E.cut2366(E.cut2366(d)) is None


def test_another_volume_in_the_same_design(monkeypatch):
    m = {'title': 'Dungeon Calamity', 'authors': [{'name': 'Dakota Krout'}], 'language': 'English'}; T = {b'now': 'DUNGEON CALAMITY', b'good': 'DUNGEON CALAMITY', b'two': 'DUNGEON MADNESS', b'mute': 'xy'}
    for d, t in T.items(): CT.store()['x'][CT.md5(d)] = {'x': rows((t, 300, 90)), 't': 1, 'g': CT.SHAPES}
    monkeypatch.setattr(CT, 'certain', lambda a, h, t: ['Dungeon Madness'])
    assert CT.other_volume2366(b'two', b'now', m, None) and not CT.other_volume2366(b'good', b'now', m, None) and CT.other_volume2366(b'two', b'mute', m, None) and not CT.other_volume2366(b'mute', b'mute', m, None)


# ---- F2367
def line(sides='ltrb', w=1000, h=1500, n=8, col=(235, 235, 235)):
    im = art(w, h, 3); d = ImageDraw.Draw(im); box = {'l': (0, 0, n - 1, h), 't': (0, 0, w, n - 1), 'r': (w - n, 0, w, h), 'b': (0, h - n, w, h)}; [d.rectangle(box[s], fill=col) for s in sides]; return im


def test_a_thin_light_line():
    np_(); assert CT.line2367(line()) == (9, 9, 991, 991 + 500) and CT.line2367(line('rb'))[:2] == (0, 0) and CT.verdict(png(line('rb')), book('X'))[0] == 'LINE'
    for im in (line(n=2), line(n=40), line(col=(20, 20, 20)), art(1000, 1500), Image.new('RGB', (1000, 1500), 'white')): assert CT.line2367(im) is None
    p = art(1000, 1500); d = ImageDraw.Draw(p); [d.rectangle((x, 0, x + 7, 1500), fill=(235, 235, 235)) for x in range(0, 1000, 16)]; assert CT.line2367(p) is None  # "Time's Second Arrow": the pattern of the design


def test_side_bars_in_the_colour_of_the_cover():
    S, bg = 1200, (238, 235, 220); im = Image.new('RGB', (S, S), bg); im.paste(c := Image.new('RGB', (780, S), (245, 242, 227)), (210, 0)); im.paste(picture(4, (780, 640)), (210, 300)); d = E.even_bars2367(im)
    assert d and abs(d[0] - 210) <= 6 and abs(d[2] - 990) <= 6 and E.cover_verdict896(png(im)) == 'white bars' and max(E._img750(E.dark_bars896(png(im))).getpixel((20, 600))) < 190
    flat = Image.new('RGB', (S, S), bg); flat.paste(art(400, 400), (400, 400)); assert E.even_bars2367(flat) is None  # a light design with a picture in it


def test_the_part_that_is_the_cover():
    im = Image.new('RGB', (1000, 1000), 'white'); im.paste(art(600, 900), (200, 50)); d = E.squared2367(jpg(im), [200, 50, 800, 950]); q = E._img750(d); assert q.size == (900, 900) and max(q.getpixel((5, 450))) < 200 and E.squared2367(b'x') is None
    m = {'title': 'T', 'authorName': 'Ann Example', 'language': 'English'}; own = CT.scope('T', ['Ann Example'], E.lang_of('English'))
    CT._REFUSED['d'] = [{'f': CT.md5(b'p'), 'd': None, 'c': 'FRAME', 'b': own, 'cut': [200, 50, 800, 950]}]; assert CT.cut2367(b'p', m) == [200, 50, 800, 950] and CT.cut2367(b'q', m) is None and CT.cut2367(b'p', {**m, 'title': 'U'}) is None
    CT._REFUSED['d'][0]['cut'] = [800, 50, 200, 950]; assert CT.cut2367(b'p', m) is None


@pytest.fixture
def one(shops, monkeypatch):
    W = shops; monkeypatch.setattr(CT, 'look', lambda *a, **k: {}); it = W['items'][0]; f = os.path.join(A.SCRIPT_DIR, E.COVER_CHECK763)
    def go(code): st = os.path.join(A.SCRIPT_DIR, E.STATE853); os.path.exists(st) and os.remove(st); A.rw_json(f, {f"{LIB}_{it['id']}": {'code': code, 'why': CT.LISTED, 'by': 'F1180', 'title': 'x'}}); return W['run']()
    W['go'] = go; W['it'] = it; return W


def test_an_audiobooks_tiny_cover_gives_way_to_apples_portrait_one_with_our_reader(one, monkeypatch):
    W = one; before = W['cov'][W['it']['id']]; m = W['it']['media']['metadata']; W['shop']('audiobook', m['title'], art(950, 1200, 8), author=m['authorName']); monkeypatch.setattr(CT, 'names2367', lambda d, m: False)
    assert not W['go']('BARS').get('set') and W['cov'][W['it']['id']] == before; monkeypatch.setattr(CT, 'names2367', lambda d, m: True)
    assert W['go']('BARS')['set'] == 1 and E.image_size742(W['cov'][W['it']['id']]) == (1200, 1200)


def test_an_audiobooks_cover_is_cut_where_somebody_said_so(one, monkeypatch):
    W = one; monkeypatch.setattr(CT, 'cut2367', lambda d, m: [100, 0, 1000, 1000]); assert W['go']('PHOTO')['set'] == 1 and abs(E.cover_ratio774(W['cov'][W['it']['id']]) - 1) < 0.01


# ---- F2368
def test_grey_only_starts_a_search(listed, monkeypatch):
    np_(); c = picture(2, (900, 1400)); g = c.convert('L').convert('RGB'); assert CT.grey2368(g) and not CT.grey2368(c) and CT.verdict(jpg(g), book('X'))[0] == 'GREY'
    listed['now'] = jpg(g); listed['new'] = jpg(picture(5, (900, 1400))); said = []; monkeypatch.setattr(E, 'review758', lambda k, w, why, t=None: said.append(why)); ent(listed, 'GREY')
    assert E.cover_check763('l', IT(), False, {}) is False and not listed['calls'] and not any(said) and 'l_i' in E._COVERLIST763['d'] and E._CVSTATE765['i']['cl'][1] == 1  # another design: the grey one stays, nobody is asked
    monkeypatch.setattr(E, 'look_alike776', lambda a, b: True); listed['new'] = jpg(c); ent(listed, 'GREY'); assert E.cover_check763('l', IT(), False, {}) is True and listed['calls'] == [('SET', listed['new'])] and not E._COVERLIST763['d']


def test_a_source_down_leaves_no_wait_for_a_grey_one(listed, monkeypatch):
    np_(); listed['now'] = jpg(picture(2, (900, 1400)).convert('L').convert('RGB')); ent(listed, 'GREY'); monkeypatch.setitem(E._APPLE750, 'stopped', 'x'); E.cover_check763('l', IT(), False, {}); assert not (E._CVSTATE765.get('i') or {}).get('cl')


# ---- F2369
def test_our_series_before_the_title():
    f = E.own_name2369; hr = [{'name': 'Star Wars: The High Republic', 'sequence': '5'}]; assert f('Star Wars: The High Republic: Defy the Storm', 'Defy the Storm', hr) == 'Defy the Storm'
    dm = [{'name': 'His Dark Materials', 'sequence': '1'}]; n = 'His Dark Materials: The Golden Compass (Book 1)'; assert f(n, 'The Golden Compass', dm) == 'The Golden Compass'
    for name, title, se in ((n, 'The Golden Compass', []), (n.replace('1', '2'), 'The Golden Compass', dm), (n, 'The Subtle Knife', dm), ('A Study Guide: The Golden Compass', 'The Golden Compass', dm)): assert f(name, title, se) == name


# ---- review
def test_a_cut_does_not_come_back(monkeypatch):
    np_()
    for h, want in ((500, 500), (900, 900), (1500, None)):  # without the line 496: 'tiny', searched, found, cut, set in every run
        d = jpg(line('ltrb', round(h / 1.6), h, max(2, round(0.006 * h)))); c = E.cut2366(d); assert c and E.cut2366(c) is None and (E.image_size742(c)[1] == want if want else E.image_size742(c)[1] < h) and not E.cover_format765(c)
    a = jpg(strip()); c = E.cut2366(a); assert E.back2366(a, c) and not E.back2366(jpg(strip(seed=5)), c) and not E.back2366(c, c) and not E.back2366(a, None)
    small = E.cut2366(jpg(strip(600, 900, 48))); monkeypatch.setattr(E, 'look_alike776', lambda a, b: True); assert not E.back2366(a, small)  # clearly larger: welcome


def test_the_daily_number_stays_below_the_brake(monkeypatch):
    B = E.A.BR; monkeypatch.setattr(B, 'ON', True); monkeypatch.setattr(B, 'RUN', B._Run()); monkeypatch.setattr(E.A, 'journal_last', lambda k, f: {}); now = time.time(); most = B.limit('cover')
    B.RUN.seen['ebook_cover763|cover'] = {**{f'a{i}': now - 3600 for i in range(70)}, **{f'b{i}': now - 90000 for i in range(50)}}; assert E.cover_room2370() == most - 20 - 70  # yesterday evening counts, the day before does not
    monkeypatch.setattr(CT, 'store', lambda: S); S = {}; assert len(CT.portion([f'k{i}' for i in range(40)], (), 5)) == 35 and len(CT.portion([f'n{i}' for i in range(40)], (), -3)) == 40 and len(CT.portion([f'm{i}' for i in range(40)])) == 40 - 2 * CT.PER_RUN
    monkeypatch.setattr(B, 'ON', False); assert E.cover_room2370() is None
