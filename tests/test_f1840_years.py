"""F1840 - F1842: "first published" against sources that all know a later edition; the page of a collection; a volume younger than the recorded collection that contains it. Real books, the stored answers of 2026-12-25."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import abs_ratings as A
import ebook_meta as E
import year_imprint as Y
from test_f1107_year_imprint import lib  # noqa: F401 (fixture)


def test_first_published_alone():
    yr = {'c': [2017], 'f': [2017], 'e': [2019]}; S = lambda *a, **k: (Y.settle(*a, **k) or (None,))[0]
    assert S(yr, [2019], ey=[2019] * 3) == 2017                                                     # The Last Dog on Earth
    assert S({'c': [2010], 'f': [2010], 'e': [2014]}, [2014], wd=[2012], hc=[2014], ey=[2014] * 5) == 2010   # A Good Marriage: Wikidata has the film
    assert S(yr, [2019], ey=[2019], asked=False) is None                                           # Wikidata was not asked yet
    assert S(yr, [2019], wd=[2019], ey=[2019]) is None                                             # Wikidata has the present year, too
    assert S(yr, [2019], ey=[2016, 2019]) is None and S(yr, [2019], ol=[2017], ey=[2019]) == 2017   # a source is older; one agrees: the rules from before
    assert S({'c': [2017], 'e': [2019]}, [2019], ey=[2019]) is None and S({'c': [2017, 2019], 'f': [2017]}, [2019], ey=[2019]) is None   # the copyright alone, two of them
    assert S({'c': [2017], 'o': [2017], 'e': [2019]}, [2019], ey=[2019]) is None                    # only the original's line ('Baptism of Fire')
    assert S({'c': [2017], 'f': [2017], 'n': [2019]}, [2019], ey=[2019]) is None                    # a revised text
    assert S({'f': [2012], 'o': [2012], 't': [2013]}, [2014], ey=[2014] * 2) is None                # Sphären der Macht: the page of volume 2
    assert S({'c': [2025], 'f': [2025]}, [2026], hc=[2026], ey=[2026] * 3) is None                  # Daughter of Fate: on sale in 2026
    assert S(yr, [2019], ey=[2019], aud=2016) is None                                               # younger than the recording


def test_several_works_on_one_page():
    many = {'f': [1937, 1947, 1960], 'c': [1984]}
    assert Y.works1841(many) and Y.answer(many) is None and not Y.works1841({'f': [1937, 1938]}) and not Y.works1841({'f': [2008, 2009, 2010]}) and Y.answer({'f': [1937]}) == (1937, 'first')


def test_the_years_own_mistake_goes_back(lib):
    lib.add('e_b', '1937', False, Y.SOURCE, old='1984'); lib.yr['e_b'] = {'v': 'right', 'yv': Y.VERSION, 'yr': {'f': [1937, 1947, 1960]}}
    A.YEAR_IMPRINT1107['e_b'] = e = {'y': '1937', 't': 'blood song', 'e': 'e_b', 'why': 'x', 'bad': '1984'}; (lib.tmp / Y.FILE).write_text(json.dumps({'e_b': e}))
    A.HC_CACHE['e_b'] = {'id': 7, 'y': 1923, 'ey': [1923]}
    assert lib.go(4) == [('e_b', '1984', Y.SOURCE)] and A.imprint_year1107('e_b', 'Blood Song', '1984') == '1984'
    lib.J[('e_b', 'publishedYear')] = {'source': 'manual: mine', 'new': '1990', 'old': '1984'}; lib.its['e_b'][1]['media']['metadata']['publishedYear'] = '1990'; assert not lib.go(2)


def test_a_page_of_several_works_alone_moves_nothing(lib):
    lib.add('e_b', '1984', False, 'year_hc767'); lib.yr['e_b'] = {'v': 'right', 'yv': Y.VERSION, 'yr': {'f': [1937, 1947, 1960]}}; assert lib.go(3) == [] and not A.YEAR_IMPRINT1107


def test_year_of_a_volume():
    f = E.omnibus_year1842
    assert f('2020', 2019, 2016, [2016, 2020]) == '2016' and f('', 2019, 2017, [2017]) is None      # The Beginning After the End 1, 2 (really of January 2016: the bound is no proof of Hardcover's year)
    assert f('2024', 2020, 2024, [2024]) == '' and f('2024', 2020, 2016, [2024]) == ''              # 3, 4: no source has a possible year; Hardcover's own without an edition is none
    assert f('2019', 2019, 2016, [2016]) is None and f('', 2019, 2024, [2024]) is None and f('2024', 2020, None, (), (None, 2018)) == '2018'


@pytest.fixture
def tb(lib, monkeypatch):
    def vol(k, q, year, audio=False, lang='English', t=None):
        lib.add(k, year, audio, t=t or f'Volume {q}'); m = lib.its[k][1]['media']['metadata']; m['seriesName'] = f'Shadow #{q}'; m['language'] = lang
    for n, y in ((1, '2015'), (3, '2024'), (6, '2024')): vol(f'e_{n}', n, y)
    vol('a_o', '1-5', '2020', True); A.SOURCE_STATE['a_o'] = {'audible': {'st': 'found'}, 'aud': {'release': '2020-03-01'}}; lib.vol = vol; monkeypatch.setattr(E, '_OMNI1842', {}); return lib


def test_bound_and_gate(tb):
    st = {}; books = list(tb.its.values()); E.omnibus_years1842(books, False, st); assert tb.out == [('e_3', '', 'year_omnibus1842')] and st['year_omnibus'] == 1
    assert E._OMNI1842 == {'e_1': 2020, 'e_3': 2020} and E.recorded1404('e_3') == 2020; tb.out.clear(); E.omnibus_years1842(books, False, st); assert not tb.out   # settled; the gate of abs_update refuses a later year


@pytest.mark.parametrize('how', ['not proven', 'another language', 'no range', 'printed collection', 'lock', 'yours'])
def test_bound_needs_its_proof(tb, how):
    if how == 'not proven': A.SOURCE_STATE['a_o']['audible']['st'] = 'none'
    if how == 'another language': tb.its['a_o'][1]['media']['metadata']['language'] = 'German'
    if how == 'no range': tb.its['a_o'][1]['media']['metadata']['seriesName'] = 'Shadow #1'
    if how == 'printed collection': tb.its['a_o'][1]['media'].pop('duration')   # The Lord of the Rings 1954, The Return of the King 1955
    if how == 'lock': tb.its['e_3'][1]['media']['tags'] = ['lock_year']
    if how == 'yours': tb.J[('e_3', 'publishedYear')]['source'] = 'manual: read'
    E.omnibus_years1842(list(tb.its.values()), False, {}); assert not tb.out


# ---------------------------------------------------------------- the review
def test_review_first_published_of_another_volume(lib):
    S = lambda *a, **k: (Y.settle(*a, **k) or (None,))[0]; yr = {'c': [2017], 'f': [2017]}
    assert S(yr, [2023], ey=[2023], before=2022) is None and S(yr, [2023], ey=[2023], before=2017) == 2017   # the line of volume 1 on every page
    assert S({'c': [2017], 'f': [2017], 't': [2023]}, [2023], wd=[2022], ey=[2023]) is None                  # Solo Leveling 7: a translation is original1270's
    lib.add('e_b', '2023', False, 'year_hc767'); lib.yr['e_b'] = {'v': 'right', 'yv': Y.VERSION, 'yr': yr}; A.HC_CACHE['e_b'] = {'id': 7, 'y': 2023, 'ey': [2023]}; lib.ys['e_b'] = {'wd': []}
    lib.add('e_a', '2022', False, 'year_hc767', t='The one before'); lib.its['e_a'][1]['media']['metadata']['seriesName'] = 'Shadow #1'; lib.its['e_b'][1]['media']['metadata']['seriesName'] = 'Shadow #2'
    assert lib.go(2) == []
    lib.its['e_a'][1]['media']['metadata']['publishedYear'] = '2016'; assert lib.go(2) == [('e_b', '2017', Y.SOURCE)]


def test_review_magazine():
    f = lambda t: Y.years([(5, 1, ['Copyright © 2012 by Ann Lee', t, 'All rights reserved', 'ISBN 9781250000000'])], ['Ann Lee']).get('f')
    assert not f("First published in Asimov's Science Fiction, March 2012") and not f('First published in The New Yorker, 2012') and f('First published in 2012 by Orbit') == [2012] and f('First published by the Science Fiction Book Club in 2012') == [2012]


def test_review_lost_state_does_not_bring_the_mistake_back(lib):
    lib.add('e_b', '1984', False, Y.SOURCE, old='1937'); lib.yr['e_b'] = {'v': 'right', 'yv': Y.VERSION, 'yr': {'f': [1937, 1947, 1960]}}; A.HC_CACHE['e_b'] = {'id': 7, 'y': 1923, 'ey': [1923]}
    assert lib.go(3) == [] and A.imprint_year1107('e_b', 'Blood Song', '1984') == '1984'


def test_review_bound(tb, monkeypatch):
    B = lambda: E.omnibus_bounds1842(list(tb.its.values())); m = tb.its['a_o'][1]['media']['metadata']
    m['publishedYear'] = '2023'; assert B() == {'e_1': 2023, 'e_3': 2023}; m['publishedYear'] = '2020'      # Audible's date is older than the collection: wrong (F1404)
    tb.its['e_3'][1]['media']['metadata']['genres'] = ['Fantasy', 'Manga']; assert B() == {'e_1': 2020}     # the comic counts its volumes otherwise
    # the volume's own recording counts beside the collection's
    monkeypatch.setitem(E._PATH766, '1', '/b/x'); monkeypatch.setattr(E, '_AUDIO_BY750', {('__folder__', E.folder_key739('/b/x')): ('a', {'id': 'v', 'media': {'metadata': {'publishedYear': '2015'}}})})
    A.SOURCE_STATE['a_v'] = {'audible': {'st': 'found'}, 'aud': {'release': '2016-01-01'}}; assert E.recorded1404('e_1') == 2016; E._OMNI1842.update(e_1=2020); assert E.recorded1404('e_1') == 2016


def test_review_removed_year_stays_away(tb):
    E._OMNI1842.clear(); A.SOURCE_STATE.clear(); tb.J[('e_3', 'publishedYear')] = {'source': 'year_omnibus1842', 'old': '2024', 'new': ''}; assert E.recorded1404('e_3') == 2023   # the book steps before the pass, a lost state
    tb.J[('e_3', 'publishedYear')] = {'source': 'manual: read', 'old': '', 'new': '2024'}; assert E.recorded1404('e_3') is None


def test_review_an_empty_year_is_not_filled(tb):
    tb.its['e_3'][1]['media']['metadata']['publishedYear'] = ''; A.HC_CACHE['e_3'] = {'id': 3, 'y': 2017, 'ey': [2017]}; E.omnibus_years1842(list(tb.its.values()), False, {}); assert not tb.out and E._OMNI1842['e_3'] == 2020
