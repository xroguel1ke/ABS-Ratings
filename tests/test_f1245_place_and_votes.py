"""F1245: a place alone is no genre ('King Noir': 'United States'); the readers' votes of the e-book's entry judge the audiobook's cross-listing too ('Thud!': 'Romance')."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import abs_series as S
import ebook_meta as E
from tests.test_f983_genres import lib  # noqa: F401
E.A = A
US = ['Literature & Fiction', 'World Literature', 'United States']


def test_place_alone():
    r = S.rebuild_genres
    for cur in ([], ['United States']):
        assert r(cur, [['Literature & Fiction', 'Literary History & Criticism'], US]) == ['Literary History & Criticism']
        assert 'Historical Fiction' in r(cur, [US, ['Literature & Fiction', 'Historical Fiction']])
    assert r([], [['History', 'Americas', 'United States']]) == ['History', 'United States']
    assert not S.only_places1245([]) and not S.only_places1245(['Great Britain', 'War']) and S.only_places1245(['Great Britain'])


def test_a_place_is_never_the_first_genre():
    f = S.places_last1245
    assert f(['Great Britain', 'Historical Fiction']) == ['Historical Fiction', 'Great Britain'] and f(['History', 'Europe', 'Military']) == ['History', 'Europe', 'Military']
    assert f(['Great Britain']) == ['Great Britain'] and f([]) == [] and f(f(['Europe', 'War', 'Italy'])) == ['War', 'Europe', 'Italy']


def test_an_ebook_with_only_a_place(lib, monkeypatch):
    monkeypatch.setattr(A, 'AUD_GENRES', {'Great Britain', 'Historical Fiction', 'War'})
    mk, out = lib; P = '/data/media/books/ebooks/A B/S/01 - T'
    E._AUDIO_BY750[('__folder__', E.folder_key739(P))] = ('au', {'id': 'a1', 'path': P, 'media': {'metadata': {'title': 'T', 'language': 'English', 'genres': ['Great Britain', 'Historical Fiction']}}})
    b = [mk('1', 'T', ['Great Britain'], path=P), mk('2', 'Nothing known', ['Great Britain']), mk('3', 'War', ['Great Britain', 'War'], path=P)]
    E.genre_pass985(b, False, {}); assert out == [('1', ['Historical Fiction', 'Great Britain'], 'ebook_genres985'), ('3', ['War', 'Great Britain'], 'ebook_genres985')]
    out.clear(); E.genre_pass985(b, False, {}); assert out == []


FAN = [['Science Fiction & Fantasy', 'Fantasy', 'Epic']]; ROM = FAN + [['Romance', 'Historical', 'Ancient World']]
def fill(own, best):
    out = []; mk = lambda i, g: {'id': i, 'lib': 'l', 'title': i, 'subtitle': '', 'description': '', 'duration': 20000, 'genres': g, 'tags': set(), 'series': [{'name': 'Disc', 'sequence': i}], 'authors': ['T P'], 'year': '1999', 'added': 0}
    rs = [mk('1', ['Romance', 'Fantasy', 'Epic Fantasy']), mk('2', ['Fantasy', 'Epic Fantasy']), mk('3', ['Fantasy', 'Epic Fantasy'])]
    ctx = {'abs_update': lambda i, k, t, up, em, src, **kw: out.append((i, up['genres'])) or True, 'dry_run': False, 'genre_drops': {}, 'genre_series_drops': {}, 'genre_ladders': {'l_1': ROM, 'l_2': FAN, 'l_3': FAN},
           'genre_votes984': {'l_9': [['War', 9]], **({'l_1': own} if own else {})}, 'genre_votes1167': {'l_1': best}, 'genre_max': 6}
    S.series_genre_fill(ctx, rs); first = list(out); out.clear(); S.series_genre_fill(ctx, rs); assert out == []; return first


def test_votes_of_the_other_entry():
    assert fill(None, [['Fantasy', 9], ['Humour', 3]]) == [('1', ['Fantasy', 'Epic Fantasy'])]
    stays = lambda *a: 'Romance' in dict(fill(*a)).get('1', ['Romance'])
    assert all(stays(None, v) for v in ([['Fantasy', 9], ['Romance', 1]], [[x, 1] for x in ('Fantasy', 'War', 'Magic', 'Adventure', 'Dystopian')], []))  # the readers know it / single votes / none
    assert stays([['Fantasy', 9], ['Love', 1]], [['Fantasy', 99]])  # its own names count first
