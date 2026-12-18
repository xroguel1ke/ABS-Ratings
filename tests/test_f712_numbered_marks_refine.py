import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import abs_ratings as A

DUR = 36000.0
OWN = [{'id': i, 'start': i * 1200.0, 'end': min(DUR, (i + 1) * 1200.0), 'title': f'Chapter {i + 1}'} for i in range(30)]


def _aud(names=True, n=33, total=DUR - 20):
    ln = total / n
    words = ['Purge', 'Meat Nest', 'Medbay', 'Word', 'Escape', 'Hunt', 'Ashes', 'Dawn', 'River', 'Storm', 'Gate']
    return [(i * ln, ln, (f'{i}. {words[i % 11]} {i // 11}' if names else f'Chapter {i}')) for i in range(n)], 0.0, 0.0


def test_numbered_marks_take_named_audible_list():
    new, why = A.match_chapters(OWN, DUR, _aud())
    assert new and len(new) == 33 and why.startswith("the file's marks are only numbers"), why
    assert A.RE_REFINE_WHY712.match(why)


def test_numbered_audible_list_not_taken_loosely():
    new, why = A.match_chapters(OWN, DUR, _aud(names=False))
    assert not (why or '').startswith("the file's marks are only numbers")


def test_too_far_off_not_taken():
    new, why = A.match_chapters(OWN, DUR, _aud(total=DUR - 200))
    assert new is None


def test_refine_file_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(A, 'CHAPTER_REFINE_FILE', str(tmp_path / 'cache' / 'chapter_refine.json'))
    monkeypatch.setattr(A, 'DRY_RUN', False)
    A.refine_update712(add={'L_x': 'the file has no chapters, length within 60 s'})
    assert 'L_x' in A.refine_load712()
    A.refine_update712(drop=['L_x'])
    assert A.refine_load712() == {}


def test_wiring():
    src = open(os.path.join(os.path.dirname(__file__), '..', 'abs_ratings.py'), encoding='utf-8').read()
    cc = open(os.path.join(os.path.dirname(__file__), '..', 'chapter_check.py'), encoding='utf-8').read()
    wc = open(os.path.join(os.path.dirname(__file__), '..', 'webui', 'core.py'), encoding='utf-8').read()
    assert 'refine_update712(add={key: why_c})' in src
    assert "if what == 'ok' and key in refine_:" in cc and 'A.refine_update712(drop=[key])' in cc
    assert "'chapter_refine.json'" in wc
