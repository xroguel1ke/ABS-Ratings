import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import abs_ratings as A

DUR = 24099.185
PARTS = [{'id': i, 'start': s, 'end': e, 'title': f'Chapter {i + 1:03d}  - 01:10:10'} for i, (s, e) in
         enumerate([(0, 4275), (4275, 8486), (8486, 12577), (12577, 16961), (16961, 21171), (21171, DUR)])]


def _aud(n=46, total=24118.1):
    ln = total / n
    return [(i * ln, ln, f'{i}. Chapter') for i in range(n)], 0.0, 0.0


def test_download_parts_get_audible_chapters():
    new, why = A.match_chapters(PARTS, DUR, _aud())
    assert new and len(new) == 46, why


def test_named_own_chapters_not_replaced_loosely():
    named = [dict(c, title=t) for c, t in zip(PARTS, ['Purge', 'Meat Nest', 'Medbay', 'Word', 'Escape', 'End'])]
    new, why = A.match_chapters(named, DUR, _aud())
    assert new is None
