"""F670 (batch 25, reviews review300_g32 / g33 / g34): non-fiction books left with one fiction genre, more own series label forms on
books without a series, guide taglines never become the title, promo / print-format subtitles, 'gripping' / 'charming' only as praise."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f670_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402

TC = ['Biographies & Memoirs', 'True Crime', 'Murder', 'Serial Killers']
LF = ['Literature & Fiction']
CF = ['Mystery, Thriller & Suspense', 'Crime Fiction']
MY = ['Mystery, Thriller & Suspense', 'Mystery', 'International Mystery & Crime']


def _fic(lads):
    return [l_ for l_ in lads if S.fiction_ladder646(l_)]


# --- P1 ---
def test_true_crime_drops_lone_crime_shelf():
    assert not _fic(S.genre_fix670([TC, MY], 'The Murderer Next Door | True Stories of Hidden Killers'))
    assert not _fic(S.genre_fix670([TC, LF, CF], 'Serial Killers: | Ted Bundy'))
    assert not _fic(S.genre_fix670([TC, MY], 'Compendium of Unsolved and Unexplained | The World’s Greatest Mysteries'))


def test_true_crime_keeps_novels():
    akA = [TC, ['Literature & Fiction', 'Genre Fiction', 'Sea Adventures'], CF, ['Mystery, Thriller & Suspense', 'Mystery', 'Cozy'], MY]
    assert S.genre_fix670(akA, 'All Killers Aboard | A deathly funny, unputdownable murder mystery') == akA
    dl = [['Biographies & Memoirs', 'True Crime', 'Organized Crime'], ['Mystery, Thriller & Suspense', 'Mystery', 'Dramatizations'],
          ['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Crime Thrillers'], ['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Suspense']]
    assert S.genre_fix670(dl, 'Deadlocked: A Trial Beginning, Volume 1 | ') == dl
    # no true-crime word: unchanged
    assert S.genre_fix670([TC, MY], 'The Dark Lake | ') == [TC, MY]


def test_memoir_and_self_help():
    lads = [CF, ['Relationships, Parenting & Personal Development', 'Parenting & Families', 'Fatherhood'],
            ['Relationships, Parenting & Personal Development', 'Relationships']]
    out = S.genre_fix670(lads, 'THE SINS OF THE MAN I CALLED DAD | ', '“The Sins …” is the unforgettable memoir of Christine Petrizzo')
    assert not _fic(out) and ['Biographies & Memoirs'] in out
    rp = 'Relationships, Parenting & Personal Development'
    sh = [[rp, 'Personal Development'], [rp, 'Relationships', 'Abuse'], [rp, 'Relationships', 'Conflict Resolution'], ['Romance', 'Paranormal']]
    assert not _fic(S.genre_fix670(sh, 'WHY ... LOVE ITSELF IS SO ILLOGICAL?! | abstract motivation / essays. self-therapy sessions'))
    assert S.genre_fix670(sh, 'Healing Hearts | A Second Chance Romance') == sh


# --- P2 ---
def test_noseries_label_forms():
    nl = S.noseries_label644
    assert nl('Unlock Boundless Power! 3 (Revised Edition)') == ('', 'Unlock Boundless Power!', '3')
    assert nl('(Redeem Me Series) : Book 1') == ('', 'Redeem Me', '1')
    assert nl('Project Reflection: Book Two') == ('', 'Project Reflection', '2')
    assert nl('Lynyrd Station Protectors: Trafficking, Book 3') == ('', 'Lynyrd Station Protectors: Trafficking', '3')
    assert nl('The Adventures of Joe the Space Pirate, Episode 6') == ('', 'The Adventures of Joe the Space Pirate', '6')
    assert nl('Tenth Novel in the Yesterdays War series') == ('', 'Yesterdays War', '10')
    assert nl('A LitRPG Space Rescue | Book One of The Lattice Ascendant') == ('A LitRPG Space Rescue', 'The Lattice Ascendant', '1')
    assert nl('For seventeen years, one man kept calling. The Dominion Chronicles: Book One') == ('For seventeen years, one man kept calling.', 'The Dominion Chronicles', '1')
    r = nl('A Step-by-Step Guide (Tabby’s Inspirations: Quick Guides, Book 10)')
    assert r and r[1] == 'Tabby’s Inspirations: Quick Guides' and r[2] == '10'
    assert nl('Volume I: The Calling') is None and nl('The Book of Five Rings') is None


# --- P3 / P4 ---
def test_guide_tagline_never_title():
    assert A.RE_GUIDE670.search('Your Guide to Confident Choices and Boundaries')
    assert A.RE_GUIDE670.search('Storytelling for the Whole Family')
    assert not A.RE_GUIDE670.search('He Taught It how To Hunt') and not A.RE_GUIDE670.search('Project Vanguard')


def test_promo_forms():
    assert A.promo_sub667('THE PAPERBACK EDITION') == ''
    assert A.promo_sub667('Second Edition, Revised') is None
    assert A.promo_sub667('The next instalment in the Chivalry series from a master of historical fiction') == ''
    assert A.promo_sub667('A luxurious friends to lovers, billionaire sports romance from VH Nicolson for 2026', ['VH Nicolson']) == ''
    assert not S._MARKETING.search('He’s not your Prince Charming')
    assert S._MARKETING.search('A charming cozy mystery') and S._MARKETING.search('a gripping thriller')
    assert S.noseries_label644('An Exciting Adventure for Beginners | Explore Spanish Culture, Food, Flamenco, Book 4') is None or ',' not in (S.noseries_label644('An Exciting Adventure for Beginners | Explore Spanish Culture, Food, Flamenco, Book 4')[1] or '')
