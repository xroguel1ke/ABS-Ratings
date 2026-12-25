"""F1503 (live import 2026-12-25): 'Yoda: Dark Rendezvous' got Hardcover's subtitle 'Dark Rendezvous: Star Wars Legends' - a piece of its own title and its series."""
import pytest

import abs_ratings as A
import main_fields as MF
import test_f924_main_fields as T
from test_f924_main_fields import lib  # noqa: F401 (fixture)

S = lambda *x: [{'name': n, 'sequence': q} for n, q in x]
SW = S(('Star Wars Legends', None))


@pytest.mark.parametrize('sub, title, series', [
    ('Dark Rendezvous: Star Wars Legends', 'Yoda: Dark Rendezvous', SW), ('Dark Rendezvous (Star Wars Legends)', 'Yoda: Dark Rendezvous', SW), ('Star Wars Legends', 'Yoda: Dark Rendezvous', SW),
    ('Outbound Flight - Star Wars Legends: Thrawn', 'Outbound Flight', S(('Star Wars Legends: Thrawn', '1'))), ('Defiance of the Fall Series, Book 6: Defiance of the Fall', 'Defiance of the Fall 6', S(('Defiance of the Fall', '6'))),
    ('Eldest: The Inheritance Saga', 'Eldest', S(('Inheritance', '2'))), ('Eldest (Book 2)', 'Eldest', S(('Inheritance', '2.0'))), ('The Foundation Series, Book 1', 'Foundation', S(('Foundation', '1'))), ('Band 2 - Inheritance', 'Eldest', S(('Inheritance', None), ('X', '2')))])
def test_says_nothing(sub, title, series): assert A.says_nothing1503(sub, title, series) and A.sub_repeats667(sub, title, series)


@pytest.mark.parametrize('sub, title, series', [
    ('A Cosy Collection of Legends & Lattes Short Stories', 'Tales from the Territory', S(('Legends & Lattes', '5'))), ('A Novel of Arrakis', 'Dune', S(('Dune', '1'))), ('Dune: A Novel of Arrakis', 'Dune', S(('Dune', '1'))),
    ('An Epic Novel of the Samurai Era', 'Musashi', S(('Musashi: An Epic Novel of the Samurai Era', '1-7'))), ('Dark Elf Trilogy, Book 3', 'Sojourn', S(('Legend of Drizzt', '3'))),
    ('Inheritance, Book 3', 'Eldest', S(('Inheritance', '2'))), ('Book 7', 'Eldest', S(('Inheritance', '2'))), ('Dark Rendezvous: Star Wars Legends', 'Yoda: Dark Rendezvous', []), ('', 'Dune', S(('Dune', '1'))), (None, None, None),
    # review: the word that tells two halves of one volume apart; title pieces in another order; series called like a common word
    ('Teil 1', 'Die Furcht des Weisen', S(('Die Königsmörder-Chronik', '1'))), ('Part 1', 'The Way of Kings', S(('The Stormlight Archive', '1'))), ('Love: A History', 'A History of Love', S(('H', '1'))),
    ('A Novel', 'It', S(('It', '1'))), ('There and Back Again', 'The Hobbit', S(('Middle-earth', '1'))), ('The History of a Family', 'Family', S(('History', '1'))), ('Ein Roman aus der Welt von Emma', 'Emma', S(('Emma', '1')))])
def test_has_a_word_of_its_own(sub, title, series): assert not A.says_nothing1503(sub, title, series)


YODA, SUB = 'Yoda: Dark Rendezvous', 'Dark Rendezvous: Star Wars Legends'


def test_no_source_writes_it_but_you_may(lib):
    k = lib.add(T.AU, 'y', YODA, ['Sean Stewart'], [('Star Wars Legends', None)]); up = lambda u, src: A.abs_update('y', k, YODA, u, dict(lib.md(k)), src)
    for src in ('hardcover_subtitle', 'audible_meta', 'ebook_twin725', 'ebook_hc739'): up({'subtitle': SUB}, src); assert lib.out == [], src
    up({'subtitle': SUB, 'publisher': 'Random House Audio'}, 'audible_meta'); assert [x[1] for x in lib.out] == ['publisher']  # the other fields are written
    up({'subtitle': 'A Clone Wars Novel'}, 'hardcover_subtitle'); assert lib.md(k)['subtitle'] == 'A Clone Wars Novel'
    up({'subtitle': SUB}, 'manual'); assert lib.md(k)['subtitle'] == SUB


def test_the_first_run_and_the_full_run_agree(lib):
    """What stands there already goes once, in the run of the new book (only) as in the full run; nothing brings it back."""
    k = lib.add(T.AU, 'y', YODA, ['Sean Stewart'], [('Star Wars Legends', None)], subtitle=SUB); e = lib.add(T.EB, 'e', YODA, ['Sean Stewart'], [('Star Wars Legends', None)], subtitle=SUB, folder='Sean Stewart/x')
    t = lib.add(T.AU, 't', 'Tales from the Territory', ['Travis Baldree'], [('Legends & Lattes', '5')], subtitle='A Cosy Collection of Legends & Lattes Short Stories')
    assert lib.run(only={'y'}) == [(k, 'subtitle', '')] and lib.run() == [(e, 'subtitle', '')] and lib.run() == [] and lib.md(t)['subtitle']
    A.abs_update('y', k, YODA, {'subtitle': SUB}, dict(lib.md(k)), 'hardcover_subtitle'); assert lib.md(k)['subtitle'] == '' and lib.run() == []
