"""F2320 - F2329 (2026-12-26): values a new file brings, one spelling per reader, genres as series, Hardcover's years, subtitles and series. The examples are real books."""
import logging, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import pytest
import abs_ratings as A, abs_series as S, ebook_meta as E, first_run as FR, graphic_audio as G, weekly_check as W
E.A = A


def test_f2320_new_file_is_noted(caplog):
    caplog.set_level(logging.INFO)
    m = {'title': 'Scarlett', 'publisher': 'Warner'}; it = {'id': 'b1', 'path': '/b/Scarlett', 'size': 20, 'media': {'metadata': {**m, 'publisher': 'Grand Central'}}}
    kept = {'l_b1': {'p': '/b/Scarlett', 's': 10, 'm': {f: E._plain803(f, m.get(E._API837.get(f, f))) for f in E._F803}}}
    seen = {}; assert E.file_read2320('l', [it], kept, seen) == 1
    assert [r[1:] for r in seen['l_b1']['publisher']] == [['Warner', 'Grand Central']] and 'read it' in caplog.text
    assert E.file_read2320('l', [{**it, 'size': 10}], kept, {}) == 0  # the same file: F803's case
    assert W.READ in W.YOURS


def test_f2320_our_own_write_is_not_the_files(monkeypatch, tmp_path):
    """Review: a new file and a write of ours between two runs: the journal names the writer already"""
    import json
    f = tmp_path / 'c.jsonl'; f.write_text(json.dumps({'ts': '2026-12-26T05:00:00+00:00', 'run': 'r', 'key': 'l_b1', 'item': 'b1', 'field': 'publisher', 'old': 'Warner', 'new': 'Grand Central', 'source': 'publisher_house1164'}) + '\n'); monkeypatch.setattr(A, 'CHANGES_FILE', str(f))
    it = {'id': 'b1', 'path': '/b/S', 'size': 20, 'media': {'metadata': {'title': 'Scarlett: A Novel', 'publisher': 'Grand Central'}}}; kept = {'l_b1': {'p': '/b/S', 's': 10, 't': '2026-12-26T04:00:00+00:00', 'm': {'title': 'Scarlett', 'publisher': 'Warner'}}}
    seen = {}; assert E.file_read2320('l', [it], kept, seen) == 1 and list(seen['l_b1']) == ['title']


def test_f2322_one_spelling_per_reader():
    assert G.alike2322('Chris Genebach', 'Christopher Genebach') and G.alike2322('Tracy Olivera', 'Tracy Lynn Olivera')
    assert not G.alike2322('Bradley Smith', 'Bradley Foster Smith') and not G.alike2322('Chris Genebach', 'Chris Davenport') and not G.alike2322('Bradley Smith', 'Terence Smith')


@pytest.mark.parametrize('n', ['Epische Fantasy', 'Gay Romance', 'Historical Romance', 'Historische Romane', 'A LitRPG Adventure', 'Historical', 'Liebesroman'])
def test_f2323_genre_is_no_series(n):
    assert S.genre_row2323(n) and [r['name'] for r in S.one_row2248([{'name': n, 'part': '1'}, {'name': 'Dune', 'part': '1'}])] == ['Dune']


@pytest.mark.parametrize('n', ['Dark Mysteries', 'Roman Mysteries', 'The Dark', 'The Space Opera', 'The Short Stories', 'Memoir', 'SteamPunk Adventures', 'Epic Adventure'])
def test_f2323_real_names_stay(n): assert not S.genre_row2323(n)


def test_f2322_together_once_is_two_people():
    """'Heroes Road: Volume One' names both 'Bradley Smith's in one part: whoever stands together in a cast once is never merged"""
    mates = [f'Reader {c}ane Voice{c}' for c in 'abcdefghij']
    st = lambda *more: {'pages': {str(i): {'cast': c} for i, c in enumerate([['Tracy Olivera', *mates], ['Tracy Lynn Olivera', *mates], ['Tracy Lynn Olivera', *mates], *more])}, 'audible': {}}
    G._PERSONS2322.clear(); one = G.persons2322(st()); assert one['Tracy Olivera'] == one['Tracy Lynn Olivera'] == 'Tracy Lynn Olivera'
    G._PERSONS2322.clear(); assert G.persons2322(st(['Tracy Olivera', 'Tracy Lynn Olivera'])) == {}
    G._PERSONS2322.clear()


