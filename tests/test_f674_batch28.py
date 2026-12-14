"""F674 (batch 28, reviews review300_g41 / g42 + live imports 2026-12-14): Hardcover subtitle fills in another language / shop lines,
the narrator credited as author, theme-shelf novels and bare 'Romance' roots keep fiction, non-fiction left with fiction only, the series
genre step never cuts a new book to bare roots or adds Classics, photographer credits."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f674_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402

LF = ['Literature & Fiction', 'Literary Fiction']


# --- P1: Hardcover subtitle fill ---
def test_hc_subtitle_foreign_language_rejected():
    assert A.hc_sub_bad674('A Verdade Torna-se Lenda', 'English')  # Legend (Marie Lu)
    assert A.hc_sub_bad674('Terre et Fondation', 'English')
    assert A.hc_sub_bad674('historia de una venganza', 'English')
    assert A.hc_sub_bad674('De Nederlandse vertaling van I\'m Glad My Mom Died', 'English')
    assert A.hc_sub_bad674('Nur du kannst die Erde retten', 'English')
    assert A.hc_title_tail('Legend: A Verdade Torna-se Lenda', 'Legend', [], 'English') is None


def test_hc_subtitle_shop_lines_rejected():
    assert A.hc_sub_bad674('The Classic of English Literature', 'English')  # Great Expectations B005ZIMPJG
    assert A.hc_sub_bad674('Chapter 1', 'English')
    assert A.hc_sub_bad674('Illustrations by Marjolein Bastin', 'English')


def test_hc_subtitle_real_ones_kept():
    for s_ in ('Man Out of Time', 'Quacks, Hacks, and Big Pharma Flacks', 'An American Life', 'Opium―Caffeine―Mescaline', 'Adventures of a Curious Character',
               'Or the Necessity of Violence: An Arcane History of the Translators\' Revolution', 'An Autobiography'):
        assert not A.hc_sub_bad674(s_, 'English'), s_
    assert not A.hc_sub_bad674('Ein Märchen aus Zamonien', 'German')
    assert A.hc_title_tail('Tesla: Man Out of Time', 'Tesla', [], 'English') == 'Man Out of Time'


# --- P1: the narrator as extra author ---
def test_narrator_author_dropped():
    cur = ['David Graeber', 'David Wengrow', 'Mark Williams']  # The Dawn of Everything
    assert A.narrator_author674(cur, ['David Graeber', 'David Wengrow'], ['David Graeber', 'David Wengrow'], ['Mark Williams']) == ['Mark Williams']


def test_narrator_author_kept():
    # an author who narrates and IS on Audible's list stays; Hardcover crediting the narrator keeps him; no narrator match -> nothing
    assert A.narrator_author674(['A Writer', 'B Writer'], ['A Writer', 'B Writer'], [], ['A Writer']) == []
    assert A.narrator_author674(['David Graeber', 'Mark Williams'], ['David Graeber'], ['David Graeber', 'Mark Williams'], ['Mark Williams']) == []
    assert A.narrator_author674(['David Graeber', 'Mark Williams'], ['David Graeber'], [], ['Someone Else']) == []
    # an Audible author no import author matches -> nothing (the extra name may be that one in another form)
    assert A.narrator_author674(['David Graeber', 'Mark Williams'], ['David Graeber', 'David Wengrow'], [], ['Mark Williams']) == []


# --- P2: theme-shelf novels / bare Romance ---
def test_theme_shelf_novel_gets_fiction():
    lads = [['Home & Garden', 'Pets & Animal Care'], ['Literature & Fiction', 'Genre Fiction', 'Animals'], ['Sports & Outdoors', 'Equestrian Sports']]
    out = S.genre_fix674(lads, 'The Dressage Puzzle | ', "Elise Thornton's life revolves around the quiet sanctuary of her dressage farm")
    assert LF in out
    raw = [['Home & Garden', 'Pets & Animal Care'], ['Literature & Fiction', 'Genre Fiction', 'Christian Fiction', 'Romance'], ['Sports & Outdoors', 'Equestrian Sports']]
    out = S.genre_fix674([raw[0], raw[2]], 'The Greatest of These Is Love | The Saga of TKC Silver Sabre', 'Horses heal hearts.', raw)
    assert ['Literature & Fiction', 'Genre Fiction', 'Christian Fiction', 'Romance'] in out


def test_classics_war_novel_gets_fiction():
    lads = [['Literature & Fiction', 'Classics'], ['Literature & Fiction', 'Genre Fiction', 'War & Military'], ['History', 'Military']]
    assert LF in S.genre_fix674(lads, 'Im Westen nichts Neues | ', 'Die URKATASTROPHE des 20. JAHRHUNDERTS')


def test_theme_shelf_self_help_untouched():
    lads = [['Literature & Fiction', 'Genre Fiction', 'Family Life'], ['Relationships, Parenting & Personal Development', 'Parenting & Families', 'Single Parents']]
    sm = 'Single parents sacrifice their hearts and souls providing for their families as they work through depression, shame, and guilt.'
    assert S.genre_fix674(lads, 'I Am Enough | ', sm) == lads
    assert S.genre_fix674(lads, 'Raising Kids Alone | A Practical Guide', 'Elise had it all') == lads


def test_bare_romance_root():
    L = [['Relationships, Parenting & Personal Development', 'Relationships'], ['LGBTQ+', 'Parenting & Families']]
    assert S.bare_romance674('Romance', 'The Woman in The Mirror | ', 'Donald had it all—a loving wife, two beautiful children', L)
    assert S.bare_romance674('Romance', 'The Lovers Pentacle 5 | ', 'The lovers pentacle 5 follows the romantic misadventures of Kain Sanson.', L)
    assert not S.bare_romance674('Romance', 'My Marriage Rescue | ', 'Donald had it all. This guide shows you how to', L)
    assert not S.bare_romance674('Fantasy', 'X | ', 'Donald had it all', L)


# --- P2: non-fiction left with fiction only ---
def test_true_crime_beats_crime_fiction():
    lads = [['Biographies & Memoirs', 'True Crime', 'Murder'], ['Mystery, Thriller & Suspense', 'Crime Fiction'],
            ['Politics & Social Sciences', 'Law', 'Judicial Systems'], ['Politics & Social Sciences', 'Politics & Government', 'Political Science']]
    out = S.nf_rescue674(lads, 'Unmaking A Murder | The Mysterious Death of Anna-Jane Cheney', 'This is the story of perhaps the biggest miscarriage of justice')
    assert ['Mystery, Thriller & Suspense', 'Crime Fiction'] not in out and len(out) == 3


def test_field_guide_and_haunted_place():
    lads = [['Religion & Spirituality', 'Occult', 'Demonology & Satanism'], ['Religion & Spirituality', 'Occult', 'Magic Studies'],
            ['Science Fiction & Fantasy', 'Fantasy', 'Paranormal & Urban', 'Paranormal']]
    assert len(S.nf_rescue674(lads, 'A Field Guide to Demons, Vampires, Fallen Angels | ', 'How to spot and identify demons')) == 2
    lads = [['History', 'Africa'], ['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Suspense']]
    assert S.nf_rescue674(lads, 'South Africa’s Haunted Fortress | ', 'takes you deep into the shadows of the Castle, one of the most haunted locations') == [['History', 'Africa']]


def test_nf_rescue_keeps_novels():
    lads = [['History', 'Africa'], ['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Suspense']]
    assert S.nf_rescue674(lads, 'The Fortress | A Novel', 'takes you deep into the haunted locations') == lads
    lads = [['History', 'Ancient Civilizations', 'Rome'], ['Literature & Fiction', 'Historical Fiction', 'Ancient Worlds']]
    assert S.nf_rescue674(lads, 'Soldier of Rome | ', 'his philosophy of war') == lads
    lads = [['Biographies & Memoirs', 'True Crime', 'Murder'], ['Mystery, Thriller & Suspense', 'Crime Fiction'], ['Politics & Social Sciences', 'Law']]
    assert S.nf_rescue674(lads, 'A Deadly Affair | A Cozy Mystery', 'x') == lads


# --- P2: the series genre step on new books ---
def test_series_genre_never_bare_roots_or_classics():
    r = {'added': time.time() * 1000}
    lads = [['Home & Garden', 'Pets & Animal Care'], ['Sports & Outdoors', 'Equestrian Sports']]
    assert S.series_genre_bad674(['Pets & Animal Care', 'Equestrian Sports'], ['Home & Garden'], lads, r, {})
    lads = [['Politics & Social Sciences', 'Law', 'Judicial Systems']]
    assert S.series_genre_bad674(['Judicial Systems'], ['Classics'], lads, r, {})
    assert not S.series_genre_bad674(['Judicial Systems'], ['Judicial Systems', 'Law'], lads, r, {})
    # B0B9QGL6N5: its own ladders hold a Classics cross-listing the book step dropped - the series does not bring it back
    assert S.series_genre_bad674(['Judicial Systems'], ['Classics'], lads + [['Literature & Fiction', 'Classics']], r, {})
    # poems from the series stay possible ('London Baby' verse books)
    assert not S.series_genre_bad674(['Photography'], ['Photography', 'Poetry'], [['Arts & Entertainment', 'Photography']], r, {})
    old_r = {'added': (time.time() - 400 * 86400) * 1000}  # existing books: unchanged behaviour
    assert not S.series_genre_bad674(['Judicial Systems'], ['Classics'], lads, old_r, {})


# --- P4: names ---
def test_photographer_role_credit():
    assert S.is_role_credit('Ann Elliott Cutting - photographer')
    assert not S.is_role_credit('RJ Womack (Brother Nero)')
