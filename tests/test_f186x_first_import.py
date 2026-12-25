"""F1860 - F1866 (2026-12-25, bench frisch9, 300 fresh books). Each rule with its real example and the books it must leave alone."""
import pytest
import abs_ratings as A, abs_series as Q, ebook_meta as E, first_proofs as FP, first_run as FR, main_fields as MF

E.A = A; FR.A = A
EB = 'eb'


def book(i, title, author, series, path, sp=None, fresh=False):
    r = FR.row(f'{EB}_{i}', title, [author], 'English', series, '/data/ebooks/' + path, True, A, fresh, fresh); r['w'] = i; r['fresh'] = fresh; r['omni'] = False
    if sp: r['hc'] = sp
    return r


def series(rows, umbrella=lambda n: False, hl=(('Some Series', '99'),)):  # hl: Hardcover's list of the book, None = no answer
    return {k: v[0] for k, v in FP.more_series(rows, {}, lambda k: next(({'sp': r.get('hc'), 'id': 7} for r in rows if r['k'] == k), {}), lambda ids: {7: ('T', list(hl))} if hl else {}, umbrella).items()}


def drag(sp=('dragonriders of pern', 20.0), folder='Pern/20 - Dragonheart', ser=(('Pern Pass 3', '4'),), vols=6, off=0, fresh=True):
    out = [book(f'p{i}', f'Volume of Pern {i}', 'Anne McCaffrey', [('Pern', str(i))], f'Anne McCaffrey/Pern/{i:02} - Volume of Pern {i}', ('dragonriders of pern', float(i + (i <= off)))) for i in range(1, vols + 1)]
    out += [book('t1', "Dragon's Time", 'Todd McCaffrey', [('Pern', '24')], "Todd McCaffrey/Pern/24 - Dragon's Time")]
    return out + [book('x', 'Dragonheart', 'Todd McCaffrey', list(ser), 'Todd McCaffrey/' + folder, sp, fresh)]


def test_f1860_folder_and_hardcover_against_the_file():
    kay = book('x', 'Sailing to Sarantium', 'Guy Gavriel Kay', [('Kay Historical', '4'), ('Sarantine Universe', '1')], 'Guy Gavriel Kay/Sarantine Mosaic/01 - Sailing to Sarantium', ('sarantine mosaic', 1.0), True)
    lord = book('l', 'Lord of Emperors', 'Guy Gavriel Kay', [('Sarantine Universe', '2'), ('Sarantine Mosaic', '2')], 'Guy Gavriel Kay/Sarantine Mosaic/02 - Lord of Emperors')
    assert series([kay, lord]) == {'eb_x': [('Sarantine Universe', '1'), ('Sarantine Mosaic', '1')]}
    assert series([dict(kay, ser=[('Kay Historical', '4')])]) == {'eb_x': [('Sarantine Mosaic', '1')]}  # the first one here: the folder's name
    assert series(drag()) == {'eb_x': [('Pern', '20')]}  # Hardcover's own name for it, it counts six volumes like the library


def test_f1860_review_a_real_part_stays():
    own = (('Harper Hall of Pern', '1'),)
    both = {'eb_x': [('Harper Hall of Pern', '1'), ('Pern', '20')]}; gone = {'eb_x': [('Pern', '20')]}
    assert series(drag(ser=own), hl=(('Dragonriders of Pern', '20'), ('Harper Hall', '1'))) == both  # its first volume here; Hardcover knows it
    assert series(drag(ser=own), hl=(('Dragonriders of Pern', '20'), ('Another Name', '1'))) == both  # or knows one with this number
    assert series(drag(ser=own), hl=None) == both and series(drag(ser=own), hl=()) == both  # no answer
    assert series(drag(ser=own), hl=(('Dragonriders of Pern', '20'), ('Pern (Chronological Order)', '14'))) == gone


def test_f1860_review_the_name_a_folder_cannot_have():
    r = lambda fs, sp: series([book('x', 'Chaos Rising', 'Timothy Zahn', [('Zahn Books', '9')], f'Timothy Zahn/{fs}/01 - Chaos Rising', (sp, 1.0), True)])
    assert r('Star Wars - Thrawn Ascendancy', 'star wars: thrawn ascendancy') == {'eb_x': [('Star Wars: Thrawn Ascendancy', '1')]}
    assert not r('Who Goes', 'who goes?') and not r('Alpha - Omega', 'alpha/omega') and r('Thrawn Ascendancy', 'thrawn ascendancy')


