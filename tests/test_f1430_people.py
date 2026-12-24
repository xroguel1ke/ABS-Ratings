"""F1430 - F1432: author and narrator of a new book before anything is searched ('Iron Fist', 2026-12-24, by and read by 'NLS BARD Program'); beside each rule the books it must leave alone."""
import inspect, json, time

import pytest
import requests

import abs_ratings as A
import ebook_meta as E
import first_run as FR
import test_behaviour_r101 as R

E.A = A; FR.A = A
P = FR.people1430


def test_iron_fist():
    a, n, why = P(['NLS BARD Program'], ['NLS BARD Program'], 'Aaron Allston', ['Doug Ramsdell'], 'Star Wars - X-Wing [06] Iron Fist', ['Star Wars Legends - X-Wing'])
    assert (a, n) == (['Aaron Allston'], ['Doug Ramsdell']) and len(why) == 2


@pytest.mark.parametrize('x', ['NLS BARD Program', 'BARD', 'NLS', 'National Library Service for the Blind', 'LibriVox', 'LibriVox Volunteers', 'Audible Studios', 'GraphicAudio', 'Graphic Audio LLC', 'Full Cast', 'Unknown', '<unknown>',
                               'Unknown Author', 'www.audiobookbay.nl', 'kindle@netgalley.com', 'chenjin5.com', 'Random House Audiobooks', 'Listening Library', 'Penguin Audio', 'Der Hörverlag', 'Lucasfilm Press', 'The Great Courses', 'Read by the Author'])
def test_nobody(x): assert P([x], [], 'Aaron Allston')[0] == ['Aaron Allston']


@pytest.mark.parametrize('x', ['Bard Constantine', 'Nell Slater', 'Pirateaba', 'H0st', 'TurtleMe', 'SourpatchHero', 'The Critical Drinker', 'Ursula K. Le Guin', 'Studs Terkel', 'Paige Turner', 'Anonymous', 'Various', 'Audrey Niffenegger', 'Bill Press-Smith', 'Noname Jane'])
def test_somebody(x): assert not FR.nobody1430(x) and P([x], [], 'Aaron Allston')[0] is None


def test_beside_a_person():
    assert P(['Alexander Freed', 'Penguin Audio'], ['January LaVoy'], 'Alexander Freed', ['January LaVoy'])[:2] == (['Alexander Freed'], None)
    assert P(['Helene Wecker'], ['George Guidall', 'John Marshall Media'], 'Helene Wecker', ['George Guidall'])[1] == ['George Guidall']
    assert P(['Bill Press', 'Aaron Allston'], [], 'Aaron Allston')[0] is None  # a surname
    assert P(['Dan] Dan Simmons [Simmons', 'chenjin5.com'], [], 'Dan Simmons')[0] == ['Dan Simmons']
    assert P(['Brian Jacques'], ['Brian Jacques', 'Full Cast'], 'Brian Jacques', ['Brian Jacques'])[1] is None  # a cast reads


def test_title_or_series_as_author():
    assert P(['Guns of Tanith'], [], 'Dan Abnett', [], 'Guns of Tanith', ["Gaunt's Ghosts"])[0] == ['Dan Abnett']
    assert P(['Star Wars'], [], 'Timothy Zahn', [], 'Thrawn: Treason', ['Star Wars'])[0] == ['Timothy Zahn']
    assert P(['Loriot'], [], 'Loriot', [], 'Loriot', ['Loriot'])[0] is None


@pytest.mark.parametrize('folder', ['', 'Unknown', 'Star Wars', 'Iron Fist', 'Various', 'Audible Studios', 'Ellen Datlow - author_editor', 'Brian Andrews, Jeffrey Wilson'])
def test_folder_names_nobody(folder): assert P(['NLS BARD Program'], ['NLS'], folder, [], 'Iron Fist', ['Star Wars'])[:2] == (None, None)


def test_folder_surname_first(): assert P(['LibriVox'], [], 'Allston, Aaron')[0] == ['Aaron Allston']


def test_two_people_in_the_folder_name(): assert P(['NLS'], [], 'Margaret Weis & Tracy Hickman')[0] is None and P(['NLS'], [], 'Simon and Schuster')[0] is None


