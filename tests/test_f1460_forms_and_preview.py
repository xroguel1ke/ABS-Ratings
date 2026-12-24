"""F1460 / F1461: a form ('Light Novel') alone is no genre, the series or Hardcover's readers tell the rest; F1462: 'SPECIAL SNEAK PREVIEW!' on a cover is an advance edition's picture."""
import pytest
import abs_ratings as A
import abs_series as S
import cover_text as CT
import ebook_meta as E
from tests.test_f983_genres import lib  # noqa: F401
from tests.test_f1180_cover_text import book, rows

E.A = A
HERO = 'How a Realist Hero Rebuilt the Kingdom'; FULL = ['Fantasy', 'Historical Fantasy', 'Light Novel', 'War']


@pytest.fixture
def run(lib, monkeypatch):  # noqa: F811
    mk, out = lib; monkeypatch.setattr(A, 'AUD_GENRES', {*FULL, 'Young Adult', 'Romance', 'Short Stories', 'Great Britain', 'Science Fiction'}); monkeypatch.setattr(A, 'GENRE_MAX', 6); monkeypatch.setattr(A, 'GENRE_LADDERS', {})
    monkeypatch.setattr(A, 'votes1167', lambda: {}); monkeypatch.setattr(E, 'items', lambda l: []); monkeypatch.setattr(E, '_AUD1450', {})
    def go(*books):
        out.clear(); E.genre_pass985(list(books), False, {}); got = {i: g for i, g, s in out}; assert all(s == 'ebook_genres985' for _, _, s in out)
        out.clear(); E.genre_pass985(list(books), False, {}); assert out == []  # a second run writes nothing
        return got
    return mk, go


def ser(name, *vols): E._SER_GENRES761[E.series_key732(name)] = [list(v) for v in vols]


def test_what_a_form_is():
    f = S.only_forms1460
    assert f(['Light Novel']) and f(['Short Stories', 'Light Novel']) and f(['Light Novel', 'Japan'])
    assert not any(f(x) for x in ([], None, ['Japan'], ['Light Novel', 'Fantasy'], ['Classics'], ['Poetry'], ['LitRPG'], ['Young Adult']))


def test_a_light_novel_gets_the_genres_of_its_series(run):
    mk, go = run; ser(HERO, FULL, FULL, [*FULL, 'Epic Fantasy'], ['Light Novel'])
    assert go(mk('1', f'{HERO}: Volume 20', ['Light Novel'], f'{HERO} #20')) == {'1': FULL}
    ser('Tales', ['Fantasy'], ['Fantasy', 'War']); assert go(mk('2', 'T', ['Short Stories'], 'Tales #3')) == {'2': ['Fantasy', 'Short Stories']}  # the form stays
    ser('Novels', ['Fantasy', 'Short Stories'], ['Fantasy', 'Short Stories']); assert go(mk('3', 'N', ['Light Novel'], 'Novels #3')) == {'3': ['Fantasy', 'Light Novel']}  # another book's form is not taken (F375)


def test_nothing_is_guessed(run):
    mk, go = run; ser(HERO, FULL, ['Light Novel'], ['Light Novel']); ser('Two', ['Romance'], ['War'])
    assert go(mk('1', 'V', ['Light Novel'], f'{HERO} #2'), mk('2', 'V', ['Light Novel'], 'Two #3'), mk('3', 'V', ['Light Novel']), mk('4', 'V', ['Light Novel', 'War'], f'{HERO} #2')) == {}  # one volume that tells / no majority / no series / has one
    ser('Teens', ['Young Adult'], ['Young Adult']); assert go(mk('5', 'V', ['Light Novel'], 'Teens #3')) == {}  # whom it is for is not what it tells


