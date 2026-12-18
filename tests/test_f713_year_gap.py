import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import year_source as Y

WD = lambda y: [{'q': 'Q1', 'l': True, 'y': [y], 's': []}]


def test_one_year_earlier_is_serial_wikidata_wins():
    assert Y.decide(WD(1915), 1914, {'y': 1914}, 2020)[:2] == (1915, 'year_wikidata')   # The Valley of Fear
    assert Y.decide(WD(2020), 2019, {'y': 2019}, 2024)[:2] == (2020, 'year_wikidata')   # Malorie


def test_big_gap_is_data_error_wikidata_wins():
    assert Y.decide(WD(2005), 2000, {'y': 2000}, 2010)[:2] == (2005, 'year_wikidata')   # Shadow of the Giant


def test_two_three_years_later_edition_hc_ol_win():
    assert Y.decide(WD(2000), 1998, {'y': 1998}, 2020)[:2] == (1998, 'year_hc_ol')      # The Last Full Measure
    assert Y.decide(WD(2003), 2000, {'y': 2000}, 2020)[:2] == (2000, 'year_hc_ol')