def test_a_person_the_book_is_named_after():  # a life told by two; a pen name that is the series' name
    assert P(['Dolly Parton', 'Robert K. Oermann'], [], 'Dolly Parton', [], 'Dolly Parton')[0] is None and P(['Dolly Parton', 'Robert K. Oermann'], [], 'Robert K. Oermann', [], 'Dolly Parton')[0] is None
    assert P(['The Dalai Lama', 'Howard C. Cutler'], [], 'The Dalai Lama', [], 'The Dalai Lama')[0] is None and P(['Ellery Queen', 'Ann Other'], [], 'Ellery Queen', [], 'The Greek Coffin Mystery', ['Ellery Queen'])[0] is None
    assert P(['Bill Bryson'], [], 'Bill Bryson', [], 'Shakespeare')[0] is None and P(['John Williams'], [], 'John Williams', [], 'Augustus')[0] is None and P(['Matthew Perry'], ['Matthew Perry'], 'Matthew Perry', ['Matthew Perry'], 'Matthew Perry')[:2] == (None, None)
    assert P(['Guns of Tanith', 'Dan Abnett'], [], 'Dan Abnett', [], 'Guns of Tanith')[0] == ['Dan Abnett'] and P(['ELIZABETH BARD', 'Ann Other'], [], 'Ann Other')[0] is None


def test_narrator_as_author():
    assert P(['Chris Guerrero'], ['Kugane Maruyama'], 'Kugane Maruyama', ['Chris Guerrero'], 'Overlord, Vol. 14')[:2] == (['Kugane Maruyama'], ['Chris Guerrero'])
    assert P(['Mark Forsyth/Don Hagen'], [], 'Mark Forsyth', ['Don Hagen'])[0] == ['Mark Forsyth']
    assert P(['Neil Gaiman'], ['Neil Gaiman'], 'Neil Gaiman', ['Neil Gaiman'])[:2] == (None, None)
    assert P(['Frank Verstraete', 'Céline Broeckaert'], ['x y'], 'Frank Verstraete', ['Frank Verstraete & Celine Broeckaert'])[0] is None


def test_reader():
    assert P(['Ryan Cahill'], ['Ryan Cahill'], 'Ryan Cahill', ['Derek Perkins'])[1] == ['Derek Perkins']
    for n, r in ((['Elen Feuerriegel'], ['Dr. Elen Feurriegel']), (['Paul M. Sutter'], ['Paul M. Sutter PhD']), (['Michael Kramer'], ['Kate Reading']), (['Full Cast'], ['Brian Jacques']), (['Various'], ['Ann Example']), ([], ['Doug Ramsdell'])):
        assert P(['Elen Feuerriegel', 'Paul M. Sutter'], n, 'Elen Feuerriegel', r)[1] is None  # a namesake, another reader, a cast, nothing: Audible decides


def test_twin():
    T = lambda a, f, tw: P(a, [], f, [], 'T', [], tw)[0]
    assert T(['Jim Butcher'], 'Aaron Allston', ['Aaron Allston', 'Co Author']) == ['Aaron Allston', 'Co Author']
    assert T(['Lisa Smedman'], 'R.A. Salvatore', ['Lisa Smedman']) is None  # the folder is the series' editor
    assert T(['SourpatchHero'], 'Tommy Kerper', ['Tommy Kerper']) is None and T(['Rifujin'], 'Fjodor Dostojewski', ['Fjodor Dostojewski']) is None  # a pen name
    assert T(['Fyodor Dostoevsky'], 'Fjodor Dostojewski', ['Fjodor Dostojewski']) is None and T(['理不尽な孫の手'], 'Rifujin na Magonote', ['Rifujin na Magonote']) is None
    assert T(['Todd McCaffrey'], 'Anne McCaffrey', ['Anne McCaffrey']) is None and T(['Jim Butcher'], 'Aaron Allston', ['NLS BARD Program']) is None
    assert P(['Jim Butcher'], [], 'Aaron Allston', [], 'Storm Front', [], ['Aaron Allston'], 'Iron Fist')[0] is None and P(['Jim Butcher'], [], 'Aaron Allston', [], 'X-Wing [06] Iron Fist', [], ['Aaron Allston'], 'Iron Fist')[0] == ['Aaron Allston']  # another title too: another book
    assert T(['Christopher Golden', 'Brian Keene'], 'Stephen King', ['Christopher Golden', 'Brian Keene']) is None


def test_online():
    O = FR.online1431
    assert O(['Alan Moore'], 'Michael Moorcock', 'The White Wolf', [('The White Wolf', ['Michael Moorcock'])])
    assert O(['Alan Moore'], 'Michael Moorcock', 'The White Wolf', [('The White Wolf: Elric 3', ['Michael Moorcock'])])
    for au, f, t, h in ((['Simon Clark'], 'John Wyndham', 'The Night of the Triffids', [('The Day of the Triffids', ['John Wyndham']), ('The Night of the Triffids', ['Simon Clark'])]),
                        (['Lisa Smedman'], 'R.A. Salvatore', 'Extinction', [('Extinction', ['Lisa Smedman', 'R.A. Salvatore'])]), (['Lisa Smedman'], 'R.A. Salvatore', 'Extinction', [('Extinction', ['R.A. Salvatore']), ('Extinction', ['Lisa Smedman'])]),
                        (['SourpatchHero'], 'Tommy Kerper', 'Secrets', [('Secrets', ['Tommy Kerper'])]), (['Alan Moore'], 'Michael Moorcock', 'The White Wolf', [])): assert not O(au, f, t, h)


