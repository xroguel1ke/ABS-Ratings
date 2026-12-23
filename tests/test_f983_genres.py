"""F983 / F984 / F985: one name per genre, a genre only Audible's cross-listing gives, e-books without a genre."""
import abs_ratings as A
import abs_series as S
import ebook_meta as E
import pytest

E.A = A


def test_one_name_per_genre():
    c = S.canonical_genre
    assert [c(x) for x in ('Military & Wars', 'Crime', 'Biological Sciences', 'Education & Learning')] == ['Military & War', 'Crime Fiction', 'Biology', 'Education']
    assert c('Military Science Fiction') == 'Military Science Fiction' and c('Hard-Boiled') == 'Hard-Boiled' and c('Epic Science Fantasy') == 'Epic Science Fantasy' and c('True Crime') != 'Crime Fiction'


THR = [['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Supernatural'], ['Science Fiction & Fantasy', 'Fantasy', 'Epic']]
FAN = [['Science Fiction & Fantasy', 'Fantasy', 'Epic']]
VOTES = [['Fantasy', 20], ['Fiction', 5]]


def lone(lad=THR, others=(FAN, FAN), votes=VOTES, og=('Fantasy',)):
    r = {'_k984': 'r', 'genres': ['Thriller', 'Fantasy', 'Supernatural', 'Epic Fantasy']}; o = [{'_k984': str(i), 'genres': list(og)} for i in range(len(others))]
    return S.lone_genres984(r, o, {'r': lad, **{str(i): x for i, x in enumerate(others)}}, votes)


def test_lone_genre_goes():
    assert lone() == {'thriller', 'supernatural'}


@pytest.mark.parametrize('kw', [dict(others=(FAN,)), dict(others=(FAN, THR)), dict(og=('Fantasy', 'Thriller')), dict(votes=VOTES + [['Suspense', 1]]), dict(votes=[['Fantasy', 3]]), dict(votes=[]), dict(lad=FAN), dict(votes=[['War', 4], ['English', 3]])])
def test_lone_genre_stays(kw):
    """One other volume only / another volume is one too / the readers name it / too few votes / not from Audible's categories."""
    assert lone(**kw) == set()


def test_romance_fantasy_goes_whole():
    """'The Hollow' (Poirot): 'Romance > Fantasy' and 'Romance > Paranormal' beside the detective shelf - it stayed a fantasy without its Romance."""
    pd = [['Mystery, Thriller & Suspense', 'Mystery', 'Traditional Detectives']]; lad = pd + [['Romance', 'Fantasy'], ['Romance', 'Paranormal']]; v = [['Mystery', 5], ['Classics', 3]]
    assert lone(lad=lad, others=(pd, pd), votes=v, og=('Mystery',)) == {'romance', 'fantasy', 'fantasyromance', 'paranormalromance'}
    assert 'fantasy' not in lone(lad=lad, others=(pd, pd), votes=v + [['Fantasy', 1]], og=('Mystery',)) and 'fantasy' not in lone(lad=lad + FAN, others=(pd, pd), votes=v, og=('Mystery',))


def test_votes():
    v = E.votes_genres985
    assert set(v([['Sci-fi', 2], ['Science Fiction', 1], ['Fantasy', 2], ['["Fantasy"', 1], ['Adventure', 1], ['Dystopian', 1], ['Novella', 2]])) == {'Science Fiction', 'Fantasy'}  # 'Perfect State'
    assert v([['Fantasy', 1], ['Young Adult', 1]]) == [] and v([['Biography', 1], ['Biography & Autobiography', 1]] + [[x, 1] for x in ('Art', 'War', 'History', 'Travel', 'Family', 'Paris', 'Japan', 'Vienna')]) == []  # too few
    assert v([['Fantasy', 5]]) == [] and v([['Fantasy', 30], ['Horror', 4]]) == ['Fantasy'] and v([['War', 9], ['Art', 4]]) == [] and v([]) == v(None) == []


