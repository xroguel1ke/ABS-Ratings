"""F681 (batch 35, real-import replay b35 on the 630 fully recorded books): Hardcover subtitle fills that are ad copy / genre words /
labels / omnibus lines / short foreign lines, 'Classics' back on old books whose own ladders file them under it (F674 block), the
'Literary Fiction' stand-in dropped when 'Classics' comes back, replay tooling (excluded chunks, live genre ladders)."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f681_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def test_hc_sub_bad681_rejects():
    for sub, title, lang in (('The Brand New Blockbuster Lincoln Lawyer Thriller', 'The Proving Ground', 'English'),
                             ('In de aanval', 'Full Force and Effect', 'English'),
                             ('Horrorthriller', "My Best Friend's Exorcism", 'English'),
                             ('The Year Of The Flood - Little Brown', 'The Year of the Flood', 'English'),
                             ('The hope-filled story of a world changed by global catastrophe', 'The Dog Stars', 'English'),
                             ('What Maisie Knew & Atonement', 'Atonement', 'English'),
                             ('A Collection of Favorite Quotations', 'The Miniaturist', 'English'),
                             ('Maarten S. Sneijder und Sabine Nemez 5 - Thriller', 'Todesmal', 'German'),
                             ('Nueva Traducción', 'Little Women', 'English')):
        assert A.hc_sub_bad681(sub, title, lang), sub
        assert A.hc_title_tail(f'{title}: {sub}', title, [], lang) is None, sub


def test_hc_sub_bad681_keeps_real_subtitles():
    for sub, title in (('Or the Necessity of Violence', 'Babel'), ('A Tale of El Dorado', 'Gold'), ('The Life of de Gaulle', 'Charles'),
                       ("Shackleton's Incredible Voyage", 'Endurance'), ('Tales by Masters of Fantasy', 'Unfettered'),
                       ('A Journey Through Dangerous Astrophysical Phenomena', 'How to Die in Space'), ('Bones of the Hills', 'Genghis'),
                       ('The Evolution and Future of the Human Animal', 'The Third Chimpanzee')):
        assert not A.hc_sub_bad681(sub, title, 'English'), sub
        assert A.hc_title_tail(f'{title}: {sub}', title, [], 'English') == sub


def _rec(year, added_days=1):
    return {'lib': 'L', 'id': 'i1', 'year': year, 'added': (time.time() - added_days * 86400) * 1000, 'tags': set()}


def test_classics_back_on_old_book681():
    lads = [["Children's Audiobooks", 'Literature & Fiction', 'Animal Fiction'], ['Literature & Fiction', 'Classics']]
    old, new = ["Children's Audiobooks", 'Animal Fiction'], ['Classics', "Children's Audiobooks", 'Animal Fiction']
    assert not S.series_genre_bad674(old, new, lads, _rec('1903'), {'new_book_days': 30})
    # modern / unknown year or no own Classics ladder: still blocked (F674)
    assert S.series_genre_bad674(old, new, lads, _rec('2018'), {'new_book_days': 30})
    assert S.series_genre_bad674(old, new, lads, _rec(''), {'new_book_days': 30})
    assert S.series_genre_bad674(old, new, lads[:1], _rec('1903'), {'new_book_days': 30})


def test_classics_standin681():
    lads = [['Literature & Fiction', 'Classics']]
    assert S.classics_standin681(['Literary Fiction'], ['Classics', 'Literary Fiction'], lads) == ['Classics']
    assert S.classics_standin681(['Literary Fiction'], ['Classics', 'Literary Fiction'], lads + [['Literature & Fiction', 'Genre Fiction', 'Literary Fiction']]) is None
    assert S.classics_standin681(['Classics', 'Literary Fiction'], ['Classics', 'Literary Fiction', 'Satire'], lads) is None
    assert S.classics_standin681(['Humorous'], ['Classics', 'Humorous'], lads) is None


def test_replay_tooling681():
    ev = open(os.path.join(ROOT, 'tools', 'realimp_eval.py'), encoding='utf-8').read()
    assert '--max-chunk-misses' in ev and 'def excluded_keys' in ev
    rs = open(os.path.join(ROOT, 'tools', 'realimp_run.sh'), encoding='utf-8').read()
    assert 'genre_ladders_live.json' in rs and '"$d/genre_ladders.json"' in rs
