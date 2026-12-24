"""Review of F1302: the whole way of 'The Exiled Earthborn' (2015 from the copyright line, first 2013) through ebook_meta.imprint_pass1107 - with the year standing in ABS, the journal and Open Library's 2015."""
import json, os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abs_ratings as A, year_imprint as YI, year_source as YS
from test_f1270_weak_years import lib  # noqa: F401 (fixture)

OLD = {'e_e2': {'y': '2015', 't': 'volume 2 story', 'e': 'e_e2', 'why': 'the imprint and a source', 'bad': ''}}


def earthborn(lib, tmp_path, y2='2015', kept=OLD, hc=(2013, 2013, 2015, 2015), wd=(), ol=2015, yr=None, y1='2013', y3='2016', by=True):
    lib['add']('e1', 1, y1, hc=[int(y1 or 2013)]); lib['add']('e2', 2, y2, hc=list(hc), wd=wd, yr=yr or {'c': [2015]}); lib['add']('e3', 3, y3, hc=[int(y3 or 2016)], yr={'c': [2016]})
    if ol and 'e_e2' in YS.CACHE: YS.CACHE['e_e2']['ol'] = {'y': ol}
    if y2 and by: lib['last'][('e_e2', 'publishedYear')] = {'source': 'year_imprint1107', 'old': None, 'new': y2}
    (tmp_path / YI.FILE).write_text(json.dumps(kept)); A.YEAR_IMPRINT1107.update(kept)


year = lambda lib: lib['books'][1][1]['media']['metadata']['publishedYear']
state = lambda tmp_path: json.loads((tmp_path / YI.FILE).read_text())


@pytest.mark.parametrize('kept', [OLD, {}, {'e_e2': {'y': '', 't': 'volume 2 story', 'e': 'e_e2', 'open': '2015', 'top': 2014}}], ids=['decided', 'state lost', 'open'])
def test_2015_becomes_2013_and_stays(lib, tmp_path, kept):
    earthborn(lib, tmp_path, kept=kept); assert lib['run']() == [('e2', '2013')] and year(lib) == '2013'
    s = state(tmp_path); assert s['e_e2']['y'] == '2013' and s['e_e2']['bad'] == ''                                              # not 2015: that was this rule's own, no witness for itself
    for _ in range(3): assert lib['run']() == [] and year(lib) == '2013' and state(tmp_path) == s
    assert A.imprint_year1107('e_e2', 'Volume 2 Story', '2013') == '2013'                                                        # no other step moves it


def test_never_written_gets_2013(lib, tmp_path):
    earthborn(lib, tmp_path, y2='', kept={}); assert lib['run']() == [('e2', '2013')] and lib['run']() == [] and year(lib) == '2013'


def test_wikidata_not_asked_decides_nothing(lib, tmp_path):
    earthborn(lib, tmp_path, wd=None, ol=None); assert lib['run']() == [] and year(lib) == '2015'


@pytest.mark.parametrize('k', [{'y1': ''}, {'y3': ''}, {'y1': '2014'}, {'ol': 2014}, {'hc': (2013, 2015, 2015)}, {'yr': {'c': [2015], 'e': [2015]}}], ids=str)
def test_without_the_evidence_2015_stays_and_is_not_lost(lib, tmp_path, k):
    earthborn(lib, tmp_path, **k)
    if not k.get('y1', 1): A.HC_CACHE.pop('e_e1')   # nothing to fill volume 1 with
    if not k.get('y3', 1): A.HC_CACHE.pop('e_e3'); lib['books'][2][1]['media']['metadata']['seriesName'] = ''
    for _ in range(3): lib['run'](); assert year(lib) == '2015'


def test_open_year_wikidata_knows_by_now(lib, tmp_path):
    earthborn(lib, tmp_path, wd=[2013]); assert lib['run']() == [('e2', '2013')] and lib['run']() == [] and year(lib) == '2013'


def test_yours_stays(lib, tmp_path):
    earthborn(lib, tmp_path); A._UNDONE_VAL[('e_e2', 'publishedYear')] = {'2013'}; assert lib['run']() == [] and year(lib) == '2015'


def test_never_later_than_top(lib, tmp_path):
    """An open year gives way to an older one only, also when the order of the series would take a later one."""
    import ebook_meta as E, year_order as YR
    earthborn(lib, tmp_path); real = YR.plan
    try: YR.plan = lambda rows: {i: (2016, 'x') for i, r in enumerate(rows) if not r['fixed'] and not r['now']}; assert lib['run']() == [] and year(lib) == '2015'
    finally: YR.plan = real


def test_the_real_figures(lib, tmp_path):
    """The Earthborn Trilogy as stored on 2026-12-24: volume 1 with its audiobook (2012), Open Library's and the page's 2015 there, too; volume 3 with its own 2016 from the page."""
    lib['add']('e1', 1, '2012', hc=[2012] * 3 + [2015], yr={'c': [2015]}); lib['add']('a1', 1, '2012', audio=1); lib['add']('e2', 2, '2015', hc=[2013, 2013, 2015, 2015], yr={'c': [2015]}); lib['add']('e3', 3, '2016', hc=[2016], yr={'c': [2016]})
    for k, y in (('e_e1', 2015), ('a_a1', 2015), ('e_e2', 2015), ('e_e3', 2016)): YS.CACHE[k]['ol'] = {'y': y}
    lib['last'][('e_e2', 'publishedYear')] = {'source': 'year_imprint1107', 'old': None, 'new': '2015'}
    kept = {**OLD, 'e_e3': {'y': '2016', 't': 'volume 3 story', 'e': 'e_e3', 'why': 'the copyright line of the imprint'}}; (tmp_path / YI.FILE).write_text(json.dumps(kept)); A.YEAR_IMPRINT1107.update(kept)
    assert lib['run']() == [('e2', '2013')] and [lib['run']() for _ in range(3)] == [[]] * 3
    assert [b['media']['metadata']['publishedYear'] for _, b in lib['books']] == ['2012', '2012', '2013', '2016']
