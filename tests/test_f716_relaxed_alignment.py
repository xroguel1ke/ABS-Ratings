import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import chapter_audio as CA


def _book(hit_share, seed=7, off=10.0):
    rnd = random.Random(seed)
    starts = [0.0] + [i * 1200.0 + rnd.uniform(-200, 200) for i in range(1, 20)]
    chs = [(s, (starts[i + 1] if i + 1 < len(starts) else 24000.0) - s, f'{i}. Name {i}') for i, s in enumerate(starts)]
    dur = 24000.0 + off
    inner = starts[1:]
    keep = set(rnd.sample(range(len(inner)), int(round(hit_share * len(inner)))))
    sil = [(s + off - 0.3, s + off + 1.2) for i, s in enumerate(inner) if i in keep]
    sil += [(t, t + 0.8) for t in (rnd.uniform(30, dur - 30) for _ in range(60))]  # speech pauses elsewhere
    return chs, dur, sorted(sil)


def test_strict_misses_relaxed_finds():
    chs, dur, sil = _book(0.68)
    assert not CA.silence_align(chs, dur, sil)  # the 80 % rule alone
    new, why = CA.decide_lists([], dur, (chs, 0.0, 0.0), sil)
    assert new and 'F716' in why, why
    assert abs(new[5]['start'] - (chs[5][0] + 10.0)) <= 1.5  # a start without a pause follows the offset too


def test_too_few_hits_stay_unaligned():
    chs, dur, sil = _book(0.3)
    new, why = CA.decide_lists([], dur, (chs, 0.0, 0.0), sil)
    assert new is None, why
