"""F1251 ('How to Train Your Dragon': an English recording with 'Kapitel 1' ... 'Kapitel 20'): numbers get the word of the book's language; no time moves."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(__file__))
import abs_ratings as A
import chapter_check as CC
import test_behaviour_r74 as R
from test_f1250_proven_editions import run, KEY  # noqa: F401 (the fixture: a real book step)

W = A.other_words1251
L = lambda ts: [{'id': i, 'start': i * 100.0, 'end': (i + 1) * 100.0, 'title': t} for i, t in enumerate(ts)]
AUD = {'asin': 'B0TEST0001', 'narrators_raw': ['Ann Reader'], 'runtime_sec': 300, 'meta_raw': {'language': 'english'}}


def item(ts, lang='English', nar=('Ann Reader',), **k): return {'id': 'w', 'path': '/b/w', 'media': {'duration': 100.0 * len(ts), 'chapters': L(ts), 'metadata': {'title': 'A Book', 'asin': 'B0TEST0001', 'language': lang, 'narrators': list(nar), 'authors': [{'name': 'B. Writer'}], **k}}}


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    for n in ('CH_BOOK1251', 'NARR_LANG801'): monkeypatch.setattr(A, n, {})
    monkeypatch.setattr(A, 'CH_WRITTEN1251', set()); monkeypatch.setattr(A, 'FILLED_NARR', set()); monkeypatch.setattr(A.SN, 'read', lambda a: {}); monkeypatch.setattr(A, 'journal_last', lambda *a: None)


def test_words():
    assert W(['Kapitel 1', 'KAPITEL 02', '3. Kapitel', 'Kapitel 4 - Teil 2', 'Teil 5'], 'English') == ['Chapter 1', 'Chapter 02', 'Chapter 3', 'Chapter 4 - Part 2', 'Part 5']
    assert W(['Chapter 1', 'Part 2', 'Chapter 3: Part 1'], 'German') == ['Kapitel 1', 'Teil 2', 'Kapitel 3 - Teil 1']
    for ts, l in ((['Prologue', 'Chapter 1', 'Opening Credits', '12', 'Track 3'], 'English'), (['Vorspann', 'Kapitel 1', 'Teil 2'], 'German')): assert W(ts, l) == ts
    assert W(['The Wolf', 'Kapitel 2', 'Track 3'], 'English') == ['The Wolf', 'Chapter 2', 'Track 3']  # names stay


def test_a_name_with_text_in_the_other_language_is_a_doubt():
    for ts in (['Kapitel 1', 'Kapitel 2: Der Wald', 'Kapitel 3'], ['Kapitel 1', 'Wie der alte Mann und das Kind in den Wald gehen und nicht mehr aus ihm kommen']): assert W(ts, 'English') == ts
    assert W(['Chapter 1', 'Chapter 2: The Wood'], 'German') == ['Chapter 1', 'Chapter 2: The Wood']


def lang(it, aud=AUD): A.chapter_book1251('L_w', it, aud); return A.CH_BOOK1251['L_w'][0]


def test_the_language_has_to_be_proven(monkeypatch):
    it = item(['Kapitel 1'] * 3); assert lang(it) == 'English' and lang(it, None) is None and lang(item(['x'], lang=None)) is None and lang(item(['x'], lang='French')) is None
    assert lang(it, {**AUD, 'meta_raw': {'language': 'german'}}) is None and lang(it, {**AUD, 'narrators_raw': ['Bob Other']}) is None and lang(it, {**AUD, 'related_edition': True}) is None and lang(it, {**AUD, 'asin': 'B0OTHER001'}) is None
    monkeypatch.setattr(A, 'FILLED_NARR', {'L_w'}); assert lang(it) == 'English' and lang(it, {**AUD, 'runtime_sec': 900}) is None  # the narrator was copied from Audible
    monkeypatch.setattr(A, 'NARR_LANG801', {A.name_key('Ann Reader'): {'English': 2}}); assert lang(it, None) is None; monkeypatch.setattr(A, 'FILLED_NARR', set()); assert lang(it, None) == 'English'  # a copied name says nothing about the file
    monkeypatch.setattr(A, 'NARR_LANG801', {A.name_key('Ann Reader'): {'English': 5, 'German': 1}}); assert lang(it, None) is None
    monkeypatch.setattr(A.SN, 'read', lambda a: {'w': {'path': '/b/w', 'language': 'en', 'duration': 300}}); assert lang(it, None) == 'English'
    monkeypatch.setattr(A.SN, 'read', lambda a: {'w': {'path': '/b/w', 'language': 'de', 'duration': 300}}); assert lang(it) is None  # heard: German


def test_written_once_with_the_same_times(monkeypatch):
    out = []; monkeypatch.setattr(A, 'journal_change', lambda *a, **k: out.append(a)); monkeypatch.setattr(A, 'undone_before', lambda *a: False); monkeypatch.setattr(A, 'DRY_RUN', True)
    it = item([f'Kapitel {i}' for i in (1, 2, 3)]); lang(it); old = it['media']['chapters']; new = A.clean_chapters1251('w', 'L_w', 'A Book', old)
    assert [c['title'] for c in new] == ['Chapter 1', 'Chapter 2', 'Chapter 3'] and [(c['start'], c['end']) for c in new] == [(c['start'], c['end']) for c in old] and len(out) == 1 and out[0][-1] == A.CH_NAMES1251 or out[0][6] == A.CH_NAMES1251
    assert A.clean_chapters1251('w', 'L_w', 'A Book', new) is new and len(out) == 1
    assert A.abs_set_chapters('w', 'L_w', 'A Book', old, new, 'audible_chapters') is None and len(out) == 1  # the same list from elsewhere: nothing to write
    assert A.abs_set_chapters('w', 'L_w', 'A Book', old, new, 'manual') and out[-1][5][0]['title'] == 'Kapitel 1'  # yours stays


def test_the_chapter_check_does_it(monkeypatch, tmp_path):
    got = {}; real = CC.main
    def main():
        monkeypatch.setattr(A, 'clean_chapters1251', lambda iid, key, t, c: got.setdefault(key, A.chapter_names1251(key, c))); monkeypatch.setattr(A, 'chapter_lang1251', lambda *a, **k: 'English'); return real()
    monkeypatch.setattr(CC, 'main', main); ts = [f'Kapitel {i + 1}' for i in range(5)]
    b = R._book('w', L(ts), asin='B0TEST'); n = R._book('n', L(ts), asin=None); k = R._book('k', L(ts), asin='B0TEST', tags=['lock_chapters']); R._run(monkeypatch, [b, n, k], decide=(None, "Audible's chapters do not line up"))
    assert {i: c[0]['title'] for i, c in got.items()} == {'L_w': 'Chapter 1', 'L_n': 'Chapter 1'}


def test_the_book_step_does_it_too(run, monkeypatch):  # noqa: F811
    out = []; real = A.abs_set_chapters; monkeypatch.setattr(A, 'abs_set_chapters', lambda iid, key, t, new, old, src: (out.append((src, [c['title'] for c in new])), real(iid, key, t, new, old, src))[1])
    monkeypatch.setattr(A, 'undone_before', lambda *a: False); monkeypatch.setattr(A.SN, 'read', lambda a: {})
    run.item['media']['chapters'] = [{'start': i * 3912.0, 'end': (i + 1) * 3912.0, 'title': f'Kapitel {i + 1}'} for i in range(5)]
    run(dry=True); assert out == []  # nothing proves the language: no ASIN
    run.put(); run(dry=True); assert out == [(A.CH_NAMES1251, [f'Chapter {i + 1}' for i in range(5)])]
    run.item['media']['tags'] = ['lock_chapters']; run(dry=True); assert len(out) == 1


def test_cleaned_names_do_not_hide_whose_list_it_is(monkeypatch):
    """The scan leaves the list from the e-book's text / of the chapter check alone (its source in the journal); a list you set stays yours for text_chapters.hand_set."""
    import text_chapters as TC
    out = []; monkeypatch.setattr(A, 'journal_change', lambda *a, **k: out.append((a, k))); monkeypatch.setattr(A, 'undone_before', lambda *a: False); monkeypatch.setattr(A, 'DRY_RUN', True)
    it = item([f'Kapitel {i}' for i in range(1, 6)]); lang(it); old = it['media']['chapters']
    def clean(last): out.clear(); A.CH_WRITTEN1251.clear(); monkeypatch.setattr(A, 'journal_last', lambda *a: last); new = A.clean_chapters1251('w', 'L_w', 'A Book', old); e = {'source': out[0][0][6], 'old': old, 'new': new, **out[0][1]['extra']}; monkeypatch.setattr(A, 'journal_last', lambda *a: e); return new, e
    for src in ('text_chapters', 'chapter_check'):
        new, e = clean({'source': src, 'new': old}); assert A.chapter_source1251('L_w') == src and A.text_list1150('L_w', new) == (src == 'text_chapters') and not TC.hand_set(it, new, e)
    for last in (None, {'source': 'text_chapters', 'new': L(['x'] * 5)}):  # no list of ours before
        new, e = clean(last); assert A.chapter_source1251('L_w') == '' and not A.text_list1150('L_w', new) and TC.hand_set(it, new, e)
    it['media']['audioFiles'] = [{'index': 1, 'duration': 500.0, 'chapters': old}]; assert not TC.hand_set(it, new, e)  # the file's own marks


