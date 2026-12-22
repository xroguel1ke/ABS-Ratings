import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A


def test_junk_names():
    for p in ('7-09999', '20211102-dioptra Verlag', '13insurgentes', 'ePubLibre'): assert E.publisher_clean755(p)[1] == 'unknown', p
    for p in ('47North', '4th Estate', '1984 Books', 'DAW', '2000 AD'): assert E.publisher_clean755(p)[1] == 'ok', p


def test_national_geographic():
    assert E.foreign_pub824('National Geographic Books', '9780441015832') and E.foreign_pub824('National Geographic Books', None)
    assert not E.foreign_pub824('National Geographic Books', '9781426217784') and not E.foreign_pub824('National Geographic Society', None)
    ed = lambda p: {'isbn_13': '9780441015832', 'publisher': {'name': p}, 'reading_format_id': 1, 'book_id': 5}
    assert E.isbn_pub755('9780441015832', 'National Geographic Books', [ed('Ace')], 'English', hc_id=5)[0] == {'publisher': 'Ace'}
    assert E.isbn_pub755('9780441015832', 'National Geographic Books', [ed('National Geographic Books')], 'English', hc_id=5)[0] == {'publisher': ''}
    assert E.isbn_pub755('9780441015832', 'Ace', [ed('National Geographic Books')], 'English', hc_id=5)[0] == {}


def test_title_label():
    assert E.title_rules755('Aces High (Reality Benders Book #6) LitRPG Series', [('Reality Benders', '6')])[0] == {'title': 'Aces High'}
    assert E.title_rules755('Aces High', [('Reality Benders', '6')])[0] == {}