def test_f2327_line_the_text_names():
    h = {'title': 'Exploring Azeroth: The Eastern Kingdoms', 'subtitle': ''}; t = '<p>Join Mathias Shaw on a tour of the Eastern Kingdoms, from Stormwind ...</p>'; f = lambda s, d, **k: E.sub_told2327(s, h, k.get('title', 'Exploring Azeroth'), 'English', d)
    assert f('The Eastern Kingdoms', t) and not f('The Eastern Kingdoms', 'A tour of Azeroth.') and not f('The Eastern Kingdoms', t, title='Azeroth')
    assert E.hc_sub1411(h, 'Exploring Azeroth', [{'name': 'World of Warcraft', 'sequence': None}], 'English', ['Christie Golden'], [], t, '', 'fi') == 'The Eastern Kingdoms'
    assert E.hc_sub1411({'title': "Dragon's Time: Dragonriders of Pern", 'subtitle': 'Dragonriders of Pern'}, "Dragon's Time", [{'name': 'Pern', 'sequence': '22'}], 'English', ['Anne McCaffrey'], [], 'The Dragonriders of Pern return.', '', 'fi') == ''


@pytest.mark.parametrize('s,ok', [('A Slow Burn Romance', 0), ('The Thrilling Conclusion', 0), ('A Reaper Novel', 0), ('A Cozy Fantasy', 0), ('Enemies to Lovers', 0), ('An Epic Fantasy Adventure', 0), ('A LitRPG Adventure', 0),
                                  ('The Nice and Accurate Prophecies of Agnes Nutter, Witch', 1), ('An Oral History of the Zombie War', 1), ('Rest Stop and Other Dark Detours', 1), ('Side Colors', 1)])
def test_f2327_a_kind_of_book_is_no_line(s, ok):
    """Review: the text of a novel names its kind and its praise word for word, too"""
    assert E.sub_told2327(s, {'title': f'Shadowfall: {s}'}, 'Shadowfall', 'English', f'<p>Here is {s}.</p>') == bool(ok)


@pytest.mark.parametrize('s,text', [('No One Is Safe', '<p><b>No One Is Safe</b></p><p>Mara returns.</p>'), ('No One Is Safe', '<b>No One Is Safe.</b> Mara returns.'), ('One House. Two Secrets.', 'He knows one house. Two secrets.'), ('The Untold Story', 'Read the untold story of Mara.'),
                                    ('Author of Skyfall', 'By the author of Skyfall, a new tale.'), ('An Audible Original', 'This is an Audible Original by Jane Doe.')])
def test_f2327_the_line_of_the_cover_is_no_subtitle(s, text):
    """Review: a slogan heads the text of a novel; the name of a volume stands inside a sentence"""
    assert not E.sub_told2327(s, {'title': f'Shadowfall: {s}'}, 'Shadowfall', 'English', text)


def test_f2328_the_librarys_spelling(monkeypatch):
    got = []; it = {'id': 'x', 'media': {'metadata': {'title': 'Lord of the Clans', 'language': 'English', 'authorName': 'Christie Golden'}}}
    for n, v in dict(audible_genres825=lambda *a, **k: a[-1].append({'series': [{'title': 'WarCraft', 'sequence': '2'}]}) or ([], True), _EB_NAMES741={E.series_key732('Warcraft'): {'Warcraft': 3}}, give_series883=lambda k, i, s, *a, **x: got.extend(s)).items(): monkeypatch.setattr(E, n, v)
    monkeypatch.setitem(A.HC_CACHE, 'l_x', {'id': 1, 'sp': ['warcraft', 2.0]}); E.genre_audible825([('l', it)], {'x': {'sv': E.SERIES_VERSION732}}, set(), False, {}); assert got == [('Warcraft', '2')]


