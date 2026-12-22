import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E


def test_stragglers(monkeypatch):
    monkeypatch.setattr(E, 'A', A); B = lambda t, s: ('E', {'id': t, 'media': {'metadata': {'title': t, 'seriesName': s}}}); al = {'E': {'A Jack Ryan Novel': 'Jack Ryan', 'Emily Wilde': 'Emily Wilde Series'}}
    jr = [B(f'T{i}', f'Jack Ryan #{i}') for i in (1, 2, 3)]; r = B('Rules', 'A Jack Ryan Novel #27')
    assert E.stragglers891([*jr, r], al) == {('E', 'a jack ryan novel'): 'Jack Ryan'} and not E.stragglers891([*jr[:2], r], al)
    assert not E.stragglers891([*jr, B('Rules', 'A Jack Ryan Novel #2')], al)  # another title holds the number
    assert not E.stragglers891([B(f'W{i}', f'Emily Wilde #{i}') for i in (1, 2, 3)], al)  # an old entry, the target is nowhere
    assert not E.stragglers891([*jr, r], {'X': al['E']})


def test_not_everybody(monkeypatch):
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, '_UNDONE_VAL', {}); monkeypatch.setattr(A, 'LIB_SERIES_NAMES', {'E': set()})
    B = lambda t, s, a='X Y', tags=(): ('E', {'id': t, 'media': {'tags': list(tags), 'metadata': {'title': t, 'seriesName': s, 'authorName': a}}}); al = {'E': {'A Jack Ryan Novel': 'Jack Ryan', 'Origins': 'Alpha World'}}
    jr = [B(f'T{i}', f'Jack Ryan #{i}') for i in (1, 2, 3)]; aw = [B(f'W{i}', f'Alpha World #{i}') for i in (1, 2, 3)]
    assert E.stragglers891([*jr, B('R', 'A Jack Ryan Novel #27', 'Ward Larsen')], al) and E.stragglers891([*aw, B('O', 'Origins #9')], al)
    assert not E.stragglers891([*aw, B('O', 'Origins #9', 'Somebody Else')], al)  # a new series of somebody else, called like an old alias
    assert not E.stragglers891([*jr, B('R', 'A Jack Ryan Novel #27'), B('S', 'A Jack Ryan Novel #28', tags=['lock_series'])], al)
    monkeypatch.setattr(A, '_UNDONE_VAL', {('E_R', 'series'): {'jack ryan #27'}}); assert not E.stragglers891([*jr, B('R', 'A Jack Ryan Novel #27')], al)
