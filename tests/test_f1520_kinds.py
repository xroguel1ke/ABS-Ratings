"""F1520 - F1525 (2026-12-25, set frisch4, 268 fresh books): rules for a KIND of difference; beside each rule the books it must leave alone."""
import pytest

import abs_ratings as A
import abs_series as Q
import ebook_meta as E
import first_run as FR

E.A = A; FR.A = A


# ------------------------------------------------------------------------------------------------ F1520
MT = 'Mushoku Tensei: Jobless Reincarnation'


def _form(title, no, series, others, hc=''):
    rows = [(f'o{q}', t, [(series, str(q))], False, 'english', '') for q, t in others.items()] + [('n', title, [(series, str(no))], False, 'english', hc)]
    return FR.forms1418(rows, {'n'}).get('n')


def _vols(form, nos, **extra): return {**{q: form.format(q) for q in nos}, **{int(k[1:]): v for k, v in extra.items()}}


def test_form_of_most_volumes():
    o = _vols(MT + ', Vol. {}', [14, 15, 16, 17, 19, 20], _28=MT + ' Recollections')
    assert _form('Jobless Reincarnation 18, Mushoku Tensei', 18, MT, o) == (MT + ', Vol. 18', '')
    sp = _vols('Spice and Wolf, Vol. {}', [14, 15, 16, 18, 19], _20='Spice and Wolf, Vol. 20: Spring Log III')
    assert _form('Epilogue', 17, 'Spice and Wolf', sp, 'Spice and Wolf, Vol. 17: Epilogue') == ('Spice and Wolf, Vol. 17', 'Epilogue')
    assert _form('Spice and Wolf 17: Epilogue', 17, 'Spice and Wolf', sp) == ('Spice and Wolf, Vol. 17', 'Epilogue')


def test_form_needs_its_proof():
    o = _vols(MT + ', Vol. {}', [14, 15, 16, 17], _28=MT + ' Recollections')
    assert _form('Recollections', 18, MT, o) is None                                      # its title says no number and Hardcover is silent
    assert _form('Jobless Reincarnation 19, Mushoku Tensei', 18, MT, o) is None           # another number than its own
    assert _form('Jobless Reincarnation 16, Mushoku Tensei', 16, MT, o) is None           # 16 stands here already
    assert _form('Jobless Reincarnation 18, Mushoku Tensei', 18, MT, _vols(MT + ', Vol. {}', [14, 15])) is None   # two volumes set no form
    assert _form('Discworld 18', 18, 'Discworld', {14: 'Lords and Ladies', 15: 'Men at Arms', 16: 'Soul Music', 17: 'Interesting Times'}) is None


def test_long_form_of_a_part_stays():
    o = {**_vols('Spice and Wolf, Vol. {}', range(10, 18)), 21: 'Spice and Wolf, Vol. 21: Spring Log IV', 22: 'Spice and Wolf, Vol. 22: Spring Log V'}
    assert _form('Spring Log VI', 23, 'Spice and Wolf', o, 'Spice and Wolf, Vol. 23: Spring Log VI') is None
    assert _form('Epilogue', 18, 'Spice and Wolf', o, 'Spice and Wolf, Vol. 18: Epilogue') == ('Spice and Wolf, Vol. 18', 'Epilogue')


# ------------------------------------------------------------------------------------------------ F1521
@pytest.mark.parametrize('name, people', [
    ('Frank Verstraete & Céline Broeckaert', ['Frank Verstraete', 'Céline Broeckaert']), ('Brian Cox and Jeffrey Forshaw', ['Brian Cox', 'Jeffrey Forshaw']), ('Anna Seghers und Bertolt Brecht', ['Anna Seghers', 'Bertolt Brecht']),
    ('Stephen King / Joe Hill', ['Stephen King', 'Joe Hill']), ('Cox, Brian & Forshaw, Jeffrey', ['Brian Cox', 'Jeffrey Forshaw']), ('Larry Niven, Jerry Pournelle and Steven Barnes', ['Larry Niven', 'Jerry Pournelle', 'Steven Barnes']),
    ('Ludwig van Beethoven and J. K. Rowling', ['Ludwig van Beethoven', 'J. K. Rowling'])])
def test_two_people(name, people): assert E.two_people1521(name) == people


