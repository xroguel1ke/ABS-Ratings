import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import chapter_audio as CA


def _book(own_title):
    starts = [0.0] + [i * 1200.0 + (i * 37 % 200) for i in range(1, 15)]
    dur = 18000.0
    chs = [(s, (starts[i + 1] if i + 1 < len(starts) else dur) - s, f'{["Arrival", "Departure", "The Road", "Storm"][i % 4]} {i}') for i, s in enumerate(starts)]
    sil = [(s - 2.5 - 0.3, s - 2.5 + 1.2) for s in starts[1:]]
    # the file's own marks: every Audible start (-2.5 s) plus a split in the middle of each chapter (finer download parts)
    own_t = sorted([0.0] + [s - 2.5 for s in starts[1:]] + [s + 600 for s in starts[:-1]])
    sil += [(t - 0.3, t + 1.2) for t in own_t[1:] if all(abs(t - (s - 2.5)) > 5 for s in starts)]
    own = [{'start': t, 'end': (own_t[i + 1] if i + 1 < len(own_t) else dur), 'title': own_title(i)} for i, t in enumerate(own_t)]
    return own, dur, chs, sorted(sil)


def test_numbered_own_marks_take_audible_names():
    own, dur, chs, sil = _book(lambda i: f'{i + 1:03d}')
    new, why = CA.decide_lists(own, dur, (chs, 0.0, 0.0), sil)
    assert new and 'F717' in why, why
    assert [c['title'] for c in new][:3] == [c[2] for c in chs][:3]


def test_named_own_marks_kept():
    own, dur, chs, sil = _book(lambda i: ['Mist', 'Harbour', 'Bells', 'Ashes', 'Lantern'][i % 5] + f' part {i}')
    new, why = CA.decide_lists(own, dur, (chs, 0.0, 0.0), sil)
    assert new is None and 'kept' in why, why
