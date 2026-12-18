import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import abs_ratings as A

SRC = open(os.path.join(os.path.dirname(__file__), '..', 'abs_ratings.py'), encoding='utf-8').read()


def test_one_word_hc_subtitle_refused():
    assert A.hc_sub_weak709('Salaisuus') is True
    assert A.hc_sub_ok697('Salaisuus', {}, {}, 'English', 'Wayward', ['Blake Crouch']) is None


def test_real_hc_subtitles_pass_weak_check():
    assert A.hc_sub_weak709('Opium―Caffeine―Mescaline') is False
    assert A.hc_sub_weak709('An Introduction to Logotherapy') is False
    assert A.hc_sub_weak709('Les Annales de la Compagnie Noire') is True


def test_spelling_variant_wired():
    assert "(Audible's spelling of the same series)" in SRC
    assert 'sq709_(y[\'name\']) == sq709_(n)' in SRC
