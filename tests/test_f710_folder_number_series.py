import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import abs_ratings as A

ENDER = [{'name': 'The Enderverse', 'part': '8'}, {'name': "Ender's Shadow", 'part': '2'}]


def test_other_series_not_compared():
    it = {'relPath': 'Orson Scott Card/The Ender Saga/06 - Shadow of the Hegemon {David Birney}'}
    assert A.folder_series_parts710(it, ENDER) == []


def test_same_series_compared():
    it = {'relPath': 'Blake Crouch/Wayward Pines/02 - Wayward {Max Meyers}'}
    s = [{'name': 'Wayward Pines Series', 'part': '2'}, {'name': 'Something Else', 'part': '9'}]
    assert A.folder_series_parts710(it, s) == [s[0]]


def test_franchise_folder_dash():
    it = {'relPath': 'Michael A. Stackpole/Star Wars Legends - X-Wing/03 - The Krytos Trap {Marc Thompson}'}
    s = [{'name': 'Star Wars Legends: X-Wing', 'part': '3'}]
    assert A.folder_series_parts710(it, s) == s


def test_no_series_folder_keeps_all():
    it = {'relPath': 'Steven Johnson/Where Good Ideas Come From {Erik Singer}'}
    assert A.folder_series_parts710(it, ENDER) == ENDER
