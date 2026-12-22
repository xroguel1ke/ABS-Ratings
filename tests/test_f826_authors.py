import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A
LIST = ', '.join(f'Person {c}{c.lower()}' for c in 'ABCDEFGH')


def _it(i, title, au): return ('L', {'id': i, 'media': {'metadata': {'title': title, 'authorName': au}}})


def test_names():
    for a, b in (('Critchley, Simon; ', 'Simon Critchley'), ('Sanders, E. P.', 'E. P. Sanders'), ('Peter Singer', 'Peter Singer'), ('Christopher;taylor, C. C. W. Taylor', ''), ('Oxford', ''), ('A, B, C', '')):
        assert E.person826(a) == b, a


def test_which_items():
    same = [_it(str(n), t, LIST) for n, t in enumerate(('Marx', 'Hume', 'Paul'))]
    assert len(E.series_authors826(same)) == 3 and not E.series_authors826(same[:2])
    assert not E.series_authors826([_it('1', 'Unfettered', LIST), _it('2', 'Unfettered', LIST), _it('3', 'Unfettered', LIST)])
    assert not E.series_authors826([_it(str(n), t, 'A B, C D') for n, t in enumerate(('X', 'Y', 'Z'))])


def test_step(monkeypatch):
    al = [_it('1', 'Marx', LIST), _it('2', 'Hume', LIST), _it('3', 'Socrates', LIST)]; wrote, rev = [], []
    opf = {'1': ['Singer, Peter'], '2': ['Alfred Ayer'], '3': ['Christopher;taylor, C. C. W. Taylor']}
    monkeypatch.setattr(E, 'read_opf731', lambda i: i); monkeypatch.setattr(E, 'parse_opf731', lambda i: {'authors': opf[i]})
    monkeypatch.setattr(E, 'full', lambda i: {'media': {'tags': ['lock_authors'] if i == '2' else [], 'metadata': {'title': i, 'authors': []}}})
    monkeypatch.setattr(E, 'review758', lambda k, kind, r, t=None: rev.append((k, bool(r)))); monkeypatch.setattr(A, 'DRY_RUN', False)
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: wrote.append((i, up)) or True)
    st = {}; E.own_authors826(al, False, st)
    assert wrote == [('1', {'authors': [{'name': 'Peter Singer'}]})] and rev == [('L_1', False), ('L_3', True)] and st == {'authors826': 1}
    assert al[0][1]['media']['metadata']['authorName'] == 'Peter Singer'