def test_f2330_surname_first(monkeypatch):
    f = E.turned2330; r = ('Cassandra Clare', 'City of Ashes'); assert f('Clare, Cassandra', r) and not f('Cassandra Clare', r) and not f('Clare, Cassandra, Holly Black', r) and not f('Clare, Cassandra', None)
    assert not f('Scalzi, John, Doctorow, Cory', ('John Scalzi, Cory Doctorow', 'X')) and not f('Doctorow, Scalzi', ('Scalzi & Doctorow', 'X')) and f('Le Guin, Ursula K.', ('Ursula K. Le Guin', 'X'))
    it = {'id': 'x', 'path': '/b/ebooks/Cassandra Clare/The Mortal Instruments/02 - City of Ashes', 'media': {'metadata': {'title': 'City of Ashes', 'authorName': 'Clare, Cassandra', 'seriesName': 'The Mortal Instruments #2', 'publishedYear': '2008', 'language': 'English'}}}
    monkeypatch.setattr(E, '_fields_all733', lambda *a, **k: ({}, [])); seen = []; monkeypatch.setattr(E, 'full', lambda i: seen.append(i) or {'media': {'metadata': {}, 'tags': ['lock_all']}})
    E.fields_step733('l', it, False, {}); assert seen == ['x']


def test_f2323_house(): assert E.house_row2213('Project Gutenberg', None) and not E.house_row2213('The Gutenberg Trilogy', '1')


def test_f2324_kind_word_is_no_title():
    assert 'Omnibus' != S.franchise_title692('Star Wars Omnibus') and S.franchise_title692('Star Wars: Revan') == 'Revan' and S.franchise_title692('Star Wars: Tales from Jabba') == 'Tales from Jabba'


@pytest.mark.parametrize('t,s,w', [('Area 51.', 'Area 51', 'Area 51'), ('Sklaventraining.', 'Sklaventraining', 'Sklaventraining'), ('Enchanted, Inc.', 'Enchanted, Inc', ''), ('Your Name.', 'Your Name.', ''), ('1177 B.C.', '1177 B.C', ''), ('Area 51.', 'Dune', '')])
def test_f2325_final_dot(t, s, w): assert E.final_dot2325(t, [(s, '1')]) == w


@pytest.mark.parametrize('cur,new,eds,want', [('1926', '2024', 0, None), ('2019', '2023', 1, None), ('1991', '2011', 1, None), ('2001', '2010', 26, '2010'), ('2012', '2013', 1, '2013'), ('2024', '2022', 1, '2022'), ('', '2022', 1, '2022'), ('2000', '2024', 1, '2024')])
def test_f2326_a_year_is_not_raised_by_one_edition(cur, new, eds, want): assert E.raised2326(new, {'publishedYear': cur}, [int(new)] * eds) == want


def test_f2326_entry_of_a_part():
    T = ['The Story of Philosophy']; b = {'title': 'The Story of Philosophy: Plato', 'release_year': 2024, 'ratings_count': 0}
    assert A.part_entry2326(T, b, '1926') and not A.part_entry2326(T, {**b, 'ratings_count': 5}, '1926') and not A.part_entry2326(T, b, '2023') and not A.part_entry2326(T, b, None)
    assert not A.part_entry2326(T, {**b, 'title': "The Story of Philosophy: The Lives and Opinions of the World's Greatest Philosophers"}, '1926')


@pytest.mark.parametrize('s,y', [('A Novel', '2009'), ('A Memoir', '2009'), ('Ein Roman', '2009'), ('Deluxe Edition', '2009'), ('Plato', '2000')])
def test_f2326_a_kind_of_book_is_no_name_of_its_own(s, y):
    """Review: 'Shadowfall: A Novel' (2021, no ratings yet) is our book, whatever year the file says"""
    assert not A.part_entry2326(['Shadowfall'], {'title': f'Shadowfall: {s}', 'release_year': 2021, 'ratings_count': 0}, y)


