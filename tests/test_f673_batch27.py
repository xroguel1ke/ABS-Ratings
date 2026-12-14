"""F673 (batch 27, reviews review300_g38 / g39 / g40): no 'The Complete(d)' series from a pack note, more non-fiction study / memoir /
forensic shapes, novels on theme-only 'Genre Fiction' shelves keep a fiction genre, more own series labels, author credits."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f673_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402

LF = ['Literature & Fiction', 'Literary Fiction']


def _fic(lads):
    return [l_ for l_ in lads if S.fiction_ladder646(l_)]


# --- P1: pack notes are no series names ---
def test_complete_series_is_no_series():
    assert S.noseries_name657('The Complete Series') is None  # B0F5KK7XDX
    assert S.noseries_name657('The Completed Series') is None  # B0F3KZLFKP
    assert S.omni_only673('The Complete') and S.omni_only673('Box Set') and S.omni_only673('The Entire Collection')
    assert S.noseries_name657('The Two Spirit Series') == 'The Two Spirit'  # batch 26 fix stays
    assert S.noseries_name657('Clean Sweep Mysteries Series') == 'Clean Sweep Mysteries'
    assert not S.omni_only673('The Complete Angler')


# --- P2: novels on theme shelves keep a fiction genre ---
def test_theme_shelf_novel_rescued():
    quilt = [['Home & Garden', 'Crafts & Hobbies'], ['Literature & Fiction', 'Genre Fiction', 'Small Town & Rural']]
    r = S.genre_fix673(quilt, 'The Stitch Witches of Maple Street | A Cozy Story of Friendship, Fabric, and Finding Joy', 'Mabel, Dot …')
    assert LF in r and ['Home & Garden', 'Crafts & Hobbies'] not in r
    lost = [['Literature & Fiction', 'Genre Fiction', 'Animals'], ['Literature & Fiction', 'Genre Fiction', 'Family Life'],
            ['Relationships, Parenting & Personal Development', 'Parenting & Families', 'Motherhood']]
    assert LF in S.genre_fix673(lost, 'Lost Illusion | ', "'Lost Illusion' is a soulful, empowering novel that will resonate")
    med = [['Health & Wellness', 'Medicine & Health Care Industry', 'Education & Training'], ['Literature & Fiction', 'Genre Fiction', 'Medical']]
    assert LF in S.genre_fix673(med, 'Med school Teens – 2nd year | ', 'The second installment in the Med School Teens series takes Mia …')


def test_theme_shelf_nonfiction_untouched():
    quilt = [['Home & Garden', 'Crafts & Hobbies'], ['Literature & Fiction', 'Genre Fiction', 'Small Town & Rural']]
    assert S.genre_fix673(quilt, 'Quilting Basics | A Beginner Guide', 'Learn to quilt step by step.') == quilt  # no novel signal
    assert S.genre_fix673(quilt, 'My Quilt Life | A Memoir', 'A story of my years at the frame.') == quilt  # memoir
    real = [['Literature & Fiction', 'Genre Fiction', 'Small Town & Rural'], ['Romance', 'Contemporary'], ['Home & Garden', 'Crafts & Hobbies']]
    assert S.genre_fix673(real, 'X | A Novel', 'a sweet novel') == real  # a fiction genre is there already


# --- P2: study / shallow fiction ladder / memoir / forensic shapes ---
def test_shallow_fiction_ladder_loses_to_study_ladders():
    reinc = [['Religion & Spirituality', 'Other Religions, Practices & Sacred Texts'], ['Religion & Spirituality', 'Spirituality', 'Channeling'],
             ['Religion & Spirituality', 'Spirituality', 'Reincarnation'], ['Science Fiction & Fantasy', 'Fantasy']]
    assert not _fic(S.genre_fix670(reinc, 'Reincarnation | A Universal Gift and the Eternal Journey of the Soul',
                                   'Have you ever wondered what happens after we die?'))
    # a fantasy tale with the same ladders stays fiction
    assert _fic(S.genre_fix670(reinc, 'Child of the Universe | ', 'An apocalyptic tale. Have you ever wondered what happens after we die?'))
    # a sub-genre fiction ladder is no shallow ladder
    deep = reinc[:3] + [['Science Fiction & Fantasy', 'Fantasy', 'Epic']]
    assert _fic(S.genre_fix670(deep, 'Reincarnation | A Universal Gift', 'Have you ever wondered what happens after we die?'))


def test_more_study_words():
    myth = [['History', 'Asia', 'China'], ['Religion & Spirituality', 'Other Religions, Practices & Sacred Texts'],
            ['Science Fiction & Fantasy', 'Fantasy', 'Fairy Tales']]
    assert not _fic(S.genre_fix670(myth, "Chinese Mythology Explained: A Complete Beginner's Guide to the Jade Emperor | ", 'Unlock the Gods'))
    pizza = [['Home & Garden', 'Food & Wine', 'Gastronomy'], ['Home & Garden', 'Food & Wine'], ['Literature & Fiction', 'Historical Fiction']]
    assert not _fic(S.genre_fix670(pizza, 'The Fabioulous Story of Pizza | ', 'The history of pizza is ancient'))
    assert _fic(S.genre_fix670(pizza, 'The Pizza Maker | A Novel', 'The history of pizza is ancient'))
    pomp = [['History', 'Ancient', 'Rome'], ['History', 'World', 'Civilization'], ['Literature & Fiction', 'Historical Fiction', 'Ancient'],
            ['Politics & Social Sciences', 'Archaeology']]
    assert not _fic(S.genre_fix670(pomp, "The Lost Voices of Pompeii | Life and Death on Pompeii's Final Day",
                                   'Award-winning ancient historian, archaeologist, and social media sensation Dr. Jess Venner re-creates'))
    assert _fic(S.genre_fix670(pomp, 'Dark Eagle III | ', 'The historian Gaius returns in the third tale of the saga'))


def test_memoir_and_forensic():
    vis = [['Mystery, Thriller & Suspense', 'Mystery'], ['Religion & Spirituality', 'Occult', 'Supernatural']]
    r = S.genre_fix670(vis, 'Visions | A Supernatural Memoir', 'At age three, he saw the man with the green face')
    assert not _fic(r) and ['Biographies & Memoirs'] in r
    um = [['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Psychological'], ['Politics & Social Sciences', 'Law'],
          ['Politics & Social Sciences', 'Social Sciences', 'Criminology', 'Forensic Science']]
    assert not _fic(S.genre_fix670(um, 'Unraveled Minds | The Psychology of Serial Killers', 'Dive into the chilling world of serial killers'))
    assert _fic(S.genre_fix670(um, 'Keeper of the Seventh Key | ', 'A detective and a serial killer'))


# --- P3 / P4: series labels + author credits ---

def test_place_or_event_number_is_no_label():
    assert S.noseries_label644('On the Front Lines with Station 8') is None
    assert S.noseries_label644('Germany versus Russia in World War 2') is None
    assert S.noseries_label644('Dashing Devil 5') == ('', 'Dashing Devil', '5')  # a real '<Name> N' label stays


def test_promo_tail_after_book_n_of_label():
    r = S.noseries_label644('Book Two of The Starwrought Saga — An Epic Space Opera for Fans of James S.A. Corey, Adrian Tchaikovsky, and Ann Leckie')
    assert r == ('', 'Starwrought Saga', '2')
    assert S.noseries_label644('Book One of the Star Aware Novels') == ('', 'Star Aware Novels', '1')
    assert S.noseries_label644('Book 3 of the Red Storm Series - The Last Siege') == ('The Last Siege', 'Red Storm', '3')  # no promo: the rest stays


def test_non_breaking_hyphen_label():
    r = S.noseries_label644('Cryptographic Event Correctness as a Monetary Architecture (Correctness‑Preserving Economics, Book 1)')
    assert r == ('Cryptographic Event Correctness as a Monetary Architecture', 'Correctness-Preserving Economics', '1')


def test_series_bracket_and_of_names():
    assert S.noseries_name657('Using a Memory Palace Specifically Designed for Arabic (Magnetic Memory Series)') == 'Magnetic Memory'
    assert S.noseries_name657("Quick & Healthy Solutions for Busy Families (Deacon OMaley's How-To & Self-Help Series)") == "Deacon OMaley's How-To & Self-Help"
    assert S.noseries_name657('Inspiring Stories of Great Minds Series') == 'Inspiring Stories of Great Minds'
    assert S.noseries_name657('Clean Sweep Cozy Mystery Series') == 'Clean Sweep Cozy Mystery'
    assert S.noseries_name657('Stories from the Past (Short Stories Series)') is None  # generic kind name
    assert S.noseries_name657('A History of the World Series') is None


def test_book_prefix_cut():
    assert S.book_prefix_cut673('Book Two - Quantum Dawn', ['2']) == 'Quantum Dawn'
    assert S.book_prefix_cut673('Book 3: Gifts and Burdens', [None, '3']) == 'Gifts and Burdens'
    assert S.book_prefix_cut673('Book Two - Quantum Dawn', ['3']) is None  # another number: left alone
    assert S.book_prefix_cut673('Quantum Dawn', ['2']) is None


def test_translator_team_and_slash_split():
    assert S.RE_TEAM_TRANSLATORS673.search('LUST translators')
    assert not S.RE_TEAM_TRANSLATORS673.search('Ken Liu')
    assert not S.slash_split_ok673('H/Dr Zafar Hussain Saeed')
    assert not S.slash_split_ok673('Dr/Jane Smith')
    assert S.slash_split_ok673('Cressida Cowell/David Tennant')
    assert A.joined_authors_split(['H/Dr Zafar Hussain Saeed'], ['H/Dr Zafar Hussain Saeed'], []) is None
    assert A.joined_authors_split(['Cressida Cowell/David Tennant'], ['Cressida Cowell'], ['David Tennant']) == ['Cressida Cowell']


def test_part_of_prefix_is_no_series_name():
    assert S.noseries_name657('Part of The Great States Series') == 'The Great States'  # B0CY57K43K
