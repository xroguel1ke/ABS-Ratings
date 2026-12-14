"""F679 (batch 33, messy-start corpus t2messy1): language of the verified Audible product for the language-gated title / subtitle
cleanups when the import's language is empty, ISBN-13 in the ASIN field, '(Unabridged)' tail without Audible data, odd import series
names ('X (English)', 'X [publication order]', 'X Series') -> Audible's name, role-credited extra author Audible does not name,
no unrated pre-order replacement of an unreleased start ASIN. The run-level rules are covered by the corpus replay; these are the
helper / source-level checks."""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f679_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402

SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), encoding='utf-8').read()


def test_odd_series_core679():
    assert A.odd_series_core679("Rachael O'Brien (English)") == "Rachael O'Brien"
    assert A.odd_series_core679('The Renascence City Chronicles [publication order]') == 'The Renascence City Chronicles'
    assert A.odd_series_core679('Lamb of God Trilogy Series') == 'Lamb of God Trilogy'
    assert A.odd_series_core679('Guido Brunetti Series') == 'Guido Brunetti'
    assert A.odd_series_core679('Artemis Fowl (Unabridged)') == 'Artemis Fowl'
    for n in ('The Expanse', 'Saga', 'Series', 'The Witcher (Full-Cast Editions)x', '', None):
        assert A.odd_series_core679(n) is None


def test_caps_title_needs_language():
    # the cleanup itself stays language-gated; F679 hands it the verified Audible language
    assert A.caps_title654('THE GREAT BIG ADVENTURE', None) is None
    assert A.caps_title654('THE GREAT BIG ADVENTURE', 'English') == 'The Great Big Adventure'
    assert A.title_edition_cut639('Ihr Cyborg-Biest [Her Cyborg Beast]', 'German') == 'Ihr Cyborg-Biest'


def test_source_rules_present():
    assert "lang679_ = meta.get('language') or lang or" in SRC
    assert SRC.count('lang679_') >= 20
    assert re.search(r"re\.fullmatch\(r'97\[89\]\\d\{10\}'", SRC)          # ISBN-13 only (ISBN-10 shapes are real Audible ASINs)
    assert "'asin_isbn679'" in SRC
    assert 'a role credit Audible\'s edition does not name' in SRC
    assert 'has no ratings either' in SRC
