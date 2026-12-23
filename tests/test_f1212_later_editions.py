"""F1212: a later edition's imprint names the first edition; a collection is not older than what its page says."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import year_imprint as YI
VSI = {'c': [2019], 'e': [2005, 2019]}; EY = [2005, 2011, 2019]
COL = {'c': [2003], 's': [1977, 2000, 2002, 2003], 'x': 1}; CEY = [1999] * 13 + [2002] * 2 + [2003] + [2004] * 2


def S(yr, cur, **k): r = YI.settle(yr, cur, **k); return r and r[0]


def test_the_first_edition(): assert S(VSI, [2019, 2021], ol=[1978], hc=[2005], ey=EY, aud=2021) == 2005 == S(VSI, [0, 2021], hc=[2005], ey=EY) == S(VSI, [2005], hc=[2005], ey=EY)


@pytest.mark.parametrize('yr,k', [
    (VSI, dict(hc=[2011], ey=EY)), (VSI, dict(hc=[2005], ey=[1999, 2005])),       # Hardcover does not say so / knows an older one
    (VSI, dict(hc=[2005], ey=EY, wd=[2004])), (VSI, dict(hc=[2005], ey=EY, aud=2003)),
    ({'c': [2010], 'e': [1965, 2010]}, dict(hc=[2010], ey=[2010] * 5)),                # a quoted book
    ({'c': [2019], 'e': [2005]}, dict(hc=[2005], ey=EY)),                              # the copyright is not of one of its editions
    ({**VSI, 't': [2019]}, dict(hc=[2005], ey=EY))])
def test_no_first_edition(yr, k): assert S(yr, [2019], **k) != 2005 and YI.editions1212(yr, set(), set(k['hc']), {y: 1 for y in k['ey']}) in (None, (2005, 'the imprint: the first of its editions'))


def test_the_collection(): assert S(COL, [1999, 1999], wd=[2002], ey=CEY) == 2002 == S(COL, [2002, 2004], wd=[2002], ey=CEY) == S(COL, [2002, 2002], wd=[2002], ey=CEY)  # and it stays


@pytest.mark.parametrize('yr,cur,k', [
    (COL, [1999], dict(wd=[], ey=CEY)), (COL, [1999], dict(wd=[2001], ey=CEY)), (COL, [1999], dict(wd=[2002], ey=[1999] * 13 + [2002])),
    (COL, [2000], dict(wd=[2002], ey=[2000] * 13 + [2002] * 2)),       # the year stands on the page
    ({**COL, 'x': 0}, [1999], dict(wd=[2002], ey=CEY)), (COL, [1999], dict(wd=[2002], ey=CEY, omnibus=True)),
    (COL, [2004], dict(wd=[2002], ey=[2002] * 5))])                    # nothing earlier: not this rule's case
def test_no_collection(yr, cur, k): assert S(yr, cur, **k) is None


def test_an_older_year_is_never_replaced_by_a_first_edition():
    """Review: the page of a translation names its own first edition."""
    assert S(VSI, [1866], hc=[2005], ey=EY) is None and S(VSI, [2019], hc=[2005, 1998], ey=EY) is None


@pytest.mark.parametrize('yr,k', [
    ({'p': [1965, 2013], 's': [2017], 'x': 1}, {}),                         # a novel with the rights of its song lines
    ({**COL, 's': [1977, 2002]}, {}), ({**COL, 's': [1977, 2000]}, {}),     # one younger story can be the foreword; none of Wikidata's year
    ({**COL, 'c': [1998, 2003]}, {}), (COL, dict(ol=[1999]))])              # an older copyright of the author; Open Library knows the earlier year too
def test_the_stories_are_the_proof(yr, k): assert S(yr, [1999], wd=[max(yr['s'])] if 'p' in yr else [2002], ey=CEY + [2017] * 2, **k) is None
