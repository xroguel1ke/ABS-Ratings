"""F2580 / F2581: a reader who wrote the book, too, stays an author. F2582: a list inside a paragraph is no change. F2584: a franchise's name in front of the title."""
import json, os, sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import abs_ratings as A, abs_series as Q, ebook_meta as E, graphic_audio as G  # noqa: E402

N, J = 'Neil deGrasse Tyson', 'James Trefil'
HC = lambda role, n=N: {'_cc_ok': True, 'contributions': [{'author': {'name': J}, 'contribution': 'Author'}, {'author': {'name': n}, 'contribution': role}]}


@pytest.fixture
def lib(monkeypatch, tmp_path):
    k = A.name_key; monkeypatch.setattr(A, 'WROTE1471', {k(N): 4, k('Stephen Fry'): 3, k(J): 1}); monkeypatch.setattr(A, 'READ1471', {k(N): 4, k('Stephen Fry'): 14, k('Scott Brick'): 40})
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, '_EB_AUTHORS2580', {})
    return lambda **m: (tmp_path / 'ebook_snapshot.json').write_text(json.dumps({'l_1': {'m': m}}))


def test_the_e_book_names_him(lib):
    lib(title='Cosmic Queries', authorName=f'{N}, {J}'); assert list(A.reader_author2580([N], [J], 'Cosmic Queries', '')) == [N]
    assert A.reader_author2580([N], ['Another Man'], 'Cosmic Queries', '') == {} and A.reader_author2580(['Lauren Fortgang'], [J], 'Cosmic Queries', '') == {}   # another book of this title; a reader the e-book does not know


def test_hardcover_the_text_the_journal(lib):
    f = lambda n=N, **x: bool(A.reader_author2580([n], [J], 'X', x.pop('desc', ''), x.pop('hc', None), x.pop('last', None)))
    assert f(hc=HC('Author')) and f(hc=HC(None)) and not f(hc=HC('Narrator')) and not f(hc={**HC('Author'), '_cc_ok': False}) and not f()
    assert f(desc=f'A new book from {N} and {J}.') and not f(desc=f'Read by {N}.')
    new = {'source': 'audible_meta', 'old': [{'name': J}], 'new': [{'name': J}, {'name': N}]}; assert f(last=new) and not f(last={**new, 'source': 'ebook_moved803'}) and not f(last={**new, 'old': new['new'], 'new': new['old']})


def test_a_professional_reader_is_none(lib):
    lib(title='X', authorName='J.K. Rowling, Stephen Fry, Scott Brick'); f = lambda n, hc=None: bool(A.reader_author2580([n], ['J.K. Rowling'], 'X', f'{n} is wonderful.', hc))
    assert not f('Scott Brick') and not f('Scott Brick', HC('Author', 'Scott Brick')) and not f('Stephen Fry') and not f('Stephen Fry', HC(None, 'Stephen Fry')) and f('Stephen Fry', HC('Author', 'Stephen Fry'))


L = '<ul><li>Drew Kopas</li><li>Dylan Lynch</li></ul>'
@pytest.mark.parametrize('abs_', [f'<p>Cast:</p><p></p>{L}<p></p>', f'<p>Cast:</p> {L}', f'<p>Cast:</p><p>{L}</p>', f'<p>Cast:</p>\n<p>\n{L}\n</p>\n'])
def test_a_list_in_a_paragraph_is_no_change(abs_):
    assert A.normalize_desc(abs_) == A.normalize_desc(f'<p>Cast:</p>{L}')
    assert A.normalize_desc(abs_ + '<br>Tail') == A.normalize_desc(f'<p>Cast:</p>{L}<br>Tail')


def test_what_stays_a_change():
    n = A.normalize_desc; assert n('<p></p><p>Text</p>') != n('<p>Text</p>') and n(f'<p>A</p>{L}<p>B</p>') == f'<p>A</p>{L}<p>B</p>' and n(f'<p>A</p>{L}') != n(f'<p>A {L}')
    assert n(f'<p>Text {L}</p>') != n('<p>Text</p>')


def test_graphic_audio_writes_the_list_alone():
    t = G.text(A, '<p>' + 'Gavin Guile is dying. ' * 6 + f'</p><p>Cast:</p><p>{L}</p>'); assert t.endswith(f'<p>Cast:</p>{L}')
    b = {'tags': {}, 'title': 'T', 'was': ()}; assert not G.mine(b, {'description': t.replace(L, f'<p></p>{L}<p></p>')}, 'description', {'description': f'{t[:-len(L)]}<p>{L}</p>'}, A)


