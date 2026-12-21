"""F769 (user 2026-12-21): audiobooks and e-books choose the same author spelling; only the library's own spellings are renamed."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', tempfile.mkdtemp())
import abs_series as S  # noqa: E402


def rec(*names): return [{'authors': [n], 'series': [], 'title': 't', 'narrators': [], 'id': i} for i, n in enumerate(names)]


def test_seed_decides_and_only_own_names_change():
    fx = S.find_author_fixes(rec('Casualfarmer', 'Casualfarmer'), seed={'CasualFarmer': 12})[0]
    assert fx == {'Casualfarmer': 'CasualFarmer'}
    assert S.find_author_fixes(rec('CasualFarmer'), seed={'Casualfarmer': 3})[0] == {}                       # nothing of this library to rename
    assert S.find_author_fixes(rec('Daphne Du Maurier', 'Daphne Du Maurier'), seed={'Daphne du Maurier': 4})[0] == {'Daphne Du Maurier': 'Daphne du Maurier'}
    assert S.find_author_fixes(rec('Pirateaba', 'Pirateaba'), seed={'pirateaba': 1})[0] == {}
    assert S.find_author_fixes(rec('A B'), seed={'C D': 9})[0] == {} and S.find_author_fixes(rec('A B'))[0] == {}


def test_both_sides_agree():
    audio, ebook = rec(*['Thefirstdefier'] * 17), rec(*['TheFirstDefier'] * 16)
    a = S.find_author_fixes(audio, seed={'TheFirstDefier': 8})[0]; e = S.find_author_fixes(ebook, seed={'Thefirstdefier': 34})[0]
    assert a == {'Thefirstdefier': 'TheFirstDefier'} and e == {}                                            # the inner capitals win on both sides
