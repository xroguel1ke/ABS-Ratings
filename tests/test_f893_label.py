import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E


def test_label_behind_title(monkeypatch):
    monkeypatch.setattr(E, 'A', A); T = lambda t, q='2': E.clean_title879(t, [('Merchant Crab', q)], ['X Y'], '', '', lambda: '')
    assert T('[Traveling] Merchant Crab (Book 2)') == '[Traveling] Merchant Crab' and T('Merchant Crab (Book 2)') is None and T('[Traveling] Merchant Crab (Book 2)', '3') is None
