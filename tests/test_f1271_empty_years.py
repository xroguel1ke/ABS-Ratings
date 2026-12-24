"""F1271: books without a year although a stored source has one (year_order.first_year, ebook_meta.order_plan1270)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import year_source as YS
from test_f1270_weak_years import lib  # noqa: F401 (fixture)


def three(lib, y2='', **k):
    lib['add']('e1', 1, '2012', wd=[2012]); lib['add']('e2', 2, y2, **k); lib['add']('e3', 3, '2016', wd=[2016])


def test_between_the_volumes(lib):
    three(lib, hc=[2013, 2013, 2015, 2015], yr={'c': [2015]}); assert lib['run']() == [('e2', '2013')] and lib['run']() == []   # The Exiled Earthborn


def test_asked_at_once_and_only_an_answer_counts(lib):
    three(lib, hc=[2013, 2013, 2015, 2015], wd=None); assert lib['run']() == []                                                 # no answer is not 'not found'
    lib['live'] = {'e_e2': {'wd': [], 'ol': None}}; assert lib['run']() == [('e2', '2013')]


def test_wikidata_first(lib):
    three(lib, hc=[2013, 2013, 2015, 2015], wd=[2014]); assert lib['run']() == [('e2', '2014')]


def test_out_of_order_stays_empty(lib):
    three(lib, hc=[2009, 2026]); assert lib['run']() == []                                                                      # New Heights


def test_the_first_of_many_reprints(lib):
    lib['lang'] = 'German'; k = {'lang': 'German'}
    lib['add']('e1', 1, '', hc=[2001] * 2 + [2004] + [2005] * 2 + [2006] * 4 + [2012] + [2020] * 4, **k); lib['add']('e2', 2, '2002', hc=[2002] * 3, wd=[2002], **k); lib['add']('e3', 3, '', hc=[2002, 2005, 2007] + [2008] * 4 + [2020] * 3, **k)
    lib['add']('e4', 4, '', hc=[2020], **k); assert lib['run']() == [('e1', '2001'), ('e3', '2002'), ('e4', '2020')] and lib['run']() == []   # Merle, Serafin


def test_a_german_translation_stays_empty(lib):
    lib['lang'] = 'English'; lib['add']('e1', 1, '', hc=[2020], lang='German'); assert lib['run']() == []


def test_a_lone_old_edition(lib):
    lib['add']('e1', 1, '', hc=[1991]); assert lib['run']() == [('e1', '1991')]                                                 # The Revenge of the Rose