@pytest.mark.parametrize('name', ['Ilona Andrews', 'Farrar, Straus & Giroux', 'Simon & Schuster', 'Dr. Jane Miller and the Harvard Team', 'Brian and Deborah Charlesworth', 'Fuse and Mitz Vah', 'Reki Kawahara and abec',
                                  'Berlin Philharmonic Orchestra and Herbert von Karajan', 'Institute of Physics and Royal Society', 'Harper Audio and Neil Gaiman', 'War and Peace', 'Sammy Davis Jr. and Frank Sinatra Jr.', 'Hand/Eye'])
def test_one_name_stays(name): assert E.two_people1521(name) == [name]


def test_folder_with_both_names():
    up = E.fields_fix733('Why Nobody Understands Quantum Physics', ['Frank Verstraete & Céline Broeckaert'], ('Frank Verstraete & Celine Broeckaert', 'Why Nobody Understands Quantum Physics'))[0]
    assert up == {'authors': ['Frank Verstraete', 'Céline Broeckaert']}
    assert E.fields_fix733('Slime 7', ['Fuse and Mitz Vah'], ('Fuse', 'Slime 7'))[0]['authors'] == ['Fuse', 'Mitz Vah']  # F783 as before


# ------------------------------------------------------------------------------------------------ F1522
EW = 'The Expansion Wars Trilogy'


@pytest.mark.parametrize('q, sub, want', [('7', 'Unification War Trilogy, Book 1', ('Unification War Trilogy', '1')), ('9', 'Book Three of the Unification War Trilogy', ('Unification War Trilogy', '3')), ('7', 'Unification War Trilogy (Book 1)', ('Unification War Trilogy', '1'))])
def test_trilogy_without_volume_7(q, sub, want): assert E.subtitle_series1522([(EW, q), ('Black Fleet Saga', q)], sub)[0] == [want, ('Black Fleet Saga', q)]


@pytest.mark.parametrize('series, sub', [
    ([(EW, '3')], 'Unification War Trilogy, Book 1'), ([(EW, '7')], 'Unification War Trilogy, Book 7'), ([(EW, '7')], None), ([(EW, '7')], 'Expansion Wars Trilogy, Book 1'), ([('The Daevabad Trilogy', '4')], 'Stories from the World'),
    ([('Ruins of the Earth', '3')], 'Ruins of the Galaxy, Book 5'), ([(EW, '7')], 'Black Fleet Saga, Book 7'), ([(EW, '3.5')], 'Unification War Trilogy, Book 1')])
def test_trilogy_number_alone_is_no_proof(series, sub): assert E.subtitle_series1522(series, sub)[0] is None


def test_step_writes_series_and_takes_the_subtitle(monkeypatch):
    wrote = []; md = {'title': 'Battleground', 'subtitle': 'Unification War Trilogy, Book 1', 'language': 'English', 'authors': [{'name': 'Joshua Dalzelle'}], 'series': [{'name': EW, 'sequence': '7'}]}
    tags = []; monkeypatch.setattr(E, 'full', lambda i: {'media': {'metadata': md, 'tags': tags}}); monkeypatch.setattr(E, 'own_names869', lambda lid, s: s); monkeypatch.setattr(A, 'hc_facts', lambda k: {})
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: wrote.append(up) or kw['written'].update(up) or True)
    ctx = {'idx': {}, 'eb_counts': {}, 'by_title': {}, 'only': (), 'names858': {(E.series_key732('Unification War'), 'dalzelle'): {'The Unification War Trilogy': {'english': 2}}}}
    it = {'id': 'x', 'path': '/ebooks/Joshua Dalzelle/The Expansion Wars Trilogy/07 - Battleground', 'media': {'metadata': {}}}
    ser = [{'name': 'The Unification War Trilogy', 'sequence': '1'}]
    assert E.series_step732('l', it, ctx, False, {}) and wrote == [{'series': ser, 'subtitle': ''}]
    tags.append('lock_subtitle'); wrote.clear(); E.series_step732('l', it, ctx, False, {}); assert wrote == [{'series': ser}]


# ------------------------------------------------------------------------------------------------ F1523
def _franchise(series, sp=None, held=('Star Wars: The Old Republic',)):
    wrote = {}
    rec = lambda i, t, ser: {'id': i, 'lib': 'l', 'title': t, 'subtitle': '', 'authors': ['Sean Williams'], 'series': ser, 'tags': set(), 'genres': ['Science Fiction'], 'year': '2010', 'asin': None}
    ctx = {'abs_update': lambda i, k, t, up, old, src: wrote.update({i: up}) or True, 'dry_run': False, 'audible_series_names': held, 'hc_facts': lambda k: {'sp': sp} if k == 'l_n' else {}}
    Q.franchise_books692(ctx, [rec('n', 'Fatal Alliance', series)]); return [(x['name'], x.get('sequence')) for x in (wrote.get('n') or {}).get('series') or series]