def hc(t, s, *votes): return {'title': f'{t}: {s}', 'subtitle': s, 'genre_votes': [(v, 1) for v in votes]}


def test_f2327_subtitle_of_non_fiction(monkeypatch):
    monkeypatch.setattr(A, 'library_nonfiction1103', lambda l: l == 'nf')
    s = 'The Autobiography of a Species in 23 Chapters'
    assert E.hc_sub1411(hc('Genome', s), 'Genome', [], 'English', ['Matt Ridley'], [], 'Arguably the most significant discovery of the century.', '', 'nf') == s
    f = 'Building and Scaling High-Performing Technology Organizations'
    assert E.sub_sure2327('Accelerate', hc('Accelerate', f, 'Nonfiction', 'Business'), 'English', 'fi') and not E.sub_sure2327('Accelerate', hc('Accelerate', f), 'English', 'fi')
    assert not E.sub_sure2327('Acacia', hc('Acacia', 'The War with the Mein', 'Fantasy', 'Fiction'), 'English', 'fi')
    assert not E.sub_sure2327('Troy', hc('Troja', 'Our Greatest Story Retold'), 'English', 'nf') and not E.sub_sure2327('Genome', hc('Genome', s), 'German', 'nf')
    assert not E.sub_sure2327('Cosmos', hc('Cosmos', 'Revised and Updated'), 'English', 'nf')


def test_f2327_a_subtitle_you_emptied_stays_empty(monkeypatch):
    """Review: the owner's own value, or a line one of our rules took off, does not come back from Hardcover"""
    monkeypatch.setattr(A, 'library_nonfiction1103', lambda l: True); monkeypatch.setattr(E, '_same_twin', lambda *a, **k: (None, '')); monkeypatch.setattr(E, 'hc_twin834', lambda *a, **k: None); monkeypatch.setattr(A, 'sub_dropped672', lambda k, s, *a: k == 'nf_y')
    s = 'The Autobiography of a Species in 23 Chapters'; em = {'title': 'Genome', 'language': 'English', 'series': [], 'genres': [], 'description': 'A discovery.'}
    f = lambda k: E.hc_sub_fill1411('nf', k, hc('Genome', s), em, ['Matt Ridley'], ''); assert f('nf_x') == s and f('nf_y') == ''
    monkeypatch.setitem(A.MANUAL_FIELDS, 'nf_x', {'subtitle': {'value': ''}}); assert f('nf_x') == ''


def test_f2327_novel_about():
    assert FR.novel_line1411('A Novel About Three Army Doctors', [('MASH', '1')]) and not FR.novel_line1411('A Discworld Big Comic', [])


def test_f2328_two_sources_name_the_series():
    P = lambda n, q: {'title': 'x', 'series': [{'title': n, 'sequence': q}]}; T = 'Wed to the Alien Warlord'
    assert E.two_series2328([P('Accidental Alien Brides', '1')], ['accidental alien brides', 1.0], T) == ('Accidental Alien Brides', '1')
    for ps, sp in (([P('Accidental Alien Brides', '2')], ['accidental alien brides', 1.0]), ([P('Other', '1')], ['accidental alien brides', 1.0]), ([], ['accidental alien brides', 1.0]), ([P('Accidental Alien Brides', '1')], None),
                   ([P('Star Wars', '1')], ['star wars', 1.0]), ([P('Gay Romance', '1')], ['gay romance', 1.0]), ([P(T, '1')], [T.lower(), 1.0])):
        assert E.two_series2328(ps, sp, T) is None


def test_f2329_whole_series_label():
    f = lambda t, n, q, c: A.whole_label2329(t, [{'name': n, 'sequence': q}], c)
    assert f('Warriors: A Starless Clan #1: River', 'Warriors: A Starless Clan', '1', 'Warriors: River') == 'River'
    assert f('Warriors: River', 'Warriors: A Starless Clan', '1', 'Warriors: River') == 'Warriors: River'
    assert f('Dune 1: Der Wüstenplanet', 'Dune', '1', 'Der Wüstenplanet') == 'Der Wüstenplanet'
