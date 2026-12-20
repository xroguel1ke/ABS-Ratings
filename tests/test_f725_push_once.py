"""F725 (user 2026-12-20: 2 phone pushes 'Start failed' within 10 min - the ABS backup was too big): the same problem reaches the phone
once per 24 h, a repeat is 'normal' (web UI only)."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', tempfile.mkdtemp())
import abs_ratings as A  # noqa: E402


def test_same_problem_pushed_once_per_day():
    A.PUSH_ONCE_FILE = os.path.join(tempfile.mkdtemp(), "p.json")
    msg = 'ABS backup failed - nothing was written.'
    assert A.push_once725('ABS Ratings: Start failed', 'alert', 'Error', msg, now=1000) == ('ABS Ratings: Start failed', 'alert')
    sub, icon = A.push_once725('ABS Ratings: Start failed', 'alert', 'Error', msg, now=1300)
    assert icon == 'normal' and 'again' in sub
    assert A.push_once725('ABS Ratings: Start failed', 'alert', 'Error', msg, now=1000 + 25 * 3600)[1] == 'alert'   # next day: pushed again


def test_other_problem_and_numbers():
    A.PUSH_ONCE_FILE = os.path.join(tempfile.mkdtemp(), "p.json")
    assert A.push_once725('ABS Ratings: Warning', 'warning', '3 book(s) hit a network timeout', 'x', now=0)[1] == 'warning'
    assert A.push_once725('ABS Ratings: Warning', 'warning', '5 book(s) hit a network timeout', 'x', now=60)[1] == 'normal'  # same problem, other count
    assert A.push_once725('ABS Ratings: Error', 'alert', 'Error occurred!', 'x', now=60)[1] == 'alert'                     # another problem
