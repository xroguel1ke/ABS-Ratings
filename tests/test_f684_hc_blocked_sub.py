"""F684: the deferred F666 subtitle removal never runs when Hardcover gave no answer (blocked / disabled / fresh)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))


def test_removal_needs_a_hardcover_answer():
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), encoding='utf-8').read()
    i = src.index("elif not (hc_data or locals().get('hc_status') == 'not_found'):")
    j = src.index("Hardcover does not back it", i)
    k = src.index("elif abs_update(iid, key, title, {'subtitle': ''}, meta, 'audible_meta'):", i)
    assert i < k < j
