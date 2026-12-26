"""F1930 / F1931: the scan of a worn library copy ('Ilse Witch' from Open Library, 2026-12-25) and the print cover that stands clean in the audiobook's picture. The pictures are drawn here."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw
import abs_ratings as A
import ebook_meta as E
from test_f1180_cover_text import CT, clean, book, jpg, page, picture  # noqa: F401
from test_f1120_review_corrections import IT, cov  # noqa: F401
from test_f1690_cover_kinds import EM, barred, src  # noqa: F401

REAL = E.set_cover_bytes750


# ---- F1930
def leaning(a, b, side='r', size=(330, 500), ground=(165, 158, 140)):
    """A cover whose border runs from a to b px behind the edge of the picture; behind it the block of pages."""
    im = picture(3, size); d = ImageDraw.Draw(im); w, h = size
    d.rectangle((0, 0, w - 1, h - 1), outline=(20, 20, 40), width=20)
    d.polygon([(w, 0), (w - a, 0), (w - b, h), (w, h)] if side == 'r' else [(0, 0), (0, a), (w, b), (w, 0)], fill=ground); return im


@pytest.mark.parametrize('a, b, side', [(3, 8, 'r'), (9, 4, 'r'), (2, 9, 't')])
def test_a_border_at_an_angle_is_a_scan(a, b, side):
    im = leaning(a, b, side); assert CT.slant1930(im) and CT.slant1930(im.resize((1000, 1515)))


def test_what_runs_with_the_edge_is_the_design():
    for n in range(12): assert not CT.slant1930(picture(n)) and not CT.slant1930(picture(n, (330, 500)))
    for k in (2, 6, 12): assert not CT.slant1930(leaning(k, k)) and not CT.slant1930(leaning(k, k + 1))
    torn = leaning(6, 6); d = ImageDraw.Draw(torn)
    for y in range(0, 500, 10): d.rectangle((330 - 2 - (y * 7 // 10) % 11, y, 330, y + 9), fill=(165, 158, 140))
    assert not CT.slant1930(torn) and not CT.slant1930(leaning(3, 8, size=(500, 500)))  # 'The Hallmarked Man'; an audiobook


def test_the_verdict_and_what_is_kept():
    pytest.importorskip('numpy')  # not in the test image
    d = jpg(leaning(3, 8), 97); assert CT.shapes1690(leaning(3, 8)).get('s') == 1
    v = CT.verdict(d, book('Small Favor')); assert v[0] == 'PHOTO' and 'scan' in v[1] and CT.verdict(d, book('Small Favor', audio=True)) is None


def test_the_scans_seen_that_day_are_on_the_list():
    CT._REFUSED['d'] = None; L = CT.refused_list(); assert sum(e['c'] == 'PHOTO' for e in L) >= 40 and all(e.get('b') for e in L if e['c'] == 'PHOTO')
    assert any(e.get('b') == CT.scope('Ilse Witch', ['Terry Brooks'], 'english') for e in L)


# ---- F1931
@pytest.mark.parametrize('side', [(5, 5, 8), (128, 128, 128), (250, 248, 240), 'blur', 'mirror'])
def test_the_print_cover_between_the_bars(side):
    pytest.importorskip('numpy')  # not in the test image
    im = picture(5, (600, 900)); f = E.front1931(jpg(barred(side, im), 95)); w, h = E.image_size742(f); assert 588 <= w <= 600 and h == 900 and E.look_alike776(f, jpg(im))
    px = E._img750(f).load(); own = im.load(); assert sum(max(abs(a - b) for a, b in zip(px[1, y], own[(600 - w) // 2 + 1, y])) < 60 for y in range(0, 900, 9)) >= 85  # nothing of the bar is left
    assert E.portrait_from_square750(jpg(barred(side, im), 95)) == f  # never again the bars in front of a blurred copy of themselves


def test_no_front_in_other_pictures(monkeypatch):
    for n in range(6): assert E.front1931(jpg(picture(n, (900, 900)))) is None and E.front1931(jpg(picture(n))) is None
    assert E.front1931(b'x') is None and E.front1931(jpg(barred((5, 5, 8)).resize((400, 400)))) is None
    assert E.image_size742(E.portrait_from_square750(jpg(picture(4, (900, 900))))) == (1000, 1500)  # as before
    monkeypatch.setitem(sys.modules, 'numpy', None); assert E.front1931(jpg(barred((5, 5, 8)))) is None


def test_the_front_goes_before_open_library(src):
    ol, fr, small = jpg(picture(3, (330, 500))), jpg(picture(5, (590, 900))), jpg(picture(6, (330, 500))); no = lambda d: False; src['ol'] = ol
    assert E.more_covers1697(EM, None, no, front=lambda: fr) == (fr, E.FRONT1931) and 'ol' not in src['asked']
    assert E.more_covers1697(EM, None, no, front=lambda: None) == (ol, 'Open Library') and E.better1697(EM, None, no, None, '', front=lambda: fr)[0] == fr
    src['gb'] = jpg(picture(7)); assert E.more_covers1697(EM, None, no, front=lambda: pytest.fail('asked'))[1] == 'Apple Books (gb)'  # the last resort


def test_a_larger_front_takes_the_place_of_a_small_cover(src, monkeypatch):
    fr, small = jpg(picture(5, (590, 900))), jpg(picture(6, (330, 500))); go = lambda: E.better1697(EM, None, lambda d: False, small, 'Hardcover edition', front=lambda: fr)[0]; src['ol'] = None
    with monkeypatch.context() as m: m.setitem(sys.modules, 'numpy', None); assert not E.sharper1931(fr, small) and go() != fr  # not measured: the present one stays
    pytest.importorskip('numpy'); assert go() == fr  # clearly larger


@pytest.fixture
def twin(cov, monkeypatch):
    pytest.importorskip('numpy')
    cov['audio'] = jpg(barred((128, 128, 128), picture(5)), 95); monkeypatch.setattr(E, '_abs_cover763', lambda i: cov['audio'] if i == 'aud' else cov['now']); monkeypatch.setattr(E, 'folder_key739', lambda p: ('k',))
    monkeypatch.setattr(E, '_AUDIO_BY750', {('__folder__', ('k',)): ('AUD', {'id': 'aud'})}); monkeypatch.setattr(CT, 'able', lambda: True); monkeypatch.setattr(CT, 'gate', lambda em, hid, bad, **k: bad)
    monkeypatch.setattr(CT, 'shows', lambda d, m: d not in cov.get('mute', ())); monkeypatch.setattr(E, 'more_covers1697', lambda em, hid, bad, worse=False, front=None, **k: (f, E.FRONT1931) if front and (f := front()) else (None, ''))
    return cov


def test_ilse_witch(twin):
    """A scan on the list, no source has another one: the audiobook's print cover takes its place."""
    now = jpg(picture(1, (352, 500))); twin['now'] = now; E._COVERLIST763['d'] = {'l_i': {'code': 'PHOTO', 'why': CT.LISTED, 'ts': '2026-12-20T00:00:00+00:00'}}
    assert E.cover_check763('l', IT(), False, {}) is True and twin['calls'] == [('SET', E.front1931(twin['audio']))] and not E._COVERLIST763['d']


