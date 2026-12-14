"""F678 (batch 32, reviews review300_g53 / g54 / g55 + g50 leftovers): a lone fiction / form shelf against real non-fiction ladders
(initials in the summary, F678 signals, own true story, Satire on advice books, books about theatre, Philosophy vs 'Collections',
Children's shelves on adult books, 'a short story by'), novels keeping fiction (True Crime > Espionage, World Literature historical
fiction, story + numbered series), qualified / reversed role credits, credential lists, '/' in role suffixes, label-only title rests,
'by <Author>' after a form word, award tails, 'riotous', pipe series tails, bare volume subtitles, chapter-reference ranges."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f678_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402

R = 'Relationships, Parenting & Personal Development'
fic_left = lambda l: [x for x in l if S.fiction_ladder646(x)]


# --- P1: non-fiction against a lone fiction / form shelf ---
def test_initials_and_f678_signals_in_nf_rescue676():
    orth = [['Literature & Fiction', 'Genre Fiction', 'Literary Fiction'], ['Religion & Spirituality', 'Christianity'],
            ['Religion & Spirituality', 'Religious Studies', 'Ethics'], ['Religion & Spirituality', 'Religious Studies', 'Philosophy']]
    s = 'Orthodoxy by G.K. Chesterton is a book from the early 1900s, which explores the reasoning behind accepting Christianity.'
    assert not fic_left(S.nf_rescue676(orth, 'Orthodoxy | ', s))
    lr = [['Biographies & Memoirs', 'Professionals & Academics', 'Environmentalists & Naturalists'],
          ['Religion & Spirituality', 'Occult', 'Unexplained Mysteries'], ['Science Fiction & Fantasy', 'Fantasy', 'Fairy Tales']]
    s = "What if the shadows really are watching? Join author and paranormal investigator Shawn Thomas on his journey."
    assert not fic_left(S.nf_rescue676(lr, 'The Long Road to the Unknown | One Man’s Journey', s))
    # a fantasy blurb 'Welcome to the magical realm of Eldoria' is no signal
    assert S.nf_rescue676(lr, 'The Long Road | ', 'Welcome to the magical realm of Eldoria, where dragons rule.') == lr


def test_genre_fix678_own_true_story_and_satire_advice():
    kn = [['Business & Careers', 'Career Success'], ['Education & Learning', 'Writing & Publishing'],
          ['Literature & Fiction', 'Genre Fiction', 'Literary Fiction'], ['Mystery, Thriller & Suspense', 'Mystery'],
          [R, 'Personal Development', 'Personal Success'], [R, 'Relationships', 'Love, Dating & Attraction'], ['Comedy & Humor', 'Literature & Fiction', 'Satire']]
    s = 'A shocking story of news and fake news. This is his true story, recorded in his own voice.'
    assert not fic_left(S.genre_fix678(kn, "My Life in Ladies' Knickers | An Outrageously Funny Comedy Confession", s))
    assert S.genre_fix678(kn, 'My Life | A Novel', s) == kn
    od = [[R, 'Relationships'], ['Comedy & Humor', 'Literature & Fiction', 'Satire']]
    assert S.genre_fix678(od, 'Online Dating Tips & Advice | ', 'This is a short guide pertaining to dating online.') == od[:1]
    # a parody of a guide keeps its Satire shelf
    ov = [['Business & Careers', 'Career Success', 'Motivation & Self-Improvement'], ['Comedy & Humor', 'Literature & Fiction', 'Satire']]
    assert S.genre_fix678(ov, 'How To Overthink | A guide', 'A development book that absolutely should not count as professional development.') == ov


def test_genre_fix678_theatre_world_lit_and_story_series():
    mo = [['Arts & Entertainment', 'Entertainment & Performing Arts', 'Theater'], ['Biographies & Memoirs', 'Entertainment & Celebrities'],
          ['Literature & Fiction', 'Drama & Plays'], ['Literature & Fiction', 'World Literature', 'European']]
    s = "In 1876, Poland's leading actress, Helena Modrzejewska, emigrated to Southern California."
    assert not fic_left(S.genre_fix678(mo, 'Starring Madame Modjeska | On Tour in Poland and America', s))
    # a real play keeps Drama
    pl = [['Arts & Entertainment', 'Entertainment & Performing Arts', 'Theater'], ['Literature & Fiction', 'Drama & Plays']]
    assert S.genre_fix678(pl, 'Easy Church Holiday Plays | ', 'Five short plays for the whole congregation, performed by actors.') == pl
    sc = [['Literature & Fiction', 'World Literature', 'Jewish'], [R, 'Parenting & Families', 'Adoption & Fostering'], [R, 'Relationships']]
    out = S.genre_fix678(sc, 'Sons of the Covenant: A Tale of London Jewry | ', 'Vivid historical fiction about a London Jewish community.')
    assert ['Literature & Fiction', 'Historical Fiction'] in out and not [x for x in out if x[0] == R]
    sh = [['Biographies & Memoirs', 'Professionals & Academics', 'Science & Technology'], ['Biographies & Memoirs', 'True Crime', 'Murder'],
          ['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Suspense']]
    out = S.genre_fix678(sh, 'Shan Hai Jing | The Story of Developers (Catalog of Human Souls 5)', 'In essence, this story is about how a person found a book.')
    assert out == [sh[0], sh[2]] and len(S.memoir_majority650(out)) == 2


def test_kids_adult678():
    ke = [["Children's Audiobooks", 'Activities & Hobbies', 'Cooking & Food'], ["Children's Audiobooks", 'Growing Up & Facts of Life', 'Health'],
          ['Health & Wellness', 'Fitness, Diet & Nutrition', 'Diets, Nutrition & Healthy Eating'], ['Home & Garden', 'Food & Wine'],
          ['Science & Engineering', 'Science', 'Biological Sciences', 'Anatomy & Physiology']]
    assert S.kids_adult678(ke, "Keto for Women | The Ultimate Beginner's Guide to Losing Weight", 'x') == ke[2:]
    pu = [["Children's Audiobooks", 'Animals & Nature', 'Animals', 'Pets'], ['Home & Garden', 'Pets & Animal Care']]
    assert S.kids_adult678(pu, 'Puppy Training | Simple, Easy and Positive Training Methods', 'Be the pack leader today!') == pu[1:]
    assert S.kids_adult678(pu, 'Puppy Training for Kids, Dog Care | ', 'Puppy Training for Kids.') == pu
    assert S.kids_adult678(pu, 'Puppy Tales | ', 'Bedtime stories for children about a puppy.') == pu


def test_nf_rescue661_story_by_and_symposium():
    ve = [['Education & Learning', 'Education'], ['Education & Learning', 'Language Learning', 'French'], ['Literature & Fiction', 'Classics'],
          ['Literature & Fiction', 'World Literature', 'European']]
    s = 'The Mutineers of the Bounty is a short story by Jules Verne, part of the series The Extraordinary Voyages. It is based on a true story.'
    out = S.nf_rescue661(ve, 'The Mutineers of the Bounty | ', s)
    assert fic_left(out) and not [x for x in out if x[0] == 'Education & Learning']
    assert S.nf_rescue661(ve, 'The Mutineers of the Bounty | ', 'x') == ve[:2]  # as before without the summary line
    sy = [['Literature & Fiction', 'Ancient, Classical & Medieval Literature', 'Collections'], ['Literature & Fiction', 'Classics'],
          ['Politics & Social Sciences', 'Politics & Government', 'Political Science', 'Philosophy']]
    assert S.nf_rescue661(sy, 'Symposium | ', 'An acclaimed Plato masterpiece.') == sy[2:]
    assert S.nf_rescue661(sy, 'Symposium | ', 'Nine tales of love.') == sy


def test_nf_rescue674_espionage_and_series_guard():
    lb = [['Biographies & Memoirs', 'True Crime', 'Espionage'], ['History', 'Military', 'Intelligence & Espionage'],
          ['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Spies & Politics', 'Espionage'],
          ['Politics & Social Sciences', 'Politics & Government', 'Freedom & Security', 'Intelligence & Espionage']]
    s = 'U.S. field analyst Doc and his partner, Zita, an MI6 agent. Doc and Zita are the most original characters to appear in years.'
    assert S.nf_rescue674(lb, 'London Bridge Is Falling Down | The Hollow Man Series, Book 2', s) == lb
    tc = [['Biographies & Memoirs', 'True Crime', 'Murder'], ['History', 'Americas'], ['Politics & Social Sciences', 'Sociology'],
          ['Mystery, Thriller & Suspense', 'Thriller & Suspense']]
    assert not fic_left(S.nf_rescue674(tc, 'The Killer Next Door | ', 'In 1978 the police found the bodies.'))


def test_nf_title678_titles():
    my = [['History', 'Europe', 'Ireland'], ['Politics & Social Sciences', 'Social Sciences'], ['Science Fiction & Fantasy', 'Fantasy', 'Fairy Tales']]
    assert not fic_left(S.nf_title677(my, 'Mythology: Celtic Folklore and Ancient Myths | ', 'This audiobook will help you become familiar with Irish folklore.'))
    tr = [['History', 'Ancient', 'Greece'], ['History', 'Europe', 'Greece'], ['History', 'Europe', 'Western'],
          ['Literature & Fiction', 'Poetry', 'Themes & Styles', 'Epic']]
    assert not fic_left(S.nf_title677(tr, "Where Troy Once Stood | The Mystery of Homer's Iliad & Odyssey Revealed", 'During the great migrations ...'))
    assert S.nf_title677(tr, 'Mythology: A Novel | ', 'x') == tr


# --- P2: names ---
def test_role_credits_and_slash_split():
    assert S.is_role_credit('Ahmad Hakkak - poetry editor') and S.role_base('Ahmad Hakkak - poetry editor') == 'Ahmad Hakkak'
    assert A.anthology_editors(['Ahmad Hakkak - poetry editor', 'Nahid Mozaffari - editor']) == ['Ahmad Hakkak', 'Nahid Mozaffari']
    assert A.anthology_editors(['Gardner Dozois - editor', 'George R. R. Martin - editor/author']) == ['Gardner Dozois', 'George R. R. Martin']
    assert S.AUTHOR_NOTE_RE.sub('', 'Steve Witzki - revised by') == 'Steve Witzki'
    assert not S.slash_split_ok673('George R. R. Martin - editor/author')
    assert not S.slash_split_ok673('Debra Pascali-Bonaro LCCE - AdvCD/BDT/PDT(DONA)')
    assert S.slash_split_ok673('Cressida Cowell/David Tennant')
    assert A.author_names667(['Debra Pascali-Bonaro LCCE - AdvCD/BDT/PDT(DONA)']) == ['Debra Pascali-Bonaro LCCE']


# --- P3: titles, subtitles, series ---
def test_title_and_subtitle_rules():
    assert A.RE_LABELREST678.fullmatch('The First Five Episodes') and A.RE_LABELREST678.fullmatch('The Early Years')
    assert not A.RE_LABELREST678.fullmatch('End Game')
    assert (A.title_junk667('Short Stories by Anton Chekhov', ['Anton Chekhov']) or 'Short Stories by Anton Chekhov') == 'Short Stories by Anton Chekhov'
    assert A.title_junk667('Framley Parsonage By Anthony Trollope', ['Anthony Trollope']) == 'Framley Parsonage'
    assert A.title_junk667('Sons of the Covenant: A Tale of London Jewry (Classic Reprint)', []) == 'Sons of the Covenant: A Tale of London Jewry'
    sub = 'Running Wisdom and Magic from Above the Clouds in Ethiopia: Winner of the Margaret Mead Award 2022'
    assert S.clean_series_label_subtitle(sub, []) == 'Running Wisdom and Magic from Above the Clouds in Ethiopia'
    assert S.clean_series_label_subtitle('A Riotous History of Uncivil Action', []) == 'A Riotous History of Uncivil Action'
    assert S.clean_series_label_subtitle('A riotous rom-com you will adore', []) == ''


def test_series_labels():
    r = S.noser_label670('A Sweet Seaside Regency Summer Romance | Brighton Pavilion Book 3')
    assert r == ('A Sweet Seaside Regency Summer Romance', 'Brighton Pavilion', '3')
    assert A.bad_range678('The Prophecy of Matthew 1', 'The Prophecy of Matthew 1 & 2')
    assert not A.bad_range678('Ravenwood', 'Ravenwood Books 1 & 2')
    assert A.RE_KEEPSUB678.fullmatch('Vol. 2') and A.RE_KEEPSUB678.fullmatch('The Ozarks Cozy Mystery Series')
    assert not A.RE_KEEPSUB678.fullmatch('Tarcher Cornerstone Editions Series')


def test_real_play_and_humour_novel_keep_fiction():
    tw = [['Arts & Entertainment', 'Entertainment & Performing Arts', 'Theater'], ['Biographies & Memoirs', 'Historical'], ['Literature & Fiction', 'Drama & Plays']]
    assert S.genre_fix678(tw, 'True West | ', "Pulitzer Prize-winner Sam Shepard's classic comedy is a story of estranged brothers Austin and Lee.") == tw
    rv = [['Biographies & Memoirs', 'True Crime', 'Espionage'], ['Comedy & Humor', 'Literature & Fiction']]
    assert S.genre_fix678(rv, 'Revelations | ', 'Travel along with Manny Markovitz and his guide, Abis, on a wild, always funny journey.') == rv
    gg = [['Politics & Social Sciences', 'Social Sciences', 'Social Issues'], ['Comedy & Humor', 'Literature & Fiction', 'Satire']]
    assert S.genre_fix678(gg, 'Gaslighting for God | A Satirical Guide to Save Yourself', 'Tips and advice for leaving.') == gg
