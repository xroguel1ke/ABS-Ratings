"""F700 (live imports 2026-12-15): (1) Thrawn Ascendancy book 1 (0593215389) - Audible 'Star Wars: Thrawn Ascendancy' + subtitle 'Chaos
Rising, Book 1' became the title 'Thrawn Ascendancy' + Hardcover's subtitle 'Chaos Rising'; the real title is 'Chaos Rising'. (2) 'Heir to
the Empire: Behind the Scenes' (B005IZ9C5Q, a 2011 companion documentary) - an UNNUMBERED member of Audible's numbered 'Star Wars: The
Thrawn Trilogy - Legends' got that sub-series (user: only real numbered sub-series), and Wikidata Q2076844 (the NOVEL, matched by the title's
part before ':') made its year 1991. Fixtures = the live log rows / series_members.json entries of that day."""
import os
import sys
import tempfile
os.environ.setdefault('CONFIG_DIR', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402
import year_source as Y  # noqa: E402
from test_shadow_p1 import run_book, _product, last, HOST  # noqa: E402

ASC = [{'name': 'Star Wars: The Ascendancy Trilogy', 'sequence': '1'}, {'name': 'Star Wars', 'sequence': None}]


# ------------------------------------------------------------------------------------------------------------------- 1 label titles
def test_label_title_rule():
    aud = ('Star Wars: Thrawn Ascendancy: Chaos Rising, Book 1', 'Star Wars: Thrawn Ascendancy')
    assert S.franchise_label_title700('Thrawn Ascendancy', ASC, aud) == 'Chaos Rising'
    assert S.franchise_label_title700('Star Wars: Thrawn Ascendancy', ASC, aud) == 'Chaos Rising'
    assert S.franchise_label_title700('Star Wars: Thrawn Ascendancy: Chaos Rising, Book 1', ASC) == 'Chaos Rising'
    # Audible's bracket form of books 2 / 3
    s2 = [{'name': 'Star Wars: The Ascendancy Trilogy', 'sequence': '2'}]
    assert S.franchise_label_title700('Thrawn Ascendancy', s2, ('Star Wars: Thrawn Ascendancy (Book II: Greater Good)',)) == 'Greater Good'
    # the real title already / another number / no own numbered sub-series: nothing
    assert S.franchise_label_title700('Chaos Rising', ASC, aud) is None
    assert S.franchise_label_title700('Thrawn Ascendancy', s2, aud) is None
    assert S.franchise_label_title700('Thrawn Ascendancy', [{'name': 'Star Wars', 'sequence': None}], aud) is None
    # guards: Thrawn (Star Wars: Thrawn #1), Thrawn: Alliances #2, Aftermath, Revan, FACPOV, The Hand of Thrawn, Dark Force Rising
    th1 = [{'name': 'Star Wars: Thrawn', 'sequence': '1'}, {'name': 'Star Wars', 'sequence': None}]
    assert S.franchise_label_title700('Thrawn', th1, ('Thrawn (Star Wars)',)) is None
    th2 = [{'name': 'Star Wars: Thrawn', 'sequence': '2'}]
    assert S.franchise_label_title700('Thrawn: Alliances', th2, ('Star Wars: Thrawn: Alliances (Book 2)',)) is None
    af = [{'name': 'Star Wars: The Aftermath Trilogy', 'sequence': '1'}, {'name': 'Star Wars', 'sequence': None}]
    assert S.franchise_label_title700('Aftermath', af, ('Aftermath: Star Wars',)) is None
    af2 = [{'name': 'Star Wars: The Aftermath Trilogy', 'sequence': '2'}]
    assert S.franchise_label_title700('Life Debt', af2, ('Star Wars: Life Debt - Aftermath, Book 2',)) is None
    rv = [{'name': 'Star Wars Legends: The Old Republic', 'sequence': '1'}, {'name': 'Star Wars Legends', 'sequence': None}]
    assert S.franchise_label_title700('Revan', rv, ('Star Wars: The Old Republic: Revan',)) is None
    fp = [{'name': 'Star Wars: From a Certain Point of View', 'sequence': '3'}]
    assert S.franchise_label_title700('From a Certain Point of View: Return of the Jedi', fp, ('From a Certain Point of View: Return of the Jedi (Star Wars)',)) is None
    ht = [{'name': 'Star Wars Legends: The Hand of Thrawn', 'sequence': '1'}]
    assert S.franchise_label_title700('Specter of the Past', ht, ('Star Wars: Specter of the Past: The Hand of Thrawn, Book 1',)) is None
    tt = [{'name': 'Star Wars Legends: The Thrawn Trilogy', 'sequence': '2'}]
    assert S.franchise_label_title700('Dark Force Rising', tt, ('Star Wars: Dark Force Rising: The Thrawn Trilogy, Book 2',)) is None


def _ta_product():
    return _product('0593215389', 'Star Wars: Thrawn Ascendancy', ['Timothy Zahn'], ['Marc Thompson'], 900, sub='Chaos Rising, Book 1',
                    series=[('Star Wars - The Ascendancy Trilogy', '1', 'B081QTV378'), ('Star Wars', '15', 'B01DJPPUQG')])


def test_book_step_thrawn_ascendancy():
    p = _ta_product()
    md0 = {'title': 'Star Wars: Thrawn Ascendancy: Chaos Rising, Book 1', 'authors': [{'name': 'Timothy Zahn'}], 'narrators': ['Marc Thompson'],
           'asin': p['asin'], 'genres': ['Audiobook']}
    c = run_book('Timothy Zahn/Star Wars: Thrawn Ascendancy: Chaos Rising, Book 1 {Marc Thompson}', md0, p)
    assert last(c, 'title') == 'Chaos Rising', c
    assert not last(c, 'subtitle'), c
    assert last(c, 'series') == ASC, c
    # Hardcover's 'Thrawn Ascendancy: Chaos Rising' (live hit) fills no subtitle under the real title
    hc = {'id': 5, 'slug': 'thrawn-ascendancy-chaos-rising-2020', 'url': 'https://hardcover.app/books/thrawn-ascendancy-chaos-rising-2020', 'source': 'search',
          'title': 'Thrawn Ascendancy: Chaos Rising', 'authors': ['Timothy Zahn'], 'rating': 3.5, 'count': 5, 'series': [], 'genre_votes': None,
          'year': 2020, 'edition_years': [], 'contributions': []}
    c = run_book('Timothy Zahn/Star Wars: Thrawn Ascendancy: Chaos Rising, Book 1 {Marc Thompson}', md0, p, hc=hc)
    assert last(c, 'title') == 'Chaos Rising' and not last(c, 'subtitle'), c
    # the live result (a library rerun of 'Thrawn Ascendancy' + 'Chaos Rising' from Hardcover): the real title, the subtitle goes
    md1 = dict(md0, title='Thrawn Ascendancy', subtitle='Chaos Rising', series=[dict(x, id=str(i)) for i, x in enumerate(ASC)])
    c = run_book('Timothy Zahn/Star Wars - The Ascendancy Trilogy/01 - Thrawn Ascendancy {Marc Thompson}', md1, p, new=False)
    assert last(c, 'title') == 'Chaos Rising' and last(c, 'subtitle') == '', c


def test_book_step_thrawn_untouched():
    p = _product('B01MTYYPKY', 'Thrawn (Star Wars)', ['Timothy Zahn'], ['Marc Thompson'], 900,
                 series=[('Star Wars: Thrawn', '1', 'B07CSZR4NT'), ('Star Wars', '28', 'B01DJPPUQG')])
    md0 = {'title': 'Thrawn', 'authors': [{'name': 'Timothy Zahn'}], 'narrators': ['Marc Thompson'], 'asin': p['asin'], 'genres': ['Science Fiction']}
    c = run_book('Timothy Zahn/Star Wars - Thrawn/01 - Thrawn {Marc Thompson}', md0, p)
    assert last(c, 'title') in (None, 'Thrawn'), c
    assert last(c, 'series') == [{'name': 'Star Wars: Thrawn', 'sequence': '1'}, {'name': 'Star Wars', 'sequence': None}], c


# ------------------------------------------------------------------------------------------------------------------- 2 unnumbered members
THRAWN_TRILOGY = [('B00893WAG2', '3'), ('B005IHAT1A', '1'), ('B00875DTH6', '2'), ('B005IZ9C5Q', '')]  # series_members.json B0C447PKXY


def test_unnumbered_member_of_numbered_list():
    assert A.franchise_unnumbered700('B005IZ9C5Q', THRAWN_TRILOGY)
    assert not A.franchise_unnumbered700('B005IHAT1A', THRAWN_TRILOGY)
    assert not A.franchise_unnumbered700('B0XXXXXXXX', THRAWN_TRILOGY)  # not on the list
    assert not A.franchise_unnumbered700('0593215508', [('0593215508', ''), ('0593396820', '')])  # High Republic: no numbers at all
    assert A.franchise_seq692('B005IZ9C5Q', THRAWN_TRILOGY, {'B005IZ9C5Q': '4'}) is None  # never the 'sort' after the numbered ones
    aud = [{'name': 'Star Wars: The Thrawn Trilogy - Legends', 'sequence': None, 'no_num700': True}]
    out, notes = S.franchise_series_fix692([{'name': 'Star Wars: The Thrawn Trilogy - Legends', 'sequence': None}], aud, 'Star Wars Legends')
    assert out == [{'name': 'Star Wars Legends', 'sequence': None}], (out, notes)
    # our own Legends name of it (an earlier run) goes too; a numbered copy stays
    out, _ = S.franchise_series_fix692([{'name': 'Star Wars Legends: The Thrawn Trilogy', 'sequence': None}, {'name': 'Star Wars Legends', 'sequence': None}],
                                       aud, 'Star Wars Legends')
    assert out == [{'name': 'Star Wars Legends', 'sequence': None}], out
    out, _ = S.franchise_series_fix692([{'name': 'Star Wars Legends: The Thrawn Trilogy', 'sequence': '1'}], aud, 'Star Wars Legends')
    assert out[0] == {'name': 'Star Wars: The Thrawn Trilogy', 'sequence': '1'}, out
    # the library pass list (series_members.json) marks it
    saved = (A.SERIES_ASINS, A._MEMBERS_CACHE.get('d'))
    try:
        A.SERIES_ASINS = {'Star Wars: The Thrawn Trilogy - Legends': ['B0C447PKXY']}
        A._MEMBERS_CACHE['d'] = {'v2|api.audible.com|B0C447PKXY': {'ts': '2026-12-15T01:21:31+00:00', 'members': [
            {'asin': a, 'num': q} for a, q in THRAWN_TRILOGY]}}
        fm = A.franchise_members692()
        assert fm['B005IZ9C5Q'] == [{'name': 'Star Wars: The Thrawn Trilogy - Legends', 'sequence': None, 'no_num700': True}], fm
        assert fm['B005IHAT1A'] == [{'name': 'Star Wars: The Thrawn Trilogy - Legends', 'sequence': '1'}], fm
    finally:
        A.SERIES_ASINS = saved[0]
        if saved[1] is None: A._MEMBERS_CACHE.pop('d', None)
        else: A._MEMBERS_CACHE['d'] = saved[1]


def test_book_step_behind_the_scenes():
    A._SERIES_SEQ[(HOST, 'B0C447PKXY')] = list(THRAWN_TRILOGY)
    p = _product('B005IZ9C5Q', 'Star Wars: Heir to the Empire: Behind the Scenes', ['Timothy Zahn'], ['Betsy Mitchell'], 60, sub='An Expanded Universe is Born',
                 series=[('Star Wars: The Thrawn Trilogy - Legends', '', 'B0C447PKXY')])
    md0 = {'title': 'Star Wars: Heir to the Empire: Behind the Scenes - an Expanded Universe Is Born', 'authors': [{'name': 'Betsy Mitchell'}],
           'asin': p['asin'], 'genres': ['Sci-Fi'], 'publishedYear': '2011'}
    c = run_book('Betsy Mitchell/Star Wars - Heir to the Empire - Behind the Scenes {Betsy Mitchell}', md0, p)
    assert last(c, 'series') == [{'name': 'Star Wars Legends', 'sequence': None}], c
    assert last(c, 'title') == 'Heir to the Empire: Behind the Scenes', c
    assert last(c, 'publishedYear') in (None, '2011'), c


# ------------------------------------------------------------------------------------------------------------------- 3 year of another work
def test_companion_title_never_takes_the_novels_year():
    t = 'Heir to the Empire: Behind the Scenes'
    assert Y.other_work700(t, 'Heir to the Empire') and Y.other_work700('Star Wars: Heir to the Empire: Behind the Scenes', 'Star Wars')
    assert not Y.other_work700(t, 'Star Wars: Heir to the Empire: Behind the Scenes: An Expanded Universe is Born')
    for own, other in (('The Wheel of Time Companion', 'The Wheel of Time'), ('Dune: The Official Guide', 'Dune'), ('The Making of Star Wars', 'Star Wars')):
        assert Y.other_work700(own, other), own
    # ordinary subtitles: the part before ':' is the work
    for own, other in (('Homo Deus: A Brief History of Tomorrow', 'Homo Deus'), ('The Body: A Guide for Occupants', 'The Body'),
                       ('Heir to the Empire', 'Heir to the Empire'), ('Babel: Or the Necessity of Violence', 'Babel')):
        assert not Y.other_work700(own, other), own
    v = Y.title_variants([t, 'Star Wars: Heir to the Empire: Behind the Scenes'])
    assert 'Heir to the Empire' not in v and 'Star Wars' not in v and t in v, v
    assert 'Homo Deus' in Y.title_variants(['Homo Deus: A Brief History of Tomorrow'])
    assert '"Heir to the Empire"@en' not in Y.wd_query([t])
    # Open Library: the novel is no match for its companion
    ol = {'docs': [{'title': 'Heir to the Empire', 'author_name': ['Timothy Zahn'], 'first_publish_year': 1991}]}
    assert Y.ol_parse(ol, t, ['Timothy Zahn']) is None
    assert Y.ol_parse(ol, 'Heir to the Empire', ['Timothy Zahn'])['y'] == 1991
    # the live cache entry (asked with the cut title: Q2076844 1991) is asked again - new signature
    assert Y.sig([t], ['Betsy Mitchell', 'Timothy Zahn (editor)']) != 'heir to the empire behind the scenes | mitchell zahn editor'
    assert Y.sig(['Heir to the Empire'], ['Timothy Zahn']) == 'heir to the empire | zahn'
    # the Hardcover year guard sits before the F690 step
    src = open(A.__file__, encoding='utf-8').read()
    assert "if hy_ and YS.other_work700(meta.get('title') or title, hc_data.get('title')):" in src
