"""F1780 / F1785 through main_fields.publishers(): the other book's publisher goes, the author's own name on an old book gives way to the house of its ISBN."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abs_ratings as A
import ebook_meta as E
import main_fields as MF
from test_f1010_publishers import lib  # noqa: F401
from test_f1160_reader_cases import tor  # noqa: F401

I = '9780765391162'


def shelf(mk, **m): A.HC_CACHE['eb_u'] = {'id': 5}; return [mk('eb', f'o{n}', f'Other {n}', isbn=x, publisher='Tor Books') for n, (x, _, _) in enumerate(tor())] + [mk('eb', 'u', 'Gods and Generals', **m)]


def test_f1785_the_house_of_the_isbn(lib):  # noqa: F811
    mk, out, asked, ans = lib; eb = shelf(mk, isbn=I, publisher='Jeff Shaara', publishedYear='1996'); eb[-1][1]['media']['metadata']['authorName'] = 'Jeff Shaara'; run = lambda: MF.publishers(A, E, eb, [], False, {})
    mk.was['eb_u', 'isbn'] = {'source': 'ebook_twin725', 'new': I}  # whoever wrote the number
    run(); assert out == [] and len(asked) == 1  # no answer: it stays
    ans['editions'] = [{'isbn_13': I, 'publisher': {'name': 'Tor Books'}, 'book_id': 5, 'book': {'title': 'Gods and Generals'}, 'reading_format_id': 1}]
    run(); assert out == [('eb_u', {'publisher': 'Tor Books'}, MF.SRC_SELF1785)]; out.clear(); asked.clear(); run(); assert out == asked == []


def test_f1785_a_self_published_book(lib):  # noqa: F811
    mk, out, asked, _ = lib; eb = shelf(mk, isbn=I, publisher='Jeff Shaara', publishedYear='2016'); eb[-1][1]['media']['metadata']['authorName'] = 'Jeff Shaara'; MF.publishers(A, E, eb, [], False, {}); assert out == asked == []


def test_f1780_the_remains_go(lib, monkeypatch):  # noqa: F811
    mk, out, asked, _ = lib; eb = shelf(mk, publisher='Roc'); eb.append(mk('eb', 'b', 'Fool Moon', publisher='Roc')); eb[-2][1]['media']['metadata']['authorName'] = 'Pirateaba'; eb[-1][1]['media']['metadata']['authorName'] = 'Jim Butcher'
    monkeypatch.setattr(A, '_SWAPPED1780', {'eb_u': ['Jim Butcher']}); MF.publishers(A, E, eb, [], False, {}); assert out == [('eb_u', {'publisher': ''}, MF.SRC_SWAP1780)]
    out.clear(); MF.publishers(A, E, eb, [], False, {}); assert out == []
