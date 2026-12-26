"""F2280: what the next full run would ask once more about a new e-book is asked at the end of its first run, for the new books alone."""
import os, sys, time
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E


def eb(i, **m): return {'id': i, 'path': f'/b/ebooks/A B/{i}', 'updatedAt': 1, 'media': {'tags': [], 'coverPath': '/metadata/x', 'metadata': {'title': i, 'authorName': 'A B', 'language': 'English', 'publisher': '', 'isbn': '', 'subtitle': '', 'description': '', 'seriesName': '', **m}}}


@pytest.fixture
def w(monkeypatch, tmp_path):
    class W: pass
    W = W(); mp = W.mp = monkeypatch; E.A = A; W.log, W.its, W.st = [], {}, {}
    mp.setattr(A, 'SCRIPT_DIR', str(tmp_path)); mp.setattr(A, 'LIBRARY_IDS', ['A']); mp.setattr(A, 'HARDCOVER_ENABLED', True); mp.setattr(A, 'HC_STATE', {'disabled': None}); mp.setattr(E, '_HCF760', {'failed': False}); mp.setattr(E, '_COVERLIST763', {'d': {}, 'changed': False, 'wait': set()})
    mp.setattr(E, 'items', lambda l: list(W.its.values()) if l == 'E' else [])
    mp.setattr(E, 'isbn_pub_step755', lambda l, i, dry, st, *a: W.log.append(('isbn', i['id'])) or True); mp.setattr(E, 'hc_step', lambda l, i, st: W.log.append(('hc', i))); mp.setattr(E, 'twin_step', lambda l, i, *a: W.log.append(('twin', i['id'])))
    mp.setattr(E, 'cover_check763', lambda l, i, *a: W.log.append(('cover', i['id']))); mp.setattr(E, 'plan_links', dict); mp.setattr(E, 'load_year_journal', dict)
    mp.setattr(E, 'sibling_pass849', lambda eb, au, state, dry, st, only: W.log.append(('sib', sorted(only))) or []); mp.setattr(E.CT, 'look', lambda rows, listed, state, dry, only, seconds: W.log.append(('look', [i['id'] for _, i in rows])) or {})
    mp.setattr(A, 'abs_update', lambda i, k, t, up, old, src: W.log.append((src, i, up)) or True); mp.setattr(E, 'full', lambda i: W.its[i])
    def add(i, **m): W.its[i] = eb(i, **m); W.st[i] = {'t': 5, 'iv': E.ISBN_VERSION755}
    W.add = add; W.go = lambda *ids, dry=False: (W.log.clear(), E.last_look2280([('E', W.its[i]) for i in ids], ['E'], W.st, set(), dry, {}), list(W.log))[2]; return W


def test_only_the_new_books_and_only_once(w):
    for i in ('new', 'old'): w.add(i, isbn='978-0-345-52300-6', subtitle='A Dune Novel 3')
    assert w.go('new') == [('sib', ['new']), ('isbn_form2232', 'new', {'isbn': '9780345523006'}), ('isbn', 'new'), ('look', ['new'])]
    assert w.st['new']['iv'] == E.ISBN_VERSION755 and w.st['new']['ib'] and 'ib' not in w.st['old']
    assert w.go('new') == [('sib', ['new']), ('look', ['new'])]   # and the full run finds nothing due either
    assert E.isbn_due2280([('E', w.its['new'])], w.st, set(), False) == []


def test_a_wrong_match_is_searched_again_at_once(w):
    w.add('new'); w.mp.setattr(E, 'sibling_pass849', lambda *a, only: [('E', w.its['new'])]); assert w.go('new')[:2] == [('hc', 'new'), ('isbn', 'new')] and w.st['new']['hv'] == E.HC_VERSION740


def test_a_refused_author_and_a_bad_cover(w):
    w.add('new'); w.mp.setattr(E, 'author_due990', lambda rows, st, f: rows); w.mp.setattr(E.CT, 'look', lambda *a, **k: {'E_new': {'code': 'WRONG'}}); got = w.go('new'); assert ('hc', 'new') in got and ('cover', 'new') in got


def test_a_failed_part_stops_no_other_one_and_without_hardcover_nobody_is_asked(w):
    w.add('new', isbn='978-0-345-52300-6'); w.mp.setattr(E, 'sibling_pass849', lambda *a, **k: 1 / 0); assert ('look', ['new']) in w.go('new')
    w.add('new', subtitle='A Dune Novel 3'); w.mp.setattr(A, 'HC_STATE', {'disabled': 'x'}); assert w.go('new') == [('look', ['new'])] and 'ib' not in w.st['new']


def test_a_book_with_a_wrong_file_or_not_finished_is_left_out(w):
    w.add('new', isbn='978-0-345-52300-6'); w.st['new'] = {}; assert w.go('new') == [('sib', ['new']), ('look', [])]
