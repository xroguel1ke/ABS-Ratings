"""F721 (chain swaps 2026-12-19 'The God Delusion' / 'Dawn'): a replaced file's own named chapters on its pauses become the book's list
instead of the old file's numbered parts that ran past its end (which sent the book back to the chain)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f721_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import chapter_check as CC  # noqa: E402

SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'chapter_check.py'), encoding='utf-8').read()
DUR = 10517.0
FCH = [{'start': 0.0, 'end': 42.0, 'title': 'Opening Credits'}, {'start': 42.0, 'end': 282.0, 'title': 'Preface'},
       {'start': 282.0, 'end': 10440.0, 'title': 'Dawn'}, {'start': 10440.0, 'end': 10517.0, 'title': 'End Credits'}]
OLD = [{'start': i * 3600.0, 'end': (i + 1) * 3600.0 + (500 if i == 2 else 0), 'title': f'Dawn - Part 0{i + 1}'} for i in range(3)]
SIL = [(41.5, 43.0), (281.2, 283.0), (10439.5, 10441.0), (5000.0, 5002.0)]


def test_named_file_list_on_pauses_is_taken():
    out = CC.file_own721(FCH, OLD, DUR, SIL)
    assert out and [c['title'] for c in out] == ['Opening Credits', 'Preface', 'Dawn', 'End Credits']
    assert out[-1]['end'] <= DUR


def test_not_taken():
    assert CC.file_own721(FCH, OLD, DUR, [(5000.0, 5002.0)]) is None                       # marks not at pauses
    assert CC.file_own721(FCH[:-1], OLD, DUR, SIL) is None                                # stops 77 s before the end
    nums = [dict(c, title=f'Chapter {i + 1}') for i, c in enumerate(FCH)]
    assert CC.file_own721(nums, OLD, DUR, SIL) is None                                    # only numbers
    assert CC.file_own721([], OLD, DUR, SIL) is None


def test_wired_in():
    assert 'f721_ = file_own721(fch, chs0, dur, sil)' in SRC
    assert "if f721_ and not own_named(chs0) else CA.realign_own(chs0, dur, sil)" in SRC


def test_numbers_only_when_asked():
    nums = [dict(c, title=f'{i + 1:03d} Hoofdstuk {i + 1}') for i, c in enumerate(FCH)]
    out = CC.file_own721(nums, OLD, DUR, SIL, numbers_ok=True, lang='English')
    assert [c['title'] for c in out] == ['Chapter 1', 'Chapter 2', 'Chapter 3', 'Chapter 4']
    assert [c['title'] for c in CC.file_own721(nums, OLD, DUR, SIL, numbers_ok=True, lang='German')][:1] == ['Kapitel 1']
    assert CC.file_own721(nums, OLD, DUR, [(5000.0, 5002.0)], numbers_ok=True) is None   # still: on the pauses
    named = CC.file_own721(FCH, OLD, DUR, SIL, numbers_ok=True)
    assert named[1]['title'] == 'Preface'                                                  # names stay names


def test_numbers_fallback_wired():
    assert 'file_own721(fch, chs0, dur, sil, numbers_ok=True' in SRC
    assert 'CA.on_pause_share(n721_, sil) > sh' in SRC