def test_f1860_review_the_librarys_name_and_no_number():
    red = book('x', 'The Redemption of Time', 'Baoshu', [('Maker', '9')], "Baoshu/Remembrance of Earth's Past/04 - The Redemption of Time", ("remembrance of earth's past", 4.0), True)
    liu = lambda i, n: book(f'l{i}', f'Volume {i}', 'Cixin Liu', [(n, str(i))], f"Cixin Liu/Remembrance of Earth's Past/0{i} - Volume {i}")
    assert series([red, liu(1, "The Remembrance of Earth's Past"), liu(2, "The Remembrance of Earth's Past")]) == {'eb_x': [("The Remembrance of Earth's Past", '4')]}
    assert not series([red, liu(1, "The Remembrance of Earth's Past"), liu(2, "Remembrance of Earth's Past")]) and not series([red, liu(4, "The Remembrance of Earth's Past")])
    dusk = book('x', 'Sixth of the Dusk', 'Brandon Sanderson', [('Novellas', '3')], 'Brandon Sanderson/The Cosmere/13 - Sixth of the Dusk', ('the cosmere', 13.0), True)
    assert series([dusk, book('w', 'Warbreaker', 'Brandon Sanderson', [('The Cosmere', '')], 'Brandon Sanderson/Warbreaker')]) == {'eb_x': [('The Cosmere', '')]}


def test_f1860_a_series_others_have_stays():
    r = [book('x', 'The Measure of the Magic', 'Terry Brooks', [('Shannara', '10')], 'Terry Brooks/Legends of Shannara/02 - The Measure of the Magic', ('legends of shannara', 2.0), True), book('o', "Allanon's Quest", 'Terry Brooks', [('Shannara', '9')], "Terry Brooks/Paladins/01 - Allanon's Quest")]
    assert series(r) == {'eb_x': [('Shannara', '10'), ('Legends of Shannara', '2')]}


@pytest.mark.parametrize('kw', [{'sp': None}, {'sp': ('dragonriders of pern', 19.0)}, {'sp': ('pern', None)}, {'vols': 3}, {'off': 3}, {'folder': 'Pern/00 - Dragonheart'}, {'folder': 'Dragonheart'}, {'fresh': False}, {'ser': (('Pern', '4'),)}, {'folder': 'Pern/03 - Dragonheart', 'sp': ('pern', 3.0)}])
def test_f1860_no_proof(kw):  # Hardcover silent, another number or none, too few volumes counted alike, '00', no series folder, a finished book, the series is there, the number belongs to another book
    assert not series(drag(**kw))


def test_f1860_franchise_and_folder_spelling():
    r = lambda fs, sp: [book('x', 'Sixth of the Dusk', 'Brandon Sanderson', [('Novellas', '3')], f'Brandon Sanderson/{fs}/13 - Sixth of the Dusk', (sp, 13.0), True)]
    assert series(r('The Cosmere', 'the cosmere')) and not series(r('The Cosmere', 'the cosmere'), lambda n: 'Cosmere' in n) and not series(r('The Cosmere (Deutsch)', 'the cosmere'))


SIB = ['The Ghost Brigades', 'The Last Colony', "Zoe's Tale"]; OLD = [{'name': 'Old Man’s War', 'sequence': '1'}]


def test_f1861_volume_1_is_called_like_the_series():
    f = A.first_volume1861
    assert f("Old Man's War: Book 1", "Old Man's War", OLD, "Old Man's War", SIB)
    assert not f("Old Man's War: Book 1", "Old Man's War", OLD, "Old Man's War", SIB[:1]) and not f("Old Man's War: Book 1", "Old Man's War", OLD, "Old Man's War, Book 1", SIB) and not f("Old Man's War: Book 1", "Old Man's War", OLD, None, SIB)
    assert not f("Old Man's War: Book 1", "Old Man's War", OLD, "Old Man's War", [*SIB, "Old Man's War, Vol. 2"]) and not f("Old Man's War: Book 2", "Old Man's War", [{'name': "Old Man's War", 'sequence': '2'}], "Old Man's War", SIB)
    assert not f('Hell Mode - Volume 1', 'Hell Mode', [{'name': 'Hell Mode', 'sequence': '1'}], 'Hell Mode', ['Hell Mode - Volume 2', 'Hell Mode - Volume 3']) and not f("Old Man's War: Book 1", 'The Ghost Brigades', OLD, "Old Man's War", SIB)


def test_f1861_review_a_bare_number_is_no_name():
    assert not A.first_volume1861("Old Man's War: Book 1", "Old Man's War", OLD, "Old Man's War", ['Volume 2', 'Book Three']) and not A.first_volume1861("Old Man's War: Book 1", "Old Man's War", OLD, "Old Man's War", ['Volume 2', 'Zoe’s Tale'])


@pytest.mark.parametrize('s', ['The third novel in the classic science-fiction fantasy adventure series for kids', "The second book in the Queen's Thief series", 'The sixth epic adventure in the original bestselling series', 'The Brand New Book in the #1 Bestselling Rivers Of London Series',
                               'Music is her life. 15 songs decide how long it lasts...', 'Family is duty. Magic is power. Honour is everything.', 'Only she knows what happened. Only I can make her speak.', 'Sie will ihn verhaften. Er will sie verführen ...'])
def test_f1862_f1863_pitches(s): assert MF.blurb993(s) and MF.clean_subtitle(s, 'Messenger', []) == ''


