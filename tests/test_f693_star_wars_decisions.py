"""F693 (user decisions 2026-12-15, Star Wars import review part 2): sub-series names 'Star Wars: <Series>' with exactly ONE colon; The
High Republic = a fixed list per phase (F860: the other books between the nine main ones); Padmé fixed; 'From a
Certain Point of View: ...' keeps its full title; 'Journey to Star Wars: <Film>' is a label and its film tie-in series go; 'Western' next to
'Westerns' goes; inner double spaces in names collapse; YEAR_WD_LIBRARY defaults to true; the franchise title cleaning also on reruns.
Fixtures = real import rows of 2026-12-15."""
import os
import sys
import tempfile
os.environ.setdefault('CONFIG_DIR', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
import pytest  # noqa: E402
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402
import year_source as YS  # noqa: E402
from test_shadow_p1 import run_book, _product, last  # noqa: E402

UMB = {'name': 'Star Wars', 'sequence': None}
SF = ['Science Fiction']


def _ser(pairs):
    return [{'name': n, 'sequence': q} for n, q in pairs]


def fix(title, sub, pairs, aud=(), year=None, authors=()):
    return S.franchise_fix692(title, sub, _ser(pairs), _ser(aud), (), SF, year, authors=list(authors))[:3]


# ------------------------------------------------------------------------------------------------------------------- naming law
@pytest.mark.parametrize('name,want', [
    ('Star Wars - Thrawn', 'Star Wars: Thrawn'), ('Star Wars: Thrawn: Ascendancy', 'Star Wars: Thrawn Ascendancy'),
    ('Star Wars - The High Republic - Prequel Era', 'Star Wars: The High Republic Prequel Era'),
    ('Star Wars: The Thrawn Trilogy - Legends', 'Star Wars: The Thrawn Trilogy'),
])
def test_one_colon(name, want):
    c = S.franchise_series692(name)
    assert c[0] == 'sub' and c[2] == want and c[2].count(':') == 1


# ------------------------------------------------------------------------------------------------------------------- real import rows
def test_real_rows():
    # Phasma: catch-all #52 + Audible's film tie-in line -> umbrella only, the 'Journey to' subtitle is a label
    assert fix('Phasma', 'Journey to Star Wars: The Last Jedi', [('Star Wars', '52'), ('Star Wars: The Last Jedi', None)], year='2017') \
        == ('Phasma', '', [UMB])
    assert fix('Thrawn: Alliances', None, [('Star Wars - Thrawn', '2')], year='2018') == ('Thrawn: Alliances', None, [{'name': 'Star Wars: Thrawn', 'sequence': '2'}, UMB])
    assert fix('Star Wars: The High Republic: Path of Vengeance', None, [('Star Wars: The High Republic (Young Adult)', None)], year='2022') \
        == ('Path of Vengeance', None, [{'name': 'Star Wars: The High Republic Phase II', 'sequence': '3.2'}, UMB])  # F860
    assert fix('Canto Bight', 'Journey to Star Wars: The Last Jedi', [('Star Wars: The Last Jedi', None), ('Star Wars', '53')], year='2017') \
        == ('Canto Bight', '', [UMB])
    assert fix('Star Wars: Bloodline - New Republic', None, [('Star Wars', '30')], year='2016')[0] == 'Bloodline'
    # Lost Stars (2015) in Audible's 'The High Republic (Young Adult)': no High Republic before 2020
    assert fix('Lost Stars', None, [('Star Wars: The High Republic (Young Adult)', None)], year='2015', authors=['Claudia Gray'])[2] == [UMB]


def test_journey_title_label():
    assert S.franchise_title692('Journey to Star Wars: The Last Jedi: The Legends of Luke Skywalker', ()) == 'The Legends of Luke Skywalker'
    assert S.franchise_title692('Journey to Star Wars: The Force Awakens - Before the Awakening', ()) == 'Before the Awakening'
    assert S.franchise_subtitle692('Journey to Star Wars: The Last Jedi', ()) == ''
    assert S.franchise_subtitle692('Journey to Star Wars: The Rise of Skywalker', ()) == ''
    # a numbered film-named series stays (only Audible's unnumbered marketing lines go)
    assert fix('X', None, [('Star Wars: The Last Jedi', '2')], year='2017')[2][0] == {'name': 'Star Wars: The Last Jedi', 'sequence': '2'}
    assert fix('The Legends of Luke Skywalker', None, [('Journey to Star Wars: The Last Jedi', None), ('Star Wars', '50')], year='2017')[2] == [UMB]


# ------------------------------------------------------------------------------------------------------------------- The High Republic
@pytest.mark.parametrize('title,author,series,num', [
    ('Light of the Jedi', 'Charles Soule', 'Star Wars: The High Republic Phase I', '1'),
    ('The Rising Storm (The High Republic)', 'Cavan Scott', 'Star Wars: The High Republic Phase I', '2'),
    ('The Fallen Star', 'Claudia Gray', 'Star Wars: The High Republic Phase I', '3'),
    ('Convergence', 'Zoraida Córdova', 'Star Wars: The High Republic Phase II', '1'),
    ('The Battle of Jedha', 'George Mann', 'Star Wars: The High Republic Phase II', '2'),
    ('Star Wars: The High Republic: Cataclysm', 'Lydia Kang', 'Star Wars: The High Republic Phase II', '3'),
    ('The Eye of Darkness', 'George Mann', 'Star Wars: The High Republic Phase III', '1'),
    ('Temptation of the Force', 'Tessa Gratton', 'Star Wars: The High Republic Phase III', '2'),
    ('Trials of the Jedi', 'Charles Soule', 'Star Wars: The High Republic Phase III', '3'),
])
def test_high_republic_fixed(title, author, series, num):
    t, _, ser = fix(title, 'The High Republic', [('Star Wars', '4'), ('Star Wars: The High Republic', '7'), ('Star Wars: The High Republic: Prequel Era', None)],
                    year='2022', authors=[author])
    assert ser == [{'name': series, 'sequence': num}, UMB] and ':' not in t


def test_high_republic_others_in_between():
    for t_, a_, p_, q_ in (('Into the Dark', 'Claudia Gray', 'I', '1.2'), ('Path of Deceit', 'Tessa Gratton', 'II', '0.1'), ('Beware the Nameless', 'Zoraida Córdova', 'III', '2.1'), ('Tales of Light and Life', 'George Mann', '', '')):
        assert fix(t_, None, [('Star Wars: The High Republic (Young Adult)', None), ('Star Wars: The High Republic', '0')], year='2021',
                   authors=[a_])[2] == ([{'name': f'Star Wars: The High Republic Phase {p_}', 'sequence': q_}] if p_ else []) + [UMB]
    # the right title by another author (a namesake): no fixed number
    assert fix('Convergence', None, [('Star Wars: The High Republic', None)], year='2022', authors=['Someone Else'])[2] == [UMB]
    # a book first published before 2020 is never High Republic, even with a fixed title
    assert fix('Light of the Jedi', None, [('Star Wars', None)], year='2015', authors=['Charles Soule'])[2] == [UMB]
    # Audible's High Republic series added on the book step: dropped as well
    assert fix('Into the Dark', None, [], aud=[('Star Wars: The High Republic (Young Adult)', None)], year='2021', authors=['Claudia Gray'])[2] == [{'name': 'Star Wars: The High Republic Phase I', 'sequence': '1.2'}, UMB]
    assert fix('Into the Dark', None, [('Star Wars', None)], year='2021', authors=['Someone Else'])[2] == [UMB]


def test_padme_and_facpov():
    for i, t_ in enumerate(("Queen's Shadow", "Star Wars Queen's Peril", "Queen's Hope"), 1):
        assert fix(t_, None, [('Star Wars', str(20 + i))], year='2019', authors=['E. K. Johnston'])[2] == [{'name': 'Star Wars: Padmé', 'sequence': str(i)}, UMB]
    assert fix("Queen's Peril", None, [], year='2020', authors=['E.K. Johnston'])[0] == "Queen's Peril"
    for t_ in ('From a Certain Point of View: Return of the Jedi', 'From a Certain Point of View: The Empire Strikes Back'):
        assert fix(t_, None, [('Star Wars: From a Certain Point of View Series', '3')], year='2023')[0] == t_
        assert fix('Star Wars: ' + t_, None, [('Star Wars: From a Certain Point of View Series', '3')], year='2023')[0] == t_


def test_book_step_rows():
    # the real book step (DRY_RUN) on two import rows, run twice: stable
    p = _product('B0752Q4Y3B', 'Phasma (Star Wars)', ['Delilah S. Dawson'], ['January LaVoy'], 700,
                 sub='Journey to Star Wars: The Last Jedi', series=[('Star Wars', '52', 'B01DJPPUQG'), ('Star Wars: The Last Jedi', '', 'B0SWTLJ')])
    md0 = {'title': 'Phasma', 'subtitle': 'Journey to Star Wars: The Last Jedi', 'authors': [{'name': 'Delilah S. Dawson'}], 'narrators': ['January LaVoy'],
           'asin': p['asin'], 'publishedYear': '2017', 'series': [{'id': 'a', 'name': 'Star Wars', 'sequence': '52'}, {'id': 'b', 'name': 'Star Wars: The Last Jedi', 'sequence': None}]}
    c = run_book('Delilah S. Dawson/Star Wars/52 - Phasma {January LaVoy}', md0, p)
    assert last(c, 'series') == [UMB] and last(c, 'subtitle') == '', c
    p = _product('B0752WNPFG', 'From a Certain Point of View: Return of the Jedi (Star Wars)', ['Various'], ['Marc Thompson'], 900,
                 series=[('Star Wars: From a Certain Point of View Series', '3', 'B0FACPOV')])
    md0 = {'title': 'From a Certain Point of View: Return of the Jedi', 'authors': [{'name': 'Various'}], 'narrators': ['Marc Thompson'],
           'asin': p['asin'], 'publishedYear': '2023', 'series': [{'id': 'a', 'name': 'Star Wars: From a Certain Point of View', 'sequence': '3'}]}
    c = run_book('Various/Star Wars/From a Certain Point of View - Return of the Jedi {Marc Thompson}', md0, p)
    assert last(c, 'title') in (None, 'From a Certain Point of View: Return of the Jedi'), c


def test_rerun_cleans_franchise_title():
    # 'Star Wars [Masters & Apprentice]' left from an earlier run (library book, no new-book rules): the franchise label goes, Audible's title
    # of the confirmed product comes in
    p = _product('B07FTDBKGZ', 'Master & Apprentice (Star Wars)', ['Claudia Gray'], ['Jonathan Davis'], 702, series=[('Star Wars', '10', 'B01DJPPUQG')])
    md0 = {'title': 'Star Wars [Masters & Apprentice]', 'authors': [{'name': 'Claudia Gray'}], 'narrators': ['Jonathan Davis'], 'asin': p['asin'],
           'publishedYear': '2019', 'series': [{'id': 'a', 'name': 'Star Wars', 'sequence': None}]}
    c = run_book('Claudia Gray/Star Wars/10 - Master & Apprentice {Jonathan Davis}', md0, p, new=False)
    assert last(c, 'title') == 'Master & Apprentice', c


# ------------------------------------------------------------------------------------------------------------------- genres / names / year
def test_western_next_to_westerns():
    assert S.genre_dups693(['Westerns', 'Western', 'Historical Fiction']) == ['Westerns', 'Historical Fiction']
    assert S.genre_dups693(['Western', 'History']) == ['Western', 'History']
    # every genre write (abs_update guard) and the library's genre hygiene (normalize_genres) use it
    saved = A.DRY_RUN
    try:
        A.DRY_RUN = True
        w = {}
        A.abs_update('i', 'L_i', 'Lonesome Dove', {'genres': ['Westerns', 'Historical Fiction', 'Western']}, {'genres': []}, 'test', written=w)
        assert w.get('genres') == ['Westerns', 'Historical Fiction'], w
    finally:
        A.DRY_RUN = saved
    calls = []
    ctx = {'abs_update': lambda iid, key, t, upd, old, src, *a, **k: calls.append(upd) or True, 'dry_run': True}
    S.normalize_genres(ctx, [{'id': 'ld', 'lib': 'L', 'title': 'Lonesome Dove', 'genres': ['Westerns', 'Western', 'Historical Fiction'], 'tags': set(),
                              'language': 'English'}])
    assert calls and calls[-1]['genres'] == ['Westerns', 'Historical Fiction'], calls


def test_lost_stars_book_step():
    # 'Lost Stars' (2015) imported with the publisher 'Listening Library' as author and Audible's High Republic YA list in ABS
    p = _product('B0157LMMIW', 'Lost Stars', ['Claudia Gray'], ['January LaVoy'], 830, series=[('Star Wars', '12', 'B01DJPPUQG')])
    p['publisher_name'] = 'Listening Library'
    md0 = {'title': 'Lost Stars', 'authors': [{'name': 'Listening Library'}], 'narrators': ['January LaVoy'], 'asin': p['asin'], 'publishedYear': '2015',
           'publisher': 'Listening Library', 'series': [{'id': 'a', 'name': 'Star Wars: The High Republic (Young Adult)', 'sequence': None}]}
    c = run_book('Listening Library/Lost Stars {January LaVoy}', md0, p)
    assert last(c, 'authors') in ([{'name': 'Claudia Gray'}], ['Claudia Gray']), c
    assert last(c, 'series') == [UMB], c


def test_name_spaces():
    assert A.audible_result({'title': 'Lost Stars', 'asin': 'B0X', 'authors': [{'name': 'Daniel José  Older'}], 'narrators': [{'name': 'Saskia  Maarleveld'}]},
                            'B0X', 'www.audible.com')['authors_raw'] == ['Daniel José Older']
    fixes, _, _ = S.find_author_fixes([{'authors': ['Daniel José  Older'], 'title': 'A'}])
    assert fixes == {'Daniel José  Older': 'Daniel José Older'}
    saved = A.DRY_RUN
    try:
        A.DRY_RUN = True
        w = {}
        A.abs_update('i', 'L_i', 'X', {'narrators': ['Saskia  Maarleveld'], 'authors': [{'name': 'Daniel José  Older'}]}, {}, 'test', written=w)
        assert w.get('narrators') == ['Saskia Maarleveld'] and w.get('authors') == [{'name': 'Daniel José Older'}], w
    finally:
        A.DRY_RUN = saved


def test_lost_stars_listening_library():
    assert A.company_name691('Listening Library', ['Listening Library'])


def test_year_library_default():
    assert YS.LIBRARY_WRITES is True or os.getenv('YEAR_WD_LIBRARY', '').lower() == 'false'
    assert "os.getenv('YEAR_WD_LIBRARY', 'true')" in open(YS.__file__, encoding='utf-8').read()


def test_legends_sub_series_name():
    # user 2026-12-15: Legends sub-series 'Star Wars Legends: <Series>', canon 'Star Wars: <Series>'; stable on the next run
    s1 = fix('Darth Bane: Path of Destruction', None, [('Star Wars: Darth Bane Trilogy - Legends', '1'), ('Star Wars: Legends', None)], year='2006')[2]
    assert s1 == [{'name': 'Star Wars Legends: Darth Bane', 'sequence': '1'}, {'name': 'Star Wars Legends', 'sequence': None}]
    assert fix('Darth Bane: Path of Destruction', None, [(x['name'], x['sequence']) for x in s1], year='2006')[2] == s1
    assert fix('Thrawn: Alliances', None, [('Star Wars - Thrawn', '2')], year='2018')[2][0]['name'] == 'Star Wars: Thrawn'


def test_padme_one_series_only():
    """Queen's Hope stood in 'Star Wars: Padmé' #3 and 'Star Wars: The Padmé Trilogy' #3."""
    import abs_series as Q
    new = Q.franchise_fixed_series693("Queen's Hope", ['E.K. Johnston'], '2022', [{'name': n, 'sequence': q} for n, q in (('Star Wars: Padmé', '3'), ('Star Wars: The Padmé Trilogy', '3'), ('Star Wars', None))], [])
    assert [(x['name'], x['sequence']) for x in new] == [('Star Wars: Padmé', '3'), ('Star Wars', None)]