def test_a_photo_gives_way_to_a_clean_front_of_its_size(twin):
    """'Freedom (TM)': 353 x 500 and 327 x 500. A flaw that is no photo ('Copyrighted Material') is no reason to take another edition as small."""
    twin['audio'] = jpg(barred((128, 128, 128), picture(5)).resize((700, 700)), 95); twin['now'] = jpg(picture(1, (467, 700))); ent = lambda c: {'l_i': {'code': c, 'why': 'x', 'ts': '2026-12-20T00:00:00+00:00'}}
    E._COVERLIST763['d'] = ent('TECH'); assert E.cover_check763('l', IT(), False, {}) is False and not twin['calls']
    E._COVERLIST763['d'] = ent('PHOTO'); assert E.cover_check763('l', IT(), False, {}) is True and twin['calls'] == [('SET', E.front1931(twin['audio']))]
    twin['now'] = jpg(picture(1, (900, 1350))); E._COVERLIST763['d'] = ent('PHOTO'); assert E.cover_check763('l', IT(), False, {}) is False  # clearly smaller


def test_the_brake_holds_these_too(twin, monkeypatch):
    twin['now'] = jpg(picture(1, (352, 500))); E._COVERLIST763['d'] = {'l_i': {'code': 'PHOTO', 'why': 'x', 'ts': '2026-12-20T00:00:00+00:00'}}; monkeypatch.setattr(E, 'set_cover_bytes750', REAL); asked = []
    monkeypatch.setattr(A, 'brake922', lambda k, t, c, s: asked.append(s) or True); assert E.cover_check763('l', IT(), False, {}) is False and asked == ['ebook_cover763'] and 'l_i' in E._COVERLIST763['d']


