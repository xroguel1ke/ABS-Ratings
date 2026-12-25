"""F1844: an e-book with a publisher no other volume of its series has, its ISBN stands among the numbers of the series' house."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
import main_fields as MF
from test_f1010_publishers import lib  # noqa: F401 (fixture)
E.A = A


def rows(odd, house, n, isbn='97816450511{:02d}', own='9781645051633', extra=()):
    return [('x', own, odd, 'bx', {'S'})] + [(f'v{q}', isbn.format(q), house, f'b{q}', {'S'}) for q in range(n)] + list(extra)


def f(r, voice=()): return {k: v[0] for k, v in MF.odd_houses1844(r, lambda k: voice).items()}


def test_three_witnesses():
    assert f(rows('Seven Seas', 'Mountaindale Press', 4), ['Mountaindale Press']) == {'x': 'Mountaindale Press'}         # Unmapped
    assert f(rows('Hunan Fine Arts Publishing House', 'Yen On', 24)) == {'x': 'Yen On'}                                # Sword Art Online 11: a long series needs no audiobook
    assert not f(rows('Seven Seas', 'Mountaindale Press', 4), ['Podium Audio']) and not f(rows('Seven Seas', 'Mountaindale Press', 4))   # no audiobook of that house
    assert not f(rows('Seven Seas', 'Mountaindale Press', 2), ['Mountaindale Press'])                                  # two volumes are no series


def test_a_real_other_edition_stays():
    v = ['Little, Brown Young Readers']
    assert not f(rows('Hodder', 'Little, Brown and Company', 12, own='9780340999073'), v)                              # its number is not the series' house's
    assert not f(rows('Hodder', 'Little, Brown and Company', 12, own=''), v)
    assert not f(rows('Yen Press', 'Yen On', 24)) and not f(rows('Puffin Books', 'Viking', 12), ['Viking'])            # one group
    assert not f(rows('Hodder', 'Tor Books', 12, extra=[('o', '9781645051199', 'Hodder', 'bo', {'T'})]))               # the numbers are the present house's, too
    assert not f([*rows('Hodder', 'Tor Books', 6), ('p', '9780000000001', 'Hodder', 'bp', {'S'}), ('q', '', 'Orbit', 'bq', {'S'})], ['Tor Books'])   # twice in the series


def test_two_odd_ones_do_not_shield_each_other():
    r = rows('Cambridge University Press', 'Baen Books', 13, isbn='97816000000{:02d}') + [('y', '9781645051640', 'David Weber', 'by', {'S'}), ('z', '9781645051657', 'Baen Books', 'bz', {'S'})]
    assert f(r) == {'x': 'Baen Books', 'y': 'Baen Books'}                                                              # War of Honor, Field of Dishonor


def test_run(lib):
    mk, out, asked, ans = lib; n = dict(seriesName='Honorverse #1', authorName='David Weber', publishedYear='2002')
    eb = [mk('eb', 'x', 'War of Honor', isbn='9780743435451', publisher='Cambridge University Press', **n)] + [mk('eb', f'v{q}', f'Volume {q}', isbn=f'97807434355{q:02d}', publisher='Baen Books', **n) for q in range(10, 21)]
    MF.publishers(A, E, eb, [], False, st := {}); assert [(k, u, s) for k, u, s in out] == [('eb_x', {'publisher': 'Baen Books'}, MF.SRC_ODD1844)] and st['publisher1010'] == 1
    out.clear(); MF.publishers(A, E, eb, [], False, {}); assert not out


def test_review_the_number_of_another_edition(lib, monkeypatch):
    """A British file with the American number of its audiobook ('How to Be a Pirate'): the publisher is right, the number proves nothing."""
    mk, out, asked, ans = lib; n = dict(seriesName='Dragon #1', authorName='Cressida Cowell', publishedYear='2004')
    eb = [mk('eb', 'x', 'How to Be a Pirate', isbn='9780316085281', publisher='Titan Books', **n), mk('eb', 'o', 'Another book', isbn='9780340999080', publisher='Titan Books', authorName='B', publishedYear='2001')] \
        + [mk('eb', f'v{q}', f'Volume {q}', isbn=f'97803160852{q:02d}', publisher='Tor Books', **n) for q in range(10, 21)]
    monkeypatch.setattr(A, 'journal_last', lambda k, f: {'source': 'ebook_twin725', 'new': '9780316085281'} if (k, f) == ('eb_x', 'isbn') else None); MF.publishers(A, E, eb, [], False, {}); assert not out
    monkeypatch.setattr(A, 'journal_last', lambda k, f: None); MF.publishers(A, E, eb, [], False, {}); assert [(k, u) for k, u, s in out] == [('eb_x', {'publisher': 'Tor Books'})]


def test_review_another_edition_at_hardcover(lib, monkeypatch):
    mk, out, asked, ans = lib; n = dict(seriesName='Dragon #1', authorName='Cressida Cowell', publishedYear='2004')
    eb = [mk('eb', 'x', 'How to Be a Pirate', isbn='9780316085281', publisher='Titan Books', **n)] + [mk('eb', f'v{q}', f'Volume {q}', isbn=f'97803160852{q:02d}', publisher='Tor Books', **n) for q in range(10, 21)]
    monkeypatch.setattr(A, 'journal_last', lambda k, f: {'source': 'ebook_twin725', 'new': '9780316085281'} if (k, f) == ('eb_x', 'isbn') else None); A.HC_CACHE['eb_x'] = {'id': 77}
    ed = lambda i, l='English': (77, {'isbn_13': i, 'publisher': {'name': 'Titan Books'}, 'language': {'language': l}}); E_ = []; monkeypatch.setattr(E, 'kept_editions1011', lambda: E_)
    E_[:] = [ed('9780340999080')]; MF.publishers(A, E, eb, [], False, {}); assert not out
    E_[:] = [ed('9780316085281'), ed('9784041000000', 'Japanese')]; MF.publishers(A, E, eb, [], False, {}); assert [(k, u) for k, u, s in out] == [('eb_x', {'publisher': 'Tor Books'})]   # only the same number or another language
