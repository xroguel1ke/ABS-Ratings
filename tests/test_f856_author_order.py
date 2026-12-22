"""F856: one author order per series, one spelling per person."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A
W, H = 'Margaret Weis', 'Tracy Hickman'


def P(*rows): return E.author_plan856([(('E' if eb else 'A'), n, au.split(', '), [s] if s else [], fo, eb) for n, (au, s, fo, eb) in enumerate(rows)])


def test_order():
    r = P((f'{W}, {H}', 'D', W, False), (f'{H}, {W}', 'D', W, False), (f'{H}, {W}', 'D', W, True), (f'{W}, {H}', 'D', W, True))
    assert r == {('A', 1): [W, H], ('E', 2): [W, H]}
    assert P((f'{W}, {H}', 'D', 'X', False), (f'{H}, {W}', 'D', 'X', False)) == {}                          # a tie, no folder: nobody knows
    assert P((f'{W}, {H}', 'D', H, False), (f'{W}, {H}', 'D', H, False), (f'{H}, {W}', 'D', H, False)) == {}   # the folder's author leads already
    assert P(*[(f'{W}, {H}', 'D', W, False)] * 3, (f'{H}, {W}', 'D', H, True)) == {('E', 3): [W, H]}
    assert P((f'{W}, {H}', 'D', W, False), (f'{H}, {W}', 'Other', W, False), (W, 'D', W, False)) == {}


def test_spelling():
    assert P(('Michael Sisa', 'L', 'Michael Sisa', True), ('Michael John Sisa', 'L', 'Michael Sisa', True)) == {('E', 1): ['Michael Sisa']}
    assert P(('Richard P. Feynman', '', 'Richard P. Feynman', False), ('Richard Feynman', '', 'Richard P. Feynman', False)) == {('A', 1): ['Richard P. Feynman']}
    assert P(('Jonathan L. Howard', '', 'Jonathan L. Howard', False), ('Jonathan Howard', '', 'Alexander Betts', True)) == {}
    assert P(('Kevin J. Anderson', '', 'Kevin J. Anderson', False), ('Kevin Hearne', '', 'Kevin J. Anderson', False)) == {}


# ---- review of package 22: the pass
import pytest


@pytest.fixture
def lib(monkeypatch):
    B, log = {}, []
    monkeypatch.setattr(A, 'LIBRARY_IDS', ['A']); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'DRY_RUN', False)
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: {'d'}); monkeypatch.setattr(A, 'journal_last', lambda k, f: log.append('journal'))
    def add(l, i, title, au, folder, tags=()):
        B[i] = (l, {'id': i, 'path': f"/data/{'audiobooks' if l == 'A' else 'ebooks'}/{folder}/D/{title}", 'relPath': f'{folder}/D/{title}',
                    'media': {'tags': list(tags), 'metadata': {'title': title, 'authorName': au, 'seriesName': 'D #1', 'authors': [{'name': a} for a in au.split(', ')]}}})
    def write(i, key, title, cur, new, src):
        if i in lib_.fail: raise OSError('down')
        log.append((i, new)); B[i][1]['media']['metadata']['authors'] = [{'name': a} for a in new]; return True
    monkeypatch.setattr(E, 'full', lambda i: __import__('copy').deepcopy(B[i][1])); monkeypatch.setattr(A, 'abs_author_order', write)
    def run(): log.clear(); st = {}; E.author_pass856(list(B.values()), st, False); return [x for x in log if x != 'journal'], st
    lib_ = type('L', (), {'add': staticmethod(add), 'run': staticmethod(run), 'log': log, 'fail': set()}); return lib_


def test_ebook_follows_its_audiobook(lib):
    for n in range(4): lib.add('A', f'a{n}', f'T{n}', f'{W}, {H}', W)
    lib.add('A', 'x', 'X', f'{H}, {W}', H); lib.add('E', 'y', 'X', f'{H}, {W}', H)     # its own folder and order: the audiobook stays ...
    for n in range(4, 8): lib.add('A', f'a{n}', f'T{n}', f'{W}, {H}', W)
    assert lib.run() == ([], {})                                                       # ... so the e-book too (twin_step would copy it back)


def test_locked_audiobook_keeps_the_ebook(lib):
    for n in range(3): lib.add('A', f'a{n}', f'T{n}', f'{W}, {H}', W)
    lib.add('A', 'x', 'X', f'{H}, {W}', W, tags=['lock_authors']); lib.add('E', 'y', 'X', f'{H}, {W}', W)
    assert lib.run() == ([], {})


def test_both_halves_and_one_failure(lib):
    for n in range(3): lib.add('A', f'a{n}', f'T{n}', f'{W}, {H}', W)
    lib.add('E', 'y', 'X', f'{H}, {W}', W); lib.add('A', 'x', 'X', f'{H}, {W}', W); lib.add('A', 'z', 'Z', f'{H}, {W}', W); lib.fail.add('z')
    w, st = lib.run(); assert w == [('x', [W, H]), ('y', [W, H])] and st == {'authors856': 2}   # the audiobook first; a failed write stops no other book
    lib.fail.clear(); assert lib.run()[0] == [('z', [W, H])] and lib.run()[0] == []


def test_undone_values_are_loaded(lib):
    lib.add('A', 'a', 'T', f'{W}, {H}', W); lib.run(); assert 'journal' in lib.log


def test_folder_written_differently():
    a, b = 'Robert A. Heinlein', 'Spider Robinson'                                     # folder_lead659 compares exactly: Audible's first author would come back
    assert P((f'{a}, {b}', 'D', 'Robert Heinlein', False), (f'{b}, {a}', 'D', 'Robert Heinlein', False)) == {}


def test_ad_subtitle():
    assert E.RE_SUB_AD854.fullmatch('The Complete Manga Collection') and not E.RE_SUB_AD854.fullmatch('The Complete Manga Collection of Junji Ito')


def test_audiobooks_written_by_the_ebook_task_are_no_manual_update(monkeypatch):
    done = []
    for n, v in (('OUR_WRITTEN', {'A_old'}), ('LIBRARY_IDS', ['A']), ('DRY_RUN', False), ('rw_json', lambda p, d=None: done.append(os.path.basename(p))),
                 ('refresh_own_fingerprints', lambda: done.append(sorted(A.OUR_WRITTEN)))): monkeypatch.setattr(A, n, v)
    A.keep_own_writes(lambda: A.OUR_WRITTEN.add('E_1')); assert not done                  # e-books only: nothing to do
    def task(): A.OUR_WRITTEN.add('A_1'); raise OSError('stopped half way')
    with pytest.raises(OSError): A.keep_own_writes(task)
    assert done == ['last_written.json', ['A_1']] and A.OUR_WRITTEN == {'A_old', 'A_1', 'E_1'}
