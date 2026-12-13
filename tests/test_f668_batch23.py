"""F668 (batch 23, reviews review300_g25 / g26 / g28 + the live imports of 2026-12-13): Hardcover duplicate entries, genres of
biographies / bare fiction roots / non-writing books, series from labels, escaped credits."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f668_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402

SER = lambda n, q: [{'name': n, 'sequence': q}]

# --- 1. Hardcover duplicate entries (reconstructed from the live log 2026-12-13 10:16, run_20261213-101617) ---
DUP = {'id': '3154990', 'title': 'The Thirty-Nine Steps', 'slug': 'the-thirty-nine-steps-8a88f551-c377-487e-9eb3-52fac82f2149',
       'ratings_count': 0, 'users_count': 0, 'author_names': ['John Buchan'], 'release_year': 1915}
MAIN = {'id': '41007', 'title': 'The Thirty-Nine Steps', 'slug': 'the-thirty-nine-steps', 'ratings_count': 2400, 'users_count': 6100,
        'author_names': ['John Buchan'], 'release_year': 1915}
EDS = {3154990: [{'release_date': '2008-05-01'}], 41007: [{'release_date': f'{y}-01-01'} for y in (1915, 1919, 1940, 1992, 2004, 2008)]}


def _lookup(hits_per_query, recent, cached=None):
    calls = []

    def hq(query, variables=None):
        calls.append(query)
        if 'search(' in query:
            q = (variables or {}).get('q')
            return {'search': {'results': {'hits': [{'document': dict(d)} for d in hits_per_query.get(q, hits_per_query.get('*', []))]}}}
        if 'books(where:{id:{_eq:$id}}' in query:
            i = variables['id']
            src = {int(DUP['id']): DUP, int(MAIN['id']): MAIN}[i]
            return {'books': [dict(src, id=i, editions=EDS[i], cached_tags={})]}
        return {}
    saved = (A.hc_query, dict(A.HC_CACHE), A.HARDCOVER_ENABLED, dict(A.HC_STATE))
    A.hc_query = hq; A.HARDCOVER_ENABLED = True; A.HC_STATE['disabled'] = False
    A.HC_CACHE.clear()
    if cached: A.HC_CACHE['L_x'] = {'id': cached}
    try:
        d, st = A.get_hardcover_data('L_x', ['The Thirty-Nine Steps'], ['John Buchan'], None, None, abs_series=[('Richard Hannay', '1')],
                                     lang='English', abs_title='The Thirty-Nine Steps', recent=recent)
    finally:
        A.hc_query = saved[0]; A.HC_CACHE.clear(); A.HC_CACHE.update(saved[1]); A.HARDCOVER_ENABLED = saved[2]; A.HC_STATE.update(saved[3])
    return d, st, calls


def test_rated_entry_beats_unrated_duplicate():
    d, st, _ = _lookup({'*': [DUP, MAIN]}, recent=True)
    assert d['slug'] == 'the-thirty-nine-steps' and d['count'] == 2400


def test_thin_duplicate_is_not_used_next_query_finds_the_book():
    # the author query finds only the duplicate; the title-only query finds the real entry
    d, st, _ = _lookup({'The Thirty-Nine Steps John Buchan': [DUP], 'The Thirty-Nine Steps': [MAIN]}, recent=True)
    assert d['slug'] == 'the-thirty-nine-steps' and 1915 in d['edition_years']


def test_thin_duplicate_alone_stays_as_fallback_but_decides_no_year():
    d, st, calls = _lookup({'*': [DUP]}, recent=True)
    assert d['slug'].startswith('the-thirty-nine-steps-8a88f551') and sum('search(' in c for c in calls) >= 2  # the other queries were asked
    assert A.hc_stub668(d)  # 1915 with one 2008 edition: the year step skips it on a recent book (no 'fits none of its editions' block)
    # a brand-new book's single unrated entry (year = its edition) is no stub
    assert not A.hc_stub668({'count': 0, 'year': 2025, 'edition_years': [2025]}) and not A.hc_stub668({'count': 4, 'year': 1915, 'edition_years': [2008]})


def test_library_book_unchanged():
    d, st, _ = _lookup({'*': [DUP]}, recent=False)
    assert d['slug'].startswith('the-thirty-nine-steps-8a88f551') and d['edition_years'] == [2008]


def test_cached_unrated_entry_searched_again_on_a_recent_book():
    A.HC_PREFETCH[int(DUP['id'])] = dict(DUP, id=int(DUP['id']), editions=EDS[int(DUP['id'])])
    try:
        d, st, calls = _lookup({'*': [DUP, MAIN]}, recent=True, cached=int(DUP['id']))
        assert d['slug'] == 'the-thirty-nine-steps' and any('search(' in c for c in calls)
        d, st, calls = _lookup({'*': [DUP, MAIN]}, recent=False, cached=int(DUP['id']))
        assert d['source'] == 'cache' and not any('search(' in c for c in calls)
    finally:
        A.HC_PREFETCH.pop(int(DUP['id']), None)


def test_thin_helpers():
    assert A.hc_thin668({'ratings_count': 0, 'editions': [{'release_date': '2008-01-01'}]})
    assert not A.hc_thin668({'ratings_count': 0, 'editions': [{'release_date': '2008-01-01'}, {'release_date': '1915-01-01'}]})
    assert not A.hc_thin668({'ratings_count': 3, 'editions': []}) and not A.hc_thin668({'users_count': 2})


# --- 2. genres ---
def _lads(p):
    return A.audible_result(p, p['asin'], 'www.audible.com')['meta_raw']['ladders']


def _p(asin, title, sub, lads, summary=''):
    return {'asin': asin, 'title': title, 'subtitle': sub, 'language': 'english', 'publisher_summary': summary, 'authors': [{'name': 'X Y'}],
            'category_ladders': [{'ladder': [{'name': n} for n in l]} for l in lads]}


def test_biography_title_keeps_bm():
    p = _p('B0HL77GCG5', 'The Biography of Stephen King', 'One of the most iconic figures of modern horror',
           [['Biographies & Memoirs', 'Art & Literature', 'Authors'], ['Literature & Fiction', 'Horror', 'Occult']])
    assert S.rebuild_genres(['Audiobook'], _lads(p))[:2] == ['Biographies & Memoirs', 'Authors']
    assert S.RE_BIO_TITLE668.search('The Life and Times of Hank Williams') and S.RE_BIO_TITLE668.search('Ingeborg Bachmann. Die Biografie')
    assert not S.RE_BIO_TITLE668.search('Life Is a Biography') and not S.RE_BIO_TITLE668.search('My Life')


def test_bare_fiction_root_kept_when_the_text_names_it():
    p = _p('B0HQDQ2VN6', 'Horsepower', '"A Gripping Equestrian Romance."', [['Home & Garden', 'Pets & Animal Care'], ['Romance'], ['Sports & Outdoors', 'Equestrian Sports']])
    assert 'Romance' in S.rebuild_genres(['Audiobook'], _lads(p))
    # a self-help book with a bare 'Romance' cross-listing and a how-to text keeps its non-fiction genres only
    p = _p('B0X', 'Date Smarter', 'A Step-by-Step Guide', [['Relationships, Parenting & Personal Development', 'Relationships', 'Love, Dating & Attraction'], ['Romance']],
           'In this book you will learn how to find your partner.')
    assert 'Romance' not in S.rebuild_genres(['Audiobook'], _lads(p))


def test_grammar_leaf_on_a_marketing_book():
    lads = [['Education & Learning', 'Words, Language & Grammar'], ['Money & Finance', 'E-Commerce']]
    assert 'Words, Language & Grammar' not in S.rebuild_genres(['Audiobook'], lads)
    # a writing guide keeps its writing leaf
    assert 'Writing & Publishing' in S.rebuild_genres(['Audiobook'], [['Education & Learning', 'Writing & Publishing'], ['Money & Finance', 'E-Commerce']])


# --- 3. labels / series ---
def test_number_word_labels():
    x = {'name': 'Dark Fae FBI Book', 'sequence': ''}
    assert A.label_num659(['Dark Fae FBI Buch eins'], x) == '1' and A.label_num659(['Dark Fae FBI Buch zwei'], x) == '2'
    assert A.own_label668('Dark Fae FBI Buch eins', [x]) and not A.own_label668('Dark Fae FBI Buch eins', [dict(x, sequence='2')])
    assert A.label_word668('A Different Story Book Five', x) is None


def test_publisher_series_name_as_subtitle():
    ser = [{'name': 'Encyclopocalypse Movie Tie-In Series', 'part': ''}]
    assert A.new_book_subtitle('Encyclopocalypse Movie Tie-In Series', [], ser, 'english', 'Squirm: The Novelization') == ''
    # a numbered series / a real subtitle stays
    assert not A.own_label668('Encyclopocalypse Movie Tie-In Series', [{'name': 'Encyclopocalypse Movie Tie-In Series', 'part': '3'}])
    assert not A.own_label668('The Long Road', [{'name': 'The Long Road', 'part': ''}])


def test_great_nations_quote_form():
    assert S.noser_label664('Book 7 of "The Great Nations" series') == ('', 'Great Nations', '7')
    assert S.noser_label664('Book 8 of the "Great Nations" Series') == ('', 'Great Nations', '8')


# --- 4. names ---
def test_escaped_author_byte():
    assert A.author_names667(['Javier Stac\\xedo']) == ['Javier Stacío']
    assert S.name_key('Javier Stac\\xedo') == S.name_key('Javier Stacío') and S.author_key('Javier Stac\\xedo') == S.author_key('Javier Stacio')
    assert S.unesc668('C:\\x00 path') == 'C:\\x00 path' and S.unesc668('Plain') == 'Plain'


# --- live regression f667 rerun 2026-12-13: 'The War of the Worlds' (B002V0KHZA) got the foreign import subtitle as its title ---
def test_subtitle_never_promoted_over_audibles_title():
    b = A.sub_to_title_blocked668
    assert b('The War of the Worlds', 'The War of the Worlds', "Death And The King's Horseman")
    assert b('Infinity Blade', 'Infinity Blade: Redemption', "Death And The King's Horseman", "Death And The King's Horseman")  # F666 pending
    assert not b('Infinity Blade', 'Infinity Blade: Redemption', 'Redemption') and not b('X', 'X', '')
    assert not b('Infinity Blade', 'Infinity Blade', 'Redemption', None, 'Redemption')  # Audible's own subtitle: F601 still swaps (r105)
    src = open(A.__file__, encoding='utf-8').read()
    assert "'lock_subtitle' not in tags and not nosw668_" in src and 'not keep652 and not nosw668_' in src