def book(monkeypatch, authors, narrators, rel, title='Iron Fist', new=True, tags=(), hits=(), asin=None, user=None, dry=True):
    """One audiobook through the real book step, no source answers. -> {field: value} written, the authors of every search"""
    iid = f'f1430-{time.time_ns()}'; key = f'{R.LIB}_{iid}'; got, asked = [], []
    md = {'title': title, 'subtitle': None, 'authors': [{'name': a} for a in authors], 'narrators': list(narrators), 'asin': asin, 'genres': [], 'publisher': None, 'publishedYear': '1998', 'description': 'x' * 300, 'isbn': None, 'language': 'English',
          'explicit': False, 'abridged': False, 'series': [{'id': 's', 'name': 'Star Wars Legends - X-Wing', 'sequence': '6'}]}
    it = {'id': iid, 'libraryId': R.LIB, 'relPath': rel, 'path': '/data/audiobooks/' + rel, 'mediaType': 'book', 'tags': [], 'addedAt': (time.time() - (3600 if new else 400 * 86400)) * 1000,
          'media': {'metadata': md, 'duration': 43458, 'tags': list(tags), 'audioFiles': [], 'chapters': [], 'coverPath': None}}
    orig = A.abs_update
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, old, src, *a, **kw: got.append((src, dict(up or {}))) or orig(i, k, t, up, old, src, *a, **kw)); monkeypatch.setattr(A, 'abs_session', R._FakeABS({iid: it}))
    for n, v in (('DRY_RUN', dry), ('HARDCOVER_ENABLED', True), ('GOODREADS_ENABLED', False), ('aud_prefetch', lambda i: None), ('hc_prefetch', lambda k: None), ('hc_hits1431', lambda t, f: asked.append(('one', f)) or (hits(f) if callable(hits) else list(hits))),
                 ('get_hardcover_data', lambda k, t, au, *a, **kw: asked.append(('hc', tuple(au))) or (None, 'not_found')), ('MANUAL_FIELDS', {key: user} if user else {})): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(requests.sessions.Session, 'request', R._offline)
    monkeypatch.setattr(A.time, 'sleep', lambda s: None)  # the shops' pauses
    A.process_queue([{'id': iid, '_lib': R.LIB, 'media': it['media']}], {} if new else {key: 1}, {}, {}); return {f: v for s, u in got if s == 'first_people1430' for f, v in u.items()}, asked


REL = 'Aaron Allston/Star Wars Legends - X-Wing/06 - Iron Fist {Doug Ramsdell}'


def test_book_step(monkeypatch):
    up, asked = book(monkeypatch, ['NLS BARD Program'], ['NLS BARD Program'], REL)
    assert up == {'authors': [{'name': 'Aaron Allston'}], 'narrators': ['Doug Ramsdell']} and ('hc', ('Aaron Allston',)) in asked and not any('NLS' in str(a) for a in asked)


def test_book_step_later_run(monkeypatch):  # today's book has had its first run
    assert book(monkeypatch, ['NLS BARD Program'], ['NLS BARD Program'], REL, new=False)[0] == {'authors': [{'name': 'Aaron Allston'}], 'narrators': ['Doug Ramsdell']}
    assert book(monkeypatch, ['Chris Guerrero'], ['Aaron Allston'], REL, new=False) [0] == {}


def test_book_step_locks(monkeypatch):
    assert book(monkeypatch, ['NLS BARD Program'], ['NLS BARD Program'], REL, tags=['lock_authors'])[0] == {'narrators': ['Doug Ramsdell']}
    assert book(monkeypatch, ['NLS BARD Program'], ['NLS BARD Program'], REL, user={'authors': 1, 'narrators': 1})[0] == {}