def test_without_a_front_the_photo_stays(twin):
    twin['now'] = jpg(picture(1, (352, 500))); twin['audio'] = jpg(picture(5, (900, 900))); E._COVERLIST763['d'] = {'l_i': {'code': 'PHOTO', 'why': CT.LISTED, 'ts': '2026-12-20T00:00:00+00:00'}}
    assert E.cover_check763('l', IT(), False, {}) is False and not twin['calls'] and 'l_i' in E._COVERLIST763['d']


def step(cov, monkeypatch, now):
    monkeypatch.setattr(A, 'abs_session', type('S', (), {'get': lambda s, *a, **k: type('R', (), {'status_code': 200, 'content': now, 'headers': {}})()})()); E._CVSTATE765.clear(); cov['calls'].clear()
    return E.cover_step742('l', IT(), False, {}), [c[1] for c in cov['calls'] if c[0] == 'SET']


def test_a_small_cover_and_the_same_one_from_the_audiobook(twin, monkeypatch):
    f = E.front1931(twin['audio']); monkeypatch.setattr(E, 'look_alike776', lambda a, b: twin["same"])
    twin['same'] = True; assert step(twin, monkeypatch, jpg(picture(5, (330, 500)))) == (True, [f])
    twin['same'] = False; assert step(twin, monkeypatch, jpg(picture(9, (330, 500)))) == (False, [])  # another edition: a right cover stays
    twin['same'] = True; assert step(twin, monkeypatch, jpg(picture(5, (530, 800)))) == (False, [])  # not clearly larger
    assert step(twin, monkeypatch, jpg(picture(5, (660, 1000)))) == (False, [])  # nothing to better
    twin['mute'] = (f,); assert step(twin, monkeypatch, jpg(picture(5, (330, 500)))) == (False, [])  # the title cannot be read on it


# ---- review of F1931 (2026-12-25)
def smooth(im, h):
    """What a picture of the height h shows when it is blown up."""
    return im.resize((round(im.width * h / im.height), h), 1).resize(im.size, 3)


def fine(seed, size=(1000, 1500)):
    im = picture(seed, size); d = ImageDraw.Draw(im); r = __import__('random').Random(seed)
    for _ in range(9000): x, y = r.randrange(size[0]), r.randrange(size[1]); d.line((x, y, x + r.randrange(-9, 9), y + r.randrange(-9, 9)), fill=tuple(r.randrange(256) for _ in range(3)))
    return im


@pytest.mark.parametrize('shade', [False, True])
def test_no_piece_of_the_bar_is_left(shade):
    """'Ruin', 'Valour': the shadow of the book on the bar has its own edge; "Queen's Shadow": a white line between the bar and the picture."""
    pytest.importorskip('numpy')
    im = Image.new('RGB', (900, 900), (128, 128, 100)); d = ImageDraw.Draw(im); pic = picture(5, (580, 900))
    for x in range(140, 760):
        if shade: d.line((x, 0, x, 900), fill=(105, 105, 80) if 146 <= x < 754 else (128, 128, 100))
        elif x >= 740: d.line((x, 0, x, 900), fill=(255, 255, 255) if x < 744 else (128, 128, 100))
    im.paste(pic, (160, 0)); f = E.front1931(jpg(im, 95)); assert f
    px = E._img750(f).load(); w = E.image_size742(f)[0]; bars = ((105, 105, 80), (255, 255, 255), (128, 128, 100)); rest = lambda x: max(sum(max(abs(a - b) for a, b in zip(px[x, y], c)) < 25 for y in range(0, 900, 9)) for c in bars)
    assert 570 <= w <= 580 and rest(0) < 50 and rest(w - 1) < 50


