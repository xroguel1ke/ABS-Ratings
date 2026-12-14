"""F687 (batch 39, live imports 2026-12-14): glued author tag with narrator + trailing '/' + copyright line split to Audible's author;
'Romance > Science Fiction' / 'Technothrillers' cross-listings next to the own SF shelf dropped; new book with Hardcover blocked re-checked."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f687_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402


def test_slash_trailing687():
    assert S.slash_split_ok673('Agatha Christie/Hugh Fraser/')
    assert not S.slash_split_ok673('H/Dr Zafar Hussain Saeed')
    assert not S.slash_split_ok673('Debra Pascali-Bonaro LCCE - AdvCD/BDT/PDT(DONA)')


def test_joined_split_copyright687():
    au = ['Agatha Christie/Hugh Fraser/', '#169;2003 HarperCollins Publishers Ltd']
    assert A.joined_authors_split(au, ['Agatha Christie'], ['Hugh Fraser']) == ['Agatha Christie']
    assert A.joined_authors_split(['Cressida Cowell/David Tennant'], ['Cressida Cowell'], ['David Tennant']) == ['Cressida Cowell']
    assert A.joined_authors_split(['Agatha Christie/Somebody Else'], ['Agatha Christie'], ['Hugh Fraser']) is None
    assert A.RE_COPYRIGHT687.search('©2003 HarperCollins') and not A.RE_COPYRIGHT687.search('Agatha Christie')


OWK = [['Romance', 'Science Fiction'], ['Science Fiction & Fantasy', 'Science Fiction', 'Adventure'],
       ['Science Fiction & Fantasy', 'Science Fiction', 'Time Travel']]
SUM_OWK = "In January 1986, fifteen-year-old boy-genius Nick Hayes discovers he's dying. Nick and his Dungeons & Dragons-playing friends ..."
SF2 = [['Literature & Fiction', 'Classics'], ['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Technothrillers'],
       ['Science Fiction & Fantasy', 'Fantasy'], ['Science Fiction & Fantasy', 'Science Fiction', 'Adventure']]
SUM_SF2 = "The Foundation series is Isaac Asimov's iconic masterpiece. The Mule has seized the First Foundation and searches for the Second."


def test_sf_xlist687():
    assert S.sf_xlist687(OWK, SUM_OWK) == OWK[1:]
    assert S.sf_xlist687(OWK, 'Two time agents fall in love through letters across the war.') == OWK   # a love story keeps Romance
    assert S.sf_xlist687(OWK, '') == OWK
    assert S.sf_xlist687(OWK[:1] + [['Science Fiction & Fantasy', 'Fantasy']], SUM_OWK) == OWK[:1] + [['Science Fiction & Fantasy', 'Fantasy']]  # no SF shelf
    assert S.sf_xlist687(SF2, SUM_SF2) == [SF2[0], SF2[2], SF2[3]]
    assert S.sf_xlist687(SF2, 'A conspiracy at the heart of the Pentagon.') == SF2


def test_hc_recheck_constant687():
    assert A.HC_BLOCKED_RECHECK_H > 0


def test_sf_xlist687_needs_own_shelves():
    moon = [['Romance', 'Science Fiction'], ['Science Fiction & Fantasy', 'Fantasy'], ['Science Fiction & Fantasy', 'Science Fiction', 'Space Opera']]
    assert S.sf_xlist687(moon, 'A ship drifts between the stars.') == moon            # one SF shelf: Romance stays
    void = [['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Technothrillers'], ['Science Fiction & Fantasy', 'Science Fiction', 'Dystopian']]
    assert S.sf_xlist687(void, 'Voices come out of the void.') == void                 # one SF shelf, no Classics: Technothrillers stays