def test_era_is_no_series():
    era = [{'name': 'Star Wars: BBY 3643', 'sequence': '1'}]; names = lambda r: [n.replace(' Legends', '') for n, _ in r]
    r = _franchise(era, ['star wars: the old republic', 3.0]); assert names(r) == ['Star Wars: The Old Republic', 'Star Wars'] and r[0][1] == '3'
    assert names(_franchise(era)) == ['Star Wars']                                            # Hardcover silent: the era still goes, nothing is guessed
    assert names(_franchise(era, ['star wars: the old republic', 3.0], ())) == ['Star Wars']  # nobody here has a spelling for it
    assert not any(Q.era1523({'name': n}) for n in ('Star Wars: The High Republic Prequel Era', 'Star Wars: Fate of the Jedi', 'Mistborn, Era 2: Wax & Wayne', 'Star Wars', 'Star Wars: The High Republic Phase II'))
    assert all(Q.era1523({'name': n}) for n in ('Star Wars: 44 ABY and beyond', 'Star Wars Legends: BBY 3643', 'Star Wars: ABY 25'))


# ------------------------------------------------------------------------------------------------ F1524 / F1525
WI = ['Randall Munroe']


SAYS = lambda k, n, rows: 'Audible'  # a source names number 1


def _first(title, books, facts=None, lang=None, sub=None, au=WI, says=SAYS):
    return E.own_first1524([('l_n', title, au, []), *books], lambda k: (facts or {}) if k == 'l_n' else {}, lang, {'l_n': sub}, None, says).get('l_n')


def test_first_volume_called_like_its_series():
    two = ('l_2', 'What If? 2', WI, [('What If?', '2')]); three = ('l_3', 'What If? 3', WI, [('What If?', '3')])
    assert _first('What If?', [two]) == _first('What If?', [two, three]) == ('What If?', '1')
    assert _first('What If?', [two], says=lambda *a: '') == ('What If?', None)                      # nobody says it: the series, no number
    assert _first('What If?', [two, ('l_1', 'Another First', WI, [('What If?', '1')])]) is None   # number 1 is here
    assert _first('What If?', [three]) is None                                                     # a gap
    assert _first('What If?', [('x_2', *two[1:])]) is None                                         # another library
    assert _first('What If?', [two], au=['Somebody Else']) is None
    assert _first('What If?', [two], lang={'l_n': 'german', 'l_2': 'english'}) is None
    assert _first('What If?', [two], {'sp': ['xkcd', 4.0]}) is None                                # Hardcover names another series
    assert _first('How To', [two]) is None
    assert E.own_first1524([('l_n', 'What If?', WI, []), ('l_2', 'What If?', WI, [('What If?', '2')])], says=SAYS) == {}  # the same book once more


def test_collection_in_the_subtitle():
    v = ('l_v', 'Genes', ['Jonathan Slack'], [('Very Short Introductions', '399')]); au = ['James Binney']
    assert _first('Entropy', [v], sub='A Very Short Introduction', au=au) == _first('Entropy: A Very Short Introduction', [v], au=au) == ('Very Short Introductions', None)
    assert _first('Entropy', [], sub='A Very Short Introduction', au=au) is None      # the library has no such collection
    assert _first('Entropy', [v], sub='A Short Introduction', au=au) is None


# ------------------------------------------------------------------------------------------------ F1526
RA = "Ranger's Apprentice (chronological order)"


def _label(title, series, folder):
    it = {'path': f'/ebooks/Some Author/{series[0][0]}/{folder}'}
    return (E.title_rules743(title, series, it, E.folder_ref733(it)) or (title,))[0]


@pytest.mark.parametrize('title, series, folder, want', [
    ("Ranger's Apprentice 12: The Royal Ranger", [(RA, '11')], '11 - The Royal Ranger - A New Beginning', 'The Royal Ranger: A New Beginning'),
    ("Harry Potter 1 - Harry Potter and the Sorcerer's Stone", [('Harry Potter', '1')], "01 - Harry Potter and the Sorcerer’s Stone (Full-Cast Edition)", "Harry Potter and the Sorcerer's Stone")])
