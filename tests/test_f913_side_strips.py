"""F913: a book cover between two bars (plain, blurred) is a second-best audiobook cover; a frame inside the picture is not."""
import io, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw, ImageFilter
import abs_ratings as A
import ebook_meta as E
E.A = A


def art(w, h, seed=1):
    rnd = random.Random(seed); im = Image.new('RGB', (w, h), (150, 90, 60)); d = ImageDraw.Draw(im)
    for _ in range(260):
        x, y = rnd.randrange(w), rnd.randrange(h); d.rectangle([x, y, x + rnd.randrange(8, 60), y + rnd.randrange(8, 60)], fill=tuple(rnd.randrange(90, 256) for _ in range(3)))
    return im


def jpg(im): b = io.BytesIO(); im.save(b, 'JPEG', quality=92); return b.getvalue()


def test_f913():
    book = art(400, 600)
    for bg in (Image.new('RGB', (600, 600), (20, 20, 30)), book.resize((600, 900)).crop((0, 150, 600, 750)).filter(ImageFilter.GaussianBlur(30)).point(lambda v: v // 3)):
        bg.paste(book, (100, 0)); assert E.side_strips913(bg) and E.cover_verdict896(jpg(bg)) == 'side bars'
    assert not E.side_strips913(art(600, 600)) and E.cover_verdict896(jpg(art(600, 600))) == ''  # a real square cover
    framed = Image.new('RGB', (600, 600), (20, 20, 30)); framed.paste(art(400, 480), (100, 60)); assert not E.side_strips913(framed)  # a picture inside the design
    assert E.cover_verdict896(jpg(book)) == 'portrait'
    left = Image.new('RGB', (600, 600), (20, 20, 30)); left.paste(art(500, 600), (100, 0)); assert not E.side_strips913(left)  # one side only
