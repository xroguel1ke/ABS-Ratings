import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A
POD = '9781039414501'
ed = lambda i, p, f=1: {'isbn_13': i, 'publisher': {'name': p}, 'reading_format_id': f, 'book_id': 5, 'language': {'language': 'English'}, 'title': 'T'}
def f(eds, own, tw=POD, tp='Podium Audio'): return E.isbn_pub755(POD, '', eds, 'English', own=own, twin_isbn=tw, hc_id=5, title='T', twin_pub=tp)[0]


def test_recording():
    assert f([ed('9780399244551', 'Philomel Books')], []) == {'isbn': '9780399244551', 'publisher': 'Philomel Books'}
    assert f([], []) == {'isbn': ''}
    assert 'isbn' not in f(None, None)  # no answer: nothing is decided
    assert 'isbn' not in f([ed(POD, 'Podium Publishing', 4)], [])  # Hardcover knows it as an e-book edition
    assert 'isbn' not in f([], [], tw='9780399244551') and 'isbn' not in f([], [], tp='Mountaindale Press')
