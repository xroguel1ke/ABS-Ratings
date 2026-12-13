"""F665b (live 2026-12-13, 1984): the Simon Prebble file (686 min) was replaced IN PLACE by another recording (738 min). Folder and ABS still
name Prebble, the ASIN B004PLVY78 is his 686 min listing with 0 ratings -> it stayed 'no ratings yet' and another edition's ratings could
come in. Now: a changed file length (source_state 'file_min') + an ASIN >10 min off the new file = strict search for THIS recording
(runtime ±2 min, narrator from the file tags only) and no other-edition ratings. User rule for every book: never the ratings of another
narrator's recording - an other-edition candidate needs a SHARED narrator (no narrator on either side = not used)."""
import logging, os, sys, tempfile
os.environ['CONFIG_DIR'] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import abs_ratings as A
import test_shadow_p1 as P1
from test_shadow_p1 import run_book, _product

REL = 'George Orwell/1984 {Simon Prebble}'
META = {'title': '1984', 'authors': [{'name': 'George Orwell'}], 'narrators': ['Simon Prebble'], 'asin': 'B004PLVY78'}


class _Logs(logging.Handler):
    def __init__(self): super().__init__(); self.lines = []
    def emit(self, r): self.lines.append(r.getMessage())


def _run(file_min_before, related=None, minutes=738, narrators=('Simon Prebble',), meta=META):
    """One 1984 step; find_missing_asin is replaced by a probe that records how it was called and leaves `related` as the search's
    other-edition candidate. Returns (search calls, log lines)."""
    p = _product('B004PLVY78', '1984', ['George Orwell'], list(narrators), 686)
    key = f"L_p1-{P1._N[0] + 1}"
    calls, h, lg = [], _Logs(), logging.getLogger()
    orig_f, orig_s = A.find_missing_asin, A.find_missing_asin_via_series

    def probe(*a, **k):
        calls.append({'strict': k.get('strict'), 'narrators': list(k.get('narrators') or []), 'need_exact': bool(A.SEARCH_CTX.get('need_exact_rt')),
                      'no_related': bool(A.SEARCH_CTX.get('no_related'))})
        A.LAST_SEARCH['related'] = dict(related) if related else None
        return None
    old_lvl = lg.level; lg.addHandler(h); lg.setLevel(logging.INFO)
    A.SOURCE_STATE.clear()
    if file_min_before is not None: A.SOURCE_STATE[key] = {'audible': {'st': 'missing', 'ts': '2026-12-01T00:00:00', 'misses': 1}, 'file_min': file_min_before}
    try:
        A.find_missing_asin = probe; A.find_missing_asin_via_series = lambda *a, **k: None
        run_book(REL, meta, p, new=False, minutes=minutes)
    finally:
        A.find_missing_asin, A.find_missing_asin_via_series = orig_f, orig_s
        lg.removeHandler(h); lg.setLevel(old_lvl); A.SOURCE_STATE.clear()
    return calls, h.lines


OTHER = {'asin': 'B0OTHER001', 'title_raw': '1984', 'authors_raw': ['George Orwell'], 'narrators_raw': [], 'count': 900, 'overall': 4.5,
         'runtime_sec': 738 * 60, 'domain': 'www.audible.com', 'page_ok': True, 'meta_raw': {'language': 'english'}}


def test_f665b_swapped_file_strict_search_and_no_other_edition():
    calls, logs = _run(686, related=OTHER)
    assert any('audio file changed since the last check (686 -> 738 min)' in l for l in logs), logs
    assert calls and calls[0]['strict'] and calls[0]['need_exact'] and calls[0]['no_related'], calls
    assert calls[0]['narrators'] == [], calls  # no file-tag narrator: never the stale folder / ABS narrator (Simon Prebble)
    assert not any('Using ratings of another edition' in l for l in logs), logs
    # same guard with a narrator in the file tags: that one is searched
    orig = A.tag_narrators
    A.tag_narrators = lambda item: ['Andrew Wincott']
    try: calls, logs = _run(686, related=dict(OTHER, narrators_raw=['Andrew Wincott']))
    finally: A.tag_narrators = orig
    assert calls[0]['narrators'] == ['Andrew Wincott'], calls
    assert not any('Using ratings of another edition' in l for l in logs), logs  # blocked for a swapped file, even with a shared narrator


def test_f665b_guard_needs_a_changed_length():
    # first check (no file_min yet) and an unchanged length: the old path ('no ratings yet', no search, honest log text)
    for before in (None, 738):
        calls, logs = _run(before)
        assert not calls, (before, calls)
        assert any('no ratings yet. No replacement search; recorded as a miss' in l for l in logs), logs
        assert not any('re-check in' in l for l in logs), logs
    # changed length, but the ASIN still fits the new file (runtime within 10 min): no guard
    calls, logs = _run(700, minutes=690)
    assert not calls and not any('audio file changed' in l for l in logs), logs


def test_f665b_other_edition_needs_a_shared_narrator():
    # no ASIN -> search; its other-edition candidate without narrator is not used (was: used when one side had no narrator)
    calls, logs = _run(None, related=OTHER, meta=dict(META, asin=None))
    assert calls and not calls[0]['no_related'], calls
    assert any('not used: no shared narrator' in l for l in logs), logs
    assert not any('Using ratings of another edition' in l for l in logs), logs
    # a shared narrator: the other edition's ratings are used as before
    calls, logs = _run(None, related=dict(OTHER, narrators_raw=['Simon Prebble']), meta=dict(META, asin=None))
    assert any('Using ratings of another edition' in l for l in logs), logs


def test_ebooks_keep_other_edition_rule():
    """F665b: the shared-narrator rule is for audiobooks only - an e-book (no audio, no narrator) keeps the old behaviour (Iron Gold)."""
    src = open(A.__file__, encoding='utf-8').read()
    assert "(bool(a_narr & c_narr) or SEARCH_CTX.get('no_audio'))" in src
    assert "SEARCH_CTX['no_audio'] = not abs_dur" in src
    assert "(swap_guard_ or (abs_dur and not narr_keys(rel.get('narrators_raw')) & narr_keys(search_narr)))" in src