def test_hardcovers_readers_by_their_thresholds(run):
    mk, go = run; A.HC_CACHE.update({'eb_1': {'gva': [['Fantasy', 9], ['War', 4]]}, 'eb_2': {'gva': [['Fantasy', 2], ['Romance', 1]]}})
    assert go(mk('1', 'V', ['Light Novel']), mk('2', 'V', ['Light Novel'])) == {'1': ['Fantasy', 'War', 'Light Novel']}


def test_a_collection_of_separate_books(run):
    """'The Yoru Sumino Collection': 'I Have a Secret' (a reader says Fantasy) gets it, 'Ripping Someone Open Only Makes Them Bleed' does not."""
    mk, go = run; n = 'The Yoru Sumino Collection'; v = ['Fantasy', 'Young Adult', 'Light Novel']; ser(n, v, [*v, 'Romance'], v); ser('Yoru Sumino', v, v)
    A.HC_CACHE.update({'eb_1': {'gva': [['Fantasy', 1], ['Comics', 1], ['Young Adult', 1]]}, 'eb_2': {'gva': [['Light Novel', 1]]}, 'eb_3': {'gva': [['Romance', 1], ['Supernatural', 1]]}})
    b = lambda i, s=n, q=7: mk(i, f'B{i}', ['Light Novel'], f'{s} #{q}', author='Yoru Sumino')
    assert go(b('1'), b('2'), b('3'), b('4')) == {'1': v} and go(b('5', 'Yoru Sumino')) == {}


def test_a_series_after_the_authors_surname(run):
    """Review ('Sanderson Curiosities'): separate books as well."""
    mk, go = run; n = 'Sanderson Curiosities'; ser(n, ['Fantasy'], ['Fantasy']); A.HC_CACHE['eb_2'] = {'gva': [['Fantasy', 1]]}
    b = lambda i: mk(i, f'B{i}', ['Short Stories'], f'{n} #{i}', author='Brandon Sanderson'); assert go(b('1'), b('2')) == {'2': ['Fantasy', 'Short Stories']}


def test_what_it_tells_stands_first(run):
    """Review: the form is on every volume, the genre on most: the form must not come first, nor whom it is for."""
    mk, go = run; ser(HERO, *[['Light Novel', 'Young Adult', 'Fantasy']] * 4, ['Light Novel', 'Young Adult', 'War'])
    assert go(mk('1', 'V', ['Light Novel'], f'{HERO} #20')) == {'1': ['Fantasy', 'Light Novel', 'Young Adult']}


def test_yours_and_the_audiobook_win(run, monkeypatch):
    mk, go = run; ser(HERO, FULL, FULL); s = f'{HERO} #20'; P = '/data/media/books/ebooks/A B/S/20 - V'
    A.MANUAL_FIELDS['eb_1'] = {'genres': ['Light Novel']}; A.USER_DROPS['eb_3'] = {'genres': ['War', 'Historical Fantasy']}
    assert go(mk('1', 'V', ['Light Novel'], s), mk('2', 'V', ['Light Novel'], s, tags=['lock_genres']), mk('3', 'V', ['Light Novel'], s)) == {'3': ['Fantasy', 'Light Novel']}
    E._AUDIO_BY750[('__folder__', E.folder_key739(P))] = ('au', {'id': 'a', 'path': P, 'media': {'metadata': {'title': 'V', 'language': 'English', 'genres': ['Light Novel']}}})
    assert go(mk('4', 'V', ['Light Novel'], s, path=P)) == {}  # else the twin step takes it back in every run
    monkeypatch.setattr(A, 'yours981', lambda k, f, c: True); assert go(mk('5', 'V', ['Light Novel'], s)) == {}


def test_an_audience_taken_off_and_filled_in_one_run(run, monkeypatch):
    mk, go = run; ser(HERO, FULL, FULL); monkeypatch.setattr(E, 'audience_now1450', lambda *a: {'childrensaudiobooks'})
    assert go(mk('1', 'V', ["Children's Books", 'Light Novel'], f'{HERO} #20')) == {'1': FULL}


