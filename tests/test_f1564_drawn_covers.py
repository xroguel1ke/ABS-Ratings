"""F1564: a design on a dark or coloured ground is no title page; what is offered and thrown away leaves a line; listed covers searched in vain are due once more. Every picture is made here."""
import io, logging, os, sys, time
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ebook_meta as E
from test_f1180_cover_text import CT, clean, book, rows  # noqa: F401
pytest.importorskip('PIL')
from PIL import Image, ImageDraw, ImageFont

GOLD, GREEN, WHITE, BLACK = (255, 205, 60), (110, 190, 80), (255, 255, 255), (0, 0, 0)
RING = lambda d, ink=GOLD: d.ellipse((180, 400, 420, 640), outline=ink, width=24)


def page(ground=BLACK, title='The Return of the King', size=60, draw=None, ink=None, author='J.R.R. Tolkien', box=(600, 900)):
    im = Image.new('RGB', box, ground); d = ImageDraw.Draw(im); ink = ink or (WHITE if sum(ground) < 380 else BLACK); y = 60
    for t, s in ((title[:14], size), (title[14:], size), (author, 40)):
        f = ImageFont.load_default(s); w = d.textbbox((0, 0), t, font=f)[2]; d.text(((box[0] - w) / 2, y if t != author else box[1] - 110), t, font=f, fill=ink); y += int(1.3 * s)
    if draw: draw(d)
    b = io.BytesIO(); im.save(b, 'JPEG', quality=92); return b.getvalue()


@pytest.mark.parametrize('ground', [BLACK, (30, 50, 100), (120, 20, 20), (200, 60, 30), (150, 205, 120)])
def test_an_emblem_on_a_dark_or_coloured_ground_is_a_cover(ground):
    d = page(ground, draw=lambda d: RING(d, GOLD if sum(ground) < 300 else BLACK)); assert not E.text_like750(d) and E.cover_good765(d) and E.cover_bad750(d) == ''
    assert E.text_like750(page(ground))  # the same without the emblem


def frame(d): d.rectangle((25, 25, 574, 874), outline=WHITE, width=8)
def bar(d): d.rectangle((0, 330, 600, 480), fill=GOLD)
def panel(d): d.rectangle((120, 330, 480, 600), fill=GOLD)
def mark(d): d.ellipse((260, 700, 330, 770), fill=WHITE)
def ribbon(d): d.polygon([(0, 330), (600, 330), (580, 400), (600, 470), (0, 470), (20, 400)], fill=GOLD)


def triangle(d): d.polygon([(300, 330), (150, 620), (450, 620)], fill=GOLD)
def corner(d): d.polygon([(0, 420), (600, 700), (0, 700)], fill=(200, 60, 30))
def disc(d): d.ellipse((170, 350, 430, 610), fill=GOLD)


# review: triangle, corner, disc = the default covers of the shops; one flat shape without a hole or a dent is decoration like the bar
@pytest.mark.parametrize('draw', [None, frame, bar, panel, mark, ribbon, triangle, corner, disc])
def test_a_made_page_on_black_stays_one(draw): assert E.text_like750(page(draw=draw))


@pytest.mark.parametrize('ground', [WHITE, (250, 244, 228), (225, 238, 245), (200, 200, 200)])
def test_a_light_ground_is_never_excused(ground):
    """'Do No Harm' (a frame, a mark), the penguin alone, 'image not available': all real title pages and placeholders seen have one."""
    assert E.text_like750(page(ground, draw=lambda d: RING(d, BLACK)))


@pytest.mark.parametrize('title', ['IT', '1984', 'O', 'X', 'Emma'])
def test_large_letters_are_no_drawing(title): assert E.text_like750(page(title=title, size=170))


def test_a_mark_without_lettering_is_no_cover():
    im = Image.new('RGB', (600, 900), (230, 120, 20)); RING(ImageDraw.Draw(im), WHITE); b = io.BytesIO(); im.save(b, 'JPEG'); assert E.text_like750(b.getvalue())


# ---- the line in the log
def offers(monkeypatch, pics):
    monkeypatch.setattr(E, 'editions766', lambda h: {'editions': [{'reading_format_id': 4, 'asin': f'B00000000{i}', 'title': 'Emma', 'language': {'language': 'English'}} for i in range(len(pics))]})
    monkeypatch.setattr(E, 'amazon_cover765', lambda a: pics[int(a[-1])]); monkeypatch.setattr(E, 'apple_cover750', lambda *a, **k: None); monkeypatch.setattr(CT, 'gate', lambda em, hid, bad, **k: bad); E._DROP1564['said'].clear()
    return {'title': 'Emma', 'language': 'English', 'authors': [{'name': 'Jane Austen'}]}


