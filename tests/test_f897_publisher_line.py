import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E


def test_catalogue_line(monkeypatch):  # F897
    monkeypatch.setattr(E, 'A', A); f = E.pub_catalogue897
    assert f('New York : Little, Brown, 2006.') == 'Little, Brown' and f('London : Arrow, 1998, c1997') == 'Arrow' and f('Oxford ; Oxford University Press, 2006.') == 'Oxford University Press'
    assert f('New York : W.W. Norton & Co., c2004.') == 'W.W. Norton & Co.' and f('Heyne, 2015') == 'Heyne' and f('Brilliance Audio, all rights reserved.') == 'Brilliance Audio'
    assert f('Houghton Mifflin Harcourt (www.hmhco.com)') == 'Houghton Mifflin Harcourt' and f('http://c3jemx2ube5v5zpg.onion') == '' and E.publisher_clean755('www.royalroad.com') == ('www.royalroad.com', 'unknown')
    for ok in ('Blackstone Audio, Inc.', 'Little, Brown and Company', 'Tor', 'Henry Holt and Co.', '47North', 'Orion', 'Berlin Verlag', 'New York Review Books', 'Studio 1984', 'Oxford University Press', 'Lulu.com', 'Heyne Verlag', 'Goldmann (Random House)', 'Tor: A Tom Doherty Book'): assert f(ok) == ok


def test_review(monkeypatch):  # an abbreviation keeps its point, two cities go in one run, a second run changes nothing
    monkeypatch.setattr(E, 'A', A); f = E.pub_catalogue897
    for a, b in (('Simon and Schuster Inc. All rights reserved.', 'Simon and Schuster Inc.'), ('London ; New York : Routledge, 2005.', 'Routledge'), ('New York : Ballantine Books.', 'Ballantine Books'),
                 ('New York : Holt & Co.', 'Holt & Co.'), ('München: Heyne, 2015', 'Heyne'), ('New York : Little, Brown, 2006.', 'Little, Brown')): assert f(a) == b and f(b) == b


def test_web_address_is_removed(monkeypatch):  # called 'empty' it was never taken off; Hardcover's edition may not bring one back
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(E, '_PUB_NAMES761', {}); no = lambda i: False
    assert E.isbn_pub755('', 'www.royalroad.com', None, 'English', no)[0] == {'publisher': ''} and E.isbn_pub755('', '', None, 'English', no)[0] == {}
    assert E.isbn_pub755('', 'New York : Little, Brown, 2006.', None, 'English', no)[0] == {'publisher': 'Little, Brown'} and E.isbn_pub755('', 'Little, Brown', None, 'English', no)[0] == {}


def test_audiobook_branch(monkeypatch):  # the main run: the note goes also from Audible's own value; a lock and your own value stay
    from tests.test_behaviour_r126 import run_book
    assert run_book('Some Book Title', 'Brilliance Audio, all rights reserved.', 'Brilliance Audio') == 'Brilliance Audio' and run_book('Some Book Title', 'Brilliance Audio', 'Brilliance Audio') is None
    assert run_book('Some Book Title', '', 'Simon and Schuster Inc. All rights reserved.') == 'Simon and Schuster Inc.'
    assert run_book('Some Book Title', 'Brilliance Audio, all rights reserved.', 'Brilliance Audio', tags=['lock_publisher']) is None
    class M(dict):
        def get(self, k, d=None): return {'publisher': {'value': 'x'}}
    monkeypatch.setattr(A, 'MANUAL_FIELDS', M()); assert run_book('Some Book Title', 'Brilliance Audio, all rights reserved.', 'Brilliance Audio') is None
