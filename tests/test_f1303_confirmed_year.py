"""F1303: the two books F1264 was made for stayed as they were once Wikidata and Open Library had answered."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_f1264_file_year import TOM, plan


def test_wikidata_confirms(): assert plan('1999', [1997], print=[1997], wd=1997, ol=2001)['k'][0] == '1997'                    # 'Das Lächeln der Fortuna'
def test_a_later_reprint_at_open_library(): assert plan('2009', TOM, ol=2016)['k'][0] == '1896'                                 # 'Tom Sawyer als Detektiv'


def test_what_stands_against_it_still_does():
    assert not plan('1999', [1997], print=[1997], wd=1995) and not plan('1999', [1997], print=[1997], wd=1999)                   # Wikidata names another year
    assert not plan('2009', TOM, ol=1950) and not plan('2009', TOM, ol=2009)                                                    # Open Library: between, or the file's own
    assert not plan('1999', [1997], print=[1997], wd=1997, last=('manual', '1999')) and not plan('1999', [1997], wd=1997, own=True)
