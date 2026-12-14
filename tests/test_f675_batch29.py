"""F675 (batch 29, reviews review300_g44 / g45 / g46): split-volume parts keep Audible's series number (Perry Rhodan Silber Edition
'Teil 1-4'), one fiction ladder / theme shelves vs non-fiction ladders + a non-fiction signal, theme-shelf-only novels get Literary
Fiction, 'Erotica > Sex Instruction' on advice books, '(gekürzt)' series names, lower-case '(<Name> series)' bracket, shared-title
numbering never cuts a title that is the full series name."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f675_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402

R = 'Relationships, Parenting & Personal Development'
LF = ['Literature & Fiction', 'Literary Fiction']


# --- P1: split parts share the volume number ---
def test_split_parts_are_one_work():
    t = [A.normalize_title_text(S.split_part_raw675(f'Sie suchen Menschen, Teil {i}')) for i in (1, 2, 3, 4)]
    assert S.distinct_works(t) == 1 and S.split_part_raw675('Victory Conditions (1 of 2)') == 'Victory Conditions'
    assert S.split_part_raw675('Part 1') == 'Part 1' and S.split_part_raw675('The Departed') == 'The Departed'
    assert S.distinct_works(['victory conditions 1 of 2', 'victory conditions 2 of 2']) == 1
    assert S.distinct_works(['the blade itself', 'a little hatred', 'best served cold']) == 3  # real junk stays junk
    assert S.split_part_stem675('part 1') == 'part 1'


def test_junk_seq_spares_split_parts():
    A.SEQ_WORKS[('lib675', 'perry rhodan silber edition', '89', 'German')] = {A.normalize_title_text(S.split_part_raw675(f'Sie suchen Menschen, Teil {i}')) for i in (1, 2, 3, 4)}
    assert not A.junk_seq('lib675', 'Perry Rhodan Silber Edition', '89', 'German')
    A.SEQ_WORKS[('lib675', 'mushoku tensei', '3', 'English')] = {'a', 'b c', 'd e f'}
    assert A.junk_seq('lib675', 'Mushoku Tensei', '3', 'English')


def test_audible_confirms_number():
    md = {'series': [{'name': 'Perry Rhodan Silber Edition. Der 12. Zyklus. Die Aphilie', 'part': '89'}]}
    assert A.aud_confirms_seq675(md, 'Perry Rhodan Silber Edition. Der 12. Zyklus. Die Aphilie', '89')
    assert not A.aud_confirms_seq675(md, 'Perry Rhodan Silber Edition. Der 12. Zyklus. Die Aphilie', '82')
    assert not A.aud_confirms_seq675({}, 'X', '1') and not A.aud_confirms_seq675(md, 'Perry Rhodan Silber Edition. Der 12. Zyklus. Die Aphilie', '')


# --- P4: non-fiction rescue ---
def test_nf_rescue_one_fiction_ladder():
    lads = [['Business & Careers', 'Marketing & Sales', 'Customer Service'], ['Literature & Fiction', 'Genre Fiction', 'Christian Fiction'],
            [R, 'Personal Development', 'Personal Success']]
    out = S.nf_rescue675(lads, 'Stop Selling! Start Serving | Transforming Your Sales Approach with Biblical Principles & Servant Leadership',
                         'Are you tired of chasing sales?')
    assert ['Literature & Fiction', 'Genre Fiction', 'Christian Fiction'] not in out and len(out) == 2
    lads = [['History', 'World'], ['Mystery, Thriller & Suspense', 'Mystery'], ['Politics & Social Sciences', 'Archaeology']]
    assert S.nf_rescue675(lads, 'A World Erased | Rediscovering Tartaria', 'What if the history you know is only part of the truth?') == [lads[0], lads[2]]
    lads = [['Religion & Spirituality', 'Occult'], ['Science Fiction & Fantasy', 'Fantasy', 'Fairy Tales']]
    assert S.nf_rescue675(lads, "Fairies & Fae | A Writer's Complete Guide to the Fae in Lore, Literature, and Fiction Craft", '') == [lads[0]]


def test_nf_rescue_keeps_novels():
    lads = [['Romance', 'Contemporary'], ['Sports & Outdoors', 'Hockey', 'Professional'], ['Business & Careers', 'Management & Leadership', 'Leadership']]
    assert S.nf_rescue675(lads, 'Power Play | Book 2', 'Learn the rules of love: Jake has never lost a game.') == lads  # series / named character
    lads = [['Mystery, Thriller & Suspense', 'Mystery', 'Cozy'], ['Sports & Outdoors', 'Equestrian'], ['Hobbies & Crafts', 'Crafts', 'Quilting']]
    assert S.nf_rescue675(lads, 'Saddle Up for Murder', 'A cozy mystery. Lessons in quilting were never this deadly.') == lads
    lads = [['Literature & Fiction', 'Historical Fiction'], ['History', 'Ancient', 'Rome'], ['History', 'Europe', 'Italy']]
    assert S.nf_rescue675(lads, 'The Legion', 'An exploration of Rome through the eyes of a soldier.') == lads  # historical fiction stays


def test_sex_instruction_on_advice_books():
    lads = [['Erotica', 'Sex Instruction'], [R, 'Parenting & Families'], [R, 'Personal Development']]
    out = S.sex_instruction675(lads)
    assert out[-1] == [R, 'Sex Instruction'] and ['Erotica', 'Sex Instruction'] not in out
    lads = [['Erotica', 'Sex Instruction'], ['Erotica', 'Literature & Fiction'], [R, 'Relationships']]
    assert S.sex_instruction675(lads) == lads  # erotic fiction next to it


def test_theme_shelf_only_novel_gets_literary_fiction():
    lads = [['Literature & Fiction', 'Genre Fiction', 'Urban']]
    assert S.genre_fix675(lads, 'When Revenge Takes Over', 'You will find Brittany a young girl from a small town.')[-1] == LF
    lads = [['Literature & Fiction', 'Genre Fiction', 'War & Military'], ['Science & Engineering', 'Engineering', 'Transportation', 'Aviation']]
    assert S.genre_fix675(lads, 'Ultimatum', 'The year is 1987. The Cold War is thawing. NATO and the Warsaw Pact still face off across the Inner German Border but there are signs of change.')[-1] == LF
    lads = [['Literature & Fiction', 'Genre Fiction', 'Family Life'], [R, 'Parenting & Families', 'Single Parents']]
    assert S.genre_fix675(lads, 'I Am Enough | A Guide for Single Parents', '') == lads  # how-to
    lads = [['Literature & Fiction', 'Genre Fiction', 'Family Life'], [R, 'Parenting & Families'], ['Health & Wellness', 'Psychology']]
    assert S.genre_fix675(lads, 'Raising Kids', 'Practical tips.') == lads  # non-fiction majority


# --- P2: series names / labels ---
def test_lowercase_series_bracket():
    assert S._noseries_name657('A forbidden-lovers romance (Wolf Hollow Pack series)') == 'Wolf Hollow Pack'


def test_shared_title_never_cuts_full_series_name():
    calls = []
    c = {'dry_run': False, 'abs_update': lambda *a: calls.append(a) or True}
    rec = lambda i, t, q: {'id': i, 'lib': 'l', 'title': t, 'authors': ['A'], 'year': '2025', 'tags': set(), 'path': f'A/{t}',
                           'series': [{'name': 'Yours for the Holiday', 'sequence': q}]}
    recs = [rec(1, 'Yours for the Holiday', '1'), rec(2, 'Yours', '2')]
    assert S.number_shared_titles(c, recs) == 0 and [r['title'] for r in recs] == ['Yours for the Holiday', 'Yours']
    vhd = [dict(rec(i, 'Vampire Hunter D', str(i)), series=[{'name': 'Vampire Hunter D', 'sequence': str(i)}]) for i in (1, 2)]
    assert S.number_shared_titles(c, vhd) == 2 and [r['title'] for r in vhd] == ['Vampire Hunter D, Vol. 1', 'Vampire Hunter D, Vol. 2']


def test_series_label_subtitles():
    assert A.sub_series_label671('The Soulmate Chronicles - Two', [{'name': 'The Soulmate Chronicles', 'sequence': '2'}])[1] == '2'
    x = {'name': "Ken Jennings' Junior Genius Guides", 'sequence': None}
    assert A.sub_series_label671("Ken Jennings' Junior Genius Guides, Book standalone", [x]) == (x, None)
    assert A.sub_series_label671('Take Control of Your Finances and Your Future, Volume 3', [{'name': 'The Successful Single Mom', 'sequence': '3'}]) is None


# --- P3: title brackets ---
def test_title_genre_and_format_brackets():
    assert A.title_edition_cut639('What The Heart Desires (Part 1) (BWWM, African American, Interracial, and Multicultural)') == 'What The Heart Desires (Part 1)'
    assert A.title_edition_cut639('got money? [ebook version]') == 'got money?'
    assert A.title_edition_cut639('The Black Prince (Black, White)') == 'The Black Prince (Black, White)'
    assert A.title_edition_cut639('Love (Romance)') == 'Love (Romance)'


def test_label_only_subtitles_build_series():
    assert S._noseries_name657('The Passport to Fluency Series') == 'The Passport to Fluency'
    assert S._noseries_name657('Keys to Consciousness and Survival Series') == 'Keys to Consciousness and Survival'
    assert S._noseries_name657('The Jim Weiss Audio Collection') == 'The Jim Weiss Audio Collection'
    assert S._noseries_name657('The Complete Short Story Collection') is None


def test_own_series_title_prefixes():
    w = [{'name': 'Warstrider'}]
    assert A.title_prefix675('Warstrider Series # 5, Warstrider: Netlink', w) == 'Warstrider: Netlink'
    assert A.title_prefix675('Warstrider: Warstrider, Book 1', w) == 'Warstrider'
    assert A.title_prefix675('Warstrider: Netlink', w) is None
    assert A.own_prefix_title574('Vaiana: Das Original Hörbuch zum Disney Film', [{'name': 'Vaiana'}]) is None
    assert A.own_prefix_title574('Good Things Come: A Slow-Burn Horse Racing Drama', [{'name': 'Good Things Come'}]) is None
    assert A.own_prefix_title574('Lockwood & Co.: The Hollow Boy', [{'name': 'Lockwood & Co.'}]) == 'The Hollow Boy'


def test_review_quote_subtitle():
    assert A.RE_QUOTE_SUB675.fullmatch("'A treat for book lovers everywhere!' HEIDI SWAIN")
    assert not A.RE_QUOTE_SUB675.fullmatch("'Til Death Do Us Part")
