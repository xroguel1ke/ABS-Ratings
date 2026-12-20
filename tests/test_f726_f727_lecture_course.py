"""F726 / F727 (import 2026-12-20 'How Jesus Became God', The Great Courses lecture course by Bart D. Ehrman): the publisher line
'The Great Courses: Christianity' #0 is no series; Hardcover's print book of the same name (with its subtitle, ISBN, rating) is not
this course."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', tempfile.mkdtemp())
import abs_ratings as A  # noqa: E402

SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), encoding='utf-8').read()
AUD = {'title_raw': 'How Jesus Became God', 'subtitle_raw': None, 'authors_raw': ['Bart D. Ehrman'],
       'meta_raw': {'publisher': {'name': 'The Great Courses'}, 'language': 'english', 'series': [{'name': 'The Great Courses: Christianity', 'part': ''}]}}


def test_publisher_line_series_goes_also_with_number_0():
    assert A.publisher_line643('The Great Courses: Christianity', '', 'The Great Courses', ['Bart D. Ehrman'])
    assert "in ('', '0')" in SRC and '(F726)' in SRC


def test_print_book_is_not_the_course():
    hc = {'title': 'How Jesus Became God: The Exaltation of a Jewish Preacher from Galilee', 'authors': ['Bart D. Ehrman'], 'alts': ['How Jesus Became God']}
    ok, why = A.hc_audible_crosscheck(hc, AUD)
    assert not ok and 'F727' in why


def test_course_record_itself_and_normal_books_unchanged():
    ok, why = A.hc_audible_crosscheck({'title': 'How Jesus Became God', 'authors': ['Bart D. Ehrman']}, AUD)
    assert 'F727' not in why
    other = dict(AUD, meta_raw=dict(AUD['meta_raw'], publisher={'name': 'HarperAudio'}))
    ok2, why2 = A.hc_audible_crosscheck({'title': 'How Jesus Became God: The Exaltation of a Jewish Preacher from Galilee', 'authors': ['Bart D. Ehrman']}, other)
    assert 'F727' not in why2


def test_wrong_hardcover_fills_removed():
    assert "'hc_wrong727'" in SRC and "hc_prev727_ == hc_data.get('id')" in SRC and "'isbn'): continue" in SRC
    assert "other_ = '(F727)' in cc_why" in SRC   # another work for certain: no review-list question
