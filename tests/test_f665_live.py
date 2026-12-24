"""F665 (batch 20): errors of REAL live imports 2026-12-12/13 (review imp24, 288 imports) - paths the Audible-only corpus replay never
takes: import titles of other editions, Hardcover years / series / subtitles, Audible's no-ASIN co-author credits, narrator degrees,
the 'no ratings yet' product without a cover. Each case is rebuilt from the run logs / ABS items of that review."""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f665_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402

SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), encoding='utf-8').read()


def test_title_tails():
    # #8 Pachinko B0DJ3H33MK (Audible's own title), finalist / longlist / shortlist / nominee forms
    assert A.title_edition_cut639('Pachinko (National Book Award Finalist)', 'English') == 'Pachinko'
    assert A.title_edition_cut639('The Sea Sea (Longlisted for the Booker Prize)', 'English') == 'The Sea Sea'
    assert A.title_edition_cut639('The Sea Sea (Booker Prize Shortlisted)', 'English') == 'The Sea Sea'
    assert A.title_edition_cut639('The Sea Sea (Hugo Award Nominee)', 'English') == 'The Sea Sea'
    assert A.title_edition_cut639('The Nickel Boys (Winner 2020 Pulitzer Prize for Fiction)', 'English') == 'The Nickel Boys'
    assert A.title_edition_cut639('The Finalist (Rewrite)', 'English') == 'The Finalist (Rewrite)'
    assert A.title_edition_cut639('The Award', 'English') == 'The Award'
    # #7 Big Little Truths B0GQLNCQ28: Audible's title "Big Little Truths: Reese's Book Club" + subtitle 'A Novel: The Sequel to Big Little Lies'
    assert A.title_edition_cut639("Big Little Truths: Reese's Book Club", 'English') == 'Big Little Truths'
    assert A.title_edition_cut639("Eleanor Oliphant Is Completely Fine: Reese's Book Club (A Novel)", 'English') == 'Eleanor Oliphant Is Completely Fine'
    assert A.title_edition_cut639('The Book Club', 'English') == 'The Book Club'
    assert A.title_edition_cut639('Murder at the Book Club', 'English') == 'Murder at the Book Club'


def test_other_edition_title():
    # #1 Parable of the Talents B0036M2HXW (import = the 2025 graphic novel's title; file 13 min / 1.4 % off, same narrators)
    assert A.other_edition_title665('Parable of the Talents: A Graphic Novel Adaptation', 'Parable of the Talents') == 'Parable of the Talents'
    # #9 The Likeness B002V5H24E (file 7.7 min off, In the Woods within 2 min was cleaned by the strict rule)
    assert A.other_edition_title665('The Likeness: A Novel', 'The Likeness') == 'The Likeness'
    assert A.other_edition_title665('Kindred - The Graphic Novel', 'Kindred') == 'Kindred'
    assert A.other_edition_title665("Where the Crawdads Sing: Reese's Book Club", 'Where the Crawdads Sing') == 'Where the Crawdads Sing'
    # real subtitles / other titles stay
    assert A.other_edition_title665('The Likeness: Secrets of the Dead', 'The Likeness') is None
    assert A.other_edition_title665('The Likeness', 'The Likeness') is None
    assert A.other_edition_title665('Dune: A Novel', 'Dune Messiah') is None
    blk = SRC[SRC.index('elif recent_ and aud_title and not lang_conflict and \'lock_title\' not in tags'):][:600]
    assert 'same_recording_loose(' in blk and 'other_edition_title665(' in blk


