"""F683 (batch 37, popular corpus pop3): a one-letter author typo is no contradiction of an exact title + narrator + runtime search hit,
the preferred-store twin query drops the other store's market bracket ('(German edition)')."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f683_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def test_author_typo683():
    assert A.author_typo683(['Ken Follettt'], ['Ken Follett'])
    assert A.author_typo683(['Oliver Plaschkas'], ['Oliver Plaschka'])
    assert A.author_typo683(['Nora Roberst'], ['Nora Roberts'])
    assert not A.author_typo683(['Ken Follett'], ['Ken Follett'])          # equal: match_author's job
    assert not A.author_typo683(['Ian Banks'], ['Iain Banks'])             # short word (< 5 letters)
    assert not A.author_typo683(['John Smith'], ['Jane Smyth'])            # two words differ
    assert not A.author_typo683(['Lee Child'], ['Lee Child Jr'])           # other word count
    assert not A.author_typo683(['Mark Dawson'], ['Mark Lawson'])          # other first letter
    assert not A.author_typo683(['Follett'], ['Follettt'])                 # single word name


def test_market_bracket683():
    assert A.RE_MARKET_ED683.sub('', 'Dark Angels (German edition)') == 'Dark Angels'
    assert A.RE_MARKET_ED683.sub('', 'Animus [German Edition]') == 'Animus'
    assert A.RE_MARKET_ED683.sub('', 'Dune (Deutsche Ausgabe)') == 'Dune'
    assert A.RE_MARKET_ED683.sub('', 'Dune (Anniversary Edition)') == 'Dune (Anniversary Edition)'


def test_hooks_in_source683():
    src = open(os.path.join(ROOT, 'abs_ratings.py'), encoding='utf-8').read()
    assert 'author_typo683(authors_list, p.get(\'authors_raw\'))' in src
    assert '"title": q_title' in src and 'f"{q_title} {m[\'authors\'][0]}"' in src
