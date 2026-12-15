"""F692 (batch 43, user decisions 2026-12-15): Star Wars books get only their real sub-series ('Star Wars: <Sub-series>' + number), no
catch-all umbrella ('Star Wars' #55, 'Star Wars: Legends', 'Star Wars (Zahn)' - FRANCHISE_UMBRELLAS), titles / subtitles without franchise
decorations, 'Star Wars Audiobook' is no genre; Hardcover's subtitle in another language ('Third Girl: Tercera Muchacha') is no subtitle;
a file with trailing silence ('The Force Awakens' +249 s) is the same recording once the silence is left out (chapters)."""
import os
import sys

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, D)
sys.path.insert(0, os.path.join(D, 'tools'))
os.environ.setdefault('DATA_DIR', '/tmp/f692_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import pytest  # noqa: E402
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402
import chapter_audio as CA  # noqa: E402
import plaus_rules as PL  # noqa: E402

AUD_NAMES = ['Star Wars - The Thrawn Trilogy - Legends', 'Star Wars: The Hand of Thrawn Duology - Legends', 'Star Wars: The Old Republic - Legends',
             'Star Wars: The High Republic', 'Star Wars: X-Wing - Legends', 'Star Wars: A Clone Wars Novel - Legends',
             'Star Wars: Darth Bane Trilogy - Legends', 'Star Wars: Fate of the Jedi - Legends', 'Star Wars: The High Republic: Prequel Era',
             'Star Wars: Alphabet Squadron', 'Star Wars - The Aftermath Trilogy', 'Star Wars: Thrawn (Disney Canon)', 'Star Wars: From a Certain Point of View Series', 'Star Wars: Legends', 'Star Wars', 'Star Wars (Zahn)']
SUBS = S.franchise_sub_names692(AUD_NAMES)


@pytest.mark.parametrize('name,want', [
    ('Star Wars', ('umbrella', None)), ('Star Wars: Legends', ('umbrella', None)), ('Star Wars Legends', ('umbrella', None)),
    ('Star Wars (Zahn)', ('umbrella', None)), ('Star Wars: Disney Canon Novels', ('umbrella', None)),
    ('Star Wars - The Thrawn Trilogy - Legends', ('sub', 'Star Wars: The Thrawn Trilogy')),
    ('Star Wars: The Hand of Thrawn Duology - Legends', ('sub', 'Star Wars: The Hand of Thrawn')),
    ('Star Wars: Darth Bane Trilogy - Legends', ('sub', 'Star Wars: Darth Bane')),
    ('Star Wars: A Clone Wars Novel - Legends', ('sub', 'Star Wars: Clone Wars')),
    ('Star Wars: X-Wing - Legends', ('sub', 'Star Wars: X-Wing')),
    ('Star Wars Fate of the Jedi', ('sub', 'Star Wars: Fate of the Jedi')),
    ('Star Wars - The High Republic - Prequel Era', ('sub', 'Star Wars: The High Republic Prequel Era')),  # F693: ONE colon
    ('Star Wars: Thrawn (Disney Canon)', ('sub', 'Star Wars: Thrawn')),
    ('Star Wars: From a Certain Point of View Series', ('sub', 'Star Wars: From a Certain Point of View')),
    ('Discworld', None), ('The Horus Heresy', None), ('Star Trek', None),
])
def test_series_names(name, want):
    c = S.franchise_series692(name)
    assert (c and (c[0], c[2])) == want if want else c is None


@pytest.mark.parametrize('title,want', [
    ('Star Wars: The Old Republic: Revan', 'Revan'), ('Shatterpoint: Star Wars Legends', 'Shatterpoint'),
    ('Rogue Squadron: Star Wars Legends (Rogue Squadron)', 'Rogue Squadron'),
    ('Vision of the Future: Star Wars (The Hand of Thrawn)', 'Vision of the Future'), ('The Rising Storm (The High Republic)', 'The Rising Storm'),
    ("Star Wars Queen's Peril", "Queen's Peril"), ('Star Wars: Convergence (The High Republic) (Unabridged)', 'Convergence'),
    ('Star Wars: The Thrawn Trilogy, Book 3: The Last Command', 'The Last Command'),
    ('Star Wars: Specter of the Past: The Hand of Thrawn, Book 1', 'Specter of the Past'),
    ('Apocalypse: Star Wars Legends (Fate of the Jedi)', 'Apocalypse'), ('Star Wars: Darth Plagueis', 'Darth Plagueis'),
    ('Star Wars [Masters & Apprentice]', 'Masters & Apprentice'), ('Shadow Fall (Star Wars)', 'Shadow Fall'),
    ('Star Wars: Life Debt - Aftermath, Book 2', 'Life Debt'), ('Star Wars: Thrawn: Alliances', 'Alliances'),  # like Revan (user rule)
    # the anthology's own title stays; nothing is cut down to a bare franchise / sub-series name
    ('From a Certain Point of View: Return of the Jedi (Star Wars)', 'From a Certain Point of View: Return of the Jedi'),
    ('From a Certain Point of View', 'From a Certain Point of View'), ('Star Wars', 'Star Wars'), ('Star Wars: Legends', 'Star Wars: Legends'),
    ('The High Republic', 'The High Republic'), ('Mistborn: The Final Empire', 'Mistborn: The Final Empire'),
])
def test_titles(title, want):
    assert S.franchise_title692(title, SUBS) == want


@pytest.mark.parametrize('sub,want', [
    ('Star Wars Legends (Darth Maul)', ''), ('The High Republic', ''), ('20th Anniversary Edition', ''),
    ('(20th Anniversary Edition), The Thrawn Trilogy, Book 1', ''), ('A Novel of the Old Republic', ''), ('Book II', ''),
    ('Star Wars Legends (Dawn of the Jedi)', ''), ('The High Republic: Prequel Era', ''), ('An Alphabet Squadron Novel', ''),
    ('Lockdown', 'Lockdown'), ('The Jedi meet Lourna Dee!', 'The Jedi meet Lourna Dee!'),
])
def test_subtitles(sub, want):
    assert S.franchise_subtitle692(sub, SUBS) == want


def test_book_fix_umbrella_to_sub_series():
    # Light of the Jedi: 'Star Wars' #4 from the folder, Audible's 'Star Wars: The High Republic' (no number -> list order 1)
    t, st, ser, notes = S.franchise_fix692('Light of the Jedi', 'The High Republic', [{'name': 'Star Wars', 'sequence': '4'}],
                                           [{'name': 'Star Wars: The High Republic', 'sequence': '1'}, {'name': 'Star Wars', 'sequence': None}], SUBS, [])
    assert (t, st, ser) == ('Light of the Jedi', '', [{'name': 'Star Wars: The High Republic Phase I', 'sequence': '1'}, {'name': 'Star Wars', 'sequence': None}])  # F693: fixed list
    assert notes[0].startswith('kind: canon')
    # Allegiance: two catch-alls, standalone -> only the unnumbered Legends umbrella ('Star Wars (Zahn)' goes)
    assert S.franchise_fix692('Allegiance: Star Wars Legends', None, [{'name': 'Star Wars (Zahn)', 'sequence': None},
                              {'name': 'Star Wars: Legends', 'sequence': None}], [], SUBS, [])[:3] == ('Allegiance', None, [{'name': 'Star Wars Legends', 'sequence': None}])
    # renamed sub-series keeps its number and comes first, the umbrella last
    assert S.franchise_fix692('Star Wars: The Last Command', None, [{'name': 'Star Wars: Legends', 'sequence': None},
                              {'name': 'Star Wars - The Thrawn Trilogy - Legends', 'sequence': '3'}], [], SUBS, [])[2] \
        == [{'name': 'Star Wars Legends: The Thrawn Trilogy', 'sequence': '3'}, {'name': 'Star Wars Legends', 'sequence': None}]
    # other franchises / main series are untouched (user scope: Star Wars only)
    dw = [{'name': 'Discworld', 'sequence': '34'}, {'name': 'Discworld: City Watch', 'sequence': '7'}]
    assert S.franchise_fix692('Thud!', None, dw, [], SUBS, ['Fantasy']) == ('Thud!', None, dw, [])
    # a non-fiction title with the franchise name and no franchise series is no franchise book
    assert S.franchise_fix692('Star Wars: The Essential Guide to Warfare', None, [], [], SUBS, ['Entertainment & Performing Arts'])[0] \
        == 'Star Wars: The Essential Guide to Warfare'


def test_umbrella_list_configurable(monkeypatch):
    monkeypatch.setenv('FRANCHISE_UMBRELLAS', 'Warhammer 40,000')
    assert S.franchise_series692('Star Wars') is None and S.franchise_title692('Star Wars: Maul', ()) == 'Star Wars: Maul'
    assert S.franchise_series692('Warhammer 40,000')[0] == 'umbrella'
    monkeypatch.setenv('FRANCHISE_UMBRELLAS', '')
    assert S.franchise_series692('Star Wars') is None


def test_seq_from_list_order():
    # Audible numbers no volume of 'Star Wars: The High Republic': the list's 'sort' is the number
    assert A.franchise_seq692('0593215508', [('0593215508', ''), ('0593396820', '')], {'0593215508': '1', '0593396820': '2'}) == '1'
    # Prequel Era: Convergence 1, Cataclysm 2 numbered, The Battle of Jedha unnumbered -> nothing (F700 user rule; was its 'sort' 3)
    pairs = [('B09SGK1P6G', '1'), ('B0B94LTZGD', '2'), ('B0B2BD3MXL', '')]
    assert A.franchise_seq692('B0B2BD3MXL', pairs, {'B09SGK1P6G': '1', 'B0B94LTZGD': '2', 'B0B2BD3MXL': '3'}) is None  # F700: unnumbered in a numbered list - no number
    assert A.franchise_seq692('B0B2BD3MXL', pairs, {'B0B2BD3MXL': '2'}) is None
    assert A.franchise_seq692('B09SGK1P6G', pairs, {}) == '1'


def _rec(title, series, sub=None, asin='', tags=(), genres=('Science Fiction',), path='A/B/C', tag_sub='', year=None):
    return {'id': title, 'lib': 'L', 'title': title, 'subtitle': sub, 'series': [dict(x) for x in series], 'asin': asin, 'tags': set(tags), 'year': year,
            'genres': list(genres), 'path': path, 'authors': ['X'], 'tag_subtitle': tag_sub}


def test_library_pass(monkeypatch):
    calls = []
    ctx = {'abs_update': lambda iid, key, t, upd, old, src: calls.append((t, upd, src)) or True, 'dry_run': True,
           'audible_series_names': set(AUD_NAMES),
           'franchise_members': {'B00893WAG2': [{'name': 'Star Wars: The Thrawn Trilogy - Legends', 'sequence': '3'}, {'name': 'Star Wars: Legends', 'sequence': None}]}}
    recs = [_rec('Star Wars: The Last Command', [{'name': 'Star Wars: Legends', 'sequence': None}], asin='B00893WAG2'),
            # umbrella only, the cached lists know no sub-series (the book step adds it): the catch-all number goes
            _rec('Light of the Jedi', [{'name': 'Star Wars', 'sequence': '4'}], sub='The High Republic', asin='0593215508', year='2021'),
            _rec('Vortex', [{'name': 'Star Wars Fate of the Jedi', 'sequence': '6'}], year='2010'),
            _rec('Revan', [{'name': 'Star Wars: The Old Republic', 'sequence': '1'}], tags={'lock_series'}),
            _rec('Shadow Hunter', [], sub='Star Wars Legends (Darth Maul)', tag_sub='Star Wars Legends (Darth Maul)'),
            _rec('Thud!', [{'name': 'Discworld', 'sequence': '34'}], genres=['Fantasy'])]
    n = S.franchise_books692(ctx, recs)
    got = {t: (upd, src) for t, upd, src in calls}
    assert got['Star Wars: The Last Command'][0] == {'series': [{'name': 'Star Wars Legends: The Thrawn Trilogy', 'sequence': '3'},
                                                                {'name': 'Star Wars Legends', 'sequence': None}], 'title': 'The Last Command'}
    assert got['Star Wars: The Last Command'][1] == 'franchise692'
    assert got['Light of the Jedi'][0] == {'subtitle': '', 'series': [{'name': 'Star Wars', 'sequence': None}]}
    assert got['Vortex'][0] == {'series': [{'name': 'Star Wars Legends: Fate of the Jedi', 'sequence': '6'}, {'name': 'Star Wars Legends', 'sequence': None}]}
    assert 'Revan' not in got and 'Thud!' not in got
    # the files carry the subtitle as tag (ABS's scan would restore it): only the umbrella comes
    assert got['Shadow Hunter'][0] == {'series': [{'name': 'Star Wars Legends', 'sequence': None}]}
    assert n == 4 and recs[0]['title'] == 'The Last Command'
    calls.clear()
    assert S.franchise_books692(ctx, recs) == 0 and not calls  # second run: nothing moves


def test_folder_series_never_brings_back_an_umbrella():
    calls = []
    ctx = {'abs_update': lambda *a: calls.append(a) or True, 'dry_run': True}
    recs = [_rec(t, s, path=f'Charles Soule/Star Wars/0{i} - {t}') for i, (t, s) in enumerate(
        [('A', [{'name': 'Star Wars', 'sequence': '1'}]), ('B', [{'name': 'Star Wars', 'sequence': '2'}]), ('C', [])], 1)]
    assert S.fill_folder_series(ctx, recs) == 0 and not calls


def test_shop_shelf_genres():
    assert S.canonical_genre('Star Wars Audiobook') is None and S.canonical_genre('Star Wars') is None
    assert S.canonical_genre('Science Fiction') == 'Science Fiction' and S.canonical_genre("Children's Audiobooks")


def test_plaus_rules_flag_franchise_forms():
    r = [x[0] for x in PL.check('Shatterpoint: Star Wars Legends', '', ['Matthew Stover'], [('Star Wars', '55')], ['Science Fiction'], 2003)]
    assert 'plaus: franchise / edition label in title or subtitle' in r and 'plaus: numbered franchise umbrella series (must be unnumbered)' in r
    r = [x[0] for x in PL.check('Shatterpoint', '', ['Matthew Stover'], [('Star Wars: The High Republic: Prequel Era', '1')], ['Science Fiction'], 2023)]
    assert 'plaus: franchise sub-series with more than one colon' in r  # F693
    r = [x[0] for x in PL.check('Shatterpoint', '', ['Matthew Stover'], [('Star Wars: Clone Wars', '1')], ['Science Fiction'], 2003)]
    assert not any('franchise' in x for x in r)


@pytest.mark.parametrize('sub,title,want', [
    ('Tercera Muchacha', 'Third Girl', True), ('La chica del tren', 'The Girl on the Train', True), ('Nova', 'Star', False),
    ('A Novel', 'Third Girl', False), ('Book One of the Stormlight Archive', 'The Way of Kings', False), ('Ein Roman', 'Der Schwarm', False),
])
def test_foreign_subtitle(sub, title, want):
    assert A.foreign_sub692(sub, title, 'German' if title == 'Der Schwarm' else 'English') is want


def test_hc_title_tail_rejects_translated_title():
    assert A.hc_title_tail('Third Girl: Tercera Muchacha', 'Third Girl', [], 'English') is None
    assert A.hc_title_tail('Babel: Or the Necessity of Violence', 'Babel', [], 'English') == 'Or the Necessity of Violence'


# 'The Force Awakens' B0145UL4MI: Audible's chapter list (Audnexus, 36901.9 s), the file 37150.93 s with 256 s of silence at the end
FA_CH = [(0.0, 132.946, 'Opening Credits'), (132.946, 2309.003, 'Chapter 1'), (2441.949, 2335.184, 'Chapter 2'), (4777.133, 1838.835, 'Chapter 3'),
         (6615.968, 2118.867, 'Chapter 4'), (8734.835, 1680.8, 'Chapter 5'), (10415.635, 1864.005, 'Chapter 6'), (12279.64, 1967.613, 'Chapter 7'),
         (14247.253, 2312.475, 'Chapter 8'), (16559.728, 1502.981, 'Chapter 9'), (18062.709, 3014.6, 'Chapter 10'), (21077.309, 2241.19, 'Chapter 11'),
         (23318.499, 1846.033, 'Chapter 12'), (25164.532, 1766.063, 'Chapter 13'), (26930.595, 2189.317, 'Chapter 14'),
         (29119.912, 1808.974, 'Chapter 15'), (30928.886, 2016.792, 'Chapter 16'), (32945.678, 1969.191, 'Chapter 17'), (34914.869, 1987.024, 'Chapter 18')]
FA_DUR = 37150.93
FA_TAIL = [(36894.97, 37016.08), (37018.73, 37147.6), (37149.71, 37150.95)]
FA_SIL = [(100.0, 101.0), (2441.0, 2442.5), (20000.0, 20001.0)] + FA_TAIL


def test_trailing_silence():
    assert abs(CA.trailing_silence(FA_SIL, FA_DUR) - 255.96) < 0.1
    assert CA.trailing_silence(FA_SIL[:3], FA_DUR) == 0
    assert CA.trailing_silence([(100.0, 200.0)], 300.0) == 0


def test_loose_chapters_without_trailing_silence():
    new, why = CA.loose_chapters([], FA_DUR, (FA_CH, 0, 0), FA_SIL)
    assert new and len(new) == 19 and abs(new[-1]['end'] - FA_DUR) < 0.01
    assert CA.loose_chapters([], FA_DUR, (FA_CH, 0, 0), FA_SIL[:3]) == (None, "length differs from Audible's chapter list by +249 s")


def test_audio_chapters_same_recording_after_trim(monkeypatch):
    written = []
    monkeypatch.setattr(A, 'CHAPTER_AUDIO', True); monkeypatch.setattr(A, 'MATCH_CHAPTERS', True)
    monkeypatch.setattr(CA, 'available', lambda: True)
    monkeypatch.setattr(CA, 'book_silences', lambda item, d: FA_SIL)
    monkeypatch.setattr(CA, 'decide', lambda *a: (None, "Audible's chapters do not line up with the pauses of the file"))
    monkeypatch.setattr(A, 'abs_set_chapters', lambda iid, key, title, new, old, src: written.append(new) or True)
    aud = {'runtime_sec': 36902, 'narrators_raw': ['Marc Thompson']}
    same = lambda d_: A.same_recording(d_, ['Marc Thompson'], aud)
    assert A.audio_chapters('i', 'k', 'The Force Awakens', {}, [], FA_DUR, (FA_CH, 0, 0))[0] is False and not written
    assert A.audio_chapters('i', 'k', 'The Force Awakens', {}, [], FA_DUR, (FA_CH, 0, 0), same_rec=same)[0] is True and len(written[0]) == 19
    # another narrator: no proof
    other = lambda d_: A.same_recording(d_, ['Someone Else'], aud)
    assert A.audio_chapters('i', 'k', 'The Force Awakens', {}, [], FA_DUR, (FA_CH, 0, 0), same_rec=other)[0] is False and len(written) == 1
