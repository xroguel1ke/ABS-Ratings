"""F2288: the label rules at the end of the book step reach finished audiobooks. F2289: a series lost because it is called like its first volume comes back when Hardcover counts three main volumes."""
import time
import abs_ratings as A, audio_rules as R, ebook_meta as E
from test_f1570_audio_rules import aud, book, one, w  # noqa: F401
NOW = time.time() * 1000


def test_the_buccaneers(w):
    b = dict(title="Pinquickle's Folly", authors='R.A. Salvatore', sub='The Buccaneers', series='DemonWars: The Buccaneers #1')
    assert one(w, added=NOW, **b) == {'subtitle': ''} and one(w, i='o', added=NOW - 400 * 86400000, **b) == {}
    assert one(w, i='l', added=NOW, tags=('lock_subtitle',), **b) == {}


def test_a_real_subtitle_stays(w): assert one(w, title='Dune', sub='The Graphic Story of a Desert', series='Dune #1', added=NOW) == {}


def lost(w, name='Freakonomics', q='1', n=4, title='Freakonomics', src='audible_meta', **hc):
    w.add(book(title=title, authors='Steven D. Levitt')); w.mp.setattr(A, 'HARDCOVER_ENABLED', True); w.mp.setattr(A, 'HC_STATE', {'disabled': None}); w.mp.setattr(A, 'hc_backlog_used', lambda: False); w.mp.setitem(A.HC_CACHE, 'L_a', {'id': 7, **hc})
    w.mp.setattr(A, 'journal_last', lambda k, f: {'source': src, 'old': [{'name': name, 'sequence': q}], 'new': [], 'title': title} if f == 'series' else {}); w.q = []
    w.b = [{'id': 7, 'title': title, 'featured_series': {'position': 1, 'series': {'name': name, 'primary_books_count': n}}}]; w.mp.setattr(A, 'hc_series849', lambda b: (name, 1))
    w.mp.setattr(E, 'hc_ask760', lambda q, v: w.q.append(v['ids']) or ({'books': w.b} if w.b is not None else None)); return w


def test_it_comes_back_and_is_asked_for_once(w):
    lost(w); w.go(); assert w.q == [[7]] and w.log == [('a', {'series': [{'name': 'Freakonomics', 'sequence': '1'}]}, 'series_back2289')]
    w.its['a']['media']['metadata']['seriesName'] = ''; w.go(); assert len(w.q) == 1 and not w.log


def test_two_volumes_another_title_another_rule_are_no_reason(w):
    lost(w, n=2); w.go(); assert w.q and not w.log
    for k in (dict(title='Think Like a Freak'), dict(src='manual'), ): (w.dir if hasattr(w, 'dir') else None); A.rw_json(A.SCRIPT_DIR + '/' + R.BACK2289, {}); lost(w, **k); w.go(); assert not w.q and not w.log


def test_no_answer_asks_again_and_the_share_of_the_stock_is_kept(w):
    lost(w); w.b = None; w.go(); assert w.q and not w.log; w.b = [{'id': 7, 'title': 'Freakonomics', 'featured_series': {'position': 1, 'series': {'name': 'Freakonomics', 'primary_books_count': 4}}}]; w.go(); assert w.log
    A.rw_json(A.SCRIPT_DIR + '/' + R.BACK2289, {}); lost(w); w.mp.setattr(A, 'hc_backlog_used', lambda: True); w.go(); assert not w.q


def test_a_typo_found_before_does_not_come_back(w):
    b = dict(title='War of Secrets', authors='Phil Kelly', folder='Phill Kelly/War of Secrets', asin='B0'); aud(w, authors_raw=['Phill Kelly']); assert one(w, **b) == {'authors': ['Phill Kelly']}
    w.mp.setattr(A, 'journal_last', lambda k, f: {'source': 'author_typo1403', 'old': [{'name': 'Phill Kelly'}], 'new': [{'name': 'Phil Kelly'}]}); w.its.clear(); w.mp.setitem(E._PROGRAM1291, 'fp', 'two'); assert one(w, **b) == {}


def test_abs_did_not_take_it(w):
    lost(w); w.mp.setattr(A, 'abs_update', lambda *a, **k: False); w.go(); assert R.BACK2289 and not (A.rw_json(A.SCRIPT_DIR + '/' + R.BACK2289) or {}).get('L_a')   # an outage: once more in the next run
    w.mp.setattr(A, 'abs_update', lambda *a, written=None, **k: written.update(_undone=True)); w.go(); assert A.rw_json(A.SCRIPT_DIR + '/' + R.BACK2289)['L_a'] == 1   # you took it off
