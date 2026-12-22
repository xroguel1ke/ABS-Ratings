"""F861: the web version of a story is a series of its own ('The Wandering Inn (Web)')."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A
P = '/data/media/books/ebooks/pirateaba/'
W = 'The Wandering Inn'
R = lambda i, t, ser, f, a='pirateaba': (i, t, [a], ser, P + f)
WEB = [R('w5', W + ': Volume 5', [], W + ' (Web)/5 - x'), R('w6', W + ': Volume 6', [(W, '6')], W + ' (Web)/6 - x')]
BOOK = [R('b2', 'Fae and Fare', [(W, '2')], W + '/02 - Fae and Fare'), R('b5', 'The Last Light', [(W, '5')], W + '/05 - The Last Light')]


def test_plan():
    v2 = R('v2', W + ': Volume 2', [(W, '2')], 'Wandering Inn, The/002 - x')
    got = E.web_plan861([*WEB, *BOOK, v2])
    assert got == {'w5': [(W + ' (Web)', '5')], 'w6': [(W + ' (Web)', '6')], 'v2': [(W + ' (Web)', '2')]}
    assert E.web_plan861([(i, t, a, got.get(i, s), p) for i, t, a, s, p in [*WEB, *BOOK, v2]]) == {}     # second run
    assert E.web_plan861([WEB[0], *BOOK]) == {}                                                             # one book makes no series
    assert 'v3' not in E.web_plan861([*WEB, *BOOK, R('v3', W + ': Volume 3', [(W, '3')], 'x/3 - y')])     # the number is free: it may be the book
    assert 'o' not in E.web_plan861([*WEB, *BOOK, R('o', W + ': Volume 2', [], 'x/2 - y', 'Someone Else')])


def test_key_and_steps_keep_it():
    assert E.series_key732(W + ' (Web)') != E.series_key732(W) and E.series_key732(W + ' (German)') == E.series_key732(W)
    assert E.clean_series818(W + ' (Web)') == W + ' (Web)'
    assert E.series_fix732(W + ': Volume 5', ['pirateaba'], [(W + ' (Web)', '5')], {'pirateaba': {W: 20}}, {E.series_key732(W + ' (Web)'): 5})[0] is None


def test_a_book_in_the_web_folder_stays_a_book():
    b = R('x', 'Fae and Fare', [(W, '2')], W + ' (Web)/2 - Fae and Fare')
    audio = ('a2', 'Fae and Fare', ['pirateaba'], [(W, '2')], '/data/media/books/audiobooks/pirateaba/The Wandering Inn/02 - Fae and Fare')
    assert 'x' not in E.web_plan861([*WEB, *BOOK, b]) and 'x' not in E.web_plan861([*WEB, b, audio], {'w5', 'w6', 'x'})   # the audiobook proves it


def test_audiobooks_and_other_authors_make_no_web_series():
    assert E.web_plan861([*WEB, *BOOK], {'w5', 'b2', 'b5'}) == {}                                             # one e-book, the other is an audiobook
    v2, x2 = R('v2', W + ': Volume 2', [], 'x/2 - y'), R('x2', 'Other', [(W, '2')], 'x/2 - Other', 'Someone Else')
    assert 'v2' not in E.web_plan861([*WEB, v2, x2])                                                           # #2 is held by another author's series
    two = [(i, t, [*a, 'Editor'] if i == 'w6' else a, s, p) for i, t, a, s, p in WEB]
    assert set(E.web_plan861(two)) == {'w5', 'w6'}                                                             # a second author on one volume
    assert E.web_plan861([R('a', 'Silk', [('Spider (Web)', '1')], 'Spider (Web)/01 - Silk'), R('b', 'Knot', [('Spider (Web)', '2')], 'Spider (Web)/02 - Knot')]) == {}
    done = [(i, t, a, [('Great Tales', ''), (W + ' (Web)', t[-1])], p) for i, t, a, s, p in WEB]; assert E.web_plan861(done) == {}   # another order alone


def test_web_volume_is_no_audiobook_of_the_book_series():
    m = lambda t, s, q: {'title': t, 'authors': [{'name': 'pirateaba'}], 'series': [{'name': s, 'sequence': q}]}
    assert E.same_book(m(W, W, '1'), m(W, W, '1'))[0]
    assert not E.same_book(m(W, W + ' (Web)', '5'), m(W, W, '1'))[0] and not E.same_book(m(W, W + ' (Web)', '1'), m(W, W, '1'))[0]


def test_series_merge_keeps_them_apart():
    import abs_series as S
    def ser(name, nums):
        return [{'id': f'{name}{n}', 'lib': 'L', 'title': f'{name} {n}', 'authors': ['pirateaba'], 'series': [{'name': name, 'sequence': str(n)}], 'tags': set(), 'path': '', 'language': 'English'} for n in nums]
    merged = lambda a, b: bool(S.find_merges(ser(W, a) + ser(b, (3, 4)))[0])
    assert not merged((1, 2, 5, 6), W + ' (Web)') and merged((1, 2, 5, 6), W + ' Series')
