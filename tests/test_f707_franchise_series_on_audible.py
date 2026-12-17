import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import abs_ratings as A


def _run(monkeypatch, cur, aud):
    monkeypatch.setattr(A, 'hc_series_verified665', lambda *a, **k: False)
    return A.audible_series666(cur, aud, 'The Krytos Trap', ['Michael A. Stackpole'], 'lib', 'key')


def test_krytos_trap_same_sub_series(monkeypatch):
    drop, review = _run(monkeypatch, [{'name': 'Star Wars Legends - X-Wing', 'sequence': '3'}], ['Star Wars: X-Wing - Legends'])
    assert drop == [] and review == []


def test_other_sub_series_still_reviewed(monkeypatch):
    drop, review = _run(monkeypatch, [{'name': 'Star Wars Legends - Rogue Planet', 'sequence': '3'}], ['Star Wars: X-Wing - Legends'])
    assert drop == [] and review == [{'name': 'Star Wars Legends - Rogue Planet', 'sequence': '3'}]


def test_non_franchise_unchanged(monkeypatch):
    drop, review = _run(monkeypatch, [{'name': 'Beastborne', 'sequence': '4'}], ['Something Else'])
    assert review == [{'name': 'Beastborne', 'sequence': '4'}]