W = 'World of Warcraft'; S = lambda *x: [{'name': n, 'sequence': q} for n, q in x]
@pytest.mark.parametrize('t, ser, want', [
    (f'{W}: Traveler', S((f'{W}: Traveler', '1')), 'Traveler'), ('Warcraft: Durotan', S(('Warcraft: The Official Movie', '1')), 'Durotan'), ('Warcraft: Durotan', S(('Azeroth', ''), ('Warcraft: The Official Movie', '1.5')), 'Durotan'),
    ('Diablo: Moon of the Spider', S(('Diablo: The Sin War', '2')), 'Moon of the Spider'), ("Assassin's Creed: Vol'jin", S(("Assassin's Creed: Last Descendants", '1')), "Vol'jin"),
    (f'{W}: Traveler', S((W, '1')), None), (f'{W}: Traveler', S((f'{W}: Traveler', '')), None), ('Warcraft: Durotan', S((W, '9')), None), ('Warcraft: Durotan', S(('Azeroth: Movies', '1')), None),   # F2088's case, no number, another franchise
    ('Death: Genesis', S(('Death: Genesis', '1')), None), ('Mushoku Tensei: Jobless Reincarnation', S(('Mushoku Tensei: Jobless Reincarnation', '1')), None), ('Dune: House Atreides', S(('Dune: Prelude', '1')), None),
    ('Star Wars: Thrawn', S(('Star Wars: Thrawn', '1')), None), ('Eragon: Das Erbe', S(('Eragon: Das Erbe', '1')), None), ('Warcraft: The Sunwell', S(('Warcraft: The Sunwell', '1'), ), 'The Sunwell'),
    ('Warcraft: The Official Movie', S(('Warcraft: The Official Movie', '1')), None), ('Diablo: The Sin War', S(('Diablo: The Sin War: Books', '1')), 'The Sin War'), ('Halo: Volume Two', S(('Halo: The Forerunner Saga', '2')), None),
    ('Sherlock Holmes: The Definitive Collection', S(('Sherlock Holmes: Stephen Fry', '1')), None), (f'{W}: Traveler: The Spiral Path', S((f'{W}: Traveler', '2')), None), ('Warcraft: World of Warcraft', S(('Warcraft: World of Warcraft', '1')), None)])
def test_the_franchise_in_front(t, ser, want):
    assert Q.brand2584(t, ser) == want and (Q.own_title810(t, ser, 'English', t) == want if want else True) and not (want and Q.own_title810(want, ser, 'English', t))   # and it does not come back


def test_hardcover_keeps_the_book(monkeypatch):
    monkeypatch.setattr(E, 'A', A, raising=False)
    for n in ('Warcraft: Durotan', 'Durotan'):
        m = {'title': 'Durotan', 'seriesName': 'Warcraft: The Official Movie #1', 'authorName': 'Christie Golden'}; assert not E.brand2110(m, {'title': n}) and A.title_similarity('Durotan', n) >= 0.6
    assert not A.umbrella_title2388('L_x', f'{W}: Traveler', 'Traveler', None, f'{W}: Traveler', 'Greg Weisman', S((f'{W}: Traveler', '1')))


def test_review_what_keeps_the_franchise():
    """Second review: the kept products of Audible, read one by one (11 hits)."""
    import abs_series as Q
    f = lambda t, n, q='1': Q.brand2584(t, [{'name': n, 'sequence': q}])
    assert not f('Doctor Who: Tenth Doctor Novels', 'Doctor Who: Tenth Doctor Novels') and not f('Doctor Who: Eleventh Doctor Tales', 'Doctor Who: The Eleventh Doctor') and not f('Sherlock Holmes: Adventures Beyond the Canon', 'Sherlock Holmes: Adventures Beyond the Canon Series') and not f('Halo: Waypoint Chronicles', 'Halo: Waypoint Chronicles')
    assert f('World of Warcraft: Traveler', 'World of Warcraft: Traveler') == 'Traveler' and f('Warcraft: Durotan', 'Warcraft: The Official Movie') == 'Durotan' and f('Star Trek: Ashes of Eden', 'Star Trek: Odyssey') == 'Ashes of Eden'
