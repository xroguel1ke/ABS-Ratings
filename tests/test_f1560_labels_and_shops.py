"""F1560 - F1563: a shop's own cover, the 'eBook' label, a title made of two, whose turn it is in the search. The letterings are the ones read from the real covers (2026-12-25)."""
import os, sys, time
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ebook_meta as E
from test_f1180_cover_text import CT, clean, book, rows, item, jpg, picture, stock  # noqa: F401
from test_f1120_review_corrections import IT, cov  # noqa: F401

T = 'J.R.R. Tolkien'; LOTR = {'s': [('The Lord of the Rings', '3')]}
OTHERS = ['The Fellowship of the Ring', 'The Two Towers', "Morgoth's Ring", 'The War of the Ring']
SHOP = [['Edited by: Rafat Allam', 97, 500, 955, 31], ['Al-Mashreq eBookstore', 99, 501, 979, 28]]
KING = [['The Lord of the Rings', 96, 501, 53, 86], ['The Rerurm', 94, 494, 680, 129], ['Of the Ring', 90, 490, 824, 121], ['By: J.R.R. TOLKIEN', 97, 498, 921, 36]]
king = book('The Return of the King', T, **LOTR)


# ---- F1560
def test_a_shops_own_cover():
    f = [['The Lord of the Rings', 99, 499, 53, 86], ['Thg Fellowship', 98, 503, 488, 124], ['of the Ring', 96, 503, 627, 129], ['By: J.R.R. TOLKIEN', 99, 498, 922, 39]]
    assert CT.judge(f + SHOP, book('The Fellowship of the Ring', T, **LOTR), OTHERS) == ('shop', 'Al-Mashreq eBookstore') and CT.judge(f, book('The Fellowship of the Ring', T, **LOTR), OTHERS) is None
    assert CT.CODE['shop'] == 'REPRINT' and 'REPRINT' not in CT.SAME_DESIGN  # the same design is not welcome
    assert CT.judge(rows(('SMALL FAVOR', 300, 90), ('Edited by A. Nyone', 940, 25), ('Corner Bookshop', 970, 25)), book('Small Favor'))[0] == 'shop'


@pytest.mark.parametrize('t, x', [('The Haunted Bookstore', [('THE HAUNTED', 200, 78), ('BOOKSTORE', 280, 78)]), ('Moonbound', [('MOONBOUND', 300, 200), ("AUTHOR OF MR. PENUMBRA'S 24-HOUR BOOKSTORE", 980, 24)]), ('Small Favor', [('SMALL FAVOR', 300, 90), ('THE BOOKSTORE', 900, 30)]),
                                  ('Small Favor', [('SMALL FAVOR', 300, 90), ('TheBookstore', 900, 30)]), ('The Bookshop', [('THE BOOKSHOP', 300, 90)]), ('Beren', [('BEREN', 100, 90), ('Edited by CHRISTOPHER TOLKIEN', 259, 32), ('Portal Books', 960, 30)]), ('Small Favor', [('SMALL FAVOR', 300, 90), ('Corner Bookshop', 970, 25)])])
def test_bookshops_that_say_nothing(t, x): assert CT.judge(rows(*x), book(t)) is None


# ---- F1561
@pytest.mark.parametrize('t, x', [('Der Trafikant', [['Seetha', 99, 380, 103, 121], ['DER TRAFIKANT', 96, 621, 277, 51], ['eBOOK', 81, 853, 937, 48], ['KEIN&ABER', 91, 855, 972, 31]]), ('The Blood of Gods', [['THE-BLOOD-OF·GODS', 90, 505, 358, 48], ['EBOOKEXCLUSIVE CONTENT', 97, 501, 965, 44]]),
                                  ('Die Akte Vaterland', [['Vaterland', 98, 300, 200, 81], ['KiWieBook', 97, 730, 871, 75]]), ('Die Akte Vaterland', [['Vaterland', 98, 300, 200, 81], ['KiWie Book', 93, 730, 871, 76]]), ('Tintenherz', [['Tintenherz', 98, 500, 350, 91], ['book', 99, 165, 925, 67]]),
                                  ('Die Farbe der Rache', [['Die', 98, 375, 265, 51], ['eFarbe', 88, 553, 268, 68], ['der Rache', 96, 525, 343, 71], ['ESSEER', 41, 962, 659, 29], ['book', 99, 566, 948, 51]]),
                                  ('Small Favor', [['PENGUIN eBooks', 97, 500, 60, 30], ['SMALL FAVOR', 98, 500, 400, 110]]), ('Small Favor', [['SMALL FAVOR', 98, 500, 400, 110], ['e book', 96, 500, 950, 40]]), ('Small Favor', [['SMALL FAVOR', 98, 500, 400, 110], ['E-Book Edition', 96, 500, 950, 40]])])
