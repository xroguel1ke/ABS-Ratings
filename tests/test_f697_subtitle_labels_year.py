"""F697 (user rules 2026-12-15): (1) Hardcover's subtitle fill passes the same new-book subtitle check as Audible's (Pines B09VNFV4XF:
Audible's 'Wayward Pines: 1' refused, then Hardcover's 'Wayward Pines: 2' filled); (2) '<Name>, Book N' / '<Name> Book N' / '<Name>: N' /
'<Name> #N' with <Name> loosely one of the book's series is a label (The Sum of All Fears B00IEIB2UC: 'Jack Ryan, Book 6' under 'A Jack Ryan
Novel (chronological order)' #7); (3) a foreign-language / edition-stub Hardcover match never decides the first-publication year against an
earlier Open Library year (rerun43A: Path of Destruction 'Il Sentiero della Distruzione' 2012 vs Open Library 2006; Vision of the Future /
Shadow Hunter ': Star Wars Legends' 1-rating entries 2011). Fixtures = the logged rows."""
import os
import sys
import tempfile
os.environ.setdefault('CONFIG_DIR', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
import abs_ratings as A  # noqa: E402
import year_source as Y  # noqa: E402
from test_shadow_p1 import run_book, _product, last  # noqa: E402

JR_AUD = [{'name': 'A Jack Ryan Novel (chronological order)', 'part': '7'}, {'name': 'A Jack Ryan Novel (publication order)', 'part': '5'}]  # meta_raw form


# ------------------------------------------------------------------------------------------------------------------- 2 series labels
def test_series_label697_forms():
    jr = [{'name': 'A Jack Ryan Novel (chronological order)', 'sequence': '7'}]
    wp = [{'name': 'Wayward Pines', 'sequence': '1'}]
    assert A.series_label697('Jack Ryan, Book 6', jr)
    assert A.series_label697('Jack Ryan Book 6', jr)
    assert A.series_label697('Jack Ryan #6', jr)
    assert A.series_label697('Wayward Pines: 2', wp) and A.series_label697('Wayward Pines: 1', wp)
    assert A.series_label697('The Wayward Pines Series, Book 2', wp)
    # real subtitles / another series' label stay
    for s_ in ('A Story of the French Revolution', 'Lockdown', 'Or the Necessity of Violence', 'Episode 1'):
        assert not A.series_label697(s_, jr + wp), s_
    assert not A.series_label697('Harry Bosch, Book 16', jr + wp)
    assert not A.series_label697('Jack Ryan, Book 6', [])
    # longer names / joined labels / bracketed edition notes keep their earlier rules (F661B, F662B, F584, F472)
    assert not A.series_label697('Sookie Stackhouse Southern Vampire Mystery #12', [{'name': 'Sookie Stackhouse', 'sequence': '11'}])
    assert not A.series_label697('Chainfire Trilogy, Part 3, Sword of Truth, Book 11', [{'name': 'Sword of Truth', 'sequence': '11'}])
    assert not A.series_label697('(20th Anniversary Edition), The Thrawn Trilogy, Book 1', [{'name': 'The Thrawn Trilogy', 'sequence': '1'}])


def test_new_book_subtitle_sum_of_all_fears():
    assert A.new_book_subtitle('Jack Ryan, Book 6', [{'name': 'Jack Ryan Universe', 'sequence': '7'}], JR_AUD, 'English', 'The Sum of All Fears') == ''
    assert A.new_book_subtitle('Jack Ryan, Book 6', [], JR_AUD, 'English', 'The Sum of All Fears') == ''
    assert A.new_book_subtitle('A Story of the French Revolution', [], [], 'English', 'A Tale of Two Cities') == 'A Story of the French Revolution'
    assert A.new_book_subtitle('Lockdown', [{'name': 'Escape from Furnace', 'sequence': '1'}], [], 'English', 'Escape from Furnace') == 'Lockdown'


def test_book_step_sum_of_all_fears():
    p = _product('B00IEIB2UC', 'The Sum of All Fears', ['Tom Clancy'], ['Michael Prichard'], 1700, sub='Jack Ryan, Book 6',
                 series=[('A Jack Ryan Novel (chronological order)', '7', 'S697a'), ('A Jack Ryan Novel (publication order)', '5', 'S697b')])
    c = run_book('Tom Clancy/Jack Ryan Universe/07 - The Sum of All Fears {Michael Prichard}',
                 {'title': 'Jack Ryan Universe, Book 7 - The Sum of All Fears', 'authors': [{'name': 'Tom Clancy'}], 'narrators': ['Michael Prichard'],
                  'asin': p['asin'], 'series': [{'id': 's', 'name': 'Jack Ryan Universe', 'sequence': '7'}]}, p)
    assert not last(c, 'subtitle'), c


# ------------------------------------------------------------------------------------------------------------------- 1 Hardcover fill
def test_hc_subtitle_refused_like_audible():
    wp = [{'name': 'Wayward Pines', 'sequence': '1'}]
    aud = {'meta_raw': {'series': [{'name': 'Wayward Pines', 'part': '1'}]}, 'authors_raw': ['Blake Crouch']}
    assert A.hc_sub_ok697('Wayward Pines: 2', {'series': wp}, aud, 'English', 'Pines') is None
    assert A.hc_sub_ok697('Or the Necessity of Violence', {'series': []}, None, 'English', 'Babel') == 'Or the Necessity of Violence'


def test_book_step_pines_no_hardcover_label():
    p = _product('B09VNFV4XF', 'Pines', ['Blake Crouch'], ['Paul Michael Garcia'], 600, sub='Wayward Pines: 1', series=[('Wayward Pines', '1', 'S697p')])
    hc = {'id': 5, 'slug': 'pines', 'url': 'https://hardcover.app/books/pines', 'source': 'search', 'title': 'Pines', 'subtitle': 'Wayward Pines: 2',
          'authors': ['Blake Crouch'], 'rating': 3.88, 'count': 898, 'series': [('Wayward Pines', 1)], 'genre_votes': None, 'year': None,
          'edition_years': [], 'contributions': [], 'alts': [], 'description': '', 'gr_ids': []}
    c = run_book('Blake Crouch/Wayward Pines/01 - Pines {Paul Michael Garcia}',
                 {'title': 'Pines (Unabridged)', 'authors': [{'name': 'Blake Crouch'}], 'narrators': ['Paul Michael Garcia'], 'asin': p['asin'],
                  'series': [{'id': 'w', 'name': 'Wayward Pines', 'sequence': '1'}]}, p, hc=hc)
    assert not last(c, 'subtitle'), c


# ------------------------------------------------------------------------------------------------------------------- 3 year
def test_decide_weak_hardcover_yields_to_earlier_open_library():
    # Path of Destruction: no Wikidata year, Open Library 2006, Hardcover 'Il Sentiero della Distruzione' 2012
    assert Y.decide([], 2012, {'y': 2006}, 2012, hc_weak='a foreign-language edition')[:2] == (2006, 'year_ol697')
    # the general F690 order is unchanged: a strong match / no weakness -> no decision (Rule of Two: Open Library 2008 vs Hardcover 2007)
    assert Y.decide([], 2012, {'y': 2006}, 2012)[:2] == (None, None)
    assert Y.decide([], 2007, {'y': 2008}, 2012, hc_weak='1 ratings')[:2] == (None, None)  # Open Library LATER: no
    # Wikidata still first
    assert Y.decide([{'q': 'Q1', 'l': True, 'y': [1998], 's': []}], 2011, {'y': 2005}, 2013, hc_weak='x')[:2] == (1998, 'year_wikidata')


def test_hc_weak697_real_matches():
    assert A.hc_weak697({'title': 'Il Sentiero della Distruzione', 'count': 3}, 'English') == 'a foreign-language edition'
    assert 'Star Wars Legends' in A.hc_weak697({'title': 'Vision of the Future: Star Wars Legends', 'count': 1}, 'English')
    assert 'Star Wars Legends' in A.hc_weak697({'title': 'Shadow Hunter: Star Wars Legends', 'count': 1}, 'English')
    assert A.hc_weak697({'title': 'Path of Destruction', 'count': 2}, 'English') == '2 ratings'
    assert A.hc_weak697({'title': 'Rule of Two', 'count': 10}, 'English') == ''
    assert A.hc_foreign697('Il Sentiero della Distruzione', 'English') and not A.hc_foreign697('Path of Destruction', 'English')
    assert not A.hc_foreign697('Il Sentiero della Distruzione', None)  # book language unknown: no claim


def test_year690_open_library_beats_weak_hardcover():
    saved = (A.YS.ENABLED, A.YS.lookup, A.user_year666)
    A.YS.ENABLED = True
    A.YS.lookup = lambda key, titles, authors, want_ol=False, **k: ({'wd': [], 'ol': {'y': 2006, 't': 'Path of Destruction : Star Wars Legends'}}, None)
    A.user_year666 = lambda *a, **k: False
    writes = []
    try:
        meta = {'publishedYear': '2012'}
        assert A.year690('i', 'L_f697', 'Path of Destruction', meta, [], ['Path of Destruction'], ['Drew Karpyshyn'], 2012, 2012, True,
                         update=lambda *a, **k: writes.append(a[3]) or True, hc_weak=A.hc_weak697({'title': 'Il Sentiero della Distruzione', 'count': 3}, 'English'))
        assert writes == [{'publishedYear': '2006'}] and meta['publishedYear'] == '2006', writes
        # a strong Hardcover match: F690 unchanged (no decision)
        meta = {'publishedYear': '2012'}
        assert not A.year690('i', 'L_f697b', 'Path of Destruction', meta, [], ['Path of Destruction'], ['Drew Karpyshyn'], 2012, 2012, True,
                             update=lambda *a, **k: writes.append(a[3]) or True, hc_weak='')
    finally:
        A.YS.ENABLED, A.YS.lookup, A.user_year666 = saved


def _lookup(asin, ed_hit, search_hits):
    asked = []

    def hq(query, variables=None):
        asked.append(query.split('(')[1][:8] if '(' in query else query)
        if 'editions(where:$w' in query: return {'editions': [ed_hit]} if ed_hit else {'editions': []}
        if 'search(' in query: return {'search': {'results': {'hits': [{'document': dict(h)} for h in search_hits]}}}
        if 'books(' in query: return {'books': [{'release_year': (search_hits or [{}])[0].get('release_year'), 'editions': [], 'cached_tags': {}}]}
        return None
    saved = (A.hc_query, dict(A.HC_CTX))
    A.hc_query = hq
    A.HC_CTX.update({'lang': 'English', 'recent': False, 'title': None, 'kin': set()})
    try: return A._hardcover_lookup('L_f697l', ['Path of Destruction'], ['Drew Karpyshyn'], asin, None, None, False, [('Darth Bane', '1')]), asked
    finally:
        A.hc_query = saved[0]; A.HC_CTX.clear(); A.HC_CTX.update(saved[1])


def test_asin_hit_foreign_edition_searches_by_title():
    it = {'id': 91, 'slug': 'il-sentiero-della-distruzione', 'title': 'Il Sentiero della Distruzione', 'rating': 3.83, 'ratings_count': 3,
          'release_year': 2012, 'alternative_titles': ['Path of Destruction'], 'contributions': [{'author': {'name': 'Drew Karpyshyn'}}],
          'featured_series': {'series': {'name': 'Darth Bane'}, 'position': 1}}
    ed = {'title': 'Il Sentiero della Distruzione', 'asin': 'B009PSMXXU', 'book': it}
    en = {'id': '92', 'slug': 'path-of-destruction', 'title': 'Path of Destruction', 'author_names': ['Drew Karpyshyn'], 'rating': 3.9,
          'ratings_count': 2000, 'release_year': 2006}
    res, asked = _lookup('B009PSMXXU', ed, [en])
    assert res and res.get('title') == 'Path of Destruction' and res.get('year') == 2006, (res, asked)
    # nothing in the book's language found: the foreign entry stays (its year is never used - hc_foreign697)
    res, _ = _lookup('B009PSMXXU', ed, [])
    assert res and res.get('title') == 'Il Sentiero della Distruzione', res
