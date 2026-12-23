"""F1094: Hardcover's subtitle behind the number of the title hid it for audiobooks (title search)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import abs_ratings as A


def book(title, subtitle=None, author='Stephen King'):
    return {'id': 1, 'title': title, 'subtitle': subtitle, 'alternative_titles': [], 'contributions': [{'author': {'name': author}}], 'cached_contributors': [{'author': {'name': author}}]}


@pytest.fixture(autouse=True)
def ctx():
    old = {k: A.HC_CTX.get(k) for k in ('lang', 'title', 'ebook')}
    for k, v in (('lang', 'English'), ('title', ''), ('ebook', None)): A.HC_CTX[k] = v
    yield
    for k, v in old.items(): A.HC_CTX[k] = v


def ok(ours, b, author='Stephen King'): return A.hc_acceptable([ours], [author], b, 0.8, pure=True)


def test_the_number_before_the_subtitle_counts():
    assert ok('Mile 81', book('Mile 81', "Includes bonus story 'The Dune'"))[0]
    assert ok('Mage Tank 4', book('Mage Tank 4: A LitRPG Adventure', author='Cornman'), 'Cornman')[0]


def test_another_or_no_number_stays_refused():
    assert not ok('Mage Tank 5', book('Mage Tank: A LitRPG Adventure', author='Cornman'), 'Cornman')[0]
    assert not ok('Mage Tank 5', book('Mage Tank 4: A LitRPG Adventure', author='Cornman'), 'Cornman')[0]
    assert not ok('Mile 81', book('Mile 81', 'A Story', author='Bo Ray'))[0]


def test_a_number_of_our_subtitle_confirms_nothing():
    """Review of F1094: 'ours' holds the numbers of our subtitle too - another volume with that number was accepted."""
    t = 'Sherlock Holmes und die gestohlenen Pokale'
    ours = A.hc_target_titles(None, f'{t} - Teil 1', f'{t} - Teil 1', 'Sherlock, der kleine Detektiv, Band 3')
    A.HC_CTX.update(title=f'{t} - Teil 1', lang='German')
    check = lambda h: A.hc_acceptable(ours, ['Oliver Kalkofe'], book(h, 'Roman', author='Oliver Kalkofe'), 0.85, pure=True)
    assert not check(f'{t} 3: Roman')[0]
    assert check(f'{t} 1: Roman')[0]


def test_audible_and_abs_title_with_different_numbers_confirm_nothing():
    A.HC_CTX['title'] = 'Mage Tank 5'
    assert not A.hc_acceptable(['Mage Tank 4', 'Mage Tank 5'], ['Cornman'], book('Mage Tank 4: A LitRPG Adventure', author='Cornman'), 0.85, pure=True)[0]