def test_a_dropped_offer_has_one_line_per_book_and_run(monkeypatch, caplog):
    caplog.set_level(logging.INFO); em = offers(monkeypatch, [page(WHITE), page(box=(600, 700), draw=RING)]); say = lambda: [r.getMessage() for r in caplog.records if 'not taken' in r.getMessage()]
    assert E.best_cover765(em, 1, like=page()) == (None, '') and E.best_cover765(em, 1) == (None, '')
    assert len(say()) == 1 and '2 covers offered' in say()[0] and 'Kindle 600 x 900: text-like' in say()[0] and 'squat' in say()[0]
    E._DROP1564['said'].clear(); E.best_cover765(em, 1); assert len(say()) == 2  # the next run


def test_the_right_one_is_taken_and_nothing_is_said_without_a_reason(monkeypatch, caplog):
    caplog.set_level(logging.INFO); good = page(draw=RING); em = offers(monkeypatch, [good])
    assert E.best_cover765(em, 1) == (good, 'Kindle (Amazon)') and 'not taken' not in caplog.text
    assert E.best_cover765(em, 1, bad=lambda d: True) == (None, '') and 'not taken' not in caplog.text  # the present picture again: no news


def test_the_shops_pictures_are_reported_too(monkeypatch, caplog):
    caplog.set_level(logging.INFO); E._DROP1564['said'].clear(); em = {'title': 'Emma', 'language': 'English', 'authors': [{'name': 'Jane Austen'}]}
    r = type('R', (), {'content': page(WHITE)}); monkeypatch.setattr(E, '_get750', lambda *a, **k: r); monkeypatch.setattr(E, 'apple_hits770', lambda *a: [{'artworkUrl100': 'https://a/b/100x100bb.jpg'}]); monkeypatch.setattr(E, 'editions766', lambda h: {})
    monkeypatch.setattr(CT, 'gate', lambda em, hid, bad, **k: bad); assert E.best_cover765(em, None) == (None, '') and 'Apple Books 600 x 900: text-like' in caplog.text


# ---- searched again
def test_listed_covers_searched_in_vain_are_due_once_more(monkeypatch):
    it = {'id': 'i', 'path': '/b/x', 'size': 5, 'media': {'metadata': {}}}; monkeypatch.setitem(E._COVERLIST763, 'd', {'l_i': {'code': 'REPRINT', 'by': 'F1180'}}); monkeypatch.setitem(E._COVERLIST763, 'wait', set())
    if E.A is None: monkeypatch.setattr(E, 'A', type('A', (), {'HC_CACHE': {}}))
    monkeypatch.setattr(E, 'cover_done1121', lambda k, e: False)
    now = E.cover_list_sig954('l_i', it); assert not E.cover_list_due954({'cl': [time.time(), 2, now]}, 'l_i', it)
    assert E.cover_list_due954({'cl': [time.time(), 2, now.rsplit('|', 1)[0]]}, 'l_i', it)  # the form before F1564


def test_a_wrong_cover_goes_before_the_labels_but_not_alone():
    CT.store().pop('n', None); k = [f'l_{n:02}' for n in range(30)]; bad = {f'l_{n:02}' for n in range(20, 30)}
    CT.store()['n'] = ['2000-01-01', 0, {x: int(time.time()) - 86400 for x in bad}]; took = set(k) - CT.portion(k, bad)  # searched yesterday, due again; twenty labels never
    assert len(took) == 2 * CT.PER_RUN and len(took & bad) == CT.PER_RUN  # F2370: twice as many as long as one was never searched


# ---- F1560 / F1561 again
@pytest.mark.parametrize('x', ['#1 IN THE KINDLE EBOOK STORE', 'Nr. 1 im eBook-Shop', 'Available in the eBook Store'])
def test_advertising_is_no_shops_own_cover(x): assert CT.judge(rows(('SMALL FAVOR', 300, 90), (x, 950, 25)), book('Small Favor')) is None


def test_the_book_of_read_without_its_first_letters(): assert CT.judge(rows(('e Book', 120, 90), ('OF LOST THINGS', 230, 90)), book('The Book of Lost Things')) is None
