"""F720 (live imports 2026-12-19): 'Good Wives' took Audible's subtitle 'The March Family Series' although the book is Little Women #2;
'Dark Witch' kept the import's series "Cousins O'Dwyer" instead of Audible's "The Cousins O'Dwyer Trilogy" #1."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f720_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
from abs_series import series_key as _k, series_variant as _v  # noqa: E402

SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), encoding='utf-8').read()
SAME = lambda a, b: a == b or (_k(a) == _k(b) and _v(a) == _v(b))


def test_series_label_subtitle_goes_with_numbered_series():
    ser = [{'name': 'Little Women', 'sequence': '2'}]
    assert A.series_label_sub720('The March Family Series', ser)
    assert A.series_label_sub720("The Cousins O'Dwyer Trilogy", ser)


def test_series_label_subtitle_stays_without_number_or_when_real():
    assert not A.series_label_sub720('The March Family Series', [{'name': 'Little Women', 'sequence': None}])
    assert not A.series_label_sub720('The March Family Series', [])
    assert not A.series_label_sub720('A Novel', [{'name': 'X', 'sequence': '1'}])
    assert not A.series_label_sub720('Book 2 of the Series', [{'name': 'X', 'sequence': '2'}])
    assert not A.series_label_sub720('The Collector\'s Edition Series', [{'name': 'X', 'sequence': '2'}])


def test_audible_name_wins_for_other_spelling():
    aud = [{'name': "The Cousins O'Dwyer Trilogy", 'sequence': '1'}]
    assert A.audible_series_name720({'name': "Cousins O'Dwyer", 'sequence': None}, aud, SAME, False) == aud[0]
    assert A.audible_series_name720({'name': "Cousins O'Dwyer", 'sequence': '1'}, aud, SAME, False) == aud[0]


def test_audible_name_not_taken():
    aud = [{'name': "The Cousins O'Dwyer Trilogy", 'sequence': '1'}]
    assert A.audible_series_name720({'name': "Cousins O'Dwyer", 'sequence': None}, aud, SAME, True) is None   # library spelling
    assert A.audible_series_name720({'name': "Cousins O'Dwyer", 'sequence': '2'}, aud, SAME, False) is None   # other number
    assert A.audible_series_name720({'name': 'Little Women', 'sequence': '2'}, [{'name': 'The March Family', 'sequence': '2'}], SAME, False) is None


def test_wired_in():
    assert 'audible_series_name720(x, aud_ser, same,' in SRC
    assert 'series_label_sub720(s720_ :=' in SRC
    assert SRC.index('series_label_sub720(s720_ :=') > SRC.index('Series Update Skipped (Locked)')  # also without Audible's series
    assert "if recent_ and ser720_ and not" in SRC  # also on the re-run of a recent import


def test_genre_tagline_is_no_label():
    assert not A.series_label_sub720('A litRPG Saga', [{'name': 'Beastborne', 'sequence': '1'}])
    assert not A.series_label_sub720('An Epic Fantasy Series', [{'name': 'X', 'sequence': '1'}])
