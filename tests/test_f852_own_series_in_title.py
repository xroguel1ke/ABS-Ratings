"""F852: the own series name in front of the title goes in the whole stock; 'Eragon - ...' and official titles stay."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
import abs_series as S


def _run(mp, rows, manual=None, dry=False):
    its, wr = {}, []
    for i, (lid, t, ser, *r) in enumerate(rows):
        m = {'title': t, 'seriesName': ser, 'subtitle': (r + [None])[0]}; its[str(i)] = {'id': str(i), 'lid': lid, 'media': {'metadata': m, 'tags': (r + [None, []])[1] if len(r) > 1 else []}}
    mp.setattr(E, 'A', A); mp.setattr(E, 'full', lambda i: its[i]); mp.setattr(E, 'lib_series_names732', lambda l: None)
    mp.setattr(A, 'LIBRARY_IDS', ['AU']); mp.setattr(A, 'MANUAL_FIELDS', manual or {}); mp.setattr(A, 'DRY_RUN', dry)
    def upd(i, k, t, u, o, s, **kw): wr.append((t, u)); o.update(u); return True
    mp.setattr(A, 'abs_update', upd); pairs = [(x['lid'], x) for x in its.values()]
    st = {}; E.own_titles852(pairs, st, dry); first = list(wr); wr.clear(); E.own_titles852(pairs, st, dry); assert not wr, wr  # the second run changes nothing
    return dict(first)


def test_dash_in_both_libraries(monkeypatch):
    r = _run(monkeypatch, [('AU', 'Die Phileasson-Saga - Totenmeer', 'Phileasson #6'), ('EB', 'Die Phileasson-Saga - Echsengötter: Roman', 'Phileasson #9', 'Roman'),
                           ('EB', 'Die Chroniken von Azuhr – Der träumende Krieger: Roman', 'Die Chroniken von Azuhr #3', 'Roman'), ('EB', 'Legend of the Arch Magus- The Expansion', 'Legend of the Arch Magus #5')])
    assert [u['title'] for u in r.values()] == ['Totenmeer', 'Echsengötter', 'Der träumende Krieger', 'The Expansion']
    assert r['Die Phileasson-Saga - Echsengötter: Roman']['subtitle'] == '' and 'subtitle' not in r['Die Phileasson-Saga - Totenmeer']


def test_colon_only_ebooks_and_only_proven(monkeypatch):
    r = _run(monkeypatch, [('EB', 'Arcane Kingdom Online: Dream Druid', 'Arcane Kingdom Online #6'), ('EB', 'Arcane Kingdom Online: The Siege', 'Arcane Kingdom Online #5'),
                           ('EB', 'Dune: House Atreides', 'Dune #10'), ('AU', 'The Land: Raiders', 'The Land #6'), ('AU', 'The Land: Monsters', 'The Land #8'),
                           ('EB', 'Hell Mode: Volume 3', 'Hell Mode #3'), ('EB', 'Hell Mode: Volume 2', 'Hell Mode #2'), ('EB', 'Star Wars: Lost Stars', 'Star Wars #1'), ('EB', 'Star Wars: Bloodline', 'Star Wars #2')])
    assert {u['title'] for u in r.values()} == {'Dream Druid', 'The Siege'}


def test_official_titles_locks_and_manual_values_stay(monkeypatch):
    assert not _run(monkeypatch, [('AU', 'Eragon - Das Erbe der Macht', 'Eragon #4'), ('EB', 'Eragon - Der Auftrag des Ältesten', 'Eragon #2'), ('AU', 'Death: Genesis 3', 'Death: Genesis #3'),
                                  ('EB', 'Die Phileasson-Saga - Totenmeer', 'Phileasson #6', None, ['lock_title']), ('EB', 'Phantasm - An Isekai LitRPG', 'Phantasm #1')])
    assert not _run(monkeypatch, [('EB', 'Die Phileasson-Saga - Totenmeer', 'Phileasson #6')], manual={'EB_0': {'title': 'x'}})


def test_german_kind_word_at_the_end():
    assert E.title_tail790('Echsengötter: Roman') == 'Echsengötter' and E.title_tail790('Das Paket – Psychothriller') == 'Das Paket'
    for t in ('Der Roman', 'Mein Roman', 'Erebos: Ein Roman über das Spielen', 'Romantik: Romane'): assert E.title_tail790(t) == t
    assert S.own_title810('Eragon - Das Erbe der Macht', [{'name': 'Eragon', 'sequence': '4'}]) is None


def test_f854_file_titles():
    ser = lambda n, q: [{'name': n, 'sequence': q}]; f = E.label_title854; E.A = A
    assert f('Conn Iggulden - Emperor - 4 The Gods of War', ser('Emperor', '4'), ['Conn Iggulden'], 'The Gods of War') == 'The Gods of War'
    assert f('Arcane Kingdom Online: The Chosen: LitRPG Adventure Series, Book 1', ser('Arcane Kingdom Online', '1'), ['Jakob Tanner'], 'The Chosen') == 'The Chosen'
    assert f('Arcane Kingdom Online - 03 - The Fallen City', ser('Arcane Kingdom Online', '3'), ['Jakob Tanner'], 'The Fallen City') == 'The Fallen City'
    assert f('Nordwärts: Die Phileasson Saga Band 1 - Roman (Die Phileasson-Saga)', ser('Phileasson', '1'), ['Bernhard Hennen'], 'x') == 'Nordwärts'
    for t, s, a, d in (('Anne Frank: The Diary of a Young Girl', [], ['Anne Frank'], 'The Diary of a Young Girl'), ('Dune: House Atreides', ser('Dune', '10'), ['B. Herbert'], 'Dune - House Atreides'),
                       ('Eragon - Das Erbe der Macht', ser('Eragon', '4'), ['Christopher Paolini'], 'Das Erbe der Macht'), ('Legion: The Many Lives of Stephen Leeds', ser('Legion', '1'), ['B. S.'], 'Legion'),
                       ('Ascendant: A LitRPG Series, Book 6', ser('Tower of Somnus', '5'), ['Cale Plamann'], 'Ascendant'), ('Hell Mode: Volume 3', ser('Hell Mode', '3'), ['Hamuo'], 'Volume 3')):
        assert f(t, s, a, d) is None, t


def test_f854_advertising_subtitle(monkeypatch):
    r = _run(monkeypatch, [('AU', "The Dragon's Blade Trilogy", "Dragon's Blade #1-3", 'A Complete Epic Fantasy Series'), ('AU', "Memory's Legion", 'The Expanse #9.5', 'The Complete Expanse Story Collection')])
    assert r == {"The Dragon's Blade Trilogy": {'subtitle': ''}}


# ---------------------------------------------------------------- review of package 21 (all Audible titles in the caches read)
def test_rest_that_names_no_volume_keeps_the_series(monkeypatch):
    ser = lambda n, q: [{'name': n, 'sequence': q}]
    for t, n, q in (('Die Schwerter - Die komplette Serie', 'Die Schwerter', '1-9'), ('Erbe des goldenen Blutes - Eine Portal Progression-Fantasy Serie', 'Erbe des goldenen Blutes', '1'),
                    ('Sherlock Holmes, Die alten Fälle (Reloaded) - Ultimative Sammlung, Volume 2', 'Sherlock Holmes, Die alten Fälle (Reloaded)', '2'), ("Mage Errant - Publisher's Pack 2", 'Mage Errant', '3-4'),
                    ('The Faraway Paladin - Volume Three Secundus', 'The Faraway Paladin', '3.2'), ('Dragon Heart - Final', 'Dragon Heart', '22'), ('Wicked - Eine Liebe zwischen Licht und Dunkelheit', 'Wicked-Reihe', '1'),
                    ('Erklärs mir, als wäre ich 5 - Wirtschaft', 'Erklärs mir, als wäre ich 5', ''), ('The Dark Tower VII: The Dark Tower', 'The Dark Tower', '7')):
        assert S.own_title810(t, ser(n, q)) is None, t
        if q: assert E.label_title854(t.replace(' - ', ': '), ser(n, q), ['X'], t.split(' - ')[-1]) is None, t
    for t, n, q, w in (('Drachenreiter - Die Feder eines Greifs', 'Drachenreiter', '2', 'Die Feder eines Greifs'), ('Nachtengel - Gemini', 'Nachtengel', '2', 'Gemini')): assert S.own_title810(t, ser(n, q)) == w
    assert S.own_title810('The Force Unleashed: Star Wars Legends', ser('Star Wars Legends: The Force Unleashed', '1') + ser('Star Wars Legends', '')) == 'The Force Unleashed'
    assert S.own_title810('Nova Terra: Titan', ser('The Titan', '1')) is None
    r = _run(monkeypatch, [('EB', 'Mage Errant: ' + x, 'Mage Errant #' + str(i)) for i, x in enumerate(("Publisher's Pack", "Publisher's Pack 2", 'Books 5-6', 'The Lost City of Ithos', 'The Siege of Skyhold'))])
    assert {u['title'] for u in r.values()} == {'The Lost City of Ithos', 'The Siege of Skyhold'}


def test_roman_is_a_name_in_english():
    assert E.title_tail790('New Promises: Roman', 'English') == 'New Promises: Roman' and E.title_tail790('New Promises: Roman', 'German') == 'New Promises'
    assert E.title_rules755('New Promises: Roman', [], ['X'], 'English')[0] == {} and E.title_tail790('The Butler: A Thriller', 'English') == 'The Butler'


def test_no_two_volumes_with_one_title(monkeypatch):
    assert not _run(monkeypatch, [('AU', f'Neon Genesis Evangelion: ANIMA, Vol. {i}', f'ANIMA #{i}') for i in (2, 3)])


def test_a_new_volume_beside_clean_ones(monkeypatch):
    r = _run(monkeypatch, [('EB', 'Renegade', 'Guild Mage #5'), ('EB', 'The Lady of Winter', 'Guild Mage #6'), ('EB', 'Guild Mage: Coral Bay', 'Guild Mage #3'), ('EB', 'Dune Messiah', 'Dune #2'), ('EB', 'Children of Dune', 'Dune #3'), ('EB', 'Dune: House Atreides', 'Dune #10')])
    assert {k: u['title'] for k, u in r.items()} == {'Guild Mage: Coral Bay': 'Coral Bay'}


def test_locked_audiobook_title_no_flip_with_its_ebook(monkeypatch):
    t = 'Die Phileasson-Saga - Totenmeer'
    assert not _run(monkeypatch, [('EB', t, 'Phileasson #6'), ('AU', t, 'Phileasson #6', None, ['lock_title'])])
    assert len(_run(monkeypatch, [('EB', t, 'Phileasson #6'), ('AU', t, 'Phileasson #6')])) == 1  # (both, same key in the dict)


def test_series_behind_the_first_volume_with_the_folder():
    E.A = A; assert E.label_title854('Into the Labyrinth: Mage Errant', [{'name': 'Mage Errant', 'sequence': '1'}], ['John Bierce'], 'Into the Labyrinth') == 'Into the Labyrinth'
    assert E.label_title854('Nova Terra: Titan', [{'name': 'The Titan', 'sequence': '1'}], ['Seth Ring'], 'Nova Terra - Titan') is None


def test_advertising_subtitle_is_not_filled_again(monkeypatch):
    j = []; monkeypatch.setattr(A, 'DRY_RUN', True); monkeypatch.setattr(A, 'journal_change', lambda i, k, t, f, *a, **kw: j.append(f)); monkeypatch.setattr(A, 'journal_last', lambda *a: None)
    for s in ('hardcover_subtitle', 'audible_meta', 'ebook_twin725'): assert A.abs_update('i', 'L_i', 'Sherlock Holmes', {'subtitle': 'The Definitive Audio Collection'}, {'title': 'Sherlock Holmes', 'subtitle': None}, s)
    assert not j and A.abs_update('i', 'L_i', 'X', {'subtitle': 'A Complete Epic Fantasy Series', 'publisher': 'P'}, {'subtitle': 'Real One'}, 'audible_meta') and j == ['publisher']
    A.abs_update('i', 'L_i', 'X', {'subtitle': 'The Definitive Audio Collection'}, {}, 'manual'); assert j[-1] == 'subtitle'
