"""F2370 with the counter of unanswered questions (_MUTE2362): a time-out during the search of a listed cover is no search: tomorrow again, three times in a row at most; the same for the stopgap."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from test_f1180_cover_text import CT, clean, E  # noqa: F401
from test_f1120_review_corrections import cov, IT  # noqa: F401


def test_not_answered_is_not_searched(cov):
    due = lambda: E.cover_list_due954(E._CVSTATE765['i'], 'l_i', IT()); n = lambda: E._MUTE2362['n']; back = lambda: E._CVSTATE765['i']['cl'].__setitem__(0, E._CVSTATE765['i']['cl'][0] - 90000)
    E.searched2370('i', 'l_i', IT(), n()); back(); E.searched2370('i', 'l_i', IT(), n()); cl = E._CVSTATE765['i']['cl']; assert cl[1] == 2 and not due(); back(); assert not due()  # the second try waits 7 days
    for k in (1, 2):
        E.searched2370('i', 'l_i', IT(), n() - 1); assert E._CVSTATE765['i']['cl'][1:2] == [2] and E._CVSTATE765['i']['cl'][3] == k and not due(); back(); assert due()
    E.searched2370('i', 'l_i', IT(), n() - 1); assert E._CVSTATE765['i']['cl'][1] == 3 and len(E._CVSTATE765['i']['cl']) == 3  # a dead address is not asked for ever


def test_the_stopgap_too(cov): n = E._MUTE2362['n']; assert E.art2370(n) == ['artwork', E.LOOKS1564] and E.art2370(n - 1) == ['artwork', 0] and E.art2370(n - 1, 3) == ['artwork', E.LOOKS1564]
