"""F704: a Hardcover subtitle opening with a book / part label ('Book One: The Wall', Redwall) is never filled or kept."""
import abs_ratings as A


def test_part_head():
    for s in ('Book One: The Wall', 'Part 2 - The Return', 'Volume III: Ashes', 'Teil 1: Der Anfang'):
        assert A.RE_PART_HEAD704.match(s), s
    for s in ('Bookworm: A Memoir', 'The Wall', 'Part of the Problem', 'Book of Shadows: A Novel'):
        assert not A.RE_PART_HEAD704.match(s), s
    assert A.hc_sub_ok697('Book One: The Wall', {'series': [{'name': 'Redwall', 'sequence': '1'}]}, {}, 'English', 'Redwall') is None


def test_wiring():
    src = open('abs_ratings.py', encoding='utf-8').read()
    assert 'not RE_PART_HEAD704.match(sub666_pending_)' in src and 'not RE_PART_HEAD704.match(hs669_)' in src
