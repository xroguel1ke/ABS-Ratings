"""F2500: a single e-book far below the same reader's other books of this author is an incomplete file: an order for the chain, nothing on the review list. All books are made up."""
import pytest
import abs_ratings as A, ebook_content as C
from test_f1000_ebook_content import NOW, w  # noqa: F401
from test_f1290_night_pass import n, _old, DAY  # noqa: F401
from test_f2220_text_length import _pair, e_, got


def _row(n, words=(55000, 100000, 98000, 103000), reader='John Low', **k):
    """o00 is the book in question, the others are the same author's; 10 h each."""
    _pair(n, count=len(words), hours=10, sub=None, asub=None, narratorName=reader, **k); s = n.state()
    for i, x in enumerate(words): s['books'][f'L_o{i:02}']['nw'] = x
    A.rw_json(str(n.tmp / C.FILE), s)


def test_the_short_one_is_ordered_and_only_that(n):
    _row(n); n.go(); assert got(n) == {'o00'}; o = n.json('faults.json')['L_o00']
    assert o['kind'] == 'ebook_wrong_file' and 'only a part of this book' in o['reason'] and '3 other books of this author and reader have 104 - 110 %' in o['reason']
    assert 'L_o00|text' not in n.json('ebook_review.json')
    a = n.state(); n.go(); assert n.state() == a and got(n) == {'o00'}


@pytest.mark.parametrize('k', [dict(words=(55000, 100000, 98000)), dict(words=(55000, 100000, 98000, 70000)), dict(words=(57000, 100000, 98000, 103000)), dict(reader=''), dict(status='missing'), dict(run=5.0)],
                         ids=['only two others', 'a slow one among them', 'above 60 %', 'no reader', 'not checked', "length not Audible's"])
def test_only_noted(n, k): _row(n, **k); n.go(); assert not got(n)


def test_the_order_goes_with_a_whole_file(n):
    _row(n); n.go(); assert got(n) == {'o00'}; s = n.state(); s['books']['L_o00']['nw'] = 99000; A.rw_json(str(n.tmp / C.FILE), s); n.go(); assert not got(n) and 'part' not in e_(n)


def test_a_bonus_story_in_the_recording_is_no_missing_part(n, monkeypatch):  # review
    monkeypatch.setattr(C, 'LEAST2500', 11 * 3600); _row(n); n.go(); assert not got(n)
    for t in ('The unabridged novel. Bonus: an interview', 'This edition also includes The Lost Tale', 'Plus the original short story The Lost Tale', 'includes an exclusive novella', 'Enthält auch die Vorgeschichte'): assert C.RE_BONUS2500.search(t), t
    for t in ('The plus side of a story', 'Her story includes a novel idea', 'A tale that contains multitudes'): assert not C.RE_BONUS2500.search(t), t
