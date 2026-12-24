"""F1302: 'The Exiled Earthborn' (first 2013, the publisher's edition of 2015 in the library) got 2015: the copyright line of the later edition won against Hardcover's year."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import year_imprint as YI


def year(yr, hc, ey, cur=(0,), wd=(), ol=(2015,)): return (YI.settle(yr, list(cur), wd, ol, hc, ey) or (None,))[0]


def test_a_mere_copyright_line_does_not_win_over_the_earlier_edition(): assert year({'c': [2015]}, [2013], [2013, 2013, 2015, 2015]) is None and YI.again1230({'c': [2015]}, 2015, {2013, 2015}) == 2014


def test_a_weak_earlier_year_does_not():
    assert year({'c': [2022]}, [2021], [2021, 2021] + [2022] * 8, ol=(2022,)) == 2022  # The Maze Cutter: an announcement
    assert year({'c': [2015]}, [2013], [2013, 2015, 2015]) == 2015                     # one lone entry
    assert year({'c': [2015]}, [2014], [2014, 2014, 2015, 2015]) == 2015               # one year apart: Hardcover's dates often lie a year too early


def test_a_year_that_stands_is_not_touched(): assert year({'c': [2015]}, [2013], [2013, 2013, 2015, 2015], cur=(2015,)) in (None, 2015)
def test_wikidata_against_it(): assert year({'c': [2015]}, [2013], [2013, 2013, 2015, 2015], wd=(2015,)) == 2015