def test_a_design_keeps_its_edge():
    pytest.importorskip('numpy')
    assert [E.rest1931(picture(n)) for n in range(8)] == [0] * 8 and E.rest1931(Image.new('RGB', (600, 900), (250, 240, 200))) == 0
    im = picture(2); ImageDraw.Draw(im).rectangle((0, 0, 599, 899), outline=(10, 10, 60), width=12); assert not E.rest1931(im)  # a frame all round belongs to the design (None: the picture is not used)


def test_blown_up_is_not_better(twin, monkeypatch):
    """'Catching Fire': 2400 px of the audiobook show no more than the 500 px that are there."""
    im = fine(5); monkeypatch.setattr(E, 'look_alike776', lambda a, b: True); now = jpg(im.resize((333, 500), 1), 92)
    twin['audio'] = jpg(barred((128, 128, 128), im).resize((1500, 1500)), 95); soft = jpg(smooth(im, 500), 92)
    assert not E.sharper1931(soft, now) and E.sharper1931(jpg(im), now)
    monkeypatch.setattr(E, 'front1931', lambda d: soft); assert step(twin, monkeypatch, now) == (False, [])
    monkeypatch.setattr(E, 'front1931', lambda d: jpg(im)); assert step(twin, monkeypatch, now) == (True, [jpg(im)])


def test_a_front_that_is_no_better_leaves_open_library_its_turn(src):
    pytest.importorskip('numpy')
    im = fine(5); small = jpg(im.resize((333, 500), 1), 92); src['ol'] = ol = jpg(picture(3, (1000, 1500))); soft = jpg(smooth(im, 500), 92)
    assert E.better1697(EM, None, lambda d: False, small, 'Hardcover edition', front=lambda: soft) == (ol, 'Open Library')


def test_a_cover_you_chose_or_took_back_stays(twin, monkeypatch):
    f = E.front1931(twin['audio']); monkeypatch.setattr(E, 'look_alike776', lambda a, b: True); now = jpg(picture(5, (330, 500))); monkeypatch.setattr(A, 'cover_undone', lambda k: True)
    assert step(twin, monkeypatch, now) == (False, []) and E._CVSTATE765['i']['cv'][1] == 1  # asked again in 7 days, not in every run
    monkeypatch.setattr(A, 'cover_undone', lambda k: False); twin['jl']['l_i'] = {'source': 'applied:book_page'}; assert step(twin, monkeypatch, now) == (False, [])
    twin['jl'].clear(); assert step(twin, monkeypatch, now) == (True, [f])


def test_the_front_of_another_language_is_none(twin):
    aud = lambda la: {('__folder__', ('k',)): ('AUD', {'id': 'aud', 'media': {'metadata': {'language': la}}})}; em = {'title': 'Eragon', 'language': 'German', 'authors': []}
    E._AUDIO_BY750.update(aud('English')); assert E.twin_front1931(IT(), 'l_i', em, None) is None
    E._AUDIO_BY750.update(aud('German')); assert E.twin_front1931(IT(), 'l_i', em, None)


def test_a_painted_frame_is_no_scan_in_any_size():
    """Review of F1930: 'The Dutch House' (a painted frame that leans by 2.6 px of 500) was a scan at one size and none at the next."""
    big = leaning(24, 45, size=(2640, 4000)).resize((1320, 2000), 1)
    assert not any(CT.slant1930(big.resize((round(h * 0.66), h), m)) for h in range(400, 1000, 40) for m in (1, 3))
