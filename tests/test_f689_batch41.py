"""F689 (batch 41, real-import replay b39_rn2 + user decision 2026-12-15 'publishedYear = first book publication, Hardcover trusted'):
early-year edition weighing (hc_early_year665), old stub years, Hardcover year cache data, collection words (story_xlist688), Audible
subtitle = an Audible series name, own-ASIN 1 % runtime match with Hardcover-backed subtitle, title-cased foreign Hardcover subtitle,
narrator letter case, self-correction of our own refused subtitle / title writes."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f689_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402

SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), encoding='utf-8').read()


# (1) publication year
def test_early_year_weighed_against_recording_editions():
    # realimp editions (Hardcover, earliest 60 dated): Fall of Giants 2005 x8 / 2010 x51 -> 2010; Lamentation 2000/2001 against 8 of 2014/15
    fog = [2005] * 8 + [2007] + [2010] * 51
    assert A.hc_early_year665(2005, fog, 2010)[0] == 2010
    lam = [2000, 2001, 2014, 2014, 2014, 2014, 2014, 2015, 2015, 2015, 2021]
    assert A.hc_early_year665(2000, lam, 2015)[0] == 2014
    # The Year of the Locust (via ASIN): 2018 x1, 2022 x2 (pre-release), 2023 x4, 2024 -> 2023
    assert A.hc_early_year665(2018, [2018, 2022, 2022, 2023, 2023, 2023, 2023, 2024], 2024)[0] == 2023
    # never after the recording
    assert A.hc_early_year665(2016, [2016, 2025, 2025, 2025, 2025], 2024)[0] == 2024


def test_early_year_kept_hardcover_trusted():
    # an early year with a share of its own stays Hardcover's (Livewired 2014 x5 / 2020 x5)
    assert A.hc_early_year665(2014, [2014] * 5 + [2020] * 5, 2020) is None
    # too few editions either way: user decision - Hardcover's year (The Last Full Measure 1998, one edition; Book of Humans 2016)
    assert A.hc_early_year665(1998, [1998], 2020) is None
    assert A.hc_early_year665(2016, [2017, 2018, 2019], 2019) is None
    assert A.hc_early_year665(2012, [], 2014) is None
    # an older book's reprints between its first edition and the recording: no move
    assert A.hc_early_year665(2001, [2001, 2004, 2006, 2008, 2009, 2010, 2012, 2012, 2012, 2012], 2012) is None
    # more than 20 years before the recording: a classic, never moved
    assert A.hc_early_year665(1984, [1984, 2015, 2015, 2015, 2015], 2015) is None
    # a library book never gets the recording-time year from the rule (only the block), a new book does
    assert A.hc_year_backed666(2005, '2010', 2010, [2005] * 8 + [2010] * 51, True)[0] == 2010
    assert A.hc_year_backed666(2005, '2010', 2010, [2005] * 8 + [2010] * 51, False)[0] is None


def test_stub_old_year():
    assert A.stub_old_year689(1915, 2007) and A.stub_old_year689('1895', '2011')
    assert not A.stub_old_year689(2008, 2020) and not A.stub_old_year689(None, 2020) and not A.stub_old_year689(1915, None)
    blk = SRC[SRC.index('stub689_ = False'):][:1400]
    assert 'hc_stub668(hc_data) and stub_old_year689(hy_, ay_)' in blk
    assert '(stub689_ or hc_year_plausible(hy_, hc_data.get(\'edition_years\'), ln457_))' in SRC


def test_cache_entry_keeps_year_and_editions():
    A.HC_CACHE.clear()
    e = A.hc_cache_entry('k', {'id': 5, 'slug': 's', 'year': 2005, 'edition_years': [2005, 2010, 2010]})
    assert e['y'] == 2005 and e['ey'] == [2005, 2010, 2010]
    A.HC_CACHE['k'] = e
    e2 = A.hc_cache_entry('k', {'id': 5, 'slug': 's'})  # a rating-only answer keeps the stored data of the same book
    assert e2['y'] == 2005 and e2['ey'] == [2005, 2010, 2010]
    assert 'y' not in A.hc_cache_entry('k', {'id': 6, 'slug': 't'})
    A.HC_CACHE.clear()


# (5) collection words
LADS = [['Literature & Fiction', 'Anthologies & Short Stories', 'Anthologies'],
        ['Mystery, Thriller & Suspense', 'Mystery', 'Traditional Detectives']]


def test_story_words():
    long_ = 'Hercule Poirot and Captain Hastings solve their first mysteries in London, from a missing heiress to a stolen jewel and more.'
    for t in ("Poirot's Early Cases", 'The Complete Omnibus', 'Die frühen Fälle', 'Kurzkrimis aus dem Norden', 'A Casebook'):
        assert S.story_xlist688(LADS, t, long_, ['38']) == LADS, t
    cut = S.story_xlist688(LADS, 'The Lost World', long_, ['2'])
    assert cut != LADS and all('Anthologies' not in l_ for l_ in cut)


# (2) subtitles
def test_subtitle_series_name():
    fs = [{'name': 'Unfettered', 'sequence': '1'}]
    aus = [{'name': 'Unfettered', 'part': '', 'asin': 'B07MJTWRBW'}, {'name': 'Tales by Masters of Fantasy', 'part': '1', 'asin': 'B0C5XQ2H8S'}]
    assert A.new_book_subtitle('Tales By Masters of Fantasy', fs, aus, 'English', 'Unfettered', authors=['Shawn Speakman'], publisher='Audible Studios') \
        == 'Tales By Masters of Fantasy'
    al = [{'name': 'Unfettered', 'sequence': '1'}, {'name': 'Tales by Masters of Fantasy', 'sequence': '1'}]
    assert A.subtitle_series_name689('Tales By Masters of Fantasy', fs, al)
    # a label-like series name stays a label
    assert not A.subtitle_series_name689('A Jack Ryan Novel', [{'name': 'Jack Ryan Universe', 'sequence': '17'}], [{'name': 'A Jack Ryan Novel', 'sequence': '17'}])
    assert not A.subtitle_series_name689('Tales by Masters of Fantasy', [], al)  # no folder series: unchanged
    assert not A.subtitle_series_name689('Tales by Masters of Fantasy', [{'name': 'Tales by Masters of Fantasy', 'sequence': '1'}], al)  # the own series


def test_foreign_title_case_hc_subtitle():
    assert A.foreign_title_case689("Death And The King's Horseman")
    for ok_ in ('Religion, Terror, and the Future of Reason', 'Man Out of Time', "Or `The Modern Prometheus': The 1818 Text", 'An Autobiography'):
        assert not A.foreign_title_case689(ok_), ok_
    hc = {'_cc_ok': True, 'title': 'The War of the Worlds', 'subtitle': "Death And The King's Horseman"}
    assert A.hc_subtitle_fill666(hc, 'The War of the Worlds') is None
    assert A.hc_subtitle_fill666({'_cc_ok': True, 'title': 'Tesla', 'subtitle': 'Man Out of Time'}, 'Tesla') == 'Man Out of Time'


def test_own_asin_close():
    aud = {'asin': 'B002V9ZA6C', 'title_raw': 'Endurance', 'runtime_sec': 621 * 60, 'narrators_raw': ['Simon Prebble']}
    assert A.own_asin_close689(617.1 * 60, ['Simon Prebble'], aud, 'Endurance', 'B002V9ZA6C')
    assert not A.own_asin_close689(617.1 * 60, ['Simon Prebble'], aud, 'Endurance', 'B000000000')  # another ASIN
    assert not A.own_asin_close689(600 * 60, ['Simon Prebble'], aud, 'Endurance', 'B002V9ZA6C')  # 3.4 % off
    assert not A.own_asin_close689(617.1 * 60, ['Someone Else'], aud, 'Endurance', 'B002V9ZA6C')
    aud2 = {'asin': '1094175323', 'title_raw': 'How to Die in Space', 'runtime_sec': 761 * 60, 'narrators_raw': ['Paul M. Sutter PhD']}
    assert A.own_asin_close689(762 * 60, ['Paul M. Sutter'], aud2, 'How to Die in Space', '1094175323')
    # the old verification is unchanged (F671 runtime to the minute)
    assert not A.runtime_title671(617.1 * 60, ['Simon Prebble'], aud, 'Endurance', 'B002V9ZA6C')
    # wiring: Audible's subtitle waits for Hardcover's backing, a kind line / ad line is never written, no ': tail' cut
    assert 'sub689_pending_ = nb_s_' in SRC and 'hc_has_subtitle666(sub689_pending_, hc_data)' in SRC
    assert 'nb_sub_ = not own689_' in SRC and 'not RE_KIND_ONLY689.match(sub689_pending_)' in SRC
    assert A.RE_KIND_ONLY689.match('A Novel') and A.RE_KIND_ONLY689.match('Ein Roman') and not A.RE_KIND_ONLY689.match('A Novel of the Vietnam War')


# (3) narrator letter case
def test_narr_case():
    assert A.narr_case689(['Chris HadField'], ['Chris Hadfield']) == ['Chris Hadfield']
    assert A.narr_case689(['JIM DALE'], ['Jim Dale']) == ['Jim Dale']
    assert A.narr_case689(['Ian McDonald'], ['Ian Mcdonald']) is None  # 'Mc' names keep their capital
    assert A.narr_case689(['Ray MacLeod'], ['Ray Macleod']) is None
    assert A.narr_case689(['Chris Hadfield'], ['Chris HadField']) is None  # Audible's odd form never wins
    assert A.narr_case689(['A B'], ['A B', 'C D']) is None and A.narr_case689(['Jim Dale'], ['Jim Dale']) is None


# (4) self-correction of our own refused writes
def test_own_write_refused():
    last_sub = {'source': 'audible_meta', 'old': None, 'new': 'The Karla Trilogy, Book 1'}
    ser = [{'name': 'George Smiley', 'sequence': '5'}]
    assert A.own_write_refused689('subtitle', last_sub, 'The Karla Trilogy, Book 1', None, None, ser)[0] == ''
    # changed by hand after our write / a manual or own self-fix entry / a label of a listed series: nothing
    assert A.own_write_refused689('subtitle', last_sub, '', None, None, ser) is None
    assert A.own_write_refused689('subtitle', dict(last_sub, source='manual: review'), 'The Karla Trilogy, Book 1', None, None, ser) is None
    assert A.own_write_refused689('subtitle', dict(last_sub, source='self_fix689'), 'The Karla Trilogy, Book 1', None, None, ser) is None
    assert A.own_write_refused689('subtitle', last_sub, 'The Karla Trilogy, Book 1', None, None, ser + [{'name': 'The Karla Trilogy', 'sequence': '1'}]) is None
    last_t = {'source': 'audible_meta', 'old': 'Rumo & die Wunder im Dunkeln', 'new': 'Rumo und Die Wunder im Dunkeln'}
    assert A.own_write_refused689('title', last_t, 'Rumo und Die Wunder im Dunkeln')[0] == 'Rumo & die Wunder im Dunkeln'
    # only a write that took an '&' away: 'The Mirror & the Light' over 'The Mirror and the Light' (live 2026-12-11) stays
    assert A.own_write_refused689('title', {'source': 'audible_meta', 'old': 'The Mirror and the Light', 'new': 'The Mirror & the Light'},
                                  'The Mirror & the Light') is None
    # a real fix of ours stays ('And The' -> 'and the' is a fix, F688)
    assert A.own_write_refused689('title', {'source': 'audible_meta', 'old': 'Pride And The Fall', 'new': 'Pride and the Fall'}, 'Pride and the Fall') is None
    # the revert is never judged again (no ping-pong): the next run sees our self_fix689 entry
    assert A.own_write_refused689('title', {'source': 'self_fix689', 'old': 'Rumo und Die Wunder im Dunkeln', 'new': 'Rumo & die Wunder im Dunkeln'},
                                  'Rumo & die Wunder im Dunkeln') is None


def test_journal_last_reads_subtitle(tmp_path):
    p = tmp_path / 'changes.jsonl'
    p.write_text(json.dumps({'run': 'r', 'ts': '2026-12-15T05:07:23+00:00', 'item': 'i', 'key': 'L_i', 'field': 'subtitle', 'old': None,
                             'new': 'The Karla Trilogy, Book 1', 'source': 'audible_meta'}) + '\n')
    old_f, old_j = A.CHANGES_FILE, dict(A._JOURNAL_LAST)
    try:
        A.CHANGES_FILE = str(p); A._JOURNAL_LAST.clear()
        assert (A.journal_last('L_i', 'subtitle') or {}).get('new') == 'The Karla Trilogy, Book 1'
    finally:
        A.CHANGES_FILE = old_f; A._JOURNAL_LAST.clear(); A._JOURNAL_LAST.update(old_j)
    assert "own_write_refused689(f689_, journal_last(key, f689_), meta.get(f689_), lib_id, key, ser689_)" in SRC