def test_label_with_another_number(title, series, folder, want): assert _label(title, series, folder) == want


@pytest.mark.parametrize('title, series, folder', [
    ('Hell Difficulty Tutorial 7: A LitRPG Adventure', [('Hell Difficulty Tutorial', '1')], '01 - Hell Difficulty Tutorial'),     # another volume's file
    ("Ranger's Apprentice 12: The Red Fox Clan", [(RA, '11')], '11 - The Royal Ranger - A New Beginning'),                       # the folder says something else
    ("Ranger's Apprentice 12: Ranger's Apprentice", [(RA, '11')], "11 - Ranger's Apprentice - A New Beginning"),                 # nothing left but the series
    ('Dungeon Life 3: An Isekai LitRPG', [('Dungeon Life', '3')], '03 - Dungeon Life 3 - An Isekai LitRPG'), ('Blessed Time 2: Coda', [('Blessed Time', '2')], '02 - Blessed Time 2 Coda'),   # the folder keeps the label
    ('Another Series 12: The Royal Ranger', [(RA, '11')], '11 - The Royal Ranger - A New Beginning'),
    ('Hell Mode, Vol. 7: The Hardcore Gamer Dominates', [('Hell Mode', '7')], '07 - Hell Mode, Vol. 7 The Hardcore Gamer Dominates'),
    ('The Faraway Paladin 1: The Boy in the City of the Dead', [('The Faraway Paladin', '1')], '01 - The Faraway Paladin - The Boy in the City of the Dead')])
def test_label_without_the_folder_stays(title, series, folder): assert _label(title, series, folder) == title


# ------------------------------------------------------------------------------------------------ F1527
def test_name_merged_long_ago(monkeypatch):
    new = "Ranger's Apprentice"; monkeypatch.setattr(A, 'alias862', lambda l, n: {RA: new, 'Shannara': 'Shannara (Chronological Order)'}.get(n))
    k = lambda n: (E.series_key732(n), 'flanagan'); held = lambda own, lib: {k(RA): {RA: {'english': own}, new: {'english': lib}}}
    f = lambda names, s=((RA, '11'), ('Other', '2')): E.library_name1527('l', list(s), ['John Flanagan'], names)
    assert f(held(1, 24)) == [(new, '11'), ('Other', '2')]
    assert f(held(3, 24)) == [(RA, '11'), ('Other', '2')]      # others stand under the old name, too: the merge is theirs
    assert f(held(1, 0)) == [(RA, '11'), ('Other', '2')]       # nobody has the new one (any more)
    assert f(held(1, 24), ((RA, ''), (new, '11'))) == [(new, '11')]
    assert f({}, (('Shannara', '3'),)) == [('Shannara', '3')]


# ------------------------------------------------------------------------------------------------ review 2026-12-25
def test_form_with_names_behind_the_number_stays():
    o = {q: f'Sword Art Online {q}: Name {q * 111} Rising' for q in range(2, 7)}
    assert _form('Sword Art Online 9: Fresh Wind', 9, 'Sword Art Online', o) is None              # the others carry their name, too
    assert _form('Fresh Wind', 9, 'Sword Art Online', o, 'Sword Art Online 9: Fresh Wind') is None
    o.update({q: f'Sword Art Online {q}' for q in range(10, 17)})                                 # now most have none
    assert _form('Sword Art Online 9: Fresh Wind', 9, 'Sword Art Online', o) == ('Sword Art Online 9', 'Fresh Wind')


@pytest.mark.parametrize('name, era', [('25 ABY: The New Jedi Order', False), ('19 BBY The Clone Wars', False), ('501st', False), ('5000 - 3000 BBY', True), ('19 BBY - 4 ABY', True), ('(44 ABY)', True), ('44 ABY and beyond', True)])
def test_era_with_a_name_behind_it(name, era): assert Q.era1523({'name': 'Star Wars: ' + name}) is era


def test_later_volume_called_like_its_series():
    two = ('l_2', 'What If? 2', WI, [('What If?', '2')]); f = lambda y, sp=None: E.own_first1524([('l_n', 'What If?', WI, []), two], lambda k: {'sp': sp} if k == 'l_n' and sp else {}, None, None, {'l_n': y, 'l_2': '2022'}, SAYS)
    assert f('2014') == f('2022') == f(None) == {'l_n': ('What If?', '1')}
    assert f('2025') == {}                                                        # 'MaddAddam' #3 before volume 1 is here: younger than volume 2
    assert f('2014', ['What If?', 1.0]) == f('2014', ['What If?', None]) == {'l_n': ('What If?', '1')}
    assert f('2014', ['What If?', 0.5]) == f('2014', ['What If?', 5.0]) == {}      # Hardcover: the prequel, volume 5


