"""F909 / F910 review: a corrected narrator is the same person as Audible's misspelling in every comparison; real second names and held names stay."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_series as S, abs_ratings as A, ebook_meta as E
E.A = A
T, R = 'Jonanthan Davis', 'Jonathan Davis'


@pytest.fixture(autouse=True)
def _clean(monkeypatch): monkeypatch.setattr(S, 'NAME_TYPO909', {})


def test_only_narrator_still_same_recording():
    aud = {'runtime_sec': 36000, 'narrators_raw': [T]}
    assert not A.same_recording(36000, [R], aud)
    S.set_typos909(S.spellings790({'narrators': {R: 47, T: 1}, 'publisher': {}}))
    assert A.same_recording(36000, [R], aud) and A.same_recording(36000, [T], aud) and A.same_recording_loose(36000, [R], aud) and A.narr_keys([T]) == A.narr_keys([R])
    assert A.narr_respell([R], [T]) is None and not A.foreign_recording882(30000, [R], aud)   # no 'change' logged in every run
    assert not A.same_recording(36000, ['Jonathan Keeble'], aud)


def test_real_second_names_stay():
    for a, b in (('Nathalie Moore', 'Natalie Moore'), ('Elisabeth Moore', 'Elizabeth Moore'), ('Danielle Moore', 'Daniele Moore'), ('Nicolas Moore', 'Nicholas Moore'), ('Stephan Moore', 'Stephen Moore')):
        assert not S.name_typos909({a: 1, b: 30}), a
    assert S.name_typos909({'Micheal Moore': 1, 'Michael Moore': 30}) and not S.name_typos909({'Micheal Moore': 1, 'Michael Moore': 30, 'Micheal Jones': 4})


def test_map_gives_up_a_real_person():
    m = S.spellings790({'narrators': {R: 47, T: 1}})
    assert S.spellings790({'narrators': {R: 4}}, m) == m and S.spellings790({'narrators': {R: 4, T: 1}}, m) == m
    assert S.spellings790({'narrators': {R: 47, T: 2}}, m) == {'narrators': {}} and S.spellings790({'narrators': {'X Y': 1}}, m) == {'narrators': {}}


@pytest.mark.parametrize('how', ['', 'lock_narrators', 'manual'])
def test_pass_held_name(monkeypatch, tmp_path, how):
    monkeypatch.setattr(A, 'SPELL790_FILE', str(tmp_path / 's.json')); monkeypatch.setattr(A, '_SPELL790', {'mt': None, 'm': {}}); monkeypatch.setattr(A, 'DRY_RUN', False)
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {'L_t': {'narrators': {'value': T}}} if how == 'manual' else {})
    it = lambda i, n, tags=(): ('L', {'id': i, 'media': {'tags': list(tags), 'metadata': {'title': 'B', 'narratorName': n}}})
    stock = [it(str(i), R) for i in range(12)] + [it('t', T, [how] if how.startswith('lock') else [])]
    monkeypatch.setattr(E, 'full', lambda i: {'media': {'tags': [], 'metadata': {'title': 'B', 'narrators': [T]}}})
    got = []; monkeypatch.setattr(A, 'abs_update', lambda *a, **k: got.append(a[3]) or True)
    E.spelling_pass790(stock, {})
    assert got == ([] if how else [{'narrators': [R]}]) and bool(A.spell_map790()['narrators']) == (not how) and bool(S.NAME_TYPO909) == (not how)


def test_f910_bundle():
    t = 'Seventh Son and Red Prophet: The First Two Volumes of The Tales of Alvin Maker'
    f = lambda hc: A.hc_series_verified665('Tales of Alvin Maker', 'Seventh Son and Red Prophet', ['X Y'], 'L910', 'k', A.hc_own910(hc))
    assert not f({'title': t, 'range': '1-2'}) and f({'title': t, 'range': '1'}) and f({'title': t}) and not f({})
