"""F664 (corpus batch 19, review review300_g24 - 2,814 fresh imports): nameless 'from the … author' blurbs, balanced brackets after a title
split, own-series brackets without an article / with a label tail, '<series> Book N' titles with the name in the subtitle, edition / reissue
tails, own labels with a one-word bracket / 'Buch #N' / ranges, series from labels when Audible has none, Perry Rhodan numbers, swapped
Audible numbers keep their labels, garbled Audible authors, another book's Audible series, writing genres, glued genres, 'US' in caps."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f664_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402


def test_nameless_blurb():
    for t in ('The new 2027 crime thriller from the multi-million selling author',
              'The cosy and heartwarming new novel for 2027 from the queen of feel-good fiction',
              'the brilliant new cosy crime mystery from the beloved gardener and national treasure'):
        assert S.blurb660a(t) and A.new_book_subtitle(t, [], [], 'English', 'X') == ''
    for t in ('Life Lessons from the Wilderness', "Notes from the Author's Garden", 'New Stories from the Front'):
        assert not S.blurb660a(t) and A.new_book_subtitle(t, [], [], 'English', 'X') == t


def test_brackets_and_titles():
    assert A.bracket_bal664('a (b: c)') and not A.bracket_bal664('Book 1 (Royalty Isekai') and not A.bracket_bal664('LitRPG)')
    # B0HVSPBPSY: the genre bracket goes whole, never split at its ':'
    assert A.title_tagline579('Fantasy Princess Simulator: Book 1 (Royalty Isekai: An Otome Romance LitRPG)', []) == \
        ('Fantasy Princess Simulator: Book 1', 'Royalty Isekai: An Otome Romance LitRPG')
    assert A.title_tagline579('Stars Awoken (A LitRPG Apocalypse)') == ('Stars Awoken', 'A LitRPG Apocalypse')
    # B0HSM3VL8Q / B0HTZ4HNN8 / B0HVGYWSY5
    s1 = [{'name': 'A Redmond and Haze Mystery', 'sequence': '19'}]
    t1 = 'Murder by Malmsey: A Redmond and Haze Mystery Book 19 (Redmond and Haze Mysteries)'
    assert A.title_series_tail(t1, s1, t1, new650=True) == 'Murder by Malmsey'
    assert A.title_series_tail(t1, s1, t1, new650=False) is None  # library books unchanged
    assert A.title_series_tail('The Lost Angel (The Rosecraddick Chronicles)', [{'name': 'Rosecraddick Chronicles', 'sequence': '4'}], None, new650=True) == 'The Lost Angel'
    assert A.title_series_tail('Lieutenant Year 6 (An Officer of the Union Space Fleet)', [{'name': 'Officer of the Union Space Fleet', 'sequence': '6'}],
                               None, new650=True) == 'Lieutenant Year 6'
    assert A.title_series_tail('How to Do Consent (without Sounding Like a Robot)', [{'name': 'Robots', 'sequence': '2'}], None, new650=True) is None
    # 'Heartache Rekindled Book 1' + 'The Collision — A Second Chance … Historical Romance Novel'
    assert A.series_num_title652('Heartache Rekindled Book 1', [{'name': 'Heartache Rekindled', 'sequence': '1'}],
                                 'The Collision — A Second Chance Age Gap Enemies to Lovers Historical Romance Novel') == 'The Collision'
    # edition tails
    assert A.title_edition_cut639('Take the Slow Road: Scotland 2nd edition', 'English') == 'Take the Slow Road: Scotland'
    assert A.title_edition_cut639("Agatha Christie's The Sittaford Mystery - Unabridged", 'English') == "Agatha Christie's The Sittaford Mystery"
    assert A.title_edition_cut639('Statistics 2nd Edition', 'English') == 'Statistics 2nd Edition'
    assert A.title_edition_cut639('The Unabridged Journals', 'English') == 'The Unabridged Journals'
    nb = lambda t: A.new_book_subtitle(t, [], [], 'English', "The Omnivore's Dilemma")
    assert nb('Encore Edition') == '' and nb('Encore: A Life') == 'Encore: A Life'
    assert nb('The Search for a Perfect Meal in a Fast-Food World (reissued)') == 'The Search for a Perfect Meal in a Fast-Food World'


def test_caps_us():
    assert A.caps_title654('READY IN 30 DAYS US EDITION', 'English') == 'Ready in 30 Days US Edition'
    assert A.caps_title654('SAVE US ALL NOW', 'English') == 'Save Us All Now'
    assert A.caps_title654('GOD HELP US', 'English') == 'God Help Us'


def test_labels():
    one = lambda n, q: ([{'name': n, 'sequence': q}], [{'name': n, 'part': q}])
    assert A.new_book_subtitle('FC Bayern Team Campus (Fußball) - Folgen 39-40', *one('FC Bayern Team Campus', '39-40'), 'German', 'Zwangspause') == ''
    assert A.new_book_subtitle('FC Bayern Team Campus (Fußball), Folgen 41-42', *one('FC Bayern Team Campus', '41-42'), 'German', 'Wie die Profis') == ''
    assert A.new_book_subtitle('Außenseiter Buch #8', *one('Außenseiter', '8'), 'German', 'Der Abtrünnige') == ''
    assert A.new_book_subtitle('Außenseiter Buch #9', *one('Außenseiter', '8'), 'German', 'X') != ''
    assert A.new_book_subtitle('Eine Dystopische LitRPG-Serie (Disgardium Buch #13)', *one('Disgardium', '13'), 'German', 'X') == 'Eine Dystopische LitRPG-Serie'
    # another series' sub-series label stays
    assert A.new_book_subtitle('LEGO City: Keine Limits, Staffel 3, Folgen 101-106', *one('LEGO City', '101-106'), 'German', 'X') != ''


def test_noseries_labels():
    nl = S.noseries_label644
    assert nl('The Starborn Archives – Book 2') == ('', 'The Starborn Archives', '2')
    assert nl('Fire Planet Shifters: Book 1') == ('', 'Fire Planet Shifters', '1')
    assert nl('Book #16 of The Great Nations Series') == ('', 'Great Nations', '16')
    assert nl('Book #11 of the "GREAT NATIONS" series') == ('', 'Great Nations', '11')
    assert nl('Caesar of the Stars — Volume 3-6') == ('', 'Caesar of the Stars', '3-6')
    assert nl('LEGO City, Folgen 96-100') == ('', 'LEGO City', '96-100')
    assert nl('Kottan ermittelt - Hörspiel 7') == ('', 'Kottan ermittelt', '7')
    assert nl('Familie Vogel, Teil 4 - Special') is None and nl('BOOKS 4 - 6') is None
    # a generic time / kind phrase is no series name (B0HF7HH4NQ 'Strange Disappearances' + 'Present Day: Volume 3')
    assert nl('Present Day: Volume 3') is None and nl('Season: Book 2') is None and nl('Part One: Book 1') is None
    assert nl('Fourfold: Volume 3') == ('', 'Fourfold', '3') and nl('Feuerwehrmann Sam, Folgen 27-31') == ('', 'Feuerwehrmann Sam', '27-31')
    assert nl('Found Love Series 8') == ('', 'Found Love Series', '8')


def test_perry_rhodan_numbers():
    assert A.noseq_label664('Perry Rhodan NEO 151 - 200', 'Perry Rhodan NEO 200') == '200'
    assert A.noseq_label664('Perry Rhodan 3000-3049', 'Perry Rhodan 3014') == '3014'
    assert A.noseq_label664('Perry Rhodan - Thoregon-Zyklus', 'Perry Rhodan 1871') == '1871'
    assert A.noseq_label664('Perry Rhodan NEO 151 - 200', 'Perry Rhodan NEO 201') is None
    assert A.noseq_label664('Foo', 'The Foo 2') is None


def test_swapped_labels_and_foreign_series():
    now = time.time()
    A.SERIES_BOOKS[('L', 'die chroniken des matriarchats')] = [
        {'key': 'k1', 'num': '1', 'subtitle': 'Die Chroniken des Matriarchats, Band 2', 'author_name': 'C.S. Dupont', 'added': now},
        {'key': 'k2', 'num': '2', 'subtitle': None, 'author_name': 'C.S. Dupont', 'added': now}]
    ser = [{'name': 'Die Chroniken des Matriarchats', 'sequence': '1'}]
    assert A.swap_label664('L', 'k1', ser, 'Die Chroniken des Matriarchats, Band 2')
    A.SERIES_BOOKS[('L', 'die chroniken des matriarchats')][1]['added'] = now - 400 * 86400  # an old volume without a label: F570 as before
    assert not A.swap_label664('L', 'k1', ser, 'Die Chroniken des Matriarchats, Band 2')
    # another author's unnumbered series that names nothing of the book -> dropped only when its other books are known
    A.SERIES_BOOKS[('L', 'the nevermore murder club')] = [{'key': 'x', 'num': '1', 'author_name': 'Someone Else'}]
    assert not A.foreign_series664('L', 'k9', 'The Nevermore Murder Club', '1-3', ['Denise Hunter'], 'The Chapel Spring Romances', '')  # one book: no proof
    A.SERIES_BOOKS[('L', 'the nevermore murder club')].append({'key': 'y', 'num': '2', 'author_name': 'Someone Else'})
    assert A.foreign_series664('L', 'k9', 'The Nevermore Murder Club', '1-3', ['Denise Hunter'], 'The Chapel Spring Romances', 'Barefoot Summer ...')
    assert not A.foreign_series664('L', 'k9', 'The Nevermore Murder Club', '1-3', ['Someone Else'], 'The Chapel Spring Romances', '')
    assert not A.foreign_series664('L', 'k9', 'Unknown Series Here', '', ['Denise Hunter'], 'The Chapel Spring Romances', '')  # nothing known
    assert not A.foreign_series664('L', 'k9', 'The Nevermore Murder Club', '2', ['Denise Hunter'], 'X', '')  # a real number stays
    assert not A.foreign_series664('L', 'k9', 'The Nevermore Murder Club', '', ['Denise Hunter'], 'A Nevermore story', '')  # named


def test_garbled_authors():
    g = A.garbled_authors664
    assert g(['Steve Berry', 'G B'], [{'name': 'Steve Berry', 'asin': 'x'}],
             'New York Times bestselling authors Steve Berry and Grant Blackwood return') == ['Steve Berry', 'Grant Blackwood']
    assert g(['Singer Theresia Singer'], [], '') == ['Theresia Singer']
    assert g(['Steve Berry', 'G B'], [{'name': 'G B', 'asin': 'x'}], 'Grant Blackwood') is None  # Audible knows that name
    assert g(['Steve Berry', 'G B'], [], 'Grant Blackwood and Gina Brown') is None  # two candidates
    assert g(['J.D.'], [], 'John Doe') is None  # a lone initials name stays


def test_genres():
    lad_w = [['Education & Learning', 'Words, Language & Grammar'], ['Education & Learning', 'Writing & Publishing'], ['Money & Finance', 'E-Commerce']]
    g = S.rebuild_genres(['Audiobook'], lad_w)
    assert 'Writing & Publishing' in g and 'Words, Language & Grammar' in g and S.rebuild_genres(g, lad_w) == g
    # a memoir / history with Audible's writing shelf: the leaf is cut (as before F664)
    memo = [['Biographies & Memoirs', 'Sports'], ['Education & Learning', 'Writing & Publishing']]
    assert S.writing_ladders664(memo) == [['Biographies & Memoirs', 'Sports'], ['Education & Learning', S._SENT664['Writing & Publishing']]]
    hist = [['History', 'Russia'], ['History', 'Wars & Conflicts'], ['Education & Learning', 'Writing & Publishing'], ['Education & Learning', 'Words, Language & Grammar']]
    assert S.writing_ladders664(hist)[2:] == [['Education & Learning', S._SENT664['Writing & Publishing']], ['Education & Learning', S._SENT664['Words, Language & Grammar']]]
    assert S.writing_ladders664([['Education & Learning', 'Words, Language & Grammar'], ['Education & Learning', 'Language Learning', 'German']])[0] == ['Education & Learning', S._SENT664['Words, Language & Grammar']]
    few = [['Business', 'Leadership'], ['Business', 'Management'], ['Computers', 'AI'], ['Education & Learning', 'Writing & Publishing']]
    assert S.writing_ladders664(few)[3] == ['Education & Learning', S._SENT664['Writing & Publishing']]
    # a novel / German classic never gets the writing leaves (B00L5FY0Y6 'Der Untertan'): the old result
    cls = [['Literature & Fiction', 'Classics'], ['Education & Learning', 'Words, Language & Grammar']]
    assert S.writing_ladders664(cls)[1] == ['Education & Learning', S._SENT664['Words, Language & Grammar']]
    assert not set(S._WRITING664) & set(S.rebuild_genres(['Audiobook'], cls))
    # B00L5FY0Y6 with Classics dropped (F87): the old fallback 'Education & Learning', not the writing leaf
    unt = [['Literature & Fiction', 'Classics'], ['Literature & Fiction', 'Genre Fiction'], ['Education & Learning', 'Words, Language & Grammar']]
    assert S.rebuild_genres(['Audiobook'], unt, 6, {'classics'}) == ['Education']  # F983: one name for 'Education & Learning' / 'Education'
    assert S.canonical_genre(S._SENT664['Writing & Publishing']) is None and S._SENT664['Words, Language & Grammar'] in S.HOWTO_LEAF661
    lad = [['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Suspense']]
    r = S.rebuild_genres(['Suspense, Family Life, Literature & Fiction', 'Thriller'], lad)
    assert 'Suspense, Family Life, Literature & Fiction' not in r and S.rebuild_genres(r, lad) == r
    for real in ('Adventurers, Explorers & Survival', 'Revolutions, Uprisings & Rebellions', 'Love, Dating & Attraction'):
        assert real in S.rebuild_genres([real], lad)
    assert 'Suspense, Family Life, Literature & Fiction' not in S.AUDIBLE_COMMA_CATS664 and 'Words, Language & Grammar' in S.AUDIBLE_COMMA_CATS664