@pytest.mark.parametrize('behind', ["Ranger's Apprentice", "Ranger's Apprentice, Book 12", 'A Novel', 'Unabridged', 'Book 12'])
def test_label_behind_the_folder_title(behind): assert _label("Ranger's Apprentice 12: The Royal Ranger", [(RA, '11')], '11 - The Royal Ranger - ' + behind) == 'The Royal Ranger'


def test_label_in_front_of_a_franchise_stays(): assert _label('Star Wars 7: The Truth', [('Star Wars', '7')], '07 - The Truth') == 'Star Wars 7: The Truth'  # the franchise pass has its own rules


def test_series_kept_apart(monkeypatch):
    new = "Ranger's Apprentice"; monkeypatch.setattr(A, 'alias862', lambda l, n: {RA: new}.get(n)); k = (E.series_key732(RA), 'flanagan'); names = {k: {RA: {'english': 1}, new: {'english': 24}}}
    f = lambda s=((RA, '11'),): E.library_name1527('l', list(s), ['John Flanagan'], names)
    monkeypatch.setattr(A, 'rw_json', lambda *a, **kw: {}); assert f() == [(new, '11')]
    assert f(((RA, '11'), (new, '12'))) == [(RA, '11'), (new, '12')]              # the library's series has a number of its own
    for act in ('keep', 'undone'):                                                # you keep them apart, whichever way round it was asked
        for x, y in ((RA, new), (new, RA)):
            monkeypatch.setattr(A, 'rw_json', lambda *a, **kw: {Q.merge_id('series', 'l', x, y): {'action': act}}); assert f() == [(RA, '11')]


# F1524, the number: only from a source
def _who(monkeypatch, path='Randall Munroe/What If', sub=None, facts=None, two_sp=None, hc=(), compare=None, members=(), opf=None, desc='', kept=None, title='What If?', name='What If?', rows=None):
    monkeypatch.setattr(A, 'RESULTS', {'l_n': {'compare': compare or {}}}); monkeypatch.setattr(A, '_members_file_cache', lambda: {'v2|h|S': {'members': list(members)}, 'odd': None}); monkeypatch.setattr(A, 'LIBRARY_IDS', ['a'])
    monkeypatch.setattr(E, 'file_opf871', lambda it, more=0: {'t': opf} if opf else None); monkeypatch.setattr(E, 'answer_get855', lambda k: {'b': kept} if kept else None)
    it = {'id': 'n', 'path': '/ebooks/' + path, 'media': {'metadata': {'title': title, 'description': desc}}}
    return E.first_number1524('l_n', it, name, rows or {(name, '2', E.core_title('What If? 2'), '', 0, 'l_2')}, sub, lambda k: {'l_n': facts, 'l_2': {'sp': two_sp}}.get(k) or {}, hc)


VOLS = [{'num': '1', 'title': 'What If?'}, {'num': '2', 'title': 'What If? 2'}]


@pytest.mark.parametrize('src, who', [
    ({}, ''), ({'path': 'Randall Munroe/What If/01 - What If'}, 'folder'), ({'path': 'Randall Munroe/What If/00 - What If'}, ''), ({'facts': {'sp': ['what if?', 1.0]}}, 'Hardcover'), ({'hc': ('What If?', 'What If? #1')}, 'Hardcover'),
    ({'facts': {'id': 7}, 'kept': ['What If?', 'What If? #1']}, 'Hardcover'), ({'compare': {'Reihe': ['', 'What If? #1', '']}}, 'Audible'), ({'sub': 'What If?, Book 1'}, 'subtitle'), ({'sub': 'Serious Answers (Book One)'}, 'subtitle'), ({'opf': 'What If? (What If? #1)'}, 'file'),
    ({'members': VOLS}, 'list of the volumes'), ({'members': VOLS[:1]}, ''),                                # a list without any volume of ours may be another series
    ({'sub': 'Serious Scientific Answers'}, ''), ({'sub': 'Books 1-3'}, ''), ({'sub': 'One Man, 1 Question'}, ''),
    ({'facts': {'sp': ['what if?', 1.0]}, 'two_sp': ['what if?', 5.0]}, ''),                               # Hardcover counts our #2 as #5 ('Foundation', 'Lonesome Dove'): another order
    ({'path': 'Randall Munroe/What If/01 - What If', 'compare': {'Reihe': ['', 'What If? #3', '']}}, ''),   # two sources, two numbers
    ({'path': 'Randall Munroe/What If/01 - What If', 'facts': {'id': 7}, 'kept': ['What If?', 'What If? #1-4']}, '')])
