"""F706: no 'Cozy' mood tag on a book first published before 1980 (Christie's Evil Under the Sun 1941, Poirot's Early Cases 1974)."""
import abs_series as S


def test_cozy_classic():
    assert S.cozy_classic706('1941')
    assert S.cozy_classic706('2010', '1941')
    assert S.cozy_classic706('1974')
    assert not S.cozy_classic706('2020')
    assert not S.cozy_classic706(None)
    src = open('abs_series.py', encoding='utf-8').read()
    assert "if 'Cozy' in new and cozy_classic706(r.get('year')): new.remove('Cozy')" in src