def test_an_undone_list_stays_undone_under_the_new_names(monkeypatch):
    it = item([f'Kapitel {i}' for i in (1, 2, 3)]); lang(it); raw = it['media']['chapters']; other = [dict(c, start=c['start'] + 9) for c in raw[1:]]
    monkeypatch.setattr(A, '_UNDONE_VAL', {('L_w', 'chapters_v'): {A._undo_sig('chapters', raw)}}); monkeypatch.setattr(A, 'journal_change', lambda *a, **k: None); monkeypatch.setattr(A, 'DRY_RUN', True)
    assert A.abs_set_chapters('w', 'L_w', 'A Book', raw, other, 'audible_chapters') is None and A.abs_set_chapters('w', 'L_w', 'A Book', other, raw, 'audible_chapters')


def test_the_chapter_check_knows_the_narrators_languages(monkeypatch):
    seen = []; monkeypatch.setattr(A, 'chapter_lang1251', lambda *a, **k: seen.append({k_: dict(v) for k_, v in A.NARR_LANG801.items()}))
    b = R._book('w', L(['Kapitel 1'] * 3), asin='B0TEST'); b['media']['metadata'].update(narratorName='Ann Reader', language='English'); R._run(monkeypatch, [b], decide=(None, 'x'))
    assert seen and seen[0] == {A.name_key('Ann Reader'): {'English': 1}}
