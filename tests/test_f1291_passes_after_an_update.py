"""F1291: a run over the library makes the passes over all books although no e-book is due - after an update of the program and once a day."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import abs_ratings as A, ebook_content as C, ebook_meta as E
from test_f828_review_package13 import _World, _it, _state


@pytest.fixture
def w(monkeypatch, tmp_path):
    x = _it('a', 'Book a', 'Jane Doe'); x[1]['media']['metadata'].update(language='English', genres=['Fantasy'], publishedYear='2000')
    W = _World(monkeypatch, tmp_path, [x], {}); _state(tmp_path, 'a'); monkeypatch.setattr(A, 'ONLY_ITEMS', None); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(C, 'MODE', 'off'); monkeypatch.setattr(C, 'night', lambda now=None: False); monkeypatch.setattr(E, '_PROGRAM1291', {'fp': 'one'})
    ran = []; monkeypatch.setattr(E, 'own_titles852', lambda *a: ran.append(1)); monkeypatch.setattr(E, 'text_due829', lambda *a: False); monkeypatch.setattr(E, 'twins_waiting1092', lambda *a: False); monkeypatch.setattr(E, 'texts_pass940', lambda *a, **k: None)
    W.ran = lambda **k: (ran.clear(), W.run(**k))[0] or len(ran); W.note = lambda: A.rw_json(str(tmp_path / E.PASSES1291)); W.age = lambda h: A.rw_json(str(tmp_path / E.PASSES1291), {**W.note(), 't': int(time.time() - h * 3600)}); W.mp = monkeypatch; return W


def test_after_an_update_once(w):
    assert w.ran() == 1 and w.note()['fp'] == 'one' and w.ran() == 0; w.mp.setitem(E._PROGRAM1291, 'fp', 'two'); assert w.ran() == 1 and w.note()['fp'] == 'two' and w.ran() == 0


def test_not_in_quick_mode_nor_after_an_import(w):
    assert w.ran(new_only=True) == 0; w.mp.setattr(A, 'ONLY_ITEMS', ['L_a']); assert w.ran() == 0 and not w.note(); w.mp.setattr(A, 'ONLY_ITEMS', None); assert w.ran() == 1


def test_a_test_run_shows_them_and_notes_nothing(w): assert w.ran(dry=True) == 1 and not w.note() and w.ran() == 1


def test_an_interrupted_run_or_a_failed_pass_repeats_them(w):
    w.mp.setattr(E, 'litrpg_pass846', lambda *a: (_ for _ in ()).throw(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt): w.ran()
    assert not w.note(); w.mp.setattr(E, 'litrpg_pass846', lambda *a: 1 / 0); assert w.ran() == 1 and not w.note(); w.mp.setattr(E, 'litrpg_pass846', lambda *a: None); assert w.ran() == 1 and w.ran() == 0


def test_once_a_day(w):
    w.ran(); w.age(23); assert w.ran() == 0; w.age(25); assert w.ran() == 1 and w.ran() == 0
    w.mp.setattr(C, 'night', lambda now=None: True); assert w.ran() == 0; w.age(3); assert w.ran() == 0; w.age(5); assert w.ran() == 1            # every night, also after a run in the evening
    A.rw_json(str(w.tmp / E.PASSES1291), {'fp': 'one', 't': 'x'}); assert w.ran() == 1 and w.ran() == 0


def test_the_fingerprint(monkeypatch, tmp_path, caplog):
    fp = lambda: (monkeypatch.setattr(E, '_PROGRAM1291', {}), E.program1291())[1]
    a = fp(); assert len(a) == 16 and fp() == a; monkeypatch.setattr(E, '__file__', str(tmp_path / 'ebook_meta.py'))
    (tmp_path / 'a.py').write_text('1'); (tmp_path / 'cover_refused.json').write_text('{}'); b = fp(); (tmp_path / 'ebook_state.json').write_text('{}'); assert fp() == b            # state files may lie beside the program
    (tmp_path / 'a.py').write_text('2'); c = fp(); assert c != b; (tmp_path / 'cover_refused.json').write_text('{"x": 1}'); assert fp() not in (b, c)
    monkeypatch.setattr(E.os, 'listdir', lambda d: (_ for _ in ()).throw(PermissionError('x'))); assert fp() == '' and E.program1291() == '' and sum('not readable' in r.getMessage() for r in caplog.records) == 1


def test_not_readable_counts_as_unchanged(w): w.ran(); w.mp.setitem(E._PROGRAM1291, 'fp', ''); assert w.ran() == 0


def test_every_shipped_rule_list_is_in_it():
    names = [x for l in open('Dockerfile') if l.startswith('COPY') for x in l.split() if x.endswith('.json')]; assert names == ['cover_refused.json']
