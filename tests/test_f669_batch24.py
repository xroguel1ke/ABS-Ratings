"""F669 (batch 24, reviews review300_g29 / g30 / g31 + the live run f668 of 2026-12-13): author names with different first names
never collapse, series genres only from volumes of the same author / the same series name, no bare 'Romance' on a first-person
self-help title, the F666 subtitle removal decided once after Hardcover, more promo subtitles and own labels."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f669_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402

SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), encoding='utf-8').read()

DAO = ['London Gemach DAO', 'Grace Gemach DAO', 'Maria Gemach DAO', 'Ari Gemach DAO']


# --- P1: author mapping (review300_g29 B0HDJPCSHY) ---
def test_author_map_keeps_different_first_names():
    cur = ['Justin Goldston PhD', 'Alise G. Rune Publishing', 'Sydney Goldston'] + DAO
    assert A.author_map669(cur, ['Justin Goldston PhD', 'Sydney Goldston'] + DAO) == ['Justin Goldston PhD', 'Sydney Goldston'] + DAO
    # the same person in another spelling keeps the import spelling (old behaviour)
    assert A.author_map669(['R. A. Salvatore'], ['R.A. Salvatore']) == ['R. A. Salvatore']
    assert A.author_map669(['Rob Rowe', 'Kim Lee'], ['R. Rowe']) == ['Rob Rowe']
    # a loose match with another first name is only taken when nothing better is left, and never twice
    assert A.author_map669(['Mary Jane Watson'], ['Jane Watson']) == ['Mary Jane Watson']
    assert A.author_map669(['London Gemach DAO'], ['London Gemach DAO', 'Grace Gemach DAO']) == ['London Gemach DAO', 'Grace Gemach DAO']
    assert A.author_map669(['A B', 'A B'], ['A B']) == ['A B']


def test_first_compat():
    assert A.first_compat669('J. F. Brink', 'JF Brink') and A.first_compat669('Dr. Jane Roe', 'Jane Roe') and A.first_compat669('Shirtaloon', 'Travis Deverell')
    assert not A.first_compat669('London Gemach DAO', 'Grace Gemach DAO') and not A.first_compat669('Ian Banks', 'Brian Banks')


def test_author_sites_use_the_map():
    assert SRC.count('author_map669(') == 4  # definition + three mapping sites
    assert "next((a_ for a_ in authors if match_author([a_], b_)), b_)" not in SRC


# --- P2: series genres across authors (review300_g31 #191 B0HHPN7DTZ) ---
def _rec(i, ser, au, genres):
    return {'lib': 'L', 'id': i, 'title': i, 'series': [{'name': ser, 'sequence': '1'}], 'authors': au, 'genres': list(genres), 'tags': set(), 'year': '2025', 'added': __import__('time').time() * 1000}


def test_series_genre_fill_needs_author_or_same_name():
    ctx = {'abs_update': lambda *a, **k: True, 'dry_run': True, 'genre_max': 6, 'genre_series_drops': {}}
    recs = [_rec('r', 'Destiny Series', ['Felicia Jedlicka'], ['Romance', 'Science Fiction']),
            _rec('a', 'Destiny Cycle', ['Yrsillar'], ['Science Fiction', 'LitRPG']), _rec('b', 'Destiny Cycle', ['Yrsillar'], ['Science Fiction', 'LitRPG']),
            _rec('c', 'Destiny Cycle', ['Yrsillar'], ['Science Fiction', 'LitRPG'])]
    assert S.series_key('Destiny Series') == S.series_key('Destiny Cycle')
    S.series_genre_fill(ctx, recs)
    assert 'LitRPG' not in recs[0]['genres']
    # the same author: filled as before
    recs = [_rec('r', 'Destiny Series', ['Yrsillar'], ['Science Fiction'])] + [_rec(x, 'Destiny Cycle', ['Yrsillar'], ['Science Fiction', 'LitRPG']) for x in 'abc']
    S.series_genre_fill(ctx, recs)
    assert 'LitRPG' in recs[0]['genres']
    # a shared world under ONE name by several writers ('A Jack Ryan Novel'): filled as before
    recs = [_rec('r', 'Jack Ryan', ['Marc Cameron'], ['Thriller'])] + [_rec(x, 'Jack Ryan', [w], ['Thriller', 'Espionage'])
                                                                         for x, w in (('a', 'Tom Clancy'), ('b', 'Mark Greaney'), ('c', 'Tom Clancy'))]
    S.series_genre_fill(ctx, recs)
    assert 'Espionage' in recs[0]['genres']


# --- P3: bare fiction root (review300_g30 B0HMTPHT38) ---
def test_bare_root_not_on_first_person_self_help():
    t = 'Familiarity VS Compatibility: The Patterns I Learned in Childhood Followed Me Into Love | '
    sm = ('Ebonye Averee spent years believing she was simply unlucky in love. Different men. Different relationships. Different '
          'circumstances.Yet something kept feeling strangely familiar.Long before she understood love, Ebonye learned about relationships')
    lads = [['Relationships, Parenting & Personal Development', 'Personal Development'], ['Relationships, Parenting & Personal Development', 'Relationships', 'Abuse']]
    assert not S.bare_fic_root668('Romance', t, sm, lads)
    # a told story next to a self-help shelf needs a genre / novel word now; one with it stays (F668 'The Winter Market Promise')
    assert not S.bare_fic_root668('Romance', 'Second Spring | ', sm, lads)
    assert S.bare_fic_root668('Romance', 'Second Spring | ', 'A sweet small-town romance about two neighbours who ' + sm, lads)
    # F668 cases unchanged
    assert S.bare_fic_root668('Romance', 'Horsepower | ', 'Kate is a gripping equestrian romance about a rider and her horse at the summer show circuit', [['Sports & Outdoors', 'Equestrian Sports']])
    # first-person title: a novel word in the text still keeps it
    assert S.bare_fic_root668('Romance', 'My Summer With You | A Novel', sm, [])


# --- P4: F666 subtitle removal after Hardcover (live run f668 Sad Cypress / The Exchange) ---
def test_subtitle_removal_waits_for_hardcover_also_with_an_audible_label():
    i = SRC.index("if s666_ == '':")
    assert "sub666_pending_ = meta['subtitle']" in SRC[i:i + 900]
    assert "and not str(aud_data.get('subtitle_raw') or '').strip():\n                                # follow-up 2026-12-13" not in SRC
    j = SRC.index('hs669_ = (hc_title_tail(')
    assert SRC.index("sst_record(key, 'hardcover'") < j < SRC.index("(new book; Audible's verified edition has none, Hardcover does not back it)")


# --- promo subtitles (g29 D, g30 D, g31 D) ---
def test_promo_subtitles():
    for x in ('Amazon Storyteller Finalist', 'A Financial Times Best Book of 2026', 'A funny urban crime comedy that will have you laughing out loud',
              'A compelling mystery with a surprise twist that will keep you guessing till the end.', "'Best Book on the Housing Crisis' – The Guardian",
              '“The true tale of family dysfunction, the mob, sex, drugs & Rock N Roll.”', 'Atemraubend und elektrisierend – das Hörbuch zur Amazon-Serie',
              'An uplifting and heartwarming read of community, friendship and the joy of books, BRAND NEW for Autumn 2026!', 'Your Perfect Summer Beach Read!',
              '90th Anniversary Deluxe Edition of the Epic Modern Fantasy Classic, with a Foreword by Christopher Paolini'):
        assert A.promo_sub667(x) == '', x
    assert A.promo_sub667('Entspannt bleiben trotz Vollspackos und anderer Widrigkeiten. Die Fortsetzung des Weltbestsellers.') == \
        'Entspannt bleiben trotz Vollspackos und anderer Widrigkeiten.'
    for x in ('The Patterns I Learned in Childhood', 'A Story About Summer', 'Variorum Second Edition', "Notes from a Finalist's Diary",
              'The Will to Keep You Safe', "'Tis the Season - A Christmas Story"):
        assert A.promo_sub667(x) is None, x


# --- own labels (g30 B) ---
def test_own_labels():
    assert A.own_label667('Book #3 in the Dallin Series', [{'name': 'Dallin', 'sequence': '3'}])
    assert A.own_label667('Band 4 der Asien-Saga', [{'name': 'Asian Saga', 'sequence': '4'}])
    assert not A.own_label667('Band 5 der Asien-Saga', [{'name': 'Asian Saga', 'sequence': '4'}])
    assert not A.own_label667('Book 2 in the Sky', [{'name': 'Dallin', 'sequence': '3'}])


def test_series_genre_guard_gated_to_new_books():
    # an existing library book (added long ago) keeps the old behaviour unless NEW_RULES_LIBRARY is on
    old = lambda: [dict(_rec('r', 'Destiny Series', ['Felicia Jedlicka'], ['Romance', 'Science Fiction']), added=0)] + \
        [_rec(x, 'Destiny Cycle', ['Yrsillar'], ['Science Fiction', 'LitRPG']) for x in 'abc']
    recs = old()
    S.series_genre_fill({'abs_update': lambda *a, **k: True, 'dry_run': True, 'genre_max': 6, 'genre_series_drops': {}}, recs)
    assert 'LitRPG' in recs[0]['genres']
    recs = old()
    S.series_genre_fill({'abs_update': lambda *a, **k: True, 'dry_run': True, 'genre_max': 6, 'genre_series_drops': {}, 'new_rules_library': True}, recs)
    assert 'LitRPG' in recs[0]['genres']  # NEW_RULES_LIBRARY (default on) does not switch the guard on for existing books
