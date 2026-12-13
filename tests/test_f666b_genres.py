"""F666b (user 2026-12-13): an import genre that F666 drops (the verified Audible edition does not give it) stays when Hardcover's readers
confirm it with enough votes: the genre >= HC_CONFIRM666B_MIN votes and >= HC_CONFIRM666B_SHARE of the book's top genre, the book
>= HC_CONFIRM666B_TOTAL votes in all. Few votes -> no confirmation -> dropped as F666."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f666b_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402

SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), encoding='utf-8').read()
C = A.hc_confirmed_genres666b
# Erebos-like: import ['Crime', 'Thriller', 'Young Adult'], Audible gives only Young Adult -> F666 would drop Crime + Thriller
GONE = ['Crime', 'Thriller']


def test_constants():
    assert (A.HC_CONFIRM666B_MIN, A.HC_CONFIRM666B_SHARE, A.HC_CONFIRM666B_TOTAL) == (3, 0.2, 10)


def test_confirmed_kept():
    gva = [['Young Adult', 8], ['Thriller', 5], ['Fantasy', 2], ['Mystery', 1]]
    assert C(GONE, gva) == ['Thriller']  # Crime has no votes -> still dropped
    # tuples (this run's hc_data genre_votes) and a mapped name ('Thrillers' = 'Thriller')
    assert C(GONE, [('Thrillers', 6), ('Crime', 4), ('Young Adult', 3)]) == ['Crime', 'Thriller']


def test_not_confirmed_dropped():
    assert C(GONE, [['Young Adult', 9], ['Fantasy', 4]]) == []  # Thriller not voted
    assert C(GONE, None) == [] and C(GONE, []) == []


def test_thresholds_both_sides():
    # absolute minimum: 3 votes yes, 2 no (same total)
    assert C(['Thriller'], [['Young Adult', 7], ['Thriller', 3]]) == ['Thriller']
    assert C(['Thriller'], [['Young Adult', 8], ['Thriller', 2]]) == []
    # book total: 10 yes, 9 no
    assert C(['Thriller'], [['Thriller', 5], ['Young Adult', 5]]) == ['Thriller']
    assert C(['Thriller'], [['Thriller', 5], ['Young Adult', 4]]) == []
    # share of the top genre: 20 % yes, below no
    assert C(['Thriller'], [['Mystery', 20], ['Thriller', 4]]) == ['Thriller']
    assert C(['Thriller'], [['Mystery', 21], ['Thriller', 4]]) == []
    # a book with few voters: single votes never confirm
    assert C(['Thriller'], [['Thriller', 1], ['Crime', 1]]) == []


def test_wiring():
    for s in ("hc_confirmed_genres666b(gone666_, (HC_CACHE.get(key) or {}).get('gva'))",
              "_TL.gone666b = {key: list(gone666_)}", "gone666b_ = (getattr(_TL, 'gone666b', None) or {}).pop(key, None) or []",
              "hc_confirmed_genres666b(gone666b_, hc_data.get('genre_votes'))"):
        assert s in SRC, s
    # the run's Hardcover step re-checks only on new books, never with lock_genres, never beyond GENRE_MAX
    i = SRC.index("gone666b_ = (getattr(_TL, 'gone666b', None) or {}).pop(key, None) or []")
    blk = SRC[i:i + 1200]
    assert "new_book and 'lock_genres' not in tags" in blk and "GENRE_MAX" in blk and "user_dropped(key, 'genres')" in blk