@pytest.fixture
def lib(monkeypatch):
    out, its = [], {}
    def mk(i, title, genres, series='', path='', tags=(), author='A B'):
        its[i] = {'id': i, 'path': path, 'media': {'tags': list(tags), 'metadata': {'title': title, 'authorName': author, 'seriesName': series, 'genres': list(genres), 'language': 'English'}}}; return ('eb', its[i])
    monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', ['eb']); monkeypatch.setattr(A, 'LIBRARY_IDS', ['au']); monkeypatch.setattr(A, 'DRY_RUN', False)
    monkeypatch.setattr(A, 'genre_blocked756', lambda g, l: g in ('Authors', 'Education'))
    for n in ('MANUAL_FIELDS', 'USER_DROPS', 'HC_CACHE', 'GENRE_SERIES_DROPS'): monkeypatch.setattr(A, n, {})
    monkeypatch.setattr(E, 'full', lambda i: its[i]); monkeypatch.setattr(E, 'lib_series_names732', lambda l: None)
    monkeypatch.setattr(E, '_AUDIO_BY750', {}); monkeypatch.setattr(E, '_SER_GENRES761', {})
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, old, src, **kw: out.append((i, up['genres'], src)) or True)
    return mk, out


def test_empty_ebooks(lib):
    mk, out = lib; P = '/data/media/books/ebooks/A B/S/01 - T'
    E._AUDIO_BY750[('__folder__', E.folder_key739(P))] = ('au', {'id': 'a1', 'path': P, 'media': {'metadata': {'title': 'T', 'language': 'English', 'genres': ['Fantasy', 'Epic Fantasy']}}})
    w = E.folder_key739(P.replace('01 - T', '02 - On Writing')); E._AUDIO_BY750[('__folder__', w)] = ('au', {'id': 'a2', 'path': '', 'media': {'metadata': {'title': 'On Writing', 'language': 'English', 'genres': ['Authors']}}})
    b = [mk('1', 'T', [], path=P), mk('2', 'On Writing', [], path=P.replace('01 - T', '02 - On Writing')), mk('3', 'Locked', [], path=P, tags=['lock_genres']), mk('4', 'Nothing known', [])]
    A.HC_CACHE['eb_2'] = {'gva': [['Fantasy', 9]]}
    E.genre_pass985(b, False, {})
    assert out == [('1', ['Fantasy', 'Epic Fantasy'], 'ebook_genres985')]  # the non-fiction book, the locked and the unknown one stay
    out.clear(); E.genre_pass985(b, False, {}); assert out == []


def test_series_needs_two_volumes(lib):
    """'The Wandering Inn (Web)' has one volume with genres: they count only when most volumes of 'The Wandering Inn' have them."""
    mk, out = lib; E._SER_GENRES761[E.series_key732('The Wandering Inn (Web)')] = [['Fantasy', 'Paranormal', 'Humorous']]; b = [mk('1', 'The Wandering Inn: Volume 4', [], series='The Wandering Inn (Web) #4')]
    E.genre_pass985(b, False, {}); assert out == []
    E._SER_GENRES761[E.series_key732('The Wandering Inn')] = [['Fantasy', 'Paranormal'], ['Fantasy', 'Humorous'], ['Fantasy', 'Paranormal']]
    E.genre_pass985(b, False, {}); assert out == [('1', ['Fantasy', 'Paranormal'], 'ebook_genres985')]


def test_renames_and_twin(lib):
    mk, out = lib; P = '/data/media/books/ebooks/A B/S/02 - The Ruby Knight'
    E._AUDIO_BY750[('__folder__', E.folder_key739(P))] = ('au', {'id': 'a1', 'path': P, 'media': {'metadata': {'title': 'The Ruby Knight', 'language': 'English', 'genres': ['Fantasy']}}})
    A.GENRE_SERIES_DROPS['lone984|au_a1'] = ['supernatural', 'thriller']
    b = [mk('1', 'The Ruby Knight', ['Thriller', 'Fantasy', 'Supernatural'], path=P), mk('2', 'X', ['Crime', 'Mystery', 'Crime Fiction']), mk('3', 'Y', ['Hard-Boiled', 'Thriller']), mk('4', 'Z', ['Crime'])]
    A.MANUAL_FIELDS['eb_4'] = {'genres': ['Crime']}
    E.genre_pass985(b, False, {})
    assert out == [('1', ['Fantasy'], 'ebook_genres985'), ('2', ['Crime Fiction', 'Mystery'], 'ebook_genres985')]


def test_a_blocked_list_never_empties_a_book(monkeypatch):
    out = []; monkeypatch.setattr(A, 'DRY_RUN', True); monkeypatch.setattr(A, 'genre_blocked756', lambda g, l: True)
    monkeypatch.setattr(A, 'journal_change', lambda *a, **k: out.append(a))
    A.abs_update('1', 'au_1', 'On Writing', {'genres': ['Education']}, {'title': 'On Writing', 'genres': ['Authors', 'Education & Learning']}, 'genre_series'); assert out == []
