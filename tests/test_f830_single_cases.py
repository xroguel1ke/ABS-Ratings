import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A
ed = lambda i, p, l='English': {'isbn_13': i, 'publisher': {'name': p}, 'reading_format_id': 1, 'book_id': 5, 'language': {'language': l}, 'title': 'The Burning Bridge'}


def test_market():
    f = E.other_market830
    assert f('9783570270738', 'English') and f('9780140282580', 'German') and not f('9781781107966', 'German') and not f('9783570270738', 'German') and not f('9780140282580', 'English') and not f('', 'English') and not f('9783570270738', None)


def test_isbn():
    new = '9780399244551'
    up = E.isbn_pub755('9783570270738', 'cbj Kinderb\u00fccher', [ed('9783570270738', 'cbj Kinderb\u00fccher', 'German'), ed(new, 'Philomel Books')], 'English', hc_id=5)[0]
    assert up == {'isbn': new, 'publisher': 'Philomel Books'}
    assert E.isbn_pub755('9783570270738', 'cbj', None, 'English')[0].get('isbn') == ''
    assert 'isbn' not in E.isbn_pub755('9780140282580', 'Penguin', None, 'German')[0]  # nothing better known: stays


def test_subtitle_and_text():
    assert E.title_rules755('Die Elfen', [('Die Elfen', '1')], subtitle='Discworld Novel 33')[0] == {'subtitle': ''}
    for ok in ('A Novel', 'Roman', 'A Divine Dungeon Series', 'A Novel of 1812 and After'): assert not E.RE_SUB_LABEL830.fullmatch(ok), ok
    d = 'From the author of the classic Farseer trilogy, SHIP OF MAGIC is the first part of the Liveship Traders.'
    assert E.foreign_text830(d, 'In the City of Men') == 'SHIP OF MAGIC'
    assert not E.foreign_text830(d, 'Ship of Magic') and not E.foreign_text830('IN THE CITY OF MEN is the second part.', 'In the City of Men') and not E.foreign_text830('', 'X')
