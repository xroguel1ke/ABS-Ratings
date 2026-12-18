import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import abs_series as S

SER = [{'name': 'Star Wars: The Ascendancy Trilogy', 'sequence': '2'}, {'name': 'Star Wars', 'sequence': None}]


def test_greater_good_headless_title():
    assert S.franchise_label_title700('Thrawn Ascendancy (Book II: Greater Good)', SER,
                                      ('Star Wars: Thrawn Ascendancy (Book II: Greater Good)',)) == 'Greater Good'


def test_wrong_number_not_taken():
    assert S.franchise_label_title700('Thrawn Ascendancy (Book III: Lesser Evil)', SER,
                                      ('Star Wars: Thrawn Ascendancy (Book III: Lesser Evil)',)) is None


def test_other_title_untouched():
    assert S.franchise_label_title700('Greater Good', SER, ('Star Wars: Thrawn Ascendancy (Book II: Greater Good)',)) is None
