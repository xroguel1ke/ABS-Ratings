"""F1311: one ISBN on two volumes of a series ('The Book of Lost Tales', Part I and Part II with 9781442027503)."""
import json
import pytest
from test_f924_main_fields import A, AU, E, EB, MF, lib
I, J = '9781442027503', '9781648275289'; HME = 'The History of Middle-Earth'


@pytest.fixture
def two(lib, monkeypatch):
    kept = []; monkeypatch.setattr(E, 'kept_editions1011', lambda: kept); monkeypatch.setattr(A, 'ISBN_OWNERS', {}); monkeypatch.setitem(E._KEEP855, 'path', 'x'); lib.kept = kept
    lib.a = lib.add(AU, 'a', 'The Book of Lost Tales, Part I', ['J.R.R. Tolkien'], [(HME, '1')], isbn=I); lib.b = lib.add(AU, 'b', 'The Book of Lost Tales, Part II', ['J.R.R. Tolkien'], [(HME, '2')], isbn=I)

    def go(only=None, dry=False):
        lib.out.clear(); monkeypatch.setattr(A, 'DRY_RUN', False); post = A.journal_change
        # the real abs_update without a request
        monkeypatch.setattr(A, 'abs_update', lambda iid, k, t, up, em, src, **kw: (up := A.guard867(k, up, em, t, src)) and [post(iid, k, t, f, em.get(f), v, src) for f, v in up.items()] and True)
        st = {}; MF.isbn_volumes1311(A, E, lib.list(EB), lib.list(AU), dry, st, only); return sorted(k for k, f, v in lib.out if f == 'isbn' and v == '')
    lib.go = go; return lib


def test_nothing_proves_it_both_lose_it(two): assert two.go() == [two.a, two.b] and two.go() == [] and MF.STATE[two.a]['ni'] == [I]


def test_review_one_book_with_two_numbers_or_an_omnibus_is_never_touched(two):
    """The counting of a series differs between the e-book and the audiobook, a half recording has its own number, an omnibus stands at number 1."""
    v = lambda x, y, sx, sy: MF.other_volume1311(A, E, (x, ['A B'], sx), (y, ['A B'], sy)) or MF.other_volume1311(A, E, (y, ['A B'], sy), (x, ['A B'], sx)); s = lambda q, n='S': [(n, q)]
    assert not v('The Gunslinger', 'The Gunslinger', s('1'), s('0')) and not v('Prince Caspian', 'Prince Caspian: The Return to Narnia', s('2'), s('4')) and not v('Oathbringer', 'Oathbringer (Part 1 of 2)', s('3'), s('3.1')) and not v('It (1 of 2)', 'It (2 of 2)', [], [])
    assert not v('The Earthsea Quartet', 'The Tombs of Atuan', s('1'), s('2')) and not v('S: The Complete Trilogy', 'S 2', s('1'), s('2')) and not v('S Omnibus', 'Other', s('1'), s('2'))
    assert v('Hell Mode', 'Hell Mode: Volume 2', s('1', 'Hell Mode'), s('2', 'Hell Mode')) and v('Dune', 'Dune Messiah', s('1', 'Dune'), s('2', 'Dune')) and v('X, Vol. 5', 'X, Vol. 11', s('5'), s('11')) and v('The Lost Tales, Part I', 'The Lost Tales, Part II', s('1'), s('2'))


def test_review_both_lists_have_it_and_it_does_not_go_back_and_forth(two):
    """Each filling step knows only its own kind of books: the audiobook of volume 1 and the e-book of volume 2 got it again in every run."""
    two.its.clear(); a = two.add(AU, 'p', 'The Book of Lost Tales, Part I', ['J.R.R. Tolkien'], [(HME, '1')], isbn=I); b = two.add(EB, 'q', 'The Book of Lost Tales, Part II', ['J.R.R. Tolkien'], [(HME, '2')], isbn=I)
    A.HC_CACHE.update({a: {'id': 1}, b: {'id': 2}}); two.kept += [(1, {'isbn_13': I}), (2, {'isbn_13': I})]; assert two.go() == [a, b]
    assert A.guard867(a, {'isbn': I}, two.md(a), None, 'isbn_fill_print') == {} == A.guard867(b, {'isbn': '1442027509'}, two.md(b), None, 'ebook_isbn_pub755') and A.guard867(a, {'isbn': J}, two.md(a), None, 'isbn_fill_print') == {'isbn': J}


def test_review_the_isbn_10_is_the_same_number_and_the_e_book_module_may_be_unbound(two, monkeypatch):
    two.go(); monkeypatch.setattr(E, 'A', None); assert A.guard867(two.a, {'isbn': '1442027509'}, two.md(two.a), None, 'goodreads_isbn') == {} and MF.refused1311(A, two.a, '1-4420-2750-9')


def test_the_edition_list_of_one_volume(two):
    A.HC_CACHE.update({two.a: {'id': 1}, two.b: {'id': 2}}); two.kept += [(2, {'isbn_13': None, 'isbn_10': '1442027509'}), (1, {'isbn_13': '9780345375216'})]
    assert two.go() == [two.a] and two.md(two.b)['isbn'] == I and two.go() == []


def test_both_lists_have_it(two): A.HC_CACHE.update({two.a: {'id': 1}, two.b: {'id': 2}}); two.kept += [(1, {'isbn_13': I}), (2, {'isbn_13': I})]; assert two.go() == [two.a, two.b]