def test_sibling_split_and_dup_title():
    # #3 Genghis Lords of The Bow B002V0LR7M (Conqueror #2; Audible's title glued too; #1 = 'Genghis' + 'Birth of an Empire')
    sib = [('Genghis', 'Birth of an Empire'), ('Genghis', None), ('Conqueror', 'A Novel of Kublai Khan')]
    assert A.sibling_head_split665('Genghis Lords of The Bow', sib) == ('Genghis', 'Lords of the Bow')
    assert A.sibling_head_split665('Genghis Birth of an Empire', sib) is None  # the sibling's own subtitle
    assert A.sibling_head_split665('Genghis: Lords of the Bow', sib) is None
    assert A.sibling_head_split665('Genghis 2', sib) is None
    assert A.sibling_head_split665('Dune Messiah', [('Dune', None)]) is None  # a sibling without subtitle is no form
    assert A.sibling_head_split665('Conqueror', sib) is None
    assert A.sibling_head_split665('Artemis Fowl and the Time Paradox', [('Artemis Fowl', 'Book One')]) is None
    A.SERIES_BOOKS.clear()
    try:
        A.SERIES_BOOKS[('L', 'conqueror')] = [{'num': '1', 'title': 'Genghis', 'subtitle': 'Birth of an Empire', 'key': 'k1'},
                                              {'num': '3', 'title': 'Genghis', 'subtitle': None, 'key': 'k3'}]
        assert A.series_siblings665('L', 'k3', [{'name': 'Conqueror', 'sequence': '3'}]) == [('Genghis', 'Birth of an Empire')]
        assert A.series_siblings665('L', 'kx', [{'name': 'Conqueror', 'sequence': '03'}]) == [('Genghis', 'Birth of an Empire')]
    finally:
        A.SERIES_BOOKS.clear()
    # #2 Genghis = Conqueror #3 B002V8MNEA: Hardcover 'Genghis: Bones of the Hills' (same series and number) -> subtitle
    assert A.hc_title_tail('Genghis: Bones of the Hills', 'Genghis', [{'name': 'Conqueror', 'sequence': '3'}], 'English') == 'Bones of the Hills'
    assert 'if (nb_sub_ or dup665_) and not lbl722_ and not str(meta.get(\'subtitle\')' in SRC and "hc_data.get('_cc_ok')" in SRC[SRC.index('dup665_ = bool('):][:300]


def test_subtitles():
    nb = lambda s, ser=(), t='X': A.new_book_subtitle(s, list(ser), [], 'English', t)
    # #15 A Short History of Nearly Everything B002V0KFPW
    assert nb('2.0', t='A Short History of Nearly Everything') == '' and nb('v3.1') == '' and nb('Version 2.0') == ''
    assert nb('Web 2.0 and the Future') == 'Web 2.0 and the Future' and nb('1984') == '1984'
    # #7 Big Little Truths
    assert nb('A Novel: The Sequel to Big Little Lies', [{'name': 'Big Little Lies', 'sequence': '2'}], 'Big Little Truths') == ''
    assert nb('The Sequel to The Kite Runner') == '' and nb('The thrilling sequel to Gone Girl') == ''
    assert nb('A Companion to the Hobbit') == 'A Companion to the Hobbit'
    assert nb('Sequels and Remakes in Film') == 'Sequels and Remakes in Film'
    # recently added books keep no such line from their first run
    assert "RE_VERSION_SUB665.fullmatch(str(meta.get('subtitle') or ''))" in SRC


