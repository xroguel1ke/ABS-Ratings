"""F682 (batch 36, messy popular corpus pop2 seed 3): '(abridged)' series of an abridged recording, the title / description
search language beats the author's library language, more German title words, an English bracket with 'Den' / 'Die' / 'Band'
stripped from a German title. """
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f682_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def test_abridged_fmt682():
    assert A.abridged_fmt682('Abridged')
    assert A.abridged_fmt682('abridged')
    assert not A.abridged_fmt682('Unabridged')
    assert not A.abridged_fmt682('')
    assert not A.abridged_fmt682(None)


def test_abridged_series_variant_matches_with_format():
    v = S.series_variant('An Atlee Pine Thriller (abridged)')
    assert v == {'abridged'}
    assert not (v - (S.series_variant('A Minute to Midnight') | {'abridged'}))
    assert v - S.series_variant('A Minute to Midnight')  # without the format it is still another edition


def test_search_lang_hint_more_german_words():
    assert A.search_lang_hint680('Das Gewicht von Seifenblasen') == 'German'
    assert A.search_lang_hint680('Die Gilde der schwarzen Magier 2 (Ungekürzt)') == 'German'
    assert A.search_lang_hint680('The Lord of the Rings') == 'English'
    assert A.search_lang_hint680('Im Tod vereint') is None


def test_en_bracket_with_english_homographs():
    assert S.en_bracket642("Die Höhle des Teufels [The Devil's Den]", 'German') == 'Die Höhle des Teufels'
    assert S.en_bracket642('Hunters Entscheidung [Hunter\'s Decision]', 'German') == 'Hunters Entscheidung'
    # a German bracket stays
    assert S.en_bracket642('Der Hobbit [Kopfhörer-Hörspiel]', 'German') is None
    assert S.en_bracket642('Der Ring [Die Gefährten]', 'German') is None
    assert S.en_bracket642('Der Ring [Die Hard]', 'German') is None  # 'Die' without an English function word: unclear
    assert not S.de_bracket682('The Die Is Cast')
    assert S.de_bracket682('Der Weg in den Wald')


def test_search_hint_beats_author_language_in_source():
    src = open(os.path.join(ROOT, 'abs_ratings.py'), encoding='utf-8').read()
    assert re.search(r"if not lang and not asin and \(hl680_ := search_lang_hint680\(.*\)\) and hl680_ != slang_:", src)
