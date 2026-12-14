"""F677 (batch 31, reviews review300_g50 / g51 / g52): guards for the F675 / F676 non-fiction rescues (series cue, couple opening,
Romance shelf, told-story blurb, theme shelves vs fewer deep ladders, 'Selected Stories'), Sex Instruction kept, strong non-fiction titles
(nf_title677), biographical openers, theme-only novels (genre_fix676), source-document / 'Nonfiction' lines, 'Poems' titles, franchise /
season-label title cuts, '<Name> #13' room numbers."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f677_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402

R = 'Relationships, Parenting & Personal Development'
fic_left = lambda l: [x for x in l if S.fiction_ladder646(x)]


# --- P0: regressions of F675 / F676 ---
def test_series_cue_and_couple_opening_keep_the_novel():
    em = [['Mystery, Thriller & Suspense', 'Thriller & Suspense'], ['Politics & Social Sciences', 'Philosophy', 'Ethics & Morality'],
          ['Religion & Spirituality', 'Religious Studies', 'Religious Intolerance']]
    s = 'Bestselling author Lisa Worthey Smith continues the political suspense in part 2 of this Selah Award finalist series.'
    assert S.nf_rescue676(em, 'The Elijah Mandate | Part 2', s) == em
    rb = [['Health & Wellness', "Children's Health"], [R, 'Parenting & Families', 'Motherhood'], [R, 'Relationships'], ['Romance', 'Clean & Wholesome']]
    s = 'Ethan and Daisy have faced unimaginable battles. After facing trauma and loss, the couple has emerged stronger.'
    assert S.nf_rescue676(rb, 'Remember Beloved | ', s) == rb
    # a Romance shelf alone (no cue) needs 4+ non-fiction ladders without a signal
    assert S.nf_rescue676(rb, 'Remember Beloved | ', 'The weight of grief can be carried.') == rb


def test_f676_targets_without_signal_still_drop():
    smb = [['History', 'Military', 'Intelligence & Espionage'], ['History', 'Modern', '21st Century'], ['Mystery, Thriller & Suspense', 'Mystery', 'Historical'],
           ['Politics & Social Sciences', 'Politics & Government', 'Freedom & Security', 'Intelligence & Espionage']]
    s = 'Secret Military Bases Worldwide takes readers deep into the shadowy realm of classified installations.'
    assert not fic_left(S.nf_rescue676(smb, 'Secret Military Bases Worldwide | ', s))


def test_theme_shelves_vs_one_deep_ladder_and_told_story():
    sw = [['Literature & Fiction', 'Genre Fiction', 'Family Life'], ['Literature & Fiction', 'Genre Fiction', 'Small Town & Rural'],
          ['Literature & Fiction', "Women's Fiction"], [R, 'Relationships', 'Friendship']]
    s = ('A sweeping story set against the lush riverside of the Norfolk Broads about a group of longtime friends learning how to live life '
         'to its fullest during one dramatic summer.')
    assert S.nf_rescue675(sw, 'Swallowtail Summer | ', s) == sw
    # a title signal still decides ('Understanding a Theory of Natural Philosophy')
    un = [['Literature & Fiction', 'Genre Fiction', 'Metaphysical & Visionary'], ['Literature & Fiction', 'Genre Fiction', 'Psychological'],
          ['Politics & Social Sciences', 'Philosophy', 'Metaphysics']]
    assert not fic_left(S.nf_rescue675(un, 'Understanding a Theory of Natural Philosophy | ', 'What is a theory? What is natural law?'))


def test_selected_stories_keep_short_stories():
    salt = [['History', 'Australia, New Zealand & Oceania'], ['Literature & Fiction', 'Anthologies & Short Stories', 'Short Stories'],
            ['Literature & Fiction', 'World Literature'], ['Politics & Social Sciences', 'Social Sciences', 'Specific Demographics', 'Indigenous Studies']]
    assert S.nf_rescue676(salt, 'Salt | Selected Stories and Essays', 'A collection of stories and essays by the award-winning author.') == salt


def test_sex_instruction_becomes_advice_shelf():
    lads = [['Erotica', 'Sex Instruction'], ['Health & Wellness', 'Dentistry & Oral Health'], [R, 'Personal Development']]
    out = S.sex_instruction675(lads)
    assert [R, 'Sex Instruction'] in out and ['Erotica', 'Sex Instruction'] not in out
    # once converted, nf_majority656 has no fiction ladder to drop
    assert S.nf_majority656(out, 'Seal It with a Kiss | Tips', '') == out


# --- P1: strong non-fiction titles, biographical openers ---
def test_strong_nonfiction_title_beats_fiction_majority():
    ys = [['History', 'Americas'], ['Science Fiction & Fantasy', 'Science Fiction', 'Adventure'], ['Science Fiction & Fantasy', 'Science Fiction', 'Military'],
          ['Science Fiction & Fantasy', 'Science Fiction', 'Space Opera']]
    t = 'A Year in the South: 1865 | The True Story of Four Ordinary People Who Lived Through the Most Tumultuous Twelve Months in History'
    assert S.nf_title677(ys, t, 'A slave determined to gain freedom, a widow battling poverty, a former Confederate soldier seeking a new life.') == [['History', 'Americas']]
    oni = [['Education & Learning', 'Language Learning', 'Japanese'], ['Science Fiction & Fantasy', 'Fantasy', 'Fairy Tales']]
    assert S.nf_title677(oni, 'The Oni, a Japanese Reader (Learn Japanese with Yokai! Book 3) | ', 'Meet the oni.') == oni[:1]
    pv = [['History', 'Americas', 'Central America'], ['History', 'Ancient'], ['Science Fiction & Fantasy', 'Fantasy', 'Fairy Tales']]
    assert not fic_left(S.nf_title677(pv, 'The Maya Book of Creation: The Sacred Text of the Maya | A New Translation of the Popol Vuh', 'The Popol Vuh.'))


def test_strong_title_never_on_novels_or_documented_terror():
    lz = [['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Suspense'], ['Religion & Spirituality', 'Occult', 'Supernatural']]
    t = 'THE HOUSE THAT TRIED TO KILL THEM | A True Documented Horror - The Case That Inspired the Film'
    assert S.nf_title677(lz, t, 'EDITORIAL REVIEW A chilling entry in the Documented Terror series.') == lz
    nv = [['History', 'Americas'], ['Literature & Fiction', 'Historical Fiction']]
    assert S.nf_title677(nv, 'Steel Butterflies | A Novel Based on the True Story of …', 'x') == nv
    il = [['History', 'Ancient', 'Greece'], ['Literature & Fiction', 'Classics'], ['Literature & Fiction', 'Poetry']]
    assert S.nf_title677(il, 'The Iliad | A New Translation of Homer', 'x') == il


def test_biographical_opener_against_four_nonfiction_ladders():
    ps = [['Mystery, Thriller & Suspense', 'Crime Fiction'], ['Politics & Social Sciences', 'Politics & Government'],
          ['Politics & Social Sciences', 'Politics & Government', 'World', 'Asia'], ['Politics & Social Sciences', 'Social Sciences', 'Gender Studies'],
          ['Politics & Social Sciences', 'Social Sciences', 'Violence in Society'], ['Religion & Spirituality', 'Religious Studies', 'Church & State']]
    t = 'Pink Sari Revolution | A Tale of Women and Power in the Badlands of India'
    assert not fic_left(S.nf_rescue676(ps, t, 'Sampat Pal was married at twelve, essentially illiterate.'))
    assert S.nf_rescue676(ps[:3], t, 'Sampat Pal was married at twelve, essentially illiterate.') == ps[:3]  # fewer than 4: still a novel signal


# --- P2: theme-only novels ---
def test_theme_only_novels_get_literary_fiction():
    lf = ['Literature & Fiction', 'Literary Fiction']
    ps = [['Literature & Fiction', 'Genre Fiction', 'City Life'], ['Literature & Fiction', 'Genre Fiction', 'Urban'], ['Literature & Fiction', "Women's Fiction"]]
    assert lf in S.genre_fix676(ps, 'Shopping With The Enemy | A laugh-out-loud feel-good romantic comedy from Carmen Reid', 'x')
    om = [['Literature & Fiction', 'Genre Fiction', 'Epistolary'], ['Literature & Fiction', "Women's Fiction"], ['Comedy & Humor', 'Literature & Fiction']]
    assert lf in S.genre_fix676(om, 'Off Menu | A Novel', 'Ruthie navigates learning how to laminate pastry.')
    # no novel word: unchanged
    assert S.genre_fix676(ps, 'Shopping | ', 'x') == ps


def test_source_documents_and_poems():
    pt = [['History', 'Americas', 'Caribbean & West Indies'], ['Money & Finance', 'Economics', 'Economic Conditions'],
          ['Money & Finance', 'Economics', 'Economic History'], ['Politics & Social Sciences', 'Law']]
    raw = pt + [['Literature & Fiction', 'Genre Fiction', 'Sea Adventures']]
    s = 'Second in the series of Pirate Trials from news reports of the day and actual trial documents.'
    assert S.genre_fix674(pt, 'Pirate Trials | Pirate Trials, Book 2', s, raw) == pt
    wc = [['Literature & Fiction', 'Poetry', 'Themes & Styles', 'Animals & Nature'], ['Science & Engineering', 'Science', 'Nature & Ecology'],
          ['Sports & Outdoors', 'Outdoors & Nature'], ['Travel & Tourism', 'Adventure Travel']]
    assert fic_left(S.nf_majority656(wc, 'Wild Currents | Poems on the Transformative Power of Water', ''))


# --- P3: titles / series ---
def test_franchise_head_and_season_label():
    assert A.franchise_head677('Doctor Who') and A.franchise_head677('Star Wars:') and not A.franchise_head677('Sojourn')
    ser = [{'name': "Hitchhiker's Guide to Heaven and Hell", 'sequence': '1-22'}]
    assert A.own_prefix_title574("Hitchhiker's Guide to Heaven and Hell: Compete Season One", ser) is None


def test_room_number_is_no_series():
    h = A.hash_title651('Unlucky Room #13')
    assert h and A.hash_room677(h, 'Some doors stay locked for a reason… until Snowed Inn opens one too many.')
    assert not A.hash_room677(h, 'Book 13 of the bestselling series.')
    assert not A.hash_room677(A.hash_title651('Terror Time #2'), 'x')