def test_the_number_the_tool_wrote_itself(two):
    """'Mushoku Tensei' 11 (e-book, from Hardcover) and 5 (audiobook, tag of the file; the kept list of volume 5 does not have it)."""
    s = 'Mushoku Tensei: Jobless Reincarnation'; x = two.add(AU, 'v5', f'{s}, Vol. 5', ['Rifujin na Magonote'], [(s, '5')], isbn=J); y = two.add(EB, 'v11', f'{s}, Vol. 11', ['Rifujin na Magonote'], [(s, '11')], isbn=J)
    A.HC_CACHE.update({x: {'id': 5}, y: {'id': 11}}); two.kept.append((5, {'isbn_13': '9781645052289'})); two.last[(y, 'isbn')] = {'source': 'ebook_hc725', 'new': J}; assert two.go() == [two.a, two.b, x]
    two.md(x)['isbn'] = J; two.last[(y, 'isbn')] = {'source': 'goodreads_isbn', 'new': J}; assert two.go() == [x, y]


def test_your_lock_and_your_value(two):
    two.its['a']['media']['tags'] = ['lock_isbn']; assert two.go() == [two.b]
    two.its['a']['media']['tags'] = []; two.md(two.b)['isbn'] = I; MF.STATE.clear(); two.last[(two.b, 'isbn')] = {'source': 'applied:book-1', 'new': I}; assert two.go() == [two.a]
    two.md(two.a)['isbn'] = I; two.last.clear(); MF.STATE.clear(); A._UNDONE_VAL[(two.a, 'isbn')] = {''}; assert two.go() == [two.b]  # you undid the removal


def test_no_two_volumes(two):
    two.its.clear(); f = lambda i, t, s, l=AU, a='J.R.R. Tolkien', **k: two.add(l, i, t, [a], s, isbn=I, **k)
    f('a', 'The Hobbit', [('Middle-Earth', '1')]); f('b', 'The Hobbit', [('Middle-Earth', '1')], EB); f('c', 'Der Hobbit', [('Middle-Earth', '1'), ('Tolkien', '4')]); f('d', 'The Hobbit: Illustrated', []); f('e', 'Middle-Earth Omnibus', [('Middle-Earth', '1-3')])
    assert two.go() == []
    v = lambda x, y, sx=(), sy=(), ax='A B', ay='A B': MF.other_volume1311(A, E, (x, [ax], list(sx)), (y, [ay], list(sy)))
    assert v('X, Part I', 'X, Part II') and v('X Vol. 1', 'X Vol. 2') and v('X, Part One', 'X, Part 2') and not v('X, Part I', 'X, Part One') and not v('X, Part I', 'Y, Part II') and not v('X, Part I', 'X, Part II', ay='C D') and not v('X', 'X 2')
    assert not v('A', 'B', [('S', '1'), ('T', '3')], [('S', '1'), ('T', '4')]) and v('A', 'B', [('S', '1')], [('S', '2')]) and not v('A', 'B', [('S', '1')], [('S', None)]) and not v('A', 'B', [('S', '1')], [('U', '2')])


def test_the_other_edition_of_the_right_volume_keeps_it(two):
    x = two.add(EB, 'x', 'The Book of Lost Tales, Part I', ['J.R.R. Tolkien'], [(HME, '1')], isbn=I); A.HC_CACHE[x] = {'id': 1}; two.kept.append((1, {'isbn_13': I})); assert two.go() == [two.b]


def test_a_new_import_loses_it_the_old_volume_in_the_next_full_run(two):
    assert two.go(only={'b'}) == [two.b] and two.md(two.a)['isbn'] == I and two.go() == [two.a] and two.go() == []
    two.md(two.b)['isbn'] = I; assert two.go() == [two.b]  # a rescan brought the tag of the file back


def test_a_new_import_beside_the_proven_one(two):
    A.HC_CACHE[two.a] = {'id': 1}; two.kept.append((1, {'isbn_13': I})); assert two.go(only={'b'}) == [two.b] and two.go() == [] and two.md(two.a)['isbn'] == I


def test_it_does_not_come_back(two):
    two.go(); g = lambda src, i=I: A.guard867(two.a, {'isbn': i}, two.md(two.a), None, src)
    assert g('goodreads_isbn') == {} and g('isbn_fill_audible', I) == {} and g('isbn_fill_print') == {'isbn': I} and g('goodreads_isbn', J) == {'isbn': J} and MF.refused1311(A, two.a, I) and not MF.refused1311(A, two.a, J)
    s = json.load(open(A.os.path.join(A.SCRIPT_DIR, MF.FILE))); MF.STATE.clear(); MF.load(A); assert MF.STATE[two.a]['ni'] == s[two.a]['ni'] == [I]
    MF.run(A, E, two.list(EB), two.list(AU), False, {}); assert MF.STATE[two.a]['ni'] == [I]


def test_a_test_run_writes_nothing(two): assert two.go(dry=True) == [] and not MF.STATE


def test_a_quick_run_and_the_full_run_call_it(two, monkeypatch):
    ran = []; monkeypatch.setattr(MF, 'isbn_volumes1311', lambda A_, E_, e, a, dry, st, only=None: ran.append(only)); monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', [EB]); monkeypatch.setattr(E, 'items', lambda l_: [x for _, x in two.list(l_)]); monkeypatch.setattr(MF, 'nobody1017', lambda *a: None); monkeypatch.setattr(MF, 'publishers', lambda *a: None)
    MF.new_audio(A, [two.a]); assert ran == [{'a'}] and 'MF.isbn_volumes1311(A, sys.modules' in open(E.__file__, encoding='utf-8').read()
