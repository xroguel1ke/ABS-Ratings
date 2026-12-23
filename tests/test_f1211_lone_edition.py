"""F1211: one lone early edition at Hardcover that Open Library repeats is no first publication when eight or more editions and the recording say later."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import year_source as YS


def D(ey, hy, ol, ay, wd=(), cur=None, **eds): return YS.decide(list(wd), hy, {'y': ol}, ay, cur=cur, eds={'ey': [y for y, n in ey.items() for _ in range(n)], 'en': True, **eds})[:2]


def test_the_advance_entry(): assert D({2012: 1, 2016: 13}, 2012, 2012, 2016, cur='2016') == (None, 'unclear840')
def test_another_recording_is_the_witness(): assert D({2012: 1, 2016: 13}, 2012, 2012, None, rec={2016}, cur='2016')[1] == 'unclear840'


def test_no_year_is_written():
    """Review: 'Spark of the Everflame' (published by its author in 2021, by a big house in 2023) has the same shape: 2021 stays where it stands, and 2023 is never written."""
    assert D({2021: 1, 2023: 11}, 2021, 2021, 2023, cur='2021') == (2021, 'year_hc_ol')
    assert all(D({2021: 1, 2023: 11}, 2021, 2021, 2023, cur=c)[0] is None for c in ('2023', '2022', '', None))


@pytest.mark.parametrize('ey,ay', [
    ({2006: 1, 2007: 17}, 2014),            # 'The Lords of the North': recorded years later, 2006 is right
    ({2006: 1, 2007: 17}, None),            # nothing is known of a recording
    ({2017: 1, 2019: 1, 2020: 4}, 2020),    # 'Die Eherne Stadt': published by the author first
    ({2018: 1, 2019: 5}, 2019),             # 'Renegades': too few
    ({2005: 2, 2013: 10}, 2013),            # two early ones
    ({2009: 1, 2010: 1, 2013: 11}, 2013),   # another one between
    ({1954: 1, 1960: 9, 1961: 9}, 1960)])   # no clear main year
def test_the_early_year_stays(ey, ay): assert D(ey, min(ey), min(ey), ay) == (min(ey), 'year_hc_ol')


def test_wikidata_and_light_novels_go_before():
    assert D({2012: 1, 2016: 13}, 2012, 2012, 2016, wd=[{'q': 'Q1', 'l': True, 'y': [2012], 's': []}])[0] == 2012
    assert D({2012: 1, 2016: 13}, 2012, 2012, 2016, ln=True)[0] == 2012
