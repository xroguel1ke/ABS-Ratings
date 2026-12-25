"""F1540 / F1541 (2026-12-25: 23 of the first 24 orders of the night were false, each by a new kind of line): an order needs a second book that is KNOWN to be one. All books are made up."""
import json, os, sys, types, zlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import abs_ratings as A, ebook_content as C, ebook_meta as E
from test_f1000_ebook_content import book
from test_f1290_several_books import ALONE, AU, BOTH, CON, DEVIL, EAGLE, FRONT, TOCS, novel, three, tp
from test_f1490_lists_are_no_books import L3, OURS, P, look

LINES = ['All rights reserved.', 'An Hachette UK company', 'This book is for', 'LITTLE, BROWN AND COMPANY', 'Much better. Let’s get stuck in . . .', 'Cheers! Enjoy the mangos!', '2001, 2002, 2005 (twice), 2006', 'THE HERON TEXT', 'A word from the publisher',
         'The unique online experience built around the Liam Darrow books. Share and participate in the stories', 'Library of Congress Cataloging-in-Publication Data', 'im Verlag Daw Books, Inc., New York', 'Die Liam-Darrow-Chronik Zweiter Tag', 'Something Nobody Has Thought Of Yet']


@TOCS
@pytest.mark.parametrize('line', LINES)
def test_any_line_in_front_of_our_book(toc, line):
    """Beside the author's name, with all front matter behind it; the title of the book stands again in the middle; the chapters go through or begin again in every part. Never an order."""
    front = [('Title', P(line, AU)), ('Copyright', P('Copyright © 2016')), ('Contents', P('Contents')), ('Dedication', P('Dedication'))]; one = novel('', 500_000, 30)[1]; half = [*one[:15], (OURS, P(OURS)), *one[15:]]
    assert look([('', half)], toc=toc, before=front) == 'none' and look([('', half)], {**EAGLE, 'ser': []}, ALONE, toc=toc, before=front) == 'none'
    assert look([('', novel('a')[1]), (OURS, [(OURS, P(OURS)), *novel('b')[1]])], toc=toc, before=front) != 'wrong'


def test_a_novel_within_the_novel():
    """'Moonflower Murders' holds 'Atticus Pünd Takes the Case' with cover, title page and contents, by a made-up author."""
    x = novel('The Butler Takes the Case', page=('The Butler Takes the Case', 'Alan Conrad'), author=False, kinds=('Cover', 'Contents', 'Dedication')); assert look([novel(OURS, **tp(OURS), **CON), x], toc='flat') != 'wrong'


# ---- what is known to be a book
def test_known_by_library_number_record_or_two_title_pages():
    X = 'Touch the Ember'; bare = [novel(OURS, author=False, **FRONT), novel(X, author=False, **FRONT)]
    assert look(bare, lib=ALONE) == 'question' and look(bare, lib=BOTH) == 'wrong' and look(bare, lib=ALONE, opf=f'{OURS}, {X}') == 'wrong' and look([novel(OURS, **FRONT), novel(X, **FRONT)], lib=ALONE) == 'wrong'
    v = book('v', 'The Slow Cleric: Volume 7', AU, [('The Slow Cleric', '7')]); assert look([novel(f'The Slow Cleric: Volume {n}') for n in (7, 8)], v, C.Library([v])) == 'wrong'


def test_known_by_the_kept_lists(tmp_path, monkeypatch):
    """The gap list and Hardcover's kept answers; both broken or missing = the library alone; our own book under its number is no other one."""
    bare = [novel(OURS, author=False, **FRONT), novel('Touch the Ember', author=False, **FRONT)]; monkeypatch.setattr(A, 'REPORT_DIR', str(tmp_path)); kept = {}; monkeypatch.setattr(E, 'answers1044', lambda: kept)
    def lib(): x = C.Library([EAGLE]); C.Check.kept(types.SimpleNamespace(A=A, E=E, lib=x)); return x
    gap = lambda **m: (tmp_path / 'missing_in_series.json').write_text(json.dumps({'series': [{'series': 'Liam Darrow', 'author': AU, 'missing': [m]}]}))
    assert look(bare, lib=lib()) == 'question'; gap(num='2', title='Touch the Ember', asin='B1'); assert look(bare, lib=lib()) == 'wrong'
    gap(num='1', title='Touch the Ember', asin='B1'); assert look(bare, lib=lib()) == 'question'          # our number: our book under another title
    (tmp_path / 'missing_in_series.json').write_text('{'); kept['aut871:x:1'] = (9e9, zlib.compress(json.dumps({'b': ['Touch the Ember', [AU]]}).encode())); assert look(bare, lib=lib()) == 'wrong'
    kept['aut871:x:1'] = (9e9, b'broken'); assert look(bare, lib=lib()) == 'question'; kept['aut871:x:1'] = (9e9, zlib.compress(json.dumps({'b': ['Touch the Ember', ['Somebody Else']]}).encode())); assert look(bare, lib=lib()) == 'question'


# ---- F1541: known, but at home here
def test_the_bonus_story_of_a_volume():
    """'Warring Insanity' (#5) with 'The Man Who Sought Infinity' (#4.5) behind it."""
    s = book('s', 'The Lamp Lighter', AU, [('Liam Darrow', '0.5')]); f = lambda *a: [novel(OURS, 500_000, 30, **tp(OURS)), novel('The Lamp Lighter', 400_000, 14, **tp('The Lamp Lighter'))]; assert look(f(), lib=C.Library([EAGLE, s])) != 'wrong'
    assert look([novel(OURS, 500_000, 30), novel('The Lamp Lighter', 400_000, 14)], lib=C.Library([EAGLE, s])) == 'none'


def test_a_collection_of_stories_called_like_one_of_them():
    """'Everything's Eventual': 'The Road Virus Heads North' is also sold by itself; it ends where the next story begins."""
    T = ('The First Lamp', OURS, 'Touch the Ember', 'The Cafe', '1408', 'The Quarter'); assert look([novel(t, 50_000 if t != OURS else 100_000, 5) for t in T], {**EAGLE, 'ser': []}, C.Library([EAGLE, {**DEVIL, 'ser': []}]), toc='flat') == 'none'
