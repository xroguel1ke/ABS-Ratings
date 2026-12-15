"""F695 (live rerun44A of the Star Wars books 2026-12-15): our own 'Star Wars Legends' umbrella is no Legends evidence on the book step
(The Legends of Luke Skywalker kept it from F692's title-word bug); a case-only sub-series rename ('Reign Of The Empire' -> 'Reign of
the Empire') leaves the old spelling on every book first (ABS matches series names case-blind); the sub-series' short name is a title /
subtitle label ("Empire's End: Aftermath" + "Aftermath: Empire's End" -> "Empire's End", '')."""
import os
import sys
import tempfile
os.environ.setdefault('CONFIG_DIR', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
import abs_series as S  # noqa: E402
from test_shadow_p1 import run_book, _product, last  # noqa: E402

UMB = {'name': 'Star Wars', 'sequence': None}
LUMB = {'name': 'Star Wars Legends', 'sequence': None}
SF = ['Science Fiction']
AFT = 'Star Wars: The Aftermath Trilogy'


def _ser(pairs):
    return [{'name': n, 'sequence': q} for n, q in pairs]


# ------------------------------------------------------------------------------------------------------------------- 1 own umbrella
def test_own_legends_umbrella_no_evidence_on_book_step():
    own = [LUMB]
    # library pass (no Audible data): unchanged - our umbrella keeps the book Legends (never flipped without the verified product)
    assert S.franchise_kind692(own, [], 'The Legends of Luke Skywalker', None, '2017')[0] == 'legends'
    # book step: Luke Skywalker (2017, Audible lists no Legends series) -> canon, umbrella 'Star Wars'
    k = S.franchise_kind692(own, _ser([('Star Wars: The Last Jedi', None)]), 'The Legends of Luke Skywalker', None, '2017', own_umbrella=False,
                            aud_texts=('Journey to Star Wars: The Last Jedi The Legends of Luke Skywalker', None))
    assert k[0] == 'canon', k
    t, st, ser, _ = S.franchise_fix692('The Legends of Luke Skywalker', None, own, _ser([('Star Wars: The Last Jedi', None)]), (), SF, '2017',
                                       own_umbrella=False, aud_texts=('Journey to Star Wars: The Last Jedi The Legends of Luke Skywalker', None))
    assert ser == [UMB], ser
    # Audible's own 'Star Wars: Legends' catch-all IS evidence (Darth Plagueis), also Audible's banner subtitle (Shadow Hunter, year unsure)
    assert S.franchise_kind692(own, _ser([('Star Wars: Legends', '12')]), 'Darth Plagueis', None, '2012', own_umbrella=False)[0] == 'legends'
    assert S.franchise_kind692(own, [], 'Shadow Hunter', '', '2022', own_umbrella=False, aud_texts=('Shadow Hunter', 'Star Wars Legends (Darth Maul)'))[0] == 'legends'
    # Audible's 'Star Wars: Legends' spelling in the ABS list (from an import) still counts; our sub-series 'Star Wars Legends: X' too
    assert S.franchise_kind692(_ser([('Star Wars: Legends', None)]), [], 'Maul', None, None, own_umbrella=False)[0] == 'legends'
    assert S.franchise_kind692(_ser([('Star Wars Legends: Darth Bane', '1'), ('Star Wars Legends', None)]), [], 'X', None, None, own_umbrella=False)[0] == 'legends'
    # no evidence left, year 2009: still Legends by the year rule
    assert S.franchise_kind692(own, [], 'Abyss', None, '2009', own_umbrella=False)[0] == 'legends'


def test_book_step_luke_skywalker():
    p = _product('B074HGDLYQ', 'Journey to Star Wars: The Last Jedi The Legends of Luke Skywalker', ['Ken Liu'], ['Saskia Maarleveld'], 600,
                 series=[('Star Wars: The Last Jedi', '', 'B0SWTLJ')])
    md0 = {'title': 'The Legends of Luke Skywalker', 'authors': [{'name': 'Ken Liu'}], 'narrators': ['Saskia Maarleveld'], 'asin': p['asin'],
           'publishedYear': '2017', 'genres': SF, 'series': [{'id': 'a', 'name': 'Star Wars Legends', 'sequence': None}]}
    c = run_book('Ken Liu/The Legends of Luke Skywalker {Saskia Maarleveld}', md0, p, new=False)
    assert last(c, 'series') == [UMB], c
    assert last(c, 'title') in (None, 'The Legends of Luke Skywalker'), c


# ------------------------------------------------------------------------------------------------------------------- 2 case-only rename
def _rec(i, title, pairs, tags=()):
    return {'id': i, 'lib': 'L', 'title': title, 'subtitle': None, 'series': _ser(pairs), 'tags': set(tags), 'genres': SF, 'year': '2025',
            'authors': ['Alexander Freed'], 'asin': 'B0' + i}


def _pass(recs):
    calls = []
    ctx = {'abs_update': lambda iid, key, t, upd, old, src, *a, **k: calls.append((iid, upd, old)) or True, 'dry_run': True}
    S.franchise_books692(ctx, recs)
    return calls


def test_case_only_rename_leaves_old_spelling_first():
    recs = [_rec('1', 'The Mask of Fear', [('Star Wars: Reign Of The Empire', '1'), ('Star Wars', None)]),
            _rec('2', 'The Second Book', [('Star Wars: Reign Of The Empire', '2'), ('Star Wars', None)])]
    calls = _pass(recs)
    # both books leave the old spelling first, then both get the new one; journal 'old' = the series before the case step
    assert [(i, u['series']) for i, u, _ in calls] == [
        ('1', [UMB]), ('2', [UMB]),
        ('1', _ser([('Star Wars: Reign of the Empire', '1'), ('Star Wars', None)])), ('2', _ser([('Star Wars: Reign of the Empire', '2'), ('Star Wars', None)]))], calls
    assert calls[2][2]['series'] == _ser([('Star Wars: Reign Of The Empire', '1'), ('Star Wars', None)])
    # second run on the new spelling: nothing
    assert _pass([_rec('1', 'The Mask of Fear', [('Star Wars: Reign of the Empire', '1'), ('Star Wars', None)])]) == []


def test_case_only_rename_not_with_locked_book():
    recs = [_rec('1', 'The Mask of Fear', [('Star Wars: Reign Of The Empire', '1'), ('Star Wars', None)]),
            _rec('2', 'The Second Book', [('Star Wars: Reign Of The Empire', '2'), ('Star Wars', None)], tags={'lock_series'})]
    calls = _pass(recs)
    assert not any(u['series'] == [UMB] for _, u, _ in calls), calls


# ------------------------------------------------------------------------------------------------------------------- 3 short-name label
def test_short_series_name_label():
    t, st, ser, _ = S.franchise_fix692("Empire's End: Aftermath", "Aftermath: Empire's End", _ser([(AFT, '3'), ('Star Wars', None)]), [], (), SF, '2017')
    assert (t, st) == ("Empire's End", ''), (t, st)
    assert S.franchise_fix692('Aftermath: Life Debt', None, _ser([(AFT, '2')]), [], (), SF, '2016')[0] == 'Life Debt'
    # book 1 IS the short name: never cut
    t, st, _, _ = S.franchise_fix692('Aftermath', 'Journey to Star Wars: The Force Awakens', _ser([(AFT, '1')]), [], (), SF, '2015')
    assert (t, st) == ('Aftermath', '')
    # a subtitle with the full series name + title, and the bare short name as subtitle
    assert S.franchise_fix692("Empire's End", "Empire's End: The Aftermath Trilogy", _ser([(AFT, '3')]), [], (), SF, '2017')[1] == ''
    assert S.franchise_subtitle692('Aftermath', {'The Aftermath Trilogy'}) == ''
    # only the book's OWN sub-series: 'Thrawn: Alliances' (Star Wars: Thrawn) is not cut by 'The Thrawn Trilogy' of other books
    assert S.franchise_fix692('Thrawn: Alliances', None, _ser([('Star Wars - Thrawn', '2')]), [], {'The Thrawn Trilogy'}, SF, '2018')[0] == 'Thrawn: Alliances'
    # a real subtitle stays
    assert S.franchise_fix692("Empire's End", 'A Tale of the Fall', _ser([(AFT, '3')]), [], (), SF, '2017')[1] == 'A Tale of the Fall'
    # Audible's title through the same cleaning (rerun path)
    assert S.franchise_title694("Empire's End: Aftermath (Star Wars)", _ser([(AFT, '3')]), []) == "Empire's End"
