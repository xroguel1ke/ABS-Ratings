"""F701: a dangling volume label without its number is an odd series tail (Holes: 'Holes Series, Book' -> Audible 'Holes Series')."""
import abs_ratings as A


def test_dangling_label():
    assert A.odd_series_core679('Holes Series, Book') == 'Holes Series'
    assert A.odd_series_core679('Wings of Fire Book') == 'Wings of Fire'
    assert A.odd_series_core679('Expanse, Vol.') == 'Expanse'
    assert A.odd_series_core679('Rachael O\'Brien (English)') == "Rachael O'Brien"


def test_untouched():
    assert A.odd_series_core679('Holes Series') == 'Holes'  # F679 as before (used only when that IS Audible's name)
    assert A.odd_series_core679('Stormlight Archive') is None
    assert A.odd_series_core679('Book') is None