def test_an_empty_ebook_as_before(run):
    mk, go = run; ser(HERO, FULL, FULL); assert go(mk('1', 'V', [], f'{HERO} #20')) == {'1': FULL}


def test_audiobooks_have_their_own_fill():
    """series_genre_fill never stopped at a form: nothing to do there."""
    out = []; mk = lambda i, g: {'id': i, 'lib': 'l', 'title': i, 'subtitle': '', 'description': '', 'duration': 20000, 'genres': g, 'tags': set(), 'series': [{'name': HERO, 'sequence': i}], 'authors': ['D'], 'year': '2020', 'added': 0}
    ctx = {'abs_update': lambda i, k, t, up, em, src, **kw: out.append((i, up['genres'])) or True, 'dry_run': False, 'genre_drops': {}, 'genre_series_drops': {}, 'genre_ladders': {}, 'genre_max': 6}
    S.series_genre_fill(ctx, [mk('1', FULL), mk('2', FULL), mk('3', ['Light Novel'])]); assert len(out) == 1 and set(out[0][1]) == set(FULL)


# ---- F1462
def test_an_advance_editions_cover():
    b = book('Reckless'); t = ('RECKLESS', 100, 140); a = ('ANN EXAMPLE', 930, 50); st = lambda *x: rows(t, *[(w, 600 + 20 * i, 15) for i, w in enumerate(x)], a)
    for x in (('SPECIAL', 'SNEAK', 'PREVIEW!'), ('SPECIAL', 'mSNEAK', 'PREVIEW!'), ('SPECIAL SNEAK PREVIEW',)): assert CT.judge(st(*x), b)[0] == 'proof'  # the second: what the reader really read
    assert CT.CODE['proof'] in CT.SAME_DESIGN and CT.judge(st('SPECIAL', 'SNEAK', 'PREVIEW!'), {**b, 'audio': True})[0] == 'proof'


@pytest.mark.parametrize('x', [('SNEAK PEEK', 'INSIDE'), ('FEATURING A SNEAK', 'PEEK AT THE', 'LONG-AWAITED SEQUEL'), ('INCLUDES A', 'SPECIAL SNEAK PREVIEW', 'OF THE NEXT BOOK'), ('SPECIAL SNEAK PREVIEW', 'OF MURTAGH'), ('SPECIAL SNEAK PREVIEW INSIDE',),
                               ('mncludesa', 'SPECIAL SNEAK PREVIEW'), ('SPECIAL EDITION',), ('SNEAK PREVIEW',), ('WITH A', 'SPECIAL SNEAK PREVIEW'), ('SPECIAL SNEAK PREVIEW', 'CHAPTER')])
def test_a_final_cover_that_announces_another_book(x):
    assert CT.judge(rows(('RECKLESS', 100, 140), *[(w, 600 + 20 * i, 15) for i, w in enumerate(x)], ('ANN EXAMPLE', 930, 50)), book('Reckless')) is None


def test_a_book_called_so():
    assert CT.judge(rows(('SPECIAL', 100, 90), ('SNEAK PREVIEW', 200, 90)), book('Special Sneak Preview')) is None


@pytest.mark.parametrize('w', ['PREVIEWI', 'PREVIEWT', 'REVIEW'])
def test_a_small_copy_of_the_sticker(w):
    """Review: the same picture at 300 - 400 px width, as it was read: it passed the gate and would have replaced the large one."""
    b = book('Reckless'); assert CT.judge(rows(('RECKLESS', 100, 140), ('SPECIAL', 600, 15), ('SNEAK', 620, 15), (w, 640, 15), ('ANN EXAMPLE', 930, 50)), b)[0] == 'proof'


def test_the_stock_is_judged_by_the_new_rule():
    """Review: 'Reckless' was looked at under rules 3 on the day it came: without a new number look() never judges it again. The audiobooks (3 + 1 before) stay as they are."""
    assert CT.RULES >= 4 and CT.RULES + CT.RULES_AUDIO >= 4
