"""F1232 ('A Sorceress Comes to Call', import 2026-12-23): the text began with a note on how the hardcover is made."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A

TEXT = 'Mara knows that her mother is unusual. There are no doors in their house, and nobody may visit. When both move into the manor of a wealthy squire, she has to decide. Whom does she want to save, and what is she ready to give for it when nobody else in the whole village believes a single word of what she says about the house?'
YES = ['*The hardcover edition features a foil stamp on the casing and custom endpapers illustrated by the author.*', 'This book will be a beautifully designed package with illustrated endpapers, a map of the kingdom, and a ribbon marker.',
       'Pre-order the stunning Deluxe edition of The Lost Lamp now, out in October 2026!', 'The deluxe first printing comes with sprayed edges.', 'Die Erstauflage erscheint mit farbigem Farbschnitt.']
NO = ['This clothbound volume features the illustrations of J. L., a slipcase, and the story of a friendship.', 'The dust jacket of the book had a stain on it.', 'This special edition includes an essay and embossed initials.',
      'Mara sprayed edges of the field with foil.', 'Preorder the sequel, The Second Lamp, now.', 'The first volume of the hit series, now available in paperback, ebook, and audiobook!', 'This edition includes a new foreword.',
      'An old hardcover with a torn dust jacket holds the key to the past of her grandmother.', 'The first edition has a stained dust jacket and the name of a dead man in it.', 'This book features a robbery foiled by the cook of the house.',
      'This book comes to Mara in a torn dust jacket and with a warning.', 'Each copy of the forbidden book will drive its reader mad, whatever the endpapers say.']


@pytest.mark.parametrize('s', YES)
def test_goes_at_the_beginning_and_the_end(s):
    for d in (f'<p>{s}</p><p>{TEXT}</p>', f'<p>{TEXT}</p><p>{s}</p>', f'<p><strong>{s}</strong></p> <p>{TEXT}</p>', f'<p>{TEXT} {s}</p>', f'<p>{s} {TEXT}</p>'):
        t = A.desc_tidy940(d); assert t == f'<p>{TEXT}</p>' and A.desc_tidy940(t) == t
    assert A.desc_tidy940(f'{s}<br><br>{TEXT}') == TEXT == A.desc_tidy940(f'{TEXT}<br><br>{s}')
    assert A.make1232(d := f'<p>{TEXT}</p><p>{s}</p><p>{TEXT}</p>') == d and A.make1232(d := f'<p>{s}</p><p>Too short.</p>') == d  # in the middle; nothing would be left


def test_a_title_without_a_full_stop_before_it_is_not_taken_along():
    d = f'<p>{TEXT}</p><p><em>Raising Lamps</em> The deluxe first printing comes with sprayed edges.</p>'; assert A.make1232(d) == d


@pytest.mark.parametrize('s', NO)
def test_stays(s):
    for d in (f'<p>{s}</p><p>{TEXT}</p>', f'<p>{TEXT}</p><p>{s}</p>'): assert A.make1232(d) == d
