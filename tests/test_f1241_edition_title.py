"""F1241 ("Merlin's Tour of the Universe, Revised and Updated for the Twenty-First Century"): a note on the edition is no part of the title, and the revised edition's page names the first year."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import year_imprint as YI


@pytest.mark.parametrize('t,want', [("Merlin's Tour of the Universe, Revised and Updated for the Twenty-First Century", "Merlin's Tour of the Universe"), ('Just Visiting This Planet, Revised and Updated for the Twenty-First Century', 'Just Visiting This Planet'),
                                    ('Origins, Revised and Updated', 'Origins'), ('Origins: Revised and Expanded Edition', 'Origins')])
def test_goes(t, want):
    assert A.title_edition580(t) == want and A.title_edition580(want) is None


@pytest.mark.parametrize('t', ['The Last Jedi: Expanded Edition', 'World Tour Edition', 'Revised and Updated', 'The Revised Life', 'Lost, Updated and Found Again', 'The Expanded Universe'])
def test_stays(t):
    assert not A.RE_EDITION1241.search(t) or A.title_edition580(t) in (None, t)


def test_the_first_year_of_a_revised_book():
    f = lambda y={'f': [1989]}, **k: YI.settle(y, [2024], ol=[2024], hc=[2024], ey=[2024] * 4, **{'revised': True, **k})
    assert f() and f()[0] == 1989
    assert f(revised=False) is None and f({'c': [1989]}) is None and f({'f': [2025]}) is None


def test_expanded_alone_is_a_text_of_its_own():
    """Review: behind a comma 'The Last Jedi, Expanded Edition' is the same book as with the colon."""
    assert A.title_edition580('The Last Jedi, Expanded Edition') is None and A.title_edition580('Lost, Revised Edition') == 'Lost' and A.title_edition580('Drawdown, Revised and Expanded Edition') == 'Drawdown'
