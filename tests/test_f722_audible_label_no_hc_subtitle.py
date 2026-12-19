"""F722 (live import 2026-12-19): 'Perfect Shadow' - Audible's subtitle 'A Night Angel Novella' was refused as a series label, then
Hardcover's cover tagline 'The Perfect Killer Has No Past' was filled as the subtitle."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f722_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402

SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), encoding='utf-8').read()
SER = [{'name': 'Night Angel', 'sequence': '0'}]


def _aud(sub):
    return {'subtitle_raw': sub, 'meta_raw': {'series': [{'title': 'Night Angel', 'sequence': '0'}], 'publisher': 'Orbit'}, 'authors_raw': ['Brent Weeks']}


def test_label_only_subtitle_means_no_subtitle():
    assert A.aud_label_only722(_aud('A Night Angel Novella'), {'series': SER}, 'English', 'Perfect Shadow', ['Brent Weeks'])


def test_real_or_missing_audible_subtitle_is_not_label_only():
    assert not A.aud_label_only722(_aud(''), {'series': SER}, 'English', 'Perfect Shadow', ['Brent Weeks'])
    assert not A.aud_label_only722(_aud(None), {'series': SER}, 'English', 'Perfect Shadow', ['Brent Weeks'])
    assert not A.aud_label_only722(_aud('The Origin of Durzo Blint'), {'series': SER}, 'English', 'Perfect Shadow', ['Brent Weeks'])
    assert not A.aud_label_only722(None, {'series': SER}, 'English', 'Perfect Shadow')


def test_wiring():
    i = SRC.index("lbl722_ = bool(recent_ and not dup665_ and hc_data and aud_data and aud_label_only722(")
    fill = SRC.index("if (nb_sub_ or dup665_) and not lbl722_ and")
    clean = SRC.index("Audible's own subtitle is only a series label = no subtitle (F722)")
    hcsub = SRC.index("Subtitle from Hardcover: '{hs_}'")
    assert i < fill < hcsub < clean
