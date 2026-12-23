"""F1151 ('Scarlett', the whole novel, with Hardcover's 'Scarlett, Part 2'): a part, volume or disc of a work is another product."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__))
import pytest
import abs_ratings as A
import ebook_meta as E
from test_f849_sibling_match import env, _it, _e

P = lambda hc, t, ser=(), sub=None, path=None, lang='English', place=None: bool(A.part1151({'title': hc, 'place': place or {}}, [t], ser, sub, path, lang))
GWTW = [('Gone with the Wind', '2')]


@pytest.mark.parametrize('a', [
    ('Scarlett, Part 2', 'Scarlett', GWTW, None, '/b/Alexandra Ripley/Gone with the Wind/02 - Scarlett'), ('Scarlett, Teil 1', 'Scarlett'), ('Dune (1 of 3)', 'Dune'), ('It, Vol. 2', 'It'), ('Es, Band 2 von 3', 'Es'),
    ('The Stand, Disc 4', 'The Stand'), ('Scarlett, Part Two', 'Scarlett'), ('Scarlett, Part II', 'Scarlett'), ('Dune, Part 1', 'Dune', [('Dune', '1')]), ('Mist, Part 2: The Fall', 'Mist')])
def test_refused(a): assert P(*a)


@pytest.mark.parametrize('a,k', [
    (('Part of Your World', 'Part of Your World'), {}), (('The Part I Play', 'The Part I Play'), {}), (('Henry IV, Part 1', 'Henry IV, Part 1'), {}), (('The End of Insanity: Part 1', 'The End of Insanity: Part 1'), {}),
    (('Ascendance of a Bookworm: Part 1 Volume 2', 'Ascendance of a Bookworm: Part 1, Volume 2'), {}), (('Scarlett, Part 2', 'Scarlett'), {'sub': 'Part 2'}), (('Scarlett, Part 2', 'Scarlett'), {'path': '/b/X/Scarlett, Part 2'}),
    (('Sword Art Online, Vol. 7', 'Sword Art Online 7', [('Sword Art Online', '7')]), {}), (('Shadow Slave, Volume 1: Child of Shadows', 'Child of Shadows', [('Shadow Slave', '1')]), {}),
    (('Threadbare: Volume 6', 'An End to All Tails', [('Threadbare', '6')]), {}), (('The Path to Power (The Years of Lyndon Johnson, Volume 1)', 'The Path to Power', [('The Years of Lyndon Johnson', '1')]), {}),
    (('Forge of Destiny (Volume 1)', 'Forge of Destiny', [('Destiny Cycle', '1')]), {'place': {'hc:destiny cycle': 1.0}}), (('The Burning White, Part 1', 'Brennende Spiegel', [('Licht-Saga', '9')]), {'lang': 'German'}),
    (('Dark Screams: Volume Three', 'Dark Screams', [('Dark Screams', '3')]), {}), (('Scarlett', 'Scarlett'), {}), (('Book 2 of Swords', 'Scarlett'), {})])
def test_kept(a, k): assert not P(*a, **k)


def test_series_and_number_from_the_folder(): assert not P('Dark Screams: Volume Three', 'Dark Screams', path='/b/V A/Dark Screams/03 - Dark Screams') and P('Dark Screams: Volume Three', 'Dark Screams', path='/b/V A/Dark Screams/04 - Dark Screams')


HC = {'id': 2310443, 'slug': 'scarlett-part-2', 't': 'Scarlett, Part 2'}


def test_stock_is_searched_again(env):
    a, b = _it('f', 'Scarlett', [('Gone with the Wind', '2')], 'English'), _it('n', 'Scarlett', [], 'English')                 # also without a series
    assert env.run([a, b], hc={'L_f': dict(HC, sp=['scarlett split-volume (2) editions', 2.0]), 'L_n': dict(HC)}) == {'f', 'n'}
    assert env.run([_it('p', 'Scarlett, Part 2', [], 'English')], hc={'L_p': dict(HC)}) == set()


def test_lock_and_your_own_link_stay(env, monkeypatch):
    a = _it('f', 'Scarlett', [], 'English'); a['media']['tags'] = ['lock_all']; assert env.run([a], hc={'L_f': dict(HC)}) == set()
    monkeypatch.setitem(A.OVERRIDES, 'L_f', {'hardcover': 'https://hardcover.app/books/scarlett-part-2'}); assert env.run([_it('f', 'Scarlett', [], 'English')], hc={'L_f': dict(HC)}) == set()


def test_dry_run_changes_nothing(env): env.run([_it('f', 'Scarlett', [], 'English')], hc={'L_f': dict(HC)}, dry=True); assert not os.path.exists(A.HC_WRONG849_FILE) and not env.writes


def test_the_search_refuses_it(env, monkeypatch):
    monkeypatch.setattr(A, 'HC_CTX', {'key': 'L_f', 'title': 'Scarlett', 'lang': 'English', 'own1151': (None, '/b/G/02 - Scarlett')})
    book = {'id': 2310443, 'title': 'Scarlett, Part 2', 'slug': 'scarlett-part-2', 'book_series': []}
    assert 'Part 2' in A.hc_other849(book, ['Scarlett'], GWTW) and not A.hc_other849(dict(book, id=1, title='Scarlett'), ['Scarlett'], GWTW)


def test_the_ebook_task_refuses_it(env): assert 'Part 2' in E.bad849('E_f', {'title': 'Scarlett', 'language': 'English'}, {'id': 1, 'title': 'Scarlett, Part 2', 'series': []}, '/b/Scarlett') and not E.bad849('E_f', {'title': 'Scarlett', 'language': 'English'}, {'id': 1, 'title': 'Scarlett', 'series': []}, '/b/Scarlett')
