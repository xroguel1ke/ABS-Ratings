"""F676 (batch 30, reviews review300_g47 / g48 / g49): one fiction ladder against a non-fiction majority (nf_rescue676), theme-shelf
novels / named-character stories keep a fiction genre, a book's own Audible author is no cross-book role credit, letter-level author
variants are not merged, company suffixes join the name, '"S' caps, series label forms ('Series Book #N', '(Volume 1, Book 4)', open
bracket, own label prefix in the subtitle, descriptor between name and number, trailing ',' in series names, true-stories taglines)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f676_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402

R = 'Relationships, Parenting & Personal Development'
LF = ['Literature & Fiction', 'Literary Fiction']
fic_left = lambda l: [x for x in l if S.fiction_ladder646(x)]


# --- P1: H2 lone fiction ladder vs non-fiction majority ---
def test_three_nonfiction_ladders_beat_one_fiction():
    lads = [['History', 'Ancient', 'Egypt'], ['History', 'Middle East', 'Egypt'], ['History', 'World', 'Expeditions & Discoveries'],
            ['Mystery, Thriller & Suspense', 'Mystery', 'International Mystery & Crime']]
    s = 'Thonis-Heracleion uncovers the extraordinary story of an ancient Egyptian city lost beneath the Mediterranean.'
    assert not fic_left(S.nf_rescue676(lads, 'Thonis-Heracleion | ', s))


def test_great_courses_tall_tales():
    lads = [['History', 'Americas'], ['Literature & Fiction', 'Literary History & Criticism'], ['Politics & Social Sciences', 'Social Sciences'],
            ['Science Fiction & Fantasy', 'Fantasy', 'Fairy Tales']]
    s = 'What can we learn about our culture from the stories we tell? Join master presenter Christopher Fee to learn what our heroes tell us.'
    assert not fic_left(S.nf_rescue676(lads, 'The Truth about Tall Tales | ', s))


def test_deeper_ladders_and_title_signals():
    soc = [['Literature & Fiction', 'Historical Fiction'], ['Politics & Social Sciences', 'Politics & Government', 'Ideologies & Doctrines', 'Communism & Socialism'],
           ['Politics & Social Sciences', 'Politics & Government', 'Political Science']]
    assert not fic_left(S.nf_rescue676(soc, 'Socialism | The Walking Dead', 'Socialism: The Walking Dead examines the history and failures of an ideology.'))
    hum = [['Religion & Spirituality', 'Occult', 'Unexplained Mysteries'], ['Science Fiction & Fantasy', 'Science Fiction']]
    t = "The Taos Hum | Unraveling The Mystery Of New Mexico's Persistent Low-Frequency Noise, Scientific Investigations, & Cultural Legends"
    assert not fic_left(S.nf_rescue676(hum, t, 'The Taos Hum has fascinated people for decades. This book explores the phenomenon.'))
    ufo = [['History', 'World', 'Civilization'], ['History', 'World', 'Expeditions & Discoveries'], ['Science Fiction & Fantasy', 'Fantasy', 'Paranormal & Urban', 'Paranormal']]
    assert not fic_left(S.nf_rescue676(ufo, 'UFOs: UAPs | ', 'I had seen an UFO when I was about twelve. Was a typical spring evening.'))


def test_form_shelves_fall_to_language_course_and_essay():
    it = [['Education & Learning', 'Language Learning', 'Italian'], ['Education & Learning', 'Words, Language & Grammar'], ['Literature & Fiction', 'Poetry'],
          ['Literature & Fiction', 'World Literature', 'European'], ['Travel & Tourism', 'Europe']]
    assert not fic_left(S.nf_rescue676(it, 'Italian: Learn Italian for Beginners | A Simple Guide', 'Learn Italian fast.'))
    ww = [['Biographies & Memoirs', 'Politics & Activism', 'Politicians'], ['History', 'Americas', 'United States', 'Colonial Period'],
          ['Literature & Fiction', 'Anthologies & Short Stories', 'Anthologies'], ['Literature & Fiction', 'Classics']]
    assert not fic_left(S.nf_rescue676(ww, 'The Way to Wealth | ', "Originally published in 1757 as an essay, this essay audiobook offers advice."))
    gib = [['Literature & Fiction', 'Poetry'], ['Literature & Fiction', 'Classics'], ['Politics & Social Sciences', 'Philosophy'], ['Literature & Fiction', 'Essays']]
    assert S.nf_rescue676(gib, 'Third Treasury of Kahlil Gibran | ', 'A collection of essays and parables.') == gib


def test_novels_keep_their_fiction_ladder():
    gb = [[R, 'Parenting & Families', 'Motherhood'], [R, 'Parenting & Families', 'Single Parents'], [R, 'Personal Development', 'Grief & Loss'], [R, 'Relationships'],
          ['Romance', 'Contemporary']]
    assert S.nf_rescue676(gb, 'Before We Say Goodbye | ', "Josie Hudson's whole life has been about one thing: keeping her son Scott alive.") == gb
    ut = [['Literature & Fiction', 'Classics'], ['Politics & Social Sciences', 'Philosophy'], ['Politics & Social Sciences', 'Politics & Government', 'Political Science', 'Philosophy'],
          ['Politics & Social Sciences', 'Social Sciences']]
    assert S.nf_rescue676(ut, 'Utopia | ', 'It is a work of fiction and satire by Thomas More.') == ut
    ph = [['History', 'Europe', 'Great Britain'], ['History', 'Europe', 'Western'], ['Literature & Fiction', 'Historical Fiction']]
    assert S.nf_rescue676(ph, 'Pride and Honour | ', 'The extraordinary novel Pride and Honour is a revised version.') == ph
    de = [['Literature & Fiction', 'Genre Fiction', 'Psychological'], ['Health & Wellness', 'Psychology & Mental Health'], ['Health & Wellness', 'Psychology & Mental Health'],
          [R, 'Personal Development', 'Grief & Loss']]
    assert S.nf_rescue676(de, 'Und wir tanzen, und wir fallen | ', 'Edith und Ashley sind schon immer beste Freundinnen. Sie haben alles miteinander geteilt.') == de
    poem = [['Health & Wellness', 'Psychology & Mental Health', 'Psychology'], ['Literature & Fiction', 'Poetry', 'Themes & Styles', 'Family'],
            [R, 'Parenting & Families', 'Motherhood'], [R, 'Relationships']]
    assert S.nf_rescue676(poem, 'For My Daughter | The Poetry of Your Life', 'A recklessly honest debut poetry collection.') == poem
    # a Ted Lazaris 'True Documented Terror' novel: two fiction ladders against one non-fiction ladder stay
    lz = [['Mystery, Thriller & Suspense', 'Thriller & Suspense'], ['Religion & Spirituality', 'Occult', 'Unexplained Mysteries'], ['Science Fiction & Fantasy', 'Science Fiction']]
    assert S.nf_rescue676(lz, 'THE CIRCLEVILLE LETTERS | A True Documented Terror', 'A chilling blend of true crime and suspense.') == lz


def test_genre_fix673_story_subtitle_against_three_nonfiction():
    lads = [['Literature & Fiction', 'Genre Fiction', 'Family Life'], [R, 'Personal Development', 'Personal Success'], [R, 'Relationships', 'Divorce & Separation'],
            [R, 'Relationships', 'Marriage & Long-Term Partnerships']]
    assert S.genre_fix673(lads, 'Discovering Diamonds | A Story of Compassionate Divorce', 'By the time a marriage dissolves, divorce may be the only way out.') == lads


# --- P1b: H3 novels keep a fiction genre ---
def test_named_character_rescues():
    assert S.RE_NAMED676.search('Misti loves her life. She adores her adopted son.')
    assert S.RE_NAMED676.search('In White Oblivion Netty wakes up to a world very different.')
    assert S.RE_NAMED676.search('With the rebel forces now on the run, Dani must now lead his elite unit.')
    assert not S.RE_NAMED676.search('God loves you. This book shows how.')
    assert S.bare_romance674('Romance', 'Sexy, Sassy & Not Available | ', 'Misti loves her life. She adores her adopted son, Travis.', [[R, 'Relationships']])
    wo = [['Literature & Fiction', 'African American'], ['Politics & Social Sciences', 'Social Sciences', 'Media Studies']]
    s = 'What would you do if you woke up to find that the world turned white? In White Oblivion Netty wakes up to a world very different.'
    assert LF in S.genre_fix675(wo, 'White Oblivion | ', s)


def test_theme_genre_only_novel_gets_literary_fiction():
    lads = [['Literature & Fiction', 'Genre Fiction', 'City Life'], ['Literature & Fiction', "Women's Fiction"], [R, 'Relationships', 'Friendship']]
    assert LF in S.genre_fix676(lads, 'The Memory of You | An uplifting novel', 'Alex would like to believe in second chances.')
    assert S.genre_fix676(lads, 'City Walks | A Guide', 'How to explore the city.') == lads


def test_future_setting_opening_keeps_dystopia():
    lads = [['Politics & Social Sciences', 'Philosophy', 'Consciousness & Thought'], ['Politics & Social Sciences', 'Philosophy'], ['Science Fiction & Fantasy', 'Science Fiction', 'Dystopian']]
    assert S.nf_rescue674(lads, 'MACHINE COMMONS | A Speculative History', 'In a future city, intelligence is not weightless.') == lads


# --- P2: names ---
def test_letter_variant_and_corp_suffix():
    assert S.letter_variant676('Hans Christian Andersen', 'Hans Christian Anderson')
    assert not S.letter_variant676('R. A. Salvatore', 'R.A. Salvatore') and not S.letter_variant676('Mike Smith', 'Michael Smith')
    assert S.corp_join676(['Cottage Door Press', 'Ltd.']) == ['Cottage Door Press, Ltd.'] and S.corp_join676(['Ltd.']) == ['Ltd.']
    assert S.corp_join676(['Jane Doe', 'John Roe']) == ['Jane Doe', 'John Roe']


def test_proof1_keeps_letter_variants_apart():
    recs = [{'authors': ['Hans Christian Andersen'], 'title': 'The Snow Queen', 'series': [], 'narrators': []},
            {'authors': ['Hans Christian Anderson'], 'title': 'Thumbelina', 'series': [], 'narrators': []}]
    fixes, _, _ = S.find_author_fixes(recs, {}, {'Hans Christian Andersen': ['B000AP7TX6'], 'Hans Christian Anderson': ['B000AP7TX6']})
    assert not fixes


def test_own_audible_author_is_no_role_credit():
    recs = [{'id': 'a', 'lib': 'L', 'title': 'Season of Storms', 'authors': ['Andrzej Sapkowski', 'David French - translator'], 'tags': set()},
            {'id': 'b', 'lib': 'L', 'title': 'Rise of ISIS', 'authors': ['Jay Sekulow', 'Jordan Sekulow', 'Robert W Ash', 'David French'], 'tags': set()}]
    upd = []
    ctx = {'abs_update': lambda *a: upd.append(a) or True, 'dry_run': True, 'aud_authors': {'L_b': 'Jay Sekulow, Jordan Sekulow, Robert W Ash, David French'}}
    S.remove_role_credits(ctx, recs)
    assert recs[1]['authors'][-1] == 'David French' and recs[0]['authors'] == ['Andrzej Sapkowski']


def test_caps_quote_apostrophe():
    assert A.caps_title654('EARNEST HEMINGWAY"S BIMINI', 'English') == 'Earnest Hemingway"s Bimini'
    assert A.caps_title654('THE "BIG" ONE NOW', 'English') == 'The "Big" One Now'


# --- P3: series ---
def test_series_label_forms():
    assert S.noseries_label644('Sweethearts Series Book #1') == ('', 'Sweethearts Series', '1')
    assert S.noseries_label644('Willow Heights Series Book Five') == ('', 'Willow Heights Series', '5')
    sub = 'A small-town, best friends to lovers, sweet romance (Seasons of Sugar Creek: The Fletcher Family, Book 6'
    assert S.noseries_label644(sub) == ('A small-town, best friends to lovers, sweet romance', 'Seasons of Sugar Creek: The Fletcher Family', '6')
    assert A.title_series_bracket649("Don't Make Me Over (Sweethearts Series Book #1)") == ("Don't Make Me Over", 'Sweethearts Series', '1')
    assert A.title_series_bracket649('Stairway to Light: Hell Is a Latitude-Longitude (Volume 1, Book 4)') is None
    assert S.strip_series_format('The Legacy of the Mercenary King,') == 'The Legacy of the Mercenary King'


def test_own_prefix_subtitle_and_descriptor_number():
    assert A.own_prefix_sub676('The Grace Chronicles, Book 1: A Coming of Age Fantasy Adventure', [{'name': 'The Grace Chronicles', 'sequence': '1'}]) == 'A Coming of Age Fantasy Adventure'
    assert A.own_prefix_sub676('Star Legend Series, Book 2', [{'name': 'Star Legend', 'sequence': '4-6'}]) == ''
    assert A.own_prefix_sub676('The Murderbot Diaries, Book 8', [{'name': 'The Murderbot Diaries', 'sequence': '7'}]) is None
    assert A.noseq_label664('Will Cannon, Bounty Hunter', 'A Will Cannon, Bounty Hunter, Western Adventure Novel, Book 60') == '60'
    assert A.noseq_label664('Foo', 'The Foo 2') is None and A.noseq_label664('Foo', 'The Foo Novel 2') == '2'
    assert A.noseq_label664('Perry Rhodan NEO 151 - 200', 'Perry Rhodan NEO 300') is None


def test_true_stories_tagline_is_no_volume_name():
    assert A.own_prefix_title574('Vanished: Chilling True Stories of Missing Persons', [{'name': 'Vanished', 'sequence': '1'}]) is None
