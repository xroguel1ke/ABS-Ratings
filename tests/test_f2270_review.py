"""Review of F2270 - F2292 (2026-12-26): a plain grey design, the stopgap coming back over a small real cover, a real cover of 1000 x 1500, a white cover with only lettering, new books before the stock."""
import json, os, sys, time
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw
import abs_ratings as A, ebook_meta as E
from test_f1180_cover_text import CT, clean  # noqa: F401
from test_f896_side_bars import LIB, EB, art, jpg, world  # noqa: F401
from test_f853_audiobook_cover import ebook, old_calibre  # noqa: F401
from test_f2277_cover_faults import half, page, M, PLAIN
GREY = (128, 128, 128)


def test_a_plain_grey_design_is_no_half_picture():
    im = Image.new('RGB', (1000, 1500), GREY); d = ImageDraw.Draw(im); d.rectangle((200, 300, 800, 420), fill=(250, 250, 250)); d.rectangle((350, 1100, 650, 1150), fill=(20, 20, 20)); assert not E.cut_off2277(im) and not E.cut_off2277(Image.new('RGB', (900, 900), GREY))
    im = half(); im.paste(GREY, (500, 780, 1200, 840)); assert E.cut_off2277(im)   # a broken file: the last row of blocks came half
    assert E.cut_off2277(half(0.12)) and E.cut_off2277(half(0.9))


def small_with_artwork(W, size):
    W['add']('a', 'I, Claudius', jpg(art(900, 900)), author='Robert Graves', path='/data/audiobooks/Robert Graves/I, Claudius'); E._AUDIO_BY750[('__folder__', E.folder_key739(W['it']['path']))] = (LIB, W['items'][0]); W['cov']['e'] = jpg(art(*size, 8))


@pytest.mark.parametrize('size, stays', [((310, 460), True), ((200, 300), False)])
def test_the_stopgap_does_not_come_back_over_a_small_real_cover(ebook, monkeypatch, size, stays):
    stays = stays or not CT.able()  # without the reader nothing can be read: the small cover stays
    W = ebook; small_with_artwork(W, size); monkeypatch.setattr(CT, 'lettering', lambda d, im=None: {'x': PLAIN}); old = W['cov']['e']
    assert E.cover_step742(EB, W['it'], False, {}) is not stays and (W['cov']['e'] == old) is stays


def test_only_the_tools_own_picture_is_a_stopgap(monkeypatch):
    monkeypatch.setattr(E, '_CVSTATE765', {'m': {'cv': [1, 1, 'artwork']}}); mine = E.portrait_from_square750(jpg(art(1200, 1200, 4))); real = jpg(art(1000, 1500, 6))
    assert E.stopgap2279('x', mine) and not E.stopgap2279('x', real) and E.stopgap2279('m', real) and not E.stopgap2279('m', jpg(art(900, 1350))) and not E.stopgap2279('x', b'')


def test_new_books_before_the_stock_that_is_due_for_the_new_shops(world, monkeypatch):
    W = world; seen = []; now = int(time.time()); monkeypatch.setattr(E, 'night1047', lambda now=None: True); monkeypatch.setattr(E, 'SEARCH853', 1)
    monkeypatch.setattr(E, 'square_cover896', lambda b, *a: seen.append(b['title']) or (None, True)); monkeypatch.setattr(E, 'find_cover853', lambda b, *a, **k: seen.append(b['title']) or (None, '', True))
    for i, t, q in (('old', 'Old', 1), ('new', 'New', 2)): W['add'](i, t, jpg(art(660, 1000, q)), author='A B', narratorName='C D')
    for it in W['items']: it['addedAt'] = (now - (0 if it['id'] == 'new' else 90 * 86400)) * 1000
    json.dump({'old': {'v': 'missing', 'n': 1, 't': now - 40 * 86400}}, open(W['tmp'] / E.STATE853, 'w')); W['items'][0]['media']['coverPath'] = None
    W['run'](); assert seen == ['New']; W['run'](); assert seen == ['New', 'Old']
