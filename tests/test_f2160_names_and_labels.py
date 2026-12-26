"""F2160 - F2167 (control set 3 of the foreign books, 2026-12-26)."""
import pytest
import abs_ratings as A, abs_series as S, ebook_meta as E, first_proofs as FP, first_run as FR
E.A = A
LIB = 'eb'


# ---- F2160 'Series', 'Novel', 'Mystery' that belong to the name
@pytest.mark.parametrize('n', ['Star Trek: The Original Series', 'Nicene and Post-Nicene Fathers, Second Series', 'Superhero Stories: The W Series', 'Bunburry - A Cosy Mystery Series', 'The Interrogation: The Complete Series',
                               'A Game of Thrones: The Graphic Novel', 'A Witch on the Rocks Cozy Mystery', 'A Thomas Austin Crime Thriller', 'A Bewitching Mystery', 'Secret Kingdoms: The Draquonir Series'])
def test_word_belongs_to_the_name(n): assert E.clean_series818(n) == n


@pytest.mark.parametrize('n, new', [('Star Trek: The Original Series (Publication Order)', 'Star Trek: The Original Series'), ('Animus Series', 'Animus'), ('The Stormheart Series', 'Stormheart'), ('A Hercule Poirot Mystery', 'Hercule Poirot'),
                                    ('A Jack Ryan Novel (chronological order)', 'Jack Ryan'), ('Star Trek: Coda Series', 'Star Trek: Coda'), ('A Haunted Guesthouse Mystery', 'Haunted Guesthouse'), ('The Immortal Dracula series', 'Immortal Dracula'),
                                    ('Tangled Web Series', 'Tangled Web'), ('Do the Hard Things First Series', 'Do the Hard Things First'), ('Warriors: A Vision of Shadows Series', 'Warriors: A Vision of Shadows')])  # review
def test_shop_word_goes(n, new): assert E.clean_series818(n) == new


# ---- F2161 / F2167 one series, one name
def row(title, author, folder, hc_, series=()):
    r = FR.row('eb_1', title, [author], 'English', list(series), f'/media/ebooks/{folder}', True, A, True, True); r.update(hc=hc_, fresh=True, omni=False, w=title.lower()); return r


def plan(*rows): return FP.more_series(list(rows), {}, lambda k: {}, None, lambda n: False)


def test_one_series_is_not_added_under_a_second_name():
    P, H = 'E.J. Copperman/A Haunted Guesthouse Mystery/02 - An Uninvited Ghost', ['A Haunted Guesthouse Mystery', 2.0]
    assert not plan(row('An Uninvited Ghost', 'E.J. Copperman', P, H, [('Haunted Guesthouse', '2')]))
    assert plan(row('An Uninvited Ghost', 'E.J. Copperman', P, H))['eb_1'][0] == [('A Haunted Guesthouse Mystery', '2')]
    assert plan(row('An Uninvited Ghost', 'E.J. Copperman', P, H, [('Copperman Books', '7')]))


def test_light_novel_label_of_folder_and_hardcover():
    n = 'Secrets of the Silent Witch (Light Novel)'
    assert plan(row(n + ' Volume 3', 'Matsuri Isora', f'Matsuri Isora/{n}/03 - {n}, Vol. 3', [n, 3.0]))['eb_1'][0] == [('Secrets of the Silent Witch', '3')]
    assert not plan(row('X', 'Matsuri Isora', 'Matsuri Isora/Silent Witch (Isora)/03 - X', ['Silent Witch (Isora)', 3.0]))


# ---- F2162, F2163, F2165 titles
def title(t, folder, series=()):
    it = {'path': f'/media/ebooks/{folder}', 'id': 'i', 'libraryId': LIB}; up, _ = E.polish736(t, '', list(series), it, E.folder_ref733(it)); return up.get('title', t)


