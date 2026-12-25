"""F1850: the e-books that were 'right' before F1632 counted words are read once more, last of all: 'nw' and a note, never another verdict, an order or a review entry. All books are made up."""
import json, time
import pytest
import abs_ratings as A, ebook_content as C
from test_f1290_night_pass import n, w, _old, BOX, DAY  # noqa: F401


def _counted(n, count, **k):
    """count old books that are 'right' by all passes, only their words were never counted."""
    _old(n, count, **k); s = n.state()
    for q, e in s['books'].items(): e.update(mv=C.SEVERAL, o=1)
    A.rw_json(str(n.tmp / C.FILE), s)


def E_(n, k='o00'): return n.state()['books'][f'L_{k}']


def test_read_once(n):
    n.go(); _counted(n, 2); n.go(); assert sorted(n.read()) == ['o00', 'o01'] and E_(n)['nw'] > 1000 and E_(n)['v'] == 'right' and 'size' not in E_(n)
    assert n.state()['open'] == {'v': C.work_sig(), 'n': 0}; n.go(); assert not n.read()


def test_only_at_night(n):
    n.go(); _counted(n, 1); n.mp.setattr(C, 'night', lambda now=None: False); n.go(); assert not n.read() and 'nw' not in E_(n)
    n.mp.setattr(C, 'MODE', 'all'); n.go(); assert n.read() == ['o00']                                   # EBOOK_TEXT_NOW


@pytest.mark.parametrize('r', [{'v': 'right', 'why': 'title', 'size': '9 words, the audiobook has 9.0 h: only a part'}, {'v': 'unclear', 'why': '9 words, the audiobook has 9.0 h: only a part', 'kind': 'short'},
                               {'v': 'wrong', 'why': 'file holds 3 books', 'ev': {'several': ['a']}}, {'v': 'unclear', 'why': 'file holds 3 books', 'many': True}], ids=['note', 'weak', 'box', 'many'])
def test_never_more_than_a_note(n, r):
    n.go(); _counted(n, 1); before = n.orders(); f = C.judge; n.mp.setattr(C, 'judge', lambda d, b, l: {'ev': {}, **r} if b['id'] == 'o00' else f(d, b, l)); n.go(); n.go()
    e = E_(n); assert e['v'] == 'right' and e['nw'] and e['size'] == r.get('size', r['why'])[:200] and not {'many', 'why', 'hold', 'kind'} & set(e)
    assert n.orders() == before and not [k for k in n.json('ebook_review.json') if k.startswith('L_o00|')] and not n.state().get('finds') and e['size'] in n.text()


def test_a_box_that_was_right_is_noted_not_ordered(n):
    n.go(); _counted(n, 1, wrong=(0,)); n.go(); n.go(); assert 'o00' not in n.orders() and E_(n)['v'] == 'right' and 'file holds 3 books' in E_(n)['size']


def test_a_digest_needs_no_file(n):
    n.go(); _counted(n, 1); s = n.state(); d = C.read(__import__('io').BytesIO(n.abs.files['o00'])); s['books']['L_o00'].update(dg=C.pack(d)); A.rw_json(str(n.tmp / C.FILE), s)
    n.go(); assert not n.read() and E_(n)['nw'] == d['n']; n.go(); assert 'dg' not in E_(n)                # kept until it was counted, then gone


def test_three_tries_then_never_again(n):
    n.go(); _counted(n, 1); del n.abs.files['o00']; asked = lambda: len([x for x in n.abs.asked if 'o00' in str(x)])
    for i in range(6):
        n.go(); n.go(); s = n.state(); e = s['books']['L_o00']; assert e['v'] == 'right' and 'nw' not in e and e['wf'] == min(i + 1, 3)
        e['ww'] = 0; A.rw_json(str(n.tmp / C.FILE), s)                                                      # a day later


def test_cut_off_text_is_not_counted(n):
    n.go(); _counted(n, 1); f = C.read; n.mp.setattr(C, 'read', lambda x: {**f(x), 'cut': True}); n.go(); e = E_(n); assert 'nw' not in e and e['wf'] == 1 and e['v'] == 'right' and 'size' not in e


