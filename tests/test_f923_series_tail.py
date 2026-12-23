"""F923: the own series' name as a tail of the title, Hardcover's book is called what stands before it."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
E.A = A
T = lambda t, ser, hc, folder='': E.clean_title879(t, ser, ['J. Penner'], folder or t, hc, lambda: '', 'English')


def test_f923_tail():
    s, h = [('Adenashire', '6')], 'A Fellowship of Tomes & Troth'
    assert T(h + ': Adenashire, A Cozy Fantasy Book Series', s, h) == h and T(h + ': The Adenashire Series', s, h) == h and T(h + ': Adenashire', s, h) == h
    assert T(h + ': Adenashire, A Cozy Fantasy Book Series', s, 'Another Book') is None and T(h + ': Adenashire, A Cozy Fantasy Book Series', s, '') is None  # no witness
    assert T(h + ': Adenashire at War', s, h) is None and T(h + ': Adenashire, Book 7', s, h) is None  # a subtitle of its own / another number
    assert T('Nova Terra: Titan', [('The Titan', '1')], 'Nova Terra: Titan') is None and T('Nova Terra: Titan', [('The Titan', '1')], '') is None


def test_f923_a_number_in_words_and_a_collection_stay():
    s, h = [('Adenashire', '6')], 'A Fellowship of Tomes & Troth'
    for tail in ('Adenashire, Book Two', 'Adenashire, the Second Book', 'Adenashire: The Complete Series', 'Adenashire, The Last Novel', 'Adenashire, Books One to Three', 'Adenashire: The Book of Secrets'):
        assert T(f'{h}: {tail}', s, h) is None, tail
    assert T(h + ': Adenashire: A Cozy Fantasy Series', s, h) == h and T('Adenashire: Adenashire', [('Adenashire', '1')], 'Adenashire') in (None, 'Adenashire')
    assert T('Dune: The Saga', [('Saga', '1')], 'Dune: The Saga') is None  # Hardcover has the long title
