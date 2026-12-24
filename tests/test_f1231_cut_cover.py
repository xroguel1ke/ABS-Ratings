"""F1231 ('What Stalks the Deep', import 2026-12-23): the picture in the e-book file is cut off, only 'WHA' and 'STA' of the title are left at its right edge."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_f1180_cover_text import CT, A, E, clean, book  # noqa: F401

CUT = [['WHA', 99, 699, 691, 164], ['STA', 97, 718, 915, 171]]
B = book('What Stalks the Deep', 'T. Example')


def test_the_cut_cover_is_bad_and_stays_until_there_is_a_better_one(monkeypatch):
    assert CT.judge(CUT, B) == ('cut', 'WHA / STA') and CT.CODE['cut'] == 'TECH' and 'TECH' in CT.SAME_DESIGN
    monkeypatch.setattr(CT, 'refused', lambda *a: None); monkeypatch.setattr(CT, 'lettering', lambda *a: {'x': CUT}); assert CT.verdict(b'x', B) == ('TECH', 'cut: WHA / STA')
    assert CT.gate({'title': B['t'], 'authorName': 'T. Example', 'language': 'English'}, '', lambda d: False)(b'x')  # and it is never taken from a source
    assert CT.judge(CUT + [['EXAMPLE', 98, 500, 100, 170]], B)[0] == 'cut'  # the author's name may be whole


def test_right_covers():
    j = lambda x, b=B: CT.judge(x, b)
    assert j([['WHAT', 99, 699, 691, 164], ['STALKS', 97, 600, 915, 171]]) is None and j(CUT[:1]) is None                          # whole; one line is no proof
    assert j([[t, c, 300, y, h] for t, c, _, y, h in CUT]) is None and j([[t, c, x, y, 60] for t, c, x, y, _ in CUT]) is None     # not at the edge; small
    assert j(CUT + [['LKS', 95, 300, 960, 60]]) is None and j(CUT + [['DEEP', 98, 500, 400, 150]]) is None                         # the word goes on; a whole word stands there
    assert j([['STARLIGH', 97, 502, 127, 118], ['ENCLAV', 97, 510, 263, 151]], book('Starlight Enclave')) is None                # only the last letters are missing: misread
    assert j([['STA', 97, 718, 691, 171], ['WHA', 99, 699, 915, 164]]) is None and j(CUT, {**B, 'audio': True}) is None
    assert j([['EMONIC', 97, 468, 500, 90], ['REE', 97, 786, 700, 90]], book('Demonic Tree')) is None                              # an ornamented first letter
    assert j([['FACT', 99, 472, 221, 286], ['FUL', 99, 327, 500, 298], ['NESS', 99, 502, 780, 301]], book('Factfulness')) is None
