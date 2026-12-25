"""F723 (user 2026-12-19): 'Perfect Shadow' (English) sat in 'Night Angel' next to 3 German volumes - Audible names the series the same in
both languages. The original language keeps the name, the other language's books get '<name> (Deutsch)' / '<name> (English)'."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f723_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import year_source as Y  # noqa: E402

SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), encoding='utf-8').read()
L = 'lib'


def _setup(books, lang='English'):
    A.SERIES_BOOKS.clear()
    for name, l_ in books:
        A.SERIES_BOOKS.setdefault((L, name.lower()), []).append({'lang': l_, 'key': 'k', 'num': '1'})
    Y.author_lang723 = lambda name, live=True: lang


def test_night_angel_split():
    try:
        _setup([('Night Angel', 'German'), ('Night Angel', 'German'), ('Night Angel', 'German'), ('Night Angel', 'English')], 'English')
        assert A.lang_split_name723(L, 'Night Angel', 'German', ['Brent Weeks']) == 'Night Angel (Deutsch)'
        assert A.lang_split_name723(L, 'Night Angel', 'English', ['Brent Weeks']) == 'Night Angel'
        assert A.lang_split_name723(L, 'Night Angel (Deutsch)', 'de', ['Brent Weeks']) == 'Night Angel (Deutsch)'
    finally:
        A.SERIES_BOOKS.clear()


def test_german_original():
    try:
        _setup([('Tintenwelt', 'German'), ('Tintenwelt', 'English')], 'German')
        assert A.lang_split_name723(L, 'Tintenwelt', 'English', ['Cornelia Funke']) == 'Tintenwelt (English)'
        assert A.lang_split_name723(L, 'Tintenwelt', 'German', ['Cornelia Funke']) == 'Tintenwelt'
    finally:
        A.SERIES_BOOKS.clear()


def test_after_split_and_single_language():
    try:
        # already split: a new German volume with Audible's plain name joins the tagged series
        _setup([('Night Angel', 'English'), ('Night Angel (Deutsch)', 'German')], 'English')
        assert A.lang_split_name723(L, 'Night Angel', 'German', ['Brent Weeks']) == 'Night Angel (Deutsch)'
        # only one language: nothing
        _setup([('Mistborn', 'English'), ('Mistborn', 'English')], 'English')
        assert A.lang_split_name723(L, 'Mistborn', 'English', ['Brandon Sanderson']) is None
        # the English books left a split series: German keeps its tagged name
        _setup([('Night Angel (Deutsch)', 'German')], 'English')
        assert A.lang_split_name723(L, 'Night Angel (Deutsch)', 'German', ['Brent Weeks']) == 'Night Angel (Deutsch)'
    finally:
        A.SERIES_BOOKS.clear()


def test_unknown_or_no_answer():
    try:
        _setup([('The Witcher', 'German'), ('The Witcher', 'English')], '')
        assert A.lang_split_name723(L, 'The Witcher', 'German', ['Andrzej Sapkowski']) == '?'
        _setup([('The Witcher', 'German'), ('The Witcher', 'English')], None)
        assert A.lang_split_name723(L, 'The Witcher', 'German', ['Andrzej Sapkowski']) is None
        _setup([('X', 'German'), ('X', 'English')], 'English')
        assert A.lang_split_name723(L, 'X', 'French', ['Y']) is None
    finally:
        A.SERIES_BOOKS.clear()


def test_wiring():
    i = SRC.index("nn_ = lang_split_name723(lib, x['name'], book_lang, book_authors, ")
    assert SRC.index("user rule 2026-11-09: a series never mixes languages") < i < SRC.index("# big run 2026-11-28 ('The God Is Not Willing'")
    assert "lang_split_name723(lib_id, x['name'], abs_updates.get('language') or lang, authors, key) == x['name']: continue" in SRC
    assert SRC.index("lang_split_name723(lib_id, x['name']") < SRC.index("core679_ = odd_series_core679(x['name'])")
    assert "the author's original language is unknown - which language keeps the name? (F723)" in SRC