def test_unverified_series():
    A.SERIES_BOOKS.clear()
    try:
        A.SERIES_BOOKS[('L', 'a hercule poirot mystery')] = [{'num': '1', 'key': 'p1'}]
        A.SERIES_BOOKS[('L', 'conqueror')] = [{'num': '1', 'key': 'c1'}]
        A.SERIES_BOOKS[('L', 'genghis')] = [{'num': None, 'key': 'c5'}]  # only the book itself
        # #5 Hercule Poirot's Christmas B00435030K
        ser = [{'name': 'Drama-Poirot 01', 'sequence': None}, {'name': 'A Hercule Poirot Mystery', 'sequence': '20'}]
        aud = [{'name': 'A Hercule Poirot Mystery', 'sequence': '20'}, {'name': 'Hercule Poirot (Radio, TV)', 'sequence': '20'}]
        assert A.unverified_series665(ser, aud, "Hercule Poirot's Christmas", 'L', 'p20') == [ser[0]]
        # #4 Conqueror (#5) B006MY81CM
        ser = [{'name': 'Genghis', 'sequence': None}, {'name': 'Conqueror', 'sequence': '5'}]
        assert A.unverified_series665(ser, [{'name': 'Conqueror', 'sequence': '5'}], 'Conqueror', 'L', 'c5') == [ser[0]]
        # backed: another volume carries it / the title names it / Audible lists it / no numbered Audible series
        A.SERIES_BOOKS[('L', 'genghis')].append({'num': None, 'key': 'c9'})
        assert A.unverified_series665(ser, [{'name': 'Conqueror', 'sequence': '5'}], 'Conqueror', 'L', 'c5') == []
        ser2 = [{'name': 'Discworld', 'sequence': None}, {'name': 'Death', 'sequence': '1'}]
        assert A.unverified_series665(ser2, [{'name': 'Death', 'sequence': '1'}], 'Mort (Discworld)', 'L', 'm') == []
        assert A.unverified_series665(ser2, [{'name': 'Death', 'sequence': '1'}, {'name': 'Discworld', 'sequence': None}], 'Mort', 'L', 'm') == []
        assert A.unverified_series665(ser2, [], 'Mort', 'L', 'm') == []
        # #6 Ancestors 1398500550: Hardcover's 'ABC Death' #1, Audible lists no series
        A.SERIES_AUTHORS[('L', 'the expanse')] = {A.name_key('James S. A. Corey')}
        A.SERIES_BOOKS[('L', 'the expanse')] = [{'num': '1', 'key': 'e1'}]
        assert not A.hc_series_verified665('ABC Death', 'Ancestors', ['Alice Roberts'], 'L', 'anc')
        assert A.hc_series_verified665('The Expanse', 'Caliban\'s War', ['James S. A. Corey'], 'L', 'e2')
        assert not A.hc_series_verified665('The Expanse', 'Other', ['Someone Else'], 'L', 'x')
        assert A.hc_series_verified665('Wingfeather Saga', 'The Wingfeather Saga Book', ['A'], 'L', 'w')
    finally:
        A.SERIES_BOOKS.clear(); A.SERIES_AUTHORS.pop(('L', 'the expanse'), None)
    assert 'unverified_series665(new_list, aud_ser + aud_l862_,' in SRC and 'hc_series_verified665(hs_name,' in SRC
    blk = SRC[SRC.index("lads665_ = "):][:700]
    assert 'new_book and hs_name' in blk and 'fiction_ladder646' in blk


def test_credits():
    # #11 Tesla B00OZ8JMLG: Audible authors Margaret Cheney (ASIN) + Cassandra Campbell (none), narrator Arthur Morey; Hardcover 'Tesla:
    # Man Out of Time' credits only Margaret Cheney. #12 Long Walk to Freedom B005CKGBY2 + Sharon Gelman: the same
    asin = [{'name': 'Margaret Cheney', 'asin': 'B001IGUUZU'}]
    hc = {'_cc_ok': True, 'contributions': [{'contribution': None, 'author': {'name': 'Margaret Cheney'}}]}
    A.NARR_SPELL.clear()
    assert A.narrator_coauthor665('Cassandra Campbell', ['Arthur Morey'], asin, hc) == "not credited on this book's Hardcover entry"
    assert A.narrator_coauthor665('Cassandra Campbell', ['Cassandra Campbell'], asin, None) == 'a narrator of this book'
    assert A.narrator_coauthor665('Cassandra Campbell', ['Arthur Morey'], asin, None) is None  # no evidence either way
    assert A.narrator_coauthor665('Cassandra Campbell', ['Arthur Morey'], asin, dict(hc, _cc_ok=False)) is None
    assert A.narrator_coauthor665('Cassandra Campbell', ['Arthur Morey'], asin, {'_cc_ok': True, 'contributions': [{'author': {'name': 'Margaret Cheney'}}]}) is None  # no roles: proves nothing
    A.NARR_SPELL[A.narr_fold('Cassandra Campbell')] = {'Cassandra Campbell': 40}
    try:
        assert A.narrator_coauthor665('Cassandra Campbell', ['Arthur Morey'], asin, None) == 'a narrator in this library, no books of their own'
    finally:
        A.NARR_SPELL.clear()
    # real co-authors: on Hardcover's entry, or an Audible author page, or own books here
    hc2 = {'_cc_ok': True, 'contributions': [{'contribution': None, 'author': {'name': 'Margaret Weis'}}, {'contribution': None, 'author': {'name': 'Tracy Hickman'}}]}
    assert A.narrator_coauthor665('Tracy Hickman', ['Sandra Burr'], [{'name': 'Margaret Weis', 'asin': 'X'}], hc2) is None
    assert A.narrator_coauthor665('Tracy Hickman', ['Sandra Burr'], [{'name': 'Tracy Hickman', 'asin': 'Y'}], hc) is None
    # author-narrators credited on Hardcover stay (Soonish: Kelly + Zach Weinersmith write and read it)
    hc3 = {'_cc_ok': True, 'contributions': [{'contribution': None, 'author': {'name': 'Kelly Weinersmith'}}, {'contribution': 'Author', 'author': {'name': 'Zach Weinersmith'}}]}
    assert A.narrator_coauthor665('Zach Weinersmith', ['Kelly Weinersmith', 'Zach Weinersmith'], [], hc3) is None
    assert A.narrator_coauthor665('Zach Weinersmith', ['Zach Weinersmith'], [], {'_cc_ok': True, 'contributions': [{'contribution': 'Narrator', 'author': {'name': 'Zach Weinersmith'}}]}) == 'a narrator of this book'
    # only blocks an ADD on a new book - authors already in ABS are never removed by it
    assert "narrator_coauthor665(an, nar665_," in SRC and 'hc_data, co_late[0]) if new_book else None)' in SRC  # older books: test_f917_coauthor_again.py
    # #17 How to Die in Space 1094175323: narrator 'Paul M. Sutter' (= author) replaced by Audible's 'Paul M. Sutter PhD'
    assert A.narr_degree665('Paul M. Sutter PhD') == 'Paul M. Sutter'
    assert A.narr_degree665('Jane Doe, Ph.D.') == 'Jane Doe' and A.narr_degree665('John Smith MD') == 'John Smith'
    assert A.narr_degree665('PhD') == 'PhD' and A.narr_degree665('Yo-Yo Ma') == 'Yo-Yo Ma' and A.narr_degree665('Mark MD') == 'Mark MD'
    assert A.narr_degree665('Jo Nesbo') == 'Jo Nesbo'