@pytest.mark.parametrize('t, folder, series, new', [
    ("The Wise Man's Fear, Book 1, The Kingkiller Chronicle 2.1", "Patrick Rothfuss/The Kingkiller Chronicle/02.1 - The Wise Man's Fear, Book 1", [('The Kingkiller Chronicle', '2.1')], "The Wise Man's Fear, Book 1"),
    ('The Contract: Book 1 of The Contract (Jeter)', 'Derek Jeter/The Contract (Jeter)/01 - The Contract', [('The Contract', '1')], 'The Contract'),
    ('A Clash of Kings, Part 2: The Seed of the Golden Lion Series', 'George R.R. Martin/A Song of Ice and Fire/02.2 - A Clash of Kings, Part 2 - The Seed of the Golden Lion', [('A Song of Ice and Fire', '2.2')], 'A Clash of Kings, Part 2: The Seed of the Golden Lion'),
    ('Die Rückkehr der Hexen Series', 'Alix E. Harrow/Die Rückkehr der Hexen', [], 'Die Rückkehr der Hexen'),
    ("A Dubious Peace #7 Destiny's Crucible", "Olan Thorensen/Destiny's Crucible/07 - A Dubious Peace", [("Destiny's Crucible", '7')], 'A Dubious Peace'),
    ('The Mad God, The Grand Game 10', 'Tom Elliot/The Grand Game/10 - The Mad God', [('The Grand Game', '10')], 'The Mad God'),
    ('The The Gray Knight', 'Jonathan Moeller/Frostborn/01 - The Gray Knight', [('Frostborn', '1')], 'The Gray Knight'),
    # F2169
    ('Neufundland-Love Wenn es Liebe schneit', 'Lisa Torberg/Neufundland-Love/01 - Wenn es Liebe schneit', [('Neufundland-Love', '1')], 'Wenn es Liebe schneit'),
    ('Honor Harrington 04 Field of Dishonor', 'David Weber/Honor Harrington/04 - Field of Dishonor', [('Honor Harrington', '4')], 'Field of Dishonor'),
    ('Honor Harrington 05 Field of Dishonor', 'David Weber/Honor Harrington/04 - Field of Dishonor', [('Honor Harrington', '4')], 'Honor Harrington 05 Field of Dishonor'),
    ('Darkblade Savior', 'Andy Peloquin/Darkblade/04 - Savior', [], 'Savior'), ('Darkblade Savior Returns', 'Andy Peloquin/Darkblade/04 - Savior', [], 'Darkblade Savior Returns'),
    ('The Godling Chronicles (Shadow of the Gods, Book #3)', 'Brian D. Anderson/The Godling Chronicles/03 - The Shadow of Gods, Book 3', [('The Godling Chronicles', '3')], 'The Godling Chronicles (Shadow of the Gods, Book #3)'),  # review: half a bracket
    ('Star Wars Thrawn', 'Timothy Zahn/Star Wars/21 - Thrawn', [('Star Wars', '21')], 'Star Wars Thrawn'), ('Dune: Book One', 'F. H/Dune/01 - Book One', [('Dune', '1')], 'Dune: Book One'),  # franchises have their own rules
    # the number of the series' own name (F2020), another number, words of its own, a band called so
    ('The Cardsmith, Book 1', 'A. Author/The Cardsmith/01 - The Cardsmith', [('The Cardsmith', '1')], 'The Cardsmith, Book 1'),
    ('The Mad God, The Grand Game 11', 'Tom Elliot/The Grand Game/10 - The Mad God', [('The Grand Game', '10')], 'The Mad God, The Grand Game 11'),
    ('The Mad God Returns Series', 'Tom Elliot/The Mad God', [], 'The Mad God Returns Series'), ('The The', 'A. Author/The The', [], 'The The')])
def test_label_behind_the_title(t, folder, series, new): assert title(t, folder, series) == new


@pytest.mark.parametrize('x, new', [('Blue Ocean Strategy: How to Make the Competition Irrelevant Unabridged', 'Blue Ocean Strategy: How to Make the Competition Irrelevant'), ('Murder Unabridged', None), ('Amelia Unabridged', None),
                                    ('The Collected Poems, Complete and Unabridged', None), ('Progress and Poverty Vol. I Unabridged', None), ('Eine kurze Geschichte der Zeit ungekürzt', 'Eine kurze Geschichte der Zeit'), ('', None)])