def test_an_ebook_label(t, x):
    assert CT.judge(x, book(t, lang='german' if t[0] in 'DT' and 'Gods' not in t else 'english'))[0] == 'label'
    assert CT.CODE['label'] in CT.SAME_DESIGN  # the same cover without the label is what is wanted


@pytest.mark.parametrize('x', [[('BOOK', 969, 23)], [('Book', 925, 21)], [('BOOK THREE', 940, 30)], [('This e-book explains', 123, 31)], [('Tantor Audio & eBook Classics', 777, 36)], [('Tantor Audio & eBook Classics', 940, 36)], [('ONE PEACE BOOKS', 963, 39)], [('Portal Books', 960, 30)],
                               [('facebook.com/', 865, 19)], [('THE BOOK', 900, 30)], [('E BOOK', 900, 30)], [('THEBOOK', 900, 30)], [('NOTABLEBOOK', 900, 23)], [('eBook', 500, 40)], [('book', 500, 40)], [('the', 950, 40), ('book', 950, 40)], [('MeBook eBeacon', 848, 229)], [('VINTAGE eBooks', 950, 18)]])
def test_no_label(x): assert CT.judge(rows(('SMALL FAVOR', 300, 110), *x), book('Small Favor')) is None


def test_the_circle_in_two_pieces():  # F1586: it covers the title, 'RNES FLEISCH' stands in the row of 'book'
    x = [['CORNELIAFUNKE', 97, 502, 59, 47], ['RECKLESS', 98, 502, 163, 141], ['SE', 36, 969, 604, 32], ['e', 99, 201, 802, 112], ['book', 99, 183, 917, 73], ['RNES FLEISCH', 95, 637, 951, 43]]; b = book('Steinernes Fleisch', 'Cornelia Funke', s=[('Reckless', '1')], lang='german')
    assert CT.judge(x, b) == ('label', 'e-book logo')
    for far in (['e', 99, 600, 802, 112], ['E', 99, 201, 802, 112], ['e', 99, 201, 400, 112]): assert (CT.judge([far if q[0] == 'e' else q for q in x], b) or ('',))[0] != 'label'
    assert (CT.judge(x, book('The Book Thief', 'Cornelia Funke')) or ('',))[0] != 'label' and (CT.judge([*x, ['t', 97, 201, 600, 90], ['h', 97, 201, 700, 100]], b) or ('',))[0] != 'label'  # a title with 'book' in it, letters one below the other


def test_a_book_about_ebooks_and_the_empty_form():
    assert CT.judge(rows(('HOW TO PUBLISH', 100, 90), ('eBooks', 850, 90)), book('How to Publish eBooks')) is None and CT.judge(rows(('THE LAST', 700, 90), ('book', 900, 90)), book('The Last Book')) is None
    x = [['INTAGE', 99, 552, 52, 44], ['eBooks', 99, 502, 138, 33], ['THECURIOUSINCIDENT OF', 97, 500, 528, 33], ['THE DOGIN THENIGHT-TIME', 96, 501, 563, 36], ['MARKHADDON', 99, 500, 930, 36]]
    assert CT.judge(x, book('The Curious Incident of the Dog in the Night-Time', 'Mark Haddon'))[0] == 'page'  # F1221 as before: worse than a label, the audiobook's artwork may stand in


# ---- F1562
def test_a_title_made_of_two():
    assert CT.judge(KING, king, OTHERS) == ('other book', 'The Fellowship of the Ring') and CT.judge(KING, king, ['The Two Towers', "Morgoth's Ring"]) is None  # 'of the Ring' stands in no title


@pytest.mark.parametrize('x', [[('The Return', 680, 129), ('of the King', 824, 121)], [('The Return', 680, 129), ('of the Ring', 824, 121)],  # one misread letter is no proof
                               [('The Rerurm', 680, 129), ('of the King', 824, 121)], [('The Rerurm', 680, 129), ('of the Rinq', 824, 121)], [('of the Ring', 300, 30), ('The Rerurm', 680, 129)]])
