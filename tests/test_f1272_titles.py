"""F1272: blanks in titles, a lost hyphen, two titles of one work."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E


@pytest.fixture(autouse=True)
def mod(monkeypatch): monkeypatch.setattr(E, 'A', A)


def C(t, hc='', ser=()): return E.clean_title879(t, list(ser), ['Ann Quill'], t, hc, lambda: '', 'English')


def test_blanks():
    assert C('Terminus ', 'Terminus ') == 'Terminus' and C('The  Long Way') == 'The Long Way' and C('Terminus') is None


@pytest.mark.parametrize('src, want', [('ebook_hc725', 'Terminus'), ('manual', 'Terminus ')])
def test_no_step_writes_them(monkeypatch, src, want):
    sent = []; monkeypatch.setattr(A, 'DRY_RUN', True); monkeypatch.setattr(A, 'brake922', lambda k, t, ch, s: sent.append({f: n for f, (_, n) in ch.items()}) or True)
    A.abs_update('i', 'l_i', 'x', {'title': 'Terminus '}, {'title': 'Old Name', 'language': 'English'}, src); assert sent == [{'title': want}]
    sent.clear(); assert src == 'manual' or A.abs_update('i', 'l_i', 'x', {'title': 'Terminus '}, {'title': 'Terminus'}, src) and not sent


def test_the_lost_hyphen():
    s = [('The History of Middle-Earth', '12')]
    assert C('The Peoples of Middle Earth', 'The Peoples of Middle-earth', s) == 'The Peoples of Middle-earth' and C('The Peoples of Middle-earth', 'The Peoples of Middle-earth', s) is None
    assert C('Zee Locked In', 'Zee Locked-In', [('Zee', '1')]) is None is C('Wolf Speaker', 'Wolf-Speaker', [('The Immortals', '2')])


def tw(te, ta, se='Conqueror #4', sa=None, hid=7, **k):
    m = {'title': te, 'authorName': 'Conn Quill', 'language': 'English', 'seriesName': se}; am = {**m, 'title': ta, 'seriesName': sa or se, **k}
    A.HC_CACHE['e_x'] = {'id': hid}; E._AUDIO_ITEM834['7'] = ('a', {'id': 'y', 'media': {'metadata': am}}); return bool(E.hc_twin834('e_x', m))


def test_one_work_two_titles(monkeypatch):
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(A, 'HC_CACHE', {}); monkeypatch.setattr(E, '_AUDIO_ITEM834', {}); M = 'He Who Fights with Monsters'
    assert tw('Empire of Silver', 'Khan: Empire of Silver') and tw(f'{M} 1', M, f'{M} #1')
    assert not tw('Empire of Silver', 'Khan: Empire of Silver', sa='Conqueror #5') and not tw(f'{M} 2', M, f'{M} #2', f'{M} #1') and not tw('Empire of Silver', 'Khan: Empire of Silver', hid=8)
    assert not tw('Empire of Silver', 'Khan: Empire of Silver', authorName='Bo Alm') and not tw('Silver', 'Khan: Silver')
