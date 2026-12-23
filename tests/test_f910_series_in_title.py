"""F910: Hardcover's own title names the series - taken in the first run already."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A


def test_f910():
    f = lambda n, t, own: A.hc_series_verified665(n, t, ['X Y'], 'L910', 'k', own)
    assert f('America in the King Years', 'Parting the Waters', 'Parting the Waters : America in the King Years 1954-63')
    assert not f('America in the King Years', 'Parting the Waters', 'Parting the Waters') and not f('America in the King Years', 'Parting the Waters', None)
    assert not f('ABC Death', 'Ancestors', 'Ancestors: ABC Death in Britain') and not f('The King Years', 'Pillar', 'Pillar: The Kingdom Years')
