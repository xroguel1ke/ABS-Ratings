"""F909: a narrator Audible itself misspells."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_series as S


def test_f909_typo_known_and_kept():
    c = {'Jonathan Davis': 47, 'Jonanthan Davis': 1, 'Christina Moore': 12, 'Christine Moore': 1, 'Jon Smith': 20, 'John Smith': 1, 'Jonathan Keeble': 20}
    m = S.spellings790({'narrators': c}); f = lambda *n: S.apply_spellings790({'narrators': list(n)}, m)['narrators']
    assert f('Jonanthan Davis', 'Jessica Almasy') == ['Jonathan Davis', 'Jessica Almasy'] and f('Christine Moore') == ['Christine Moore'] and f('John Smith') == ['John Smith']
    m2 = S.spellings790({'narrators': {'Jonathan Davis': 48}}, m)  # corrected: the next run of Audible's value must not bring it back
    assert S.apply_spellings790({'narrators': ['Jonanthan Davis']}, m2)['narrators'] == ['Jonathan Davis']
    assert not S.name_typos909({'Jonathan Davis': 47, 'Jonanthan Davis': 2})
