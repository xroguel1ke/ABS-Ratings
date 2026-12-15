"""F688 (batch 40, live rerun 2026-12-15): stale cross-listing genres of the series task go (mark + series drop), anthology shelves on a
series novel, bare Romance root without a love story, Hardcover's Science Fiction against one Fantasy cross-listing, LitRPG hint kept on
new books, stale narrator co-author, no series-label subtitle written, '&' / 'und' title rewrite."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f688_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402

gk = S.genre_key


def _prod(ladders=(), title='T', summary='', series=(), language='english'):
    return {'asin': 'B000000001', 'title': title, 'authors': [{'name': 'Jane Doe'}], 'publisher_name': 'Pub', 'language': language,
            'publisher_summary': summary, 'series': [{'title': n, 'sequence': s} for n, s in series],
            'category_ladders': [{'ladder': [{'name': n} for n in lad]} for lad in ladders]}


LOST = [['Literature & Fiction', 'Anthologies & Short Stories', 'Anthologies'],
        ['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Anthologies & Short Stories'],
        ['Science Fiction & Fantasy', 'Fantasy'], ['Science Fiction & Fantasy', 'Science Fiction', 'Adventure']]
SUM_LOST = ("It is now six years since the secret disaster at Jurassic Park, six years since the extraordinary dream of science and imagination "
            "came to a crashing end - the dinosaurs destroyed, the park dismantled. There are rumors that something has survived.")


# (A3) anthology shelves on a numbered series novel
def test_story_xlist688():
    out = S.story_xlist688(LOST, 'The Lost World | ', SUM_LOST, ['2'])
    assert out == [['Mystery, Thriller & Suspense', 'Thriller & Suspense'], LOST[2], LOST[3]]
    assert S.story_xlist688(LOST, 'The Lost World | ', SUM_LOST, []) == LOST                              # no numbered series
    assert S.story_xlist688(LOST, 'The Lost World | ', SUM_LOST, ['0.5']) == LOST                         # a .5 volume may be a collection
    assert S.story_xlist688(LOST, 'The Last Wish | ', 'Seven tales of Geralt the witcher.', ['1']) == LOST  # the text names a collection
    assert S.story_xlist688(LOST, 'X | ', '', ['1']) == LOST                                               # no summary
    assert S.story_xlist688(LOST[:2], 'X | ', SUM_LOST, ['1']) == LOST[:2]                                 # nothing else left


def test_lost_world_audible_result_and_mark():
    r = A.audible_result(_prod(LOST, 'The Lost World', SUM_LOST, [('Jurassic Park', '2')]), 'B002V1CO82', 'www.audible.com')
    lads = r['meta_raw']['ladders']
    assert not any('Anthologies' in ' '.join(l_) for l_ in lads)
    assert not any('Antholog' in c_['name'] for c_ in r['meta_raw']['categories'])
    assert 'shortstories' in r['meta_raw']['xl688']
    assert 'thriller' not in r['meta_raw']['xl688'] and 'sciencefiction' not in r['meta_raw']['xl688']
    assert 'Short Stories' not in S.rebuild_genres(['Thriller', 'Science Fiction'], lads, 6, None, {'Fantasy': 0, 'Science Fiction': 7})


# (A2) bare Romance root next to a fiction ladder without a love story
PRINZ_SUM = ("Prinzessin Dylia, die sich selbst Prinzessin Insomnia nennt, ist die schlafloseste Prinzessin von ganz Zamonien. Eines Nachts "
             "erhält sie Besuch von einem alptraumfarbenen Nachtmahr. Walter Moers erzählt dieses Märchen aus der zamonischen Spätromantik.")


def test_bare_romance_xl688():
    assert S.bare_romance_xl688('Romance', 'Prinzessin Insomnia | ', PRINZ_SUM)
    assert not S.bare_romance_xl688('Romance', 'X | ', PRINZ_SUM + ' Sie verliebt sich in den Gnom.')
    assert not S.bare_romance_xl688('Romance', 'Arctic Ice Love | ', 'A hockey player and a figure skater share a rink for one long winter season of training.')
    assert not S.bare_romance_xl688('Romance', 'X | ', 'Short text.')          # no summary to judge -> F646 as before
    assert not S.bare_romance_xl688('Fantasy', 'X | ', PRINZ_SUM)


def test_prinzessin_audible_result():
    lads = [['Liebesromane'], ['Science Fiction & Fantasy', 'Fantasy', 'Humor']]
    r = A.audible_result(_prod(lads, 'Prinzessin Insomnia & der alptraumfarbene Nachtmahr', PRINZ_SUM, [('Zamonien', '7')], 'german'),
                         'B0748MMN54', 'www.audible.de')
    assert ['Romance'] not in r['meta_raw']['ladders']
    assert r['meta_raw']['xl688'] == ['romance']
    r = A.audible_result(_prod(lads, 'Prinzessin', PRINZ_SUM + ' Doch dann verliebt sie sich.', [('Zamonien', '7')], 'german'), 'B0748MMN54', 'www.audible.de')
    assert ['Romance'] in r['meta_raw']['ladders'] and r['meta_raw']['xl688'] == []


# (A1) Second Foundation: F687's dropped Technothrillers shelf -> marked
SF2 = [['Literature & Fiction', 'Action & Adventure', 'Classics'], ['Literature & Fiction', 'Classics'],
       ['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Technothrillers'],
       ['Science Fiction & Fantasy', 'Fantasy'], ['Science Fiction & Fantasy', 'Science Fiction', 'Adventure']]
SUM_SF2 = "The Foundation series is Isaac Asimov's iconic masterpiece. The Mule has seized the First Foundation and searches for the Second."


def test_second_foundation_mark():
    r = A.audible_result(_prod(SF2, 'Second Foundation', SUM_SF2, [('Foundation', '3')]), 'B003D8S2ME', 'www.audible.com')
    assert set(r['meta_raw']['xl688']) == {'thriller', 'technothrillers'}
    # nothing filtered -> no mark
    r = A.audible_result(_prod(SF2[3:], 'X', SUM_SF2, [('Foundation', '3')]), 'B003D8S2ME', 'www.audible.com')
    assert r['meta_raw']['xl688'] == []


def _rec(i, ser, genres, seq='1'):
    return {'lib': 'L', 'id': i, 'title': i, 'series': [{'name': ser, 'sequence': seq}], 'authors': ['Isaac Asimov'], 'genres': list(genres),
            'tags': set(), 'year': '1953', 'added': time.time() * 1000}


FOUND = [['Science Fiction & Fantasy', 'Science Fiction', 'Space Opera'], ['Literature & Fiction', 'Classics'],
         ['Science Fiction & Fantasy', 'Science Fiction', 'Hard Science Fiction']]


def _series_run(recs, ladders, drops):
    ctx = {'abs_update': lambda *a, **k: True, 'dry_run': True, 'genre_max': 6, 'genre_series_drops': drops, 'genre_ladders': ladders,
           'genre_drops': {}, 'genre_hc': {}}
    S.series_genre_fill(ctx, recs)
    return ctx


def test_series_task_drops_marked_genres_keeps_sibling_genres():
    sf2 = ['Classics', 'Thriller', 'Science Fiction', 'Technothrillers', 'Hard Science Fiction', 'Space Opera']
    recs = [_rec('sf2', 'Foundation', sf2, '3')] + [_rec(x, 'Foundation', ['Classics', 'Science Fiction', 'Hard Science Fiction', 'Space Opera'], n)
                                                   for x, n in (('f1', '1'), ('f2', '2'), ('f4', '4'))]
    lads = {'L_sf2': [l_ for l_ in SF2 if l_[-1] != 'Technothrillers'], 'L_f1': FOUND, 'L_f2': FOUND, 'L_f4': FOUND}
    drops = {S.XL688_PREFIX + 'L_sf2': ['technothrillers', 'thriller']}
    ctx = _series_run(recs, lads, drops)
    assert recs[0]['genres'] == ['Classics', 'Science Fiction', 'Hard Science Fiction', 'Space Opera']
    assert ctx['genre_series_drops'][S.XL688_PREFIX + 'L_sf2'] == ['technothrillers', 'thriller']  # the mark stays
    assert {'thriller', 'technothrillers'} <= set(ctx['genre_series_drops']['L_sf2'])
    # second run: nothing moves (no ping-pong)
    before = list(recs[0]['genres'])
    _series_run(recs, lads, ctx['genre_series_drops'])
    assert recs[0]['genres'] == before
    # the book step's rebuild with the series drops agrees
    assert S.rebuild_genres(before, lads['L_sf2'], 6, set(ctx['genre_series_drops']['L_sf2']), {'Fantasy': 4, 'Science Fiction': 10}) == before


OWK_L = [['Science Fiction & Fantasy', 'Science Fiction', 'Adventure'], ['Science Fiction & Fantasy', 'Science Fiction', 'Time Travel']]


def test_series_task_shared_misfiling_is_no_support():
    recs = [_rec('owk', 'Impossible Times', ['Romance', 'Science Fiction'], '1'), _rec('lw', 'Impossible Times', ['Science Fiction', 'Young Adult'], '2'),
            _rec('di', 'Impossible Times', ['Romance', 'Science Fiction'], '3')]
    lads = {'L_owk': OWK_L, 'L_lw': OWK_L, 'L_di': OWK_L}
    drops = {S.XL688_PREFIX + 'L_owk': ['romance'], S.XL688_PREFIX + 'L_di': ['romance']}
    _series_run(recs, lads, drops)
    assert 'Romance' not in recs[0]['genres'] and 'Romance' not in recs[2]['genres']
    # most other volumes carry it WITHOUT a mark -> it stays
    recs = [_rec('owk', 'S', ['Romance', 'Science Fiction'], '1')] + [_rec(x, 'S', ['Romance', 'Science Fiction'], n) for x, n in (('b', '2'), ('c', '3'))]
    _series_run(recs, {'L_owk': OWK_L, 'L_b': OWK_L, 'L_c': OWK_L}, {S.XL688_PREFIX + 'L_owk': ['romance']})
    assert 'Romance' in recs[0]['genres']


def test_xl688_effective():
    sib = [_rec('b', 'S', ['Romance']), _rec('c', 'S', ['Romance'])]
    assert S.xl688_effective({'romance'}, None, sib, {}) == set()
    assert S.xl688_effective({'romance'}, None, sib, {'L_b': {'romance'}, 'L_c': {'romance'}}) == {'romance'}
    assert S.xl688_effective({'romance'}, None, [], {}) == {'romance'}


# (A4) Parable of the Talents: one Fantasy cross-listing against Hardcover's Science Fiction
PAR = [['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Suspense'], ['Science Fiction & Fantasy', 'Fantasy', 'Paranormal & Urban', 'Contemporary'],
       ['Science Fiction & Fantasy', 'Science Fiction']]


def test_parable_hc_science_fiction688():
    m, s, d = S.genres_from_audible(PAR, None, {'Fantasy': 0, 'Science Fiction': 4})
    assert 'Science Fiction' in m and 'Fantasy' not in m and not s
    assert S.rebuild_genres(['Thriller', 'Fantasy', 'Contemporary Fantasy', 'Dystopian'], PAR, 6, None, {'Fantasy': 0, 'Science Fiction': 4}) \
        == ['Thriller', 'Science Fiction', 'Dystopian']
    # one Fantasy vote, too few Science Fiction votes, or no Hardcover data: Audible's rule (a) as before
    for hc in ({'Fantasy': 1, 'Science Fiction': 9}, {'Fantasy': 0, 'Science Fiction': 3}, None):
        assert 'Fantasy' in S.genres_from_audible(PAR, None, hc)[0]
    # two real Fantasy ladders: not a lone cross-listing
    two = PAR + [['Science Fiction & Fantasy', 'Fantasy', 'Epic']]
    assert 'Fantasy' in S.genres_from_audible(two, None, {'Fantasy': 0, 'Science Fiction': 9})[0]


# (D) LitRPG named in the summary is the book's own evidence
def test_litrpg_hint_from_summary688():
    sm = "Survive, adapt, and level up once more in this LitRPG Adventure as Drake and his party battle through a deadly landscape."
    assert 'LitRPG' in S.genre_hints(['Dual Class 2'], sm, 'Podium', None, [['Science Fiction & Fantasy', 'Fantasy', 'Action & Adventure']], ['Fantasy', 'LitRPG'])
    src = open(A.__file__, encoding='utf-8').read()
    assert '| {_gk(x) for x in hint_all688_ if isinstance(x, str)}' in src  # F666's Audible set holds the hints the book has already


# (B) stale narrator co-author
def test_stale_coauthor688():
    last = {'source': 'audible_meta', 'old': [{'name': 'Margaret Cheney'}], 'new': [{'name': 'Margaret Cheney'}, {'name': 'Cassandra Campbell'}]}
    cur = ['Margaret Cheney', 'Cassandra Campbell']
    assert A.stale_coauthor688(cur, last, ['Cassandra Campbell']) == ['Cassandra Campbell']           # a narrator of this book
    hc = {'_cc_ok': True, 'contributions': [{'author': {'name': 'Nelson Mandela'}, 'contribution': 'Author'}]}
    last2 = {'source': 'audible_meta', 'old': [{'name': 'Nelson Mandela'}], 'new': [{'name': 'Nelson Mandela'}, {'name': 'Sharon Gelman'}]}
    assert A.stale_coauthor688(['Nelson Mandela', 'Sharon Gelman'], last2, ['Michael Boatman'], None, hc) == ['Sharon Gelman']
    # an author page on Audible, a write of another source, an import author (not added by us), a lone author: nothing
    assert A.stale_coauthor688(cur, last, ['Cassandra Campbell'], [{'name': 'Cassandra Campbell', 'asin': 'B0X'}]) == []
    assert A.stale_coauthor688(cur, dict(last, source='hardcover_meta'), ['Cassandra Campbell']) == []
    assert A.stale_coauthor688(cur, dict(last, old=cur), ['Cassandra Campbell']) == []
    assert A.stale_coauthor688(['Cassandra Campbell'], last, ['Cassandra Campbell']) == []
    hc_ok = {'_cc_ok': True, 'contributions': [{'author': {'name': 'Nelson Mandela'}, 'contribution': 'Author'},
                                                {'author': {'name': 'Sharon Gelman'}, 'contribution': 'Author'}]}
    assert A.stale_coauthor688(['Nelson Mandela', 'Sharon Gelman'], last2, ['Michael Boatman'], None, hc_ok) == []  # Hardcover credits her


# (C) no label of a series the book is not listed in is written on a new book
def test_series_label_write688():
    smiley = [{'name': 'George Smiley', 'sequence': '5'}]
    assert A.series_label_write688('The Karla Trilogy, Book 1', None, None, smiley)
    assert A.series_label_write688('Book 2 of the Shadow of Terra', None, None, [{'name': 'The Duchy of Terra', 'sequence': '8'}])
    assert A.series_label_write688('A Novel in the Safehold Series', None, None, [])
    # a (sub-)series Audible lists for the product: left to F463 / F584 (Confessor keeps 'Chainfire Trilogy, Part 3')
    assert not A.series_label_write688('Chainfire Trilogy, Part 3', None, None, [{'name': 'Sword of Truth', 'sequence': '11'}, {'name': 'Chainfire Trilogy', 'part': '3'}])
    assert not A.series_label_write688('The Karla Trilogy, Book 1', None, None, smiley + ['Karla Trilogy'])
    assert not A.series_label_write688('An Illustrated History of the Targaryen Dynasty, Volume One', None, None, [])  # F472: a real subtitle
    assert not A.series_label_write688('(20th Anniversary Edition), The Thrawn Trilogy, Book 1', None, None, [])
    assert not A.series_label_write688('Man Out of Time', None, None, [])
    assert not A.series_label_write688('', None, None, [])


# (E) '&' / 'und' and small-word case only
def test_amp_case_only688():
    assert A.amp_case_only688('Rumo & die Wunder im Dunkeln', 'Rumo und Die Wunder im Dunkeln')
    assert A.amp_case_only688('Rumo & die Wunder im Dunkeln', 'Rumo und die Wunder im Dunkeln')
    assert A.amp_case_only688('Pride & Prejudice', 'Pride and Prejudice')
    assert not A.amp_case_only688('Harry Potter And The Goblet', 'Harry Potter and the Goblet')   # Audible fixes the case: taken
    assert not A.amp_case_only688('GUARDS! GUARDS!', 'Guards! Guards!')                          # capitals junk
    assert not A.amp_case_only688('Rumo & die Wunder', 'Rumo und die Wunder im Dunkeln')          # more words
    assert not A.amp_case_only688('Rumo & die Wunder', 'Rumo: Die Wunder')                        # punctuation / other word
    assert not A.amp_case_only688('Same Title', 'Same Title')