def test_book_step_other_person(monkeypatch):
    w = 'Michael Moorcock/Elric/03 - The White Wolf {Ann Reader}'; hit = [('The White Wolf', ['Michael Moorcock'])]
    up, asked = book(monkeypatch, ['Alan Moore'], ['Ann Reader'], w, 'The White Wolf', hits=hit); assert up == {'authors': [{'name': 'Michael Moorcock'}]} and [a for a in asked if a[0] == 'one'] == [('one', 'Michael Moorcock'), ('one', 'Alan Moore')]
    assert book(monkeypatch, ['Alan Moore'], ['Ann Reader'], w, 'The White Wolf')[0] == {}  # nobody confirms it
    up, asked = book(monkeypatch, ['Alan Moore'], ['Ann Reader'], w, 'The White Wolf', hits=hit, new=False); assert up == {} and not [a for a in asked if a[0] == 'one']
    hm = lambda f: hit if f == 'Michael Moorcock' else [('The White Wolf', ['Alan Moore'])]  # a book of the same title by him: the wrong file may lie there
    assert book(monkeypatch, ['Alan Moore'], ['Ann Reader'], w, 'The White Wolf', hits=hm)[0] == {}
    assert book(monkeypatch, ['Alan Moore'], ['Ann Reader'], w, 'The White Wolf', hits=lambda f: hit if f == 'Michael Moorcock' else None)[0] == {}  # the second question had no answer
    up, asked = book(monkeypatch, ['Alan Moore'], ['Ann Reader'], w, 'Watchmen', hits=hit); assert up == {} and not [a for a in asked if a[0] == 'one']  # another title and another author: another book
    assert book(monkeypatch, ['Alan Moore', 'Bo Other'], ['Ann Reader'], w, 'The White Wolf', hits=hit)[0] == {}  # the writers of an anthology


def test_read_by_the_author_with_an_asin(monkeypatch):  # Audible says who reads, {..} may be the chain's guess
    A_ = ['Aaron Allston']; assert book(monkeypatch, A_, A_, REL)[0] == {'narrators': ['Doug Ramsdell']} and book(monkeypatch, A_, A_, REL, asin='B000000001')[0] == {}
    assert book(monkeypatch, A_, ['NLS'], REL, asin='B000000001')[0] == {'narrators': ['Doug Ramsdell']}


def step(monkeypatch, wr, state=None, journal=None):
    """first_people1430 alone, not a dry run; wr = what ABS took."""
    key = 'a_1'; out = []; monkeypatch.setattr(A, 'FILLED_NARR', set())
    for n, v in (('DRY_RUN', False), ('MANUAL_FIELDS', {}), ('SOURCE_STATE', {key: {'hardcover': dict(state or {'st': 'missing', 'misses': 1}), 'file_min': 724}}), ('journal_last', lambda k, f: (journal or {}).get(f)), ('folder_narrators', lambda i: ['Doug Ramsdell'])): monkeypatch.setattr(A, n, v)
    def upd(i, k, t, up, old, src, written=None, **kw): out.append(up); written.update({f: v for f, v in up.items() if f in wr}); return bool(wr)
    monkeypatch.setattr(A, 'abs_update', upd); meta = {'title': 'Iron Fist', 'authors': [{'name': 'NLS BARD Program'}], 'narrators': ['NLS BARD Program'], 'series': []}
    return A.first_people1430('1', key, 'Iron Fist', {'relPath': REL}, meta, set(), ['NLS BARD Program']), meta, out


def test_hardcover_is_asked_in_the_same_run(monkeypatch):  # 'Hardcover not asked: missing, next check after 20 h' - it was asked for a book by 'NLS BARD Program'
    au, meta, _ = step(monkeypatch, ('authors', 'narrators')); assert au == ['Aaron Allston'] and 'hardcover' not in A.SOURCE_STATE['a_1'] and A.SOURCE_STATE['a_1']['file_min'] == 724 and A.FILLED_NARR == {'a_1'}
    step(monkeypatch, ('authors',), {'st': 'found'}); assert A.SOURCE_STATE['a_1']['hardcover'] == {'st': 'found'} and not A.FILLED_NARR


def test_nothing_goes_on_with_a_name_abs_refused(monkeypatch):  # undone by you, or no answer
    au, meta, _ = step(monkeypatch, ()); assert au == ['NLS BARD Program'] and meta['narrators'] == ['NLS BARD Program'] and A.SOURCE_STATE['a_1']['hardcover']['st'] == 'missing' and not A.FILLED_NARR


def test_your_own_choice_stays(monkeypatch):
    j = {'authors': {'source': 'applied:book-1', 'new': [{'name': 'NLS BARD Program'}]}, 'narrators': {'source': 'manual', 'new': ['NLS BARD Program']}}
    au, _, out = step(monkeypatch, ('authors', 'narrators'), journal=j); assert au == ['NLS BARD Program'] and not out