def test_misread_right_titles(x): assert CT.judge(rows(*x), king, OTHERS) is None


def test_an_announced_volume_in_small_type():
    """'A Time of Blood' names 'A Time of Dread' in 24 of 166."""
    assert CT.judge(rows(('A TIME OF', 300, 100), ('BL00D', 420, 166), ('A TIME OF DREAD', 60, 24)), book('A Time of Blood'), ['A Time of Dread']) is None


# ---- the stock


def test_the_ebooks_are_judged_once_more_and_nothing_is_read_again(monkeypatch):
    assert CT.RULES >= 5 and CT.RULES + CT.RULES_AUDIO >= 4  # the audiobooks stay as they are
    p = {'1': jpg(picture(12))}; stock(monkeypatch, p); n = []; monkeypatch.setattr(CT, 'read', lambda im: n.append(1) or [['DER TRAFIKANT', 96, 621, 277, 51], ['eBOOK', 81, 853, 937, 48]])
    r = [('l', item('1', 'Der Trafikant', language='German'))]; now, new = CT.RULES, CT.label1561
    monkeypatch.setattr(CT, 'RULES', 4); monkeypatch.setattr(CT, 'label1561', lambda T, own: None); assert CT.look(r, {}) == {}
    monkeypatch.setattr(CT, 'RULES', now); monkeypatch.setattr(CT, 'label1561', new); d = {}; CT._S['d'] = None
    assert CT.look(r, d)['l_1']['code'] == 'LABEL' and len(n) == 1 and CT.look(r, d) == {}


# ---- the search
def search(cov, monkeypatch, size, seen='EARTHSEA'):
    """A labelled cover (900 px high) and one offered picture of this size."""
    cur, new = b'label', b'new'; cov.update(now=cur, own=None, new=new); monkeypatch.setattr(CT, 'able', lambda: True); got = {}
    E._COVERLIST763['d'] = {'l_i': {'code': 'LABEL', 'why': 'label: eBOOK', 'by': 'F1180', 'h': CT.md5(cur)}}; monkeypatch.setattr(E, 'image_size742', lambda d: {cur: (600, 900), new: size}.get(d))
    monkeypatch.setattr(CT, 'shows', lambda d, m: seen == 'EARTHSEA'); monkeypatch.setattr(E, 'same_picture763', lambda a, b: False); monkeypatch.setattr(E, 'look_alike776', lambda a, b: False)
    monkeypatch.setattr(E, 'best_cover765', lambda em, hid, bad=None, like=None: got.update(like=like) or ((None, '') if bad(new) else (new, 'Apple Books')))
    r = E.cover_check763('l', IT(), False, {}); return r, cov['calls'], got['like']


def test_only_a_cover_as_good_takes_the_place(cov, monkeypatch):
    r, calls, like = search(cov, monkeypatch, (600, 900)); assert r is True and calls == [('SET', b'new')] and like == b'label'


@pytest.mark.parametrize('size, seen', [((400, 600), 'EARTHSEA'), ((700, 1000), 'EARTHSEA'), ((600, 900), 'nothing')])
def test_a_worse_one_does_not(cov, monkeypatch, size, seen):
    """smaller, squatter (1.43 for 1.5), the title not to be read on it: the labelled cover stays, it is never taken off."""
    r, calls, _ = search(cov, monkeypatch, size, seen); assert r is False and not calls and 'l_i' in E._COVERLIST763['d']


# ---- F1563
def test_nobody_starves_in_the_search():
    k = [f'l_{n:02}' for n in range(40)]; m = 2 * CT.PER_RUN; a = set(k) - CT.portion(k); assert a == set(k[:m])  # F2370: twice as many as long as one was never searched
    b = set(k) - CT.portion(k); assert b == set(k[m:2 * m]) and set(k[2 * m:]) <= set(k) - CT.portion(k)  # those in front are due again at once: they wait
    CT.store()['n'] = ['2000-01-01', 36]; assert set(k) - CT.portion(k) == set(k[:m])  # the form the file has today
    CT.store()['n'][2]['gone'] = int(time.time()) - 200 * 86400; CT.portion(k); assert 'gone' not in CT.store()['n'][2]