def test_edition_word(x, new): assert E.edition_end2165(x) == new


def test_edition_word_in_the_fields():
    BO = 'How to Create Uncontested Market Space and Make the Competition Irrelevant'; f = lambda t, s='': E.title_rules755(t, [], ['W. Chan Kim'], 'English', s)[0]
    assert f('Blue Ocean Strategy', BO + ' Unabridged').get('subtitle') == BO and f('The Wind in the Willows Unabridged').get('title') == 'The Wind in the Willows'
    assert 'title' not in f('Blue Ocean Strategy: ' + BO + ' Unabridged')  # the later step finds Hardcover's title in it and makes title and subtitle


# ---- F2168 the line of the cover
@pytest.mark.parametrize('s, junk', [('Der Schnee begräbt alles. Nur die Lügen nicht.', True), ('Traue niemandem. Opfere alles.', True), ('A hidden past. A deadly secret.', True), ('Roman, Abenteuer', True), ('Skandinavische Spannung', True),
                                     ('A Memoir on Activism. A Manual for Progress.', False), ('7 Years. 28,000 Miles. 6 Continents.', False), ('Eine neue Geschichte des Mittelalters', False), ('Live. Laugh. Love.', False), ('Mr. Holmes and Dr. Watson.', False),
                                     ('Harriet Tubman, the Combahee River Raid, and Black Freedom', False), ('The Life and Times of the St. James Hotel.', False), ('A Split-Time Romance', False), ('Auszüge aus Adams Tagebuch. Ein Besuch des Niagara.', False)])
def test_line_of_the_cover(s, junk):
    assert (S.slogan2168(s, [['Mystery, Thriller & Suspense', 'Thriller']]) or S.sub_junk640(s)) is junk
    if '. ' in s: assert not S.slogan2168(s, [['Health & Wellness', 'Fitness']]) and not S.slogan2168(s, [])


# ---- F2164 card index order
def test_article_behind_the_series():
    f = lambda n, folder='': E.series_fix732("Trickster's Queen", ['Tamora Pierce'], [(n, '2')], {}, {}, None, (), False, 'english', folder, '2')[0]
    assert f('Daughter of the Lioness, The', 'Daughter of the Lioness') == [('Daughter of the Lioness', '2')] and f('Wandering Inn, The') == [('The Wandering Inn', '2')] and not f('Loot, Lust, Die')


# ---- F2166 the brand in front of the series as an author
def test_brand_is_no_author():
    f = lambda n, s, no=True: S.nonperson_credit(n, 'Beltz', [s], [n] if no else [])
    assert f('Warrior Cats', 'Warrior Cats - Vision von Schatten') and f('Warrior Cats', 'Warrior Cats: Die Prophezeiungen beginnen')
    assert not f('Warrior Cats', 'Warrior Cats - Vision von Schatten', False)  # with a page of his own at Audible
    # review: the whole filter - nobody with a page = the answer names no pages; a writer this library has stays
    g = lambda ns, s, no: A.real_author_filter(ns, 'Beltz', [s], no)
    assert g(['Erin Hunter', 'Warrior Cats'], 'Warrior Cats - Vision von Schatten', ['Warrior Cats']) == ['Erin Hunter']
    assert g(['Erin Hunter', 'Warrior Cats'], 'Warrior Cats - Vision von Schatten', ['Erin Hunter', 'Warrior Cats']) == ['Erin Hunter', 'Warrior Cats']
    kept = dict(A.SOLO_AUTHORS); A.SOLO_AUTHORS[A.name_key('Karl May')] = 2
    try: assert g(['Karl May', 'Jo Doe'], 'Karl May - Die Hörspiele', ['Karl May']) == ['Karl May', 'Jo Doe']
    finally: A.SOLO_AUTHORS.clear(); A.SOLO_AUTHORS.update(kept)
    assert not f('Erin Hunter', 'Warrior Cats - Vision von Schatten') and not f('Jack Ryan', 'Jack Ryan Universe')