def test_hardcover_answers(monkeypatch):
    b = {'title': 'Iron Fist', 'contributions': [{'author': {'name': 'Aaron Allston'}, 'contribution': None}]}
    monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'hc_query', lambda q, v: {'search': {'results': {'hits': [{'document': b}]}}}); assert A.hc_hits1431('Iron Fist', 'x') == [('Iron Fist', ['Aaron Allston'])]
    monkeypatch.setattr(A, 'hc_query', lambda q, v: {'search': {'results': {'found': 0}}}); assert A.hc_hits1431('Iron Fist', 'x') == []
    monkeypatch.setattr(A, 'hc_query', lambda q, v: None); assert A.hc_hits1431('Iron Fist', 'x') is None and not A.online1431('Bo Other', 'Aaron Allston', 'Iron Fist')
    def down(q, v): raise requests.ConnectionError()
    monkeypatch.setattr(A, 'hc_query', down); assert A.hc_hits1431('Iron Fist', 'x') is None


def test_book_step_empty_narrator(monkeypatch):
    assert book(monkeypatch, ['Aaron Allston'], [], REL)[0] == {'narrators': ['Doug Ramsdell']}
    assert book(monkeypatch, ['Aaron Allston'], [], 'Aaron Allston/X-Wing/06 - Iron Fist')[0] == {} and book(monkeypatch, ['Aaron Allston'], [], REL.replace('Doug Ramsdell', 'Full Cast'))[0] == {}


def test_ebook_first_look(monkeypatch):
    it = {'id': 'e1', 'libraryId': 'e', 'path': "/data/ebooks/E.K. Johnston/Star Wars - Padmé/03 - Queen's Hope"}; F = lambda au, i=it: E._fields_all733("Queen's Hope", au, '2022', [('Star Wars: Padmé', '3')], i)[0].get('authors')
    monkeypatch.setattr(E, '_AUDIO_BY750', {('__folder__', E.folder_key739(it['path'])): ('a', {'media': {'metadata': {'authorName': 'E.K. Johnston', 'narratorName': 'Catherine Taber'}}})})
    assert F(['Penguin Audio']) == F(['Catherine Taber']) == ['E.K. Johnston']
    assert F(['Jim Butcher']) == ['E.K. Johnston'] and F(['E.K. Johnston']) is None and F(['Jim Butcher'], dict(it, path='/data/ebooks/E.K. Johnston/Other')) is None


def test_ebook_online(monkeypatch):
    it = {'id': 'e1', 'libraryId': 'e', 'path': '/data/ebooks/Michael Moorcock/Elric/03 - The White Wolf', 'addedAt': time.time() * 1000}; asked = []
    monkeypatch.setattr(A, 'hc_hits1431', lambda t, f: asked.append(t) or [('The White Wolf', ['Michael Moorcock'])]); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'journal_last', lambda k, f: None); monkeypatch.setattr(E, 'removed889', lambda k, n: False)
    G = lambda au, i=it, tags=(): E.folder_author1431('e_e1', {'title': 'The White Wolf', 'authors': [{'name': a} for a in au]}, i, tags)
    assert G(['Alan Moore']) == 'Michael Moorcock' and len(asked) == 1
    assert G(['Alan Moore'], dict(it, addedAt=1)) is None and G(['Michael Moorcock']) is None and G(['Alan Moore'], it, {'lock_authors'}) is None and len(asked) == 1
    assert G(['Alan Moore', 'Bo Other']) is None and E.folder_author1431('e_e1', {'title': 'Watchmen', 'authors': [{'name': 'Alan Moore'}]}, it) is None and len(asked) == 1
    s = inspect.getsource(E.hc_step); assert s.index('folder_author1431(') < s.index('file_author990(')


def test_ebook_author_you_chose(monkeypatch):
    it = {'id': 'e1', 'libraryId': 'e', 'path': '/data/ebooks/Aaron Allston/X-Wing/06 - Iron Fist', 'media': {'tags': [], 'metadata': {'title': 'Iron Fist', 'authorName': 'Penguin Audio', 'authors': [{'name': 'Penguin Audio'}], 'publishedYear': '1998', 'language': 'English'}}}; out = []
    monkeypatch.setattr(E, '_AUDIO_BY750', {}); monkeypatch.setattr(E, 'full', lambda i: json.loads(json.dumps(it))); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: out.append(up.get('authors')) or True)
    J = {}; monkeypatch.setattr(A, 'journal_last', lambda k, f: J.get(f)); go = lambda: (out.clear(), E.fields_step733('e', json.loads(json.dumps(it)), False, {}), list(out))[-1]
    assert go() == [[{'name': 'Aaron Allston'}]]
    J['authors'] = {'source': 'applied:book-1', 'new': [{'name': 'Penguin Audio'}]}; assert not any(go())