def test_last_within_the_budget_of_the_night(n):
    n.go(); _counted(n, 6); n.mp.setattr(C, 'PER_NIGHT', 4); s = n.state(); del s['books']['L_o05']['mv']; A.rw_json(str(n.tmp / C.FILE), s)   # one waits for F1290
    n.go(); r = n.read(); assert len(r) == 5 and r[0] == 'o05' and n.state()['night']['m'] == 1 and n.state()['night']['w'] == 4 and n.state()['open']['full']; n.go(); assert not n.read()
    x = n.its['o04'] if 'o04' not in r else n.its[next(k for k in ('o00', 'o01', 'o02', 'o03', 'o04') if k not in r)]; x.update(size=8888); n.go(); assert n.read() == [x['id']]  # a changed file still has its place in this night


def test_books_with_an_audiobook_first(n):
    n.go(); _counted(n, 4); n.mp.setattr(C.Library, 'hours', lambda s, b: [5.0] if b['id'] in ('o02', 'o03') else []); n.mp.setattr(C, 'PER_NIGHT', 2); n.go(); assert sorted(n.read()) == ['o02', 'o03']


def test_a_new_pass_opens_the_night_job(): assert C.work_sig().endswith(f'.{C.WORDS}') and C.open_work({'open': {'v': f'{C.VERSION}.{C.SEVERAL}.{C.YI.VERSION}.{C.JUDGE}', 'n': 0}}) == (C.MODE == 'auto' and bool(C.PER_NIGHT))


def _other_book(n, count=1):
    """count old 'right' books whose file is another author's book, as certain as at a new import."""
    _counted(n, count); bad = n.its['bad']['media']['metadata']
    for i in range(count): m = n.its[f'o{i:02}']; m['media']['metadata'].update(title='A Quiet Orchard', authorName='Nell Farrow', description=bad['description']); n.abs.files[f'o{i:02}'] = n.abs.files['bad']; m['path'] = f'/data/media/books/ebooks/Nell Farrow/{i:02}/A Quiet Orchard'


def test_another_book_takes_the_way_of_every_find(n):
    n.go(); _other_book(n); n.go(); e = E_(n); assert n.read() == ['o00'] and e['v'] == 'wrong' and e['ver'] == C.VERSION and e['nw'] and 'size' not in e and [x['o'] for x in n.state()['finds']] == ['ordered']
    n.go(); assert not n.read() and 'o00' in n.orders(); a = n.state(); n.go(); assert n.state() == a            # no loop


def test_the_brake_holds_for_them(n):
    n.go(); _other_book(n, 11); n.go('r2'); f = n.state()['finds']; assert sum(x['o'] == 'ordered' for x in f) == C.STOCK_ORDERS and sum(x['o'] == 'noted' for x in f) == 3; n.go('r3'); assert len(n.orders() - {'bad'}) == C.STOCK_ORDERS


def test_a_digest_alone_orders_nothing(n):
    n.go(); _other_book(n); d = C.read(__import__('io').BytesIO(n.abs.files['bad'])); s = n.state(); s['books']['L_o00'].update(dg=C.pack(d)); A.rw_json(str(n.tmp / C.FILE), s); del n.abs.files['o00']
    n.go(); e = E_(n); assert e['v'] == 'right' and e['wf'] == 1 and not n.state().get('finds')


def test_a_failed_verdict_leaves_the_book_right(n):
    n.go(); _other_book(n); f = C.Check.verdict
    def verdict(s, k, d):
        if k == 'L_o00': s.books[k].update(v='wrong'); raise ValueError('x')
        return f(s, k, d)
    n.mp.setattr(C.Check, 'verdict', verdict); n.go(); e = E_(n); assert e['v'] == 'right' and e['nw'] and e['size'] and 'o00' not in n.orders()


def test_a_fault_in_the_book_costs_a_try_not_the_verdict(n):
    n.go(); _counted(n, 1); f = C.Check.book
    def book(s, k):
        if k == 'L_o00' and s.old: raise ValueError('x')
        return f(s, k)
    n.mp.setattr(C.Check, 'book', book); n.go(); e = E_(n); assert e['v'] == 'right' and e['wf'] == 1