@pytest.mark.parametrize('s', ['The First 3 Books in the Acclaimed "Night" Series', 'A Novel of the Malazan World', 'The First Daidoji Shin Mystery', 'The Last Story of Mina Lee', 'The Final Book of the Dead', 'A LitRPG Adventure', 'Book One of the Stormlight Archive', 'The New Science of the Solar Cycle',
                               'Real People. Real Stories.', 'Roman. Neu übersetzt von Henning Ahrens', "What Will Happen if the U.S. Can't Reopen the Strait of Hormuz?", 'Start Where You Are. Use What You Have. Do What You Can.', 'Unbowed. Unbent. Unbroken.', 'What Is Life? And Why Is It Here'])
def test_f1862_f1863_these_stay(s): assert not MF.blurb993(s)


def test_f1862_review_cycles_that_are_no_series():
    assert not MF.blurb993('The New Story of the Business Cycle') and not MF.blurb993('The Next Chapter in the Human Life Cycle') and MF.blurb993('The third novel in the Inheritance Cycle')


@pytest.mark.parametrize('s', ['What Is Life? And Why Is It Here?', 'Who was she really? The answer is here.', 'The Economy Is Rigged. It Can Be Fixed.', 'Capitalism Is Broken. Here Is How It Will Heal.'])
def test_f1863_review_titles_and_questions_stay(s): assert not MF.blurb993(s)


def test_f1864_review_quotes_around_words():
    it = {'id': 'x', 'libraryId': EB, 'path': "/data/ebooks/Sue Grafton/Kinsey Millhone/01 - A Is for Alibi"}; ref = E.folder_ref733(it); f = lambda t: E.title_rules743(t, [('Kinsey Millhone', '1')], it, ref)
    assert not f('"A" Is for "Alibi"') and not f("'A' Is for 'Alibi'") and f('"A Is for Alibi"')[0] == 'A Is for Alibi'
    it = {'id': 'x', 'libraryId': EB, 'path': "/data/ebooks/Sue Grafton/Kinsey Millhone/01 - Surely You're Joking"}; assert E.title_rules743("'Surely You're Joking'", [], it, E.folder_ref733(it))[0] == "Surely You're Joking"


def test_f1864_quotes_behind_the_label():
    it = {'id': 'x', 'libraryId': EB, 'path': "/data/ebooks/Terry Mancour/The Spellmonger/2.2 - The Spellmonger's Wedding"}; ref = E.folder_ref733(it); f = lambda t: E.polish736(t, '2013', [('The Spellmonger', '2.2')], it, ref)[0].get('title')
    assert f('"The Spellmonger\'s Wedding" (The Spellmonger Series)') == "The Spellmonger's Wedding" and f("The Spellmonger's Wedding (The Spellmonger Series)") == "The Spellmonger's Wedding"
    assert f("The Spellmonger's Wedding") is None and f('"Another Name" (The Spellmonger Series)') in (None, '"Another Name"')


def early(a, b, lib=True, more=(), nxt=2023):
    rows = [['k', lib, 'The Fragile Threads of Power', 'V. E. Schwab', '2022']]; return E.early_entry898(rows, lambda k: ([2022] * a + [nxt] * b + list(more), ('', ''), '2023', ('book_year' if lib else 'year_hc767', '2022'), {'wd': True}))


def test_f1865_two_advance_entries():
    assert early(2, 17)['k'][0] == '2023' and early(1, 8)['k'][0] == '2023'
    assert not early(2, 15) and not early(3, 60) and not early(2, 17, nxt=2024)


def test_f1866_the_year_written_in_this_run(monkeypatch, tmp_path):
    from test_f916_audio_advance_entry import _runs
    items = [('a', 'h', '2017', '')]  # the journal as the run first read it: nobody wrote this year
    monkeypatch.setattr(A, 'RUN_YEAR1866', {}, raising=False); (tmp_path / '1').mkdir(); (tmp_path / '2').mkdir(); (tmp_path / '3').mkdir()
    assert _runs(monkeypatch, tmp_path / '1', items) == [[], [], []]
    monkeypatch.setattr(A, 'RUN_YEAR1866', {'a_h': ('book_year', '2017')}, raising=False); assert _runs(monkeypatch, tmp_path / '2', items)[0] == [('h', '2018', 'year_pair877')]
    monkeypatch.setattr(A, 'RUN_YEAR1866', {'a_h': ('year_wikidata', '2017')}, raising=False); assert _runs(monkeypatch, tmp_path / '3', items) == [[], [], []]


def test_f1866_noted_with_the_journal_line(monkeypatch, tmp_path):
    monkeypatch.setattr(A, 'CHANGES_FILE', str(tmp_path / 'c.jsonl')); monkeypatch.setattr(A, 'PLANNED_FILE', str(tmp_path / 'p.jsonl')); monkeypatch.setattr(A, 'RUN_YEAR1866', {})
    monkeypatch.setattr(A, 'DRY_RUN', True); A.journal_change('h', 'a_h', 'T', 'publishedYear', '', '2017', 'book_year'); assert not A.RUN_YEAR1866
    monkeypatch.setattr(A, 'DRY_RUN', False); A.journal_change('h', 'a_h', 'T', 'publishedYear', '2018', '2017', 'book_year'); A.journal_change('h', 'a_h', 'T', 'title', 'a', 'b', 'x'); assert A.RUN_YEAR1866 == {'a_h': ('book_year', '2017')}
