"""F694 (live rerun of 67 Star Wars books 2026-12-15, rerun43A): Audible's title of a franchise book only franchise-cleaned ('Journey to
Star Wars: The Last Jedi The Legends of Luke Skywalker' -> 'The Legends of Luke Skywalker', 'Star Wars: The Last Jedi Cobalt Squadron' ->
'Cobalt Squadron'); 'Legends' counts only as the franchise banner; the umbrella is linked LAST in ABS (series link order); 'A Han and
Lando Novel' is a label; small words of sub-series names in lower case. Fixtures = the real rows of the rerun."""
import os
import sys
import tempfile
os.environ.setdefault('CONFIG_DIR', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402
from test_shadow_p1 import run_book, _product, last  # noqa: E402

UMB = {'name': 'Star Wars', 'sequence': None}
SF = ['Science Fiction']


def _ser(pairs):
    return [{'name': n, 'sequence': q} for n, q in pairs]


def fix(title, sub, pairs, aud=(), year=None, authors=()):
    return S.franchise_fix692(title, sub, _ser(pairs), _ser(aud), (), SF, year, authors=list(authors))[:3]


# ------------------------------------------------------------------------------------------------------------------- B / C titles
def test_journey_without_colon_after_film():
    assert S.franchise_title692('Journey to Star Wars: The Last Jedi The Legends of Luke Skywalker', ()) == 'The Legends of Luke Skywalker'
    assert S.franchise_title692('Journey to Star Wars: The Last Jedi: The Legends of Luke Skywalker', ()) == 'The Legends of Luke Skywalker'
    assert S.franchise_title692('Journey to Star Wars: The Force Awakens: Lost Stars', ()) == 'Lost Stars'


def test_film_after_head_is_label():
    assert S.franchise_title692('Star Wars: The Last Jedi Cobalt Squadron', ()) == 'Cobalt Squadron'
    assert S.franchise_title692('Star Wars: The Last Jedi: Cobalt Squadron', ()) == 'Cobalt Squadron'
    # never down to the bare film: the novelizations keep their names
    assert S.franchise_title692('Star Wars: The Force Awakens', ()) == 'The Force Awakens'
    assert S.franchise_title692('The Force Awakens', ()) == 'The Force Awakens'
    assert S.franchise_title692('Star Wars: Return of the Jedi', ()) == 'Return of the Jedi'
    # 'Solo' only with a colon; nothing left that names the franchise
    assert S.franchise_title692('Star Wars: Solo Command', ()) == 'Solo Command'
    assert S.franchise_title692('Star Wars: Solo: A Star Wars Story', ()) == 'Solo: A Star Wars Story'
    # unchanged F692 / F693 cases
    assert S.franchise_title692('Star Wars: Light of the Jedi', ()) == 'Light of the Jedi'
    assert S.franchise_title692('From a Certain Point of View: Return of the Jedi', ()) == 'From a Certain Point of View: Return of the Jedi'


def test_franchise_title694():
    aud = _ser([('Journey to Star Wars: The Last Jedi', None)])
    assert S.franchise_title694('Journey to Star Wars: The Last Jedi The Legends of Luke Skywalker', [UMB], aud) == 'The Legends of Luke Skywalker'
    assert S.franchise_title694('Star Wars: Bloodline - New Republic', [UMB], []) == 'Bloodline'  # F693 era labels included
    assert S.franchise_title694('Star Wars', [UMB], []) is None  # still the franchise: the own title wins
    assert S.franchise_title694('', [UMB], []) is None


# ------------------------------------------------------------------------------------------------------------------- D Legends banner
def test_legends_only_as_banner():
    k = S.franchise_kind692([], [], 'The Legends of Luke Skywalker', None, '2017')
    assert k[0] == 'canon', k
    k = S.franchise_kind692([], [], 'Journey to Star Wars: The Last Jedi: The Legends of Luke Skywalker', None, '2017')
    assert k[0] == 'canon', k
    for t_, s_ in (('Shatterpoint: Star Wars Legends', None), ('Shadow Hunter', 'Star Wars Legends (Darth Maul)'),
                   ('Allegiance: Star Wars Legends', None)):
        assert S.franchise_kind692([], [], t_, s_, '2020')[0] == 'legends', t_
    for n_ in ('Star Wars: Legends', 'Star Wars - The Thrawn Trilogy - Legends', 'Star Wars: Fate of the Jedi - Legends', 'Star Wars Legends',
               'Star Wars Legends: Darth Bane', 'Star Wars - X-Wing (Legends)'):
        assert S.franchise_kind692(_ser([(n_, None)]), [], 'X', None, '2020')[0] == 'legends', n_
    assert S.legends_banner694('Star Wars: Legends of the Jedi') is False
    # the real row: 2017 canon, umbrella 'Star Wars', title cleaned
    t, st, ser = fix('Journey to Star Wars: The Last Jedi: The Legends of Luke Skywalker', None, [('Journey to Star Wars: The Last Jedi', None)], year='2017')
    assert (t, ser) == ('The Legends of Luke Skywalker', [UMB])


# ------------------------------------------------------------------------------------------------------------------- F subtitle labels
def test_novel_line_subtitle_label():
    assert S.franchise_subtitle692('A Han and Lando Novel', ()) == ''
    assert S.franchise_subtitle692('An Alphabet Squadron Novel', ()) == ''
    assert S.franchise_subtitle692('A Novel of the Old Republic', {'The Old Republic'}) == ''
    assert fix('Last Shot', 'A Han and Lando Novel', [('Star Wars', '48')], year='2018')[1] == ''
    assert S.franchise_subtitle692('A Tale of Two Cities and Other Stories', ()) == 'A Tale of Two Cities and Other Stories'
    assert S.franchise_subtitle692('Rise of the Red Blade', ()) == 'Rise of the Red Blade'


# ------------------------------------------------------------------------------------------------------------------- G sub-series casing
def test_sub_series_small_words():
    assert S.franchise_series692('Star Wars: Reign Of The Empire')[2] == 'Star Wars: Reign of the Empire'
    assert S.franchise_series692('Star Wars - Reign Of The Empire')[2] == 'Star Wars: Reign of the Empire'
    assert S.franchise_series692('Star Wars: The Old Republic')[2] == 'Star Wars: The Old Republic'
    assert S.franchise_series692('Star Wars: From A Certain Point Of View')[2] == 'Star Wars: From a Certain Point of View'
    assert fix('The Mask of Fear', None, [('Star Wars: Reign Of The Empire', '1')], year='2025')[2] == \
        [{'name': 'Star Wars: Reign of the Empire', 'sequence': '1'}, UMB]


# ------------------------------------------------------------------------------------------------------------------- E link order
class _R:
    def __init__(self, c): self.status_code, self.text = c, ''


class _Sess:
    def __init__(self, codes): self.calls, self.codes = [], list(codes)
    def patch(self, url, json=None, timeout=None):
        self.calls.append(json); return _R(self.codes.pop(0) if self.codes else 200)


def _run(old, new, codes=()):
    s_old, d_old, j_old = A.abs_session, A.DRY_RUN, A.journal_change
    try:
        A.abs_session, A.DRY_RUN = _Sess(codes), False
        A.journal_change = lambda *a, **k: None
        ok = A.abs_update('i', None, 't', {'series': _ser(new)}, {'series': _ser(old)}, 'test')
        return ok, [c['metadata']['series'] for c in A.abs_session.calls]
    finally:
        A.abs_session, A.DRY_RUN, A.journal_change = s_old, d_old, j_old


PH1 = 'Star Wars: The High Republic Phase I'


def test_umbrella_linked_last():
    # live: Light of the Jedi ended ['Star Wars', 'Phase I' #1] - ABS keeps the old umbrella link in front of the added sub-series
    ok, calls = _run([('Star Wars', None), (PH1, '1')], [(PH1, '1'), ('Star Wars', None)])
    assert ok and calls == [_ser([(PH1, '1')]), _ser([(PH1, '1'), ('Star Wars', None)])], calls
    ok, calls = _run([('Star Wars', '4')], [(PH1, '1'), ('Star Wars', None)])  # the book step on Audible's catch-all #4
    assert ok and calls == [_ser([(PH1, '1')]), _ser([(PH1, '1'), ('Star Wars', None)])], calls
    # nothing to reorder: one PATCH (umbrella new, or the sub-series already in front)
    assert len(_run([('Star Wars: Thrawn', '1')], [('Star Wars: Thrawn', '1'), ('Star Wars', None)])[1]) == 1
    assert len(_run([('Star Wars: Thrawn', None), ('Star Wars', None)], [('Star Wars: Thrawn', '1'), ('Star Wars', None)])[1]) == 1
    # other series untouched
    assert len(_run([('Discworld', '1')], [('Discworld', '1'), ('Discworld - Rincewind', '1')])[1]) == 1


def test_umbrella_reorder_failure_restores_old_series():
    ok, calls = _run([('Star Wars', None), (PH1, '1')], [(PH1, '1'), ('Star Wars', None)], [200, 500, 200])
    assert not ok and calls[-1] == _ser([('Star Wars', None), (PH1, '1')]), calls


def test_library_pass_order():
    # the library pass on the live state [umbrella, Phase I #1]: the wanted order is sub-series first (abs_update then relinks)
    rec = {'id': 'lotj', 'lib': 'L', 'title': 'Light of the Jedi', 'subtitle': None, 'series': _ser([('Star Wars', None), (PH1, '1')]), 'tags': set(),
           'genres': SF, 'year': '2021', 'authors': ['Charles Soule'], 'asin': '0593215508'}
    calls = []
    ctx = {'abs_update': lambda iid, key, t, upd, old, src, *a, **k: calls.append(upd) or True, 'dry_run': True,
           'franchise_members': {'0593215508': [{'name': 'Star Wars: The High Republic', 'sequence': '1'}]}}
    S.franchise_books692(ctx, [rec])
    assert calls and calls[-1]['series'] == _ser([(PH1, '1'), ('Star Wars', None)]), calls


# ------------------------------------------------------------------------------------------------------------------- A book step
def test_rerun_takes_cleaned_audible_title():
    # live row 70/71: the rerun took Audible's raw 'Journey to Star Wars: The Last Jedi The Legends of Luke Skywalker'
    p = _product('B074HGDLYQ', 'Journey to Star Wars: The Last Jedi The Legends of Luke Skywalker', ['Ken Liu'], ['Saskia Maarleveld'], 600,
                 series=[])
    md0 = {'title': 'Journey to Star Wars: The Last Jedi: The Legends of Luke Skywalker', 'authors': [{'name': 'Ken Liu'}], 'narrators': ['Saskia Maarleveld'],
           'asin': p['asin'], 'publishedYear': '2017', 'series': [{'id': 'a', 'name': 'Star Wars', 'sequence': None}]}
    c = run_book('Ken Liu/Journey to Star Wars - The Last Jedi - The Legends of Luke Skywalker {Saskia Maarleveld}', md0, p, new=False)
    assert last(c, 'title') == 'The Legends of Luke Skywalker', c
    assert last(c, 'series') in (None, [UMB]), c


def test_new_book_film_label_title():
    # live row 69/71: 'Cobalt Squadron' -> Audible's 'Star Wars: The Last Jedi Cobalt Squadron' -> 'The Last Jedi Cobalt Squadron'
    p = _product('B077MPDSJ1', 'Star Wars: The Last Jedi Cobalt Squadron', ['Elizabeth Wein'], ['Jessica Almasy'], 300,
                 series=[('Star Wars: The Last Jedi', '', 'B0SWTLJ')])
    md0 = {'title': 'Cobalt Squadron', 'authors': [{'name': 'Elizabeth Wein'}], 'narrators': ['Jessica Almasy'], 'asin': p['asin'],
           'publishedYear': '2017', 'series': []}
    c = run_book('Elizabeth Wein/Cobalt Squadron {Jessica Almasy}', md0, p)
    assert last(c, 'title') in (None, 'Cobalt Squadron'), c