def test_who_says_number_1(monkeypatch, src, who): assert _who(monkeypatch, **src) == who


def test_omnibus_in_the_folder_of_volume_1(monkeypatch):
    n = 'Four Past Midnight'; a = dict(path=f'Stephen King/{n}/01 - {n}', title=n, name=n, rows={(n, '3', 'the library policeman', '', 0, 'l_2')})
    assert _who(monkeypatch, **a) == 'folder' and _who(monkeypatch, **a, desc='<p>THREE PAST MIDNIGHT: The Library Policeman has his sights set on ...</p>') == ''
    hdm = 'His Dark Materials'; two = ('l_2', 'The Subtle Knife', ['Philip Pullman'], [(hdm, '2')])
    for t, sub in (('His Dark Materials Omnibus', None), ('His Dark Materials: The Complete Collection', None), (hdm, 'The Complete Trilogy'), (hdm, 'Books 1-3')): assert _first(t, [two], sub=sub, au=['Philip Pullman']) is None
    assert _first(hdm, [two], au=['Philip Pullman'], says=lambda *a: '') == (hdm, None)
    assert _first(hdm, [two], sub='Book One of the Trilogy', au=['Philip Pullman']) == (hdm, '1')


def _pass(monkeypatch, series, source, folder='What If', manual=None, tags=()):
    """missing_series865 over two e-books: what is written to the first."""
    wrote = []; md = lambda t, s: {'title': t, 'authorName': 'Randall Munroe', 'seriesName': s, 'language': 'English'}
    it = {'id': 'n', 'path': f'/ebooks/Randall Munroe/What If/{folder}', 'media': {'metadata': md('What If?', series), 'tags': list(tags)}}; two = {'id': '2', 'path': '/ebooks/Randall Munroe/What If/02 - What If 2', 'media': {'metadata': md('What If? 2', 'What If? #2')}}
    full = {'media': {'tags': list(tags), 'metadata': {'title': 'What If?', 'series': [{'name': 'What If?', 'sequence': None}] if series else []}}}
    for o, n, v in ((A, 'LIBRARY_IDS', []), (A, 'EBOOK_LIBRARY_IDS', ['l']), (A, 'RESULTS', {}), (A, 'hc_facts', lambda k: {}), (A, '_members_file_cache', dict), (A, 'journal_last', lambda *a: None), (A, '_JOURNAL_LAST', {('l_n', 'series'): {'source': source}} if source else {}),
                    (A, 'MANUAL_FIELDS', {'l_n': manual} if manual else {}), (A, 'OVERRIDES', {}), (E, 'lib_series_names732', lambda l: None), (E, 'full', lambda i: full), (E, 'file_opf871', lambda it, more=0: None), (E, 'twins883', lambda e, a: {}), (E, 'answer_get855', lambda k: None),
                    (A, 'abs_update', lambda i, k, t, up, em, src, **kw: wrote.append((up['series'], src)) or True)): monkeypatch.setattr(o, n, v)
    E.missing_series865({}, [('l', it), ('l', two)], [], False, {}); return wrote


def test_series_first_number_when_a_source_comes(monkeypatch):
    s = lambda q: [{'name': 'What If?', 'sequence': q}]; mine = 'series_missing865'
    assert _pass(monkeypatch, '', None) == [(s(None), mine)]                                       # nobody says a number
    assert _pass(monkeypatch, '', None, '01 - What If') == [(s('1'), mine)]
    assert _pass(monkeypatch, 'What If?', mine) == []                                              # a later run, still nobody: nothing is written
    assert _pass(monkeypatch, 'What If?', mine, '01 - What If') == [(s('1'), 'series_number859')]  # a source came
    assert _pass(monkeypatch, 'What If?', 'manual', '01 - What If') == [] == _pass(monkeypatch, 'What If?', None, '01 - What If')  # not our entry: somebody took the number away
    assert _pass(monkeypatch, 'What If?', mine, '01 - What If', {'series': 1}) == [] == _pass(monkeypatch, 'What If?', mine, '01 - What If', tags=['lock_series'])