# ---- F2170 'Stirling, S.M.' is one name
def test_surname_first_with_initials(monkeypatch):
    it = {'id': 'i', 'libraryId': LIB, 'path': '/media/ebooks/S.M. Stirling/Nantucket/03 - On the Oceans of Eternity', 'media': {'metadata': {'title': 'On the Oceans of Eternity', 'authorName': 'Stirling, S.M.', 'seriesName': 'Nantucket #3', 'language': 'English', 'publishedYear': '2000'}, 'tags': []}}
    md = {'title': 'On the Oceans of Eternity', 'authors': [{'name': 'Stirling, S.M.'}], 'series': [{'name': 'Nantucket', 'sequence': '3'}], 'language': 'English', 'publishedYear': '2000', 'subtitle': None}
    asked, put = [], []
    monkeypatch.setattr(E, 'full', lambda i: asked.append(i) or {'id': i, 'path': it['path'], 'media': {'metadata': dict(md), 'tags': []}}); monkeypatch.setattr(A, 'split_series_name', lambda *a: [('Nantucket', '3')]); monkeypatch.setattr(E, 'lib_series_names732', lambda l: None)
    monkeypatch.setattr(E, 'written1565', lambda i, l, t, up, em, src: put.append(up) or (True, up)); monkeypatch.setattr(E, '_AUDIO_BY750', {})
    E.fields_step733(LIB, it, False, {})
    assert put and put[0]['authors'] == [{'name': 'S.M. Stirling'}]
    asked.clear(); it['media']['metadata']['authorName'] = 'S.M. Stirling'; E.fields_step733(LIB, it, False, {}); assert not asked


def test_bracket_series_is_seen_by_the_clean_up():
    import inspect
    assert "abs_updates['title'] = lbl651_t = vb656_[0]" in inspect.getsource(A)


# ---- F2172 the label behind the title is the only place that names the series
def test_label_gives_the_series():
    f = lambda t, folder, s=(): E.label_series2172(t, E.folder_ref733({'path': '/media/ebooks/' + folder, 'id': 'i'}), list(s), '')
    assert f('Im Bann der Hexe - Darkest Reign, Band 1', 'Laura Labas/Im Bann der Hexe') == ('Im Bann der Hexe', 'Darkest Reign', '1')
    assert f('Smoke Bitten: Mercy Thompson Book 12', 'Patricia Briggs/Smoke Bitten') == ('Smoke Bitten', 'Mercy Thompson', '12')
    for t, d, s in (('Krieg - Die vier apokalyptischen Reiter 2', 'L. T/Krieg', ()), ('Im Bann der Hexe - Darkest Reign, Band 1', 'Laura Labas/Hexe', ()), ('Im Bann der Hexe - Darkest Reign, Band 1', 'Laura Labas/Im Bann der Hexe', [('X', '1')]),
                    ('Rivers: A Novel Book 1', 'M. S/Rivers', ()), ('Heidi - Teil 1', 'J. Spyri/Heidi', ())): assert not f(t, d, s)


# ---- F2173 an article only the file has
def test_article_only_the_file_has():
    f = lambda n, folder: E.series_fix732('Hunt for Jade Dragon', ['Richard Paul Evans'], [(n, '4')], {}, {}, None, (), False, 'english', folder, '4')[0]
    assert f('The Michael Vey', 'Michael Vey') == [('Michael Vey', '4')] and not f('The Dark Tower', 'The Dark Tower') and not f('Michael Vey', 'The Michael Vey') and not f('The Michael Vey', 'Vey')


def test_cover_line_does_not_come_back_later():
    import inspect
    src = inspect.getsource(A); i = src.index("(Audible's volume subtitle, like the series' other volumes)"); assert 'slogan2168(a565' in src[i - 1500:i]