def test_years():
    # #18 The Year of the Locust (Audible 2024, Hardcover 2018 = one early edition, the rest 2023-24) -> 2023
    assert A.hc_early_year665(2018, [2018, 2023, 2023, 2023, 2024], 2024)[0] == 2023
    # #20 Fall of Giants (Audible 2010, Hardcover 2005 = one stray edition)
    assert A.hc_early_year665(2005, [2005, 2010, 2010, 2010, 2011, 2012, 2013], 2010)[0] == 2010
    # #21 / #22 / #23 sparse lists: F689 (user 2026-12-15) - no backing either way -> Hardcover's year is taken (was: Audible's stayed)
    assert A.hc_early_year665(2014, [2014, 2020], 2020) is None
    assert A.hc_early_year665(2012, [], 2014) is None
    assert A.hc_early_year665(2009, [2015, 2016, 2020], 2020) is None  # no edition at 2009: the plausibility check rejects it
    # backed: 2+ editions near Hardcover's year, or 3+ older editions (Pachinko 2017 / Audible 2024, Tinker Tailor 1974 / 2010)
    assert A.hc_early_year665(2017, [2017, 2017, 2018, 2019, 2024], 2024) is None
    assert A.hc_early_year665(1974, [1974, 1975, 1976, 1977, 2011], 2010) is None
    assert A.hc_early_year665(1998, [1993, 1998, 1998, 2000], 2008) is None  # Parable of the Talents
    # not the rule's case: Audible before 2005, Hardcover's year within a year / later
    assert A.hc_early_year665(1990, [1990], 2003) is None and A.hc_early_year665(2023, [2023], 2024) is None
    assert A.hc_early_year665(None, [2020], 2024) is None
    # the year step: F666 generalised it (every book, a library book only loses the move - tests/test_f666_batch21.py); the fill path too
    blk = SRC[SRC.index('skip665_ = False'):][:2400]
    assert 'hc_year_backed666(hy_' in blk and 'user_year666(' in blk
    assert SRC.count('not skip665_') == 3
    hc = {'year': 2018, 'edition_years': [2018, 2023, 2023, 2023, 2024], 'id': 1}
    assert A.hc_fill_year(hc, 2024, True, False, 'German', recent=True) == 2023
    assert A.hc_fill_year(hc, 2024, True, False, 'German') == 2018  # library books unchanged
    assert A.hc_fill_year(dict(hc, edition_years=[2018, 2024]), 2024, True, False, 'German', recent=True) is None

