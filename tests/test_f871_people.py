"""F871 authors against Hardcover, F872 several persons in one author entry, F873 the narrator in the file's name."""
import inspect
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A


def test_missing_authors():
    M = E.missing_authors871
    assert M(['Arthur C. Clarke'], ['Arthur C. Clarke', 'Gentry Lee'], ['Arthur C. Clarke', 'Gentry Lee']) == ['Gentry Lee']
    assert M(['Arthur C. Clarke'], ['Arthur C. Clarke', 'Gentry Lee'], ['Arthur C. Clarke']) == []                  # one source alone
    assert M(['James Trefil'], ['Neil deGrasse Tyson', 'James Trefil'], ['Tyson, Neil De Grasse', 'Trefil, James']) == ['Neil deGrasse Tyson']
    assert M(['Natalie Maher'], ['Natalie Maher', 'Thundamoo'], ['Natalie Maher', 'Thundamoo']) == []
    assert M(['Kyle Kirrin'], ['Kyle Kirrin', 'Shadow Light Press'], ['Kyle Kirrin', 'Shadow Light Press']) == []
    assert M(["Daniel O'Malley"], ['Daniel O’Malley'], ['Daniel O’Malley']) == []


def test_joined():
    S = E.split_authors872
    assert S(['Aaron Allston, Michael A. Stackpole'], ['Aaron Allston']) == ['Aaron Allston']
    assert S(['Aaron Allston, Michael A. Stackpole'], []) == ['Aaron Allston', 'Michael A. Stackpole']
    for a in ('Martin Luther King, Jr.', 'Neil deGrasse Tyson', 'King, Stephen'): assert S([a], []) is None, a


def test_file_narrator():
    N = E.file_narrator873
    assert N(['Das Parfum {Hans Korte}.m4b']) == ['Hans Korte'] and N(['X {Sean Barrett, Louise Brealey}.m4b']) == ['Sean Barrett', 'Louise Brealey']
    for n in (['02 - The Demon Spirit {NYC.HarDCorE}.m4b'], ['Carrie.m4b'], ['A {Hans Korte}.mp3', 'B {Uve Teschner}.mp3'], ['X {Various Narrators}.m4b'], []): assert N(n) is None, n


def test_pass(monkeypatch, tmp_path):
    md = lambda t, au, **k: {'title': t, 'authorName': ', '.join(au), 'seriesName': '', '_a': au, **k}
    eb = [('E', {'id': 'e1', 'media': {'metadata': md('Rama Revealed', ['Arthur C. Clarke'])}}), ('E', {'id': 'e2', 'media': {'metadata': md('CATCH-22', ['Joseph Heller'])}}), ('E', {'id': 'e3', 'media': {'metadata': md('Iron Fist', ['Aaron Allston, Michael A. Stackpole'])}})]
    au = [('L', {'id': 'a1', 'media': {'metadata': md('Das Parfum', ['Patrick Süskind'])}}), ('L', {'id': 'a2', 'media': {'metadata': md('CATCH-22', ['Joseph Heller'], narratorName='Jay O. Sanders')}})]
    its, w, store, asked = {i['id']: i for _, i in eb + au}, [], {}, []
    def full(i):
        m = its[i]['media']['metadata']; return {'media': {'tags': [], 'audioFiles': [{'metadata': {'filename': 'Das Parfum {Hans Korte}.m4b'}}], 'metadata': {**m, 'authors': [{'name': a} for a in m['_a']]}}}
    def upd(i, k, t, up, old, src):
        w.append((i, up)); m = its[i]['media']['metadata']; m.update({x: y for x, y in up.items() if x != 'authors'})
        if 'authors' in up: m['_a'] = [x['name'] for x in up['authors']]; m['authorName'] = ', '.join(m['_a'])
        return True
    def live(q, v, wait=60): asked.append(v['i']); return {'books': [{'id': 1, 'title': 'Rama Revealed', 'contributions': [{'contribution': None, 'author': {'name': 'Arthur C. Clarke'}}, {'contribution': None, 'author': {'name': 'Gentry Lee'}}, {'contribution': 'Illustrator', 'author': {'name': 'Some Body'}}]}, {'id': 2, 'title': 'Catch-22', 'contributions': []}]}
    monkeypatch.setattr(E, 'full', full); monkeypatch.setattr(A, 'abs_update', upd); monkeypatch.setattr(E, '_hc_live855', live); monkeypatch.setattr(E, 'answer_get855', store.get); monkeypatch.setattr(E, 'answer_put855', lambda k, d, spread=None: store.__setitem__(k, d))
    monkeypatch.setattr(E, 'file_authors871', lambda i: {'e1': ['Arthur C. Clarke', 'Gentry Lee'], 'e3': ['Aaron Allston']}.get(i['id'], []))
    monkeypatch.setattr(E, 'library_authors872', lambda libs: {a for i in its.values() for a in i['media']['metadata']['_a']}); monkeypatch.setattr(E, '_OPF871', {'d': None, 'new': 0, 'changed': False})
    monkeypatch.setattr(A, 'HC_CACHE', {'E_e1': {'id': 1}, 'E_e2': {'id': 2}}); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'SAME_TITLE867', {}); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False)
    for _ in range(2): E.people_pass871(eb, au, False, {})
    assert w == [('e3', {'authors': [{'name': 'Aaron Allston'}]}), ('a1', {'narrators': ['Hans Korte']}), ('a2', {'title': 'Catch-22'}), ('e2', {'title': 'Catch-22'})] and asked == [[1, 2]]
    r = A.rw_json(str(tmp_path / 'ebook_people_check871.json')); assert [x['add'] for x in r] == [['Gentry Lee']]
    assert A.guard867('L_a2', {'title': 'CATCH-22'}, {'title': 'Catch-22'}) == {}


def test_better_title():
    B = lambda o, h, f=None: E.better_title875(o, h, lambda: f)
    assert B('CATCH-22', 'Catch-22') == 'Catch-22' and B('NOS4A2', 'NOS4A2') is None and B('SPQR', 'S.P.Q.R.') is None
    assert B('Path of Daggers', 'The Path of Daggers', 'The Path of Daggers') == 'The Path of Daggers'
    assert B("Hitchhiker's Guide to the Galaxy", 'The Hitchhiker’s Guide To The Galaxy', "The Hitchhiker's Guide to the Galaxy") == "The Hitchhiker's Guide to the Galaxy"
    assert B('First King of Shannara', 'The First King Of Shannara', None) is None and B('Ashes of Prospero', 'The Ashes of Prospero', 'ASHES OF PROSPERO') is None
    assert B('The Adventure of Christmas Pudding', 'The Adventure of the Christmas Pudding', 'The Adventure of the Christmas Pudding') == 'The Adventure of the Christmas Pudding'
    assert B('She is the Darkness', 'She Is the Darkness') == 'She Is the Darkness' and B('The Colour of Magic', 'The Colour Of Magic') is None
    assert B('The Peripheral', 'Peripheral', 'Peripheral') is None and B('Path of Daggers', 'Another Book', 'Another Book') is None


def test_own_number(monkeypatch):
    monkeypatch.setattr(A, 'SERIES_ALIASES', {'L': {'A Hercule Poirot Mystery': 'Hercule Poirot'}})
    ser = [{'name': 'A Hercule Poirot Mystery', 'part': '23'}, {'name': 'Hercule Poirot (Radio, TV)', 'part': '24'}]
    assert A.own_number876(ser, 'L', {'name': 'Hercule Poirot', 'sequence': '23'}) and not A.own_number876(ser, 'L', {'name': 'Hercule Poirot', 'sequence': '24'})
    assert not A.own_number876([{'name': 'Fractalverse', 'part': '2'}], 'L', {'name': 'Fractalverse', 'sequence': '0.5'}) and not A.own_number876(None, 'L', {'name': 'X', 'sequence': '1'})


def test_year_pair():
    r = lambda k, au, t, y, q, s='Chrysalis': (k, au, t, 'RinoZ', y, [(s, q)])
    P = lambda *x: {k: v[0] for k, v in E.year_pair_plan877(list(x)).items()}
    assert P(r('a1', 1, 'One', '2004', '1'), r('e1', 0, 'One', '2022', '1'), r('a2', 1, 'Two', '2022', '2'), r('e2', 0, 'Two', '2022', '2')) == {'a1': '2022'}
    assert P(r('a3', 1, 'Three', '2004', '3'), r('e3', 0, 'Three', '2012', '3'), r('a2', 1, 'Two', '2003', '2'), r('a4', 1, 'Four', '2005', '4')) == {'e3': '2004'}
    assert P(r('a1', 1, 'Rise', '2022', '1'), r('e1', 0, 'Rise', '2018', '1'), r('a2', 1, 'Two', '2018', '2'), r('e2', 0, 'Two', '2018', '2')) == {}  # one side, 4 years
    assert P(r('a1', 1, 'One', '2004', '1'), r('a2', 1, 'Two', '2022', '2'), r('e2', 0, 'Two', '2022', '2')) == {}  # no other edition


def test_year_pair_guard(monkeypatch):
    monkeypatch.setattr(A, 'YEAR_PAIR877', {'k': {'y': '2022', 'bad': '2004'}})
    assert A.guard867('k', {'publishedYear': '2004'}, {'publishedYear': '2022'}) == {} and A.guard867('k', {'publishedYear': '2021'}, {'publishedYear': '2022'}) == {'publishedYear': '2021'}
    assert A.guard867('k', {'publishedYear': '2004'}, {'publishedYear': '2010'}) == {'publishedYear': '2004'}


def test_cover_after_match():
    s = inspect.getsource(E.run_task); a = s.index("res = hc_step(lid, it['id'], st)")
    assert s.index('iv_ok = isbn_pub_step755') < s.index('cover_step742(lid, it, dry, st)') and a < s.index('cover_step742(lid, it, dry, st)')


def test_clean_title():
    C = lambda t, ser, folder='', hc='', file='', au=('X Y',), others=0, slug='': E.clean_title879(t, ser, list(au), folder, hc, lambda: file, 'English', others, slug)
    assert C('X-Wing 09: Starfighters Of Adumar', [('X-Wing', '9')], 'Starfighters of Adumar', 'Starfighters of Adumar') == 'Starfighters of Adumar'
    assert C('Tom Clancy Code of Honor', [('Jack Ryan', '20')], '', 'Code of Honor') == 'Code of Honor' and C('Tom Clancy Rules of Engagement', [('A Jack Ryan Novel', '27')]) == 'Rules of Engagement'
    assert C("The Dragon's Blade", [("Dragon's Blade", '3')], file="The Dragon's Blade: The Last Guardian", slug='the-last-guardian-2018') == 'The Last Guardian'
    assert C("The Dragon's Blade", [("Dragon's Blade", '3')], file="The Dragon's Blade: The Last Guardian") is None
    assert C('Rise of the Devourer 5 Death Valley', [('Rise of the Devourer', '5')]) == 'Death Valley' and C('Rise of the Devourer 4 Death Valley', [('Rise of the Devourer', '5')]) is None
    assert C('The Mad God, The Grand Game 10', [('The Grand Game', '10')]) == 'The Mad God' and C('The Grand Game, Book 1', [('The Grand Game', '1')]) is None
    assert C('Arcane Kingdom Online: The Fallen City (A LitRPG Adventure, Book 3)', [('Arcane Kingdom Online', '3')]) == 'The Fallen City'
    assert C('Legend of the Arch Magus Adamantite', [('Legend of the Arch Magus', '14')], hc='Legend of the Arch Magus: Adamantite', others=5) == 'Adamantite'
    assert C('The Maze Runner Files', [('The Maze Runner', '6')], hc='The Maze Runner Files', others=5) is None
    assert C('The Massacre of Mankind: Sequel to The War of the Worlds', [('The War of the Worlds', '2')]) == 'The Massacre of Mankind'
    assert C('Die Zwerge 01', []) == 'Die Zwerge 1' and C('the Bacta War', [], hc='The Bacta War') == 'The Bacta War' and C('your name.', [], hc='Your Name.') is None
    assert C("Curtain: Poirot's Last Case", [('Hercule Poirot', '39')], "Curtain - Poirot's Last Case", 'Curtain') is None and C('Black Summoner: Volume 9', [('Black Summoner', '9')], '', 'Black Summoner') is None


def test_clean_title_guard(monkeypatch):
    monkeypatch.setattr(A, 'CLEAN_TITLE879', {'k': {'t': 'The Mad God', 'b': 'The Mad God, The Grand Game 10'}})
    assert A.guard867('k', {'title': 'The Mad God, The Grand Game 10'}, {'title': 'The Mad God'}) == {} and A.guard867('k', {'title': 'Other'}, {'title': 'The Mad God'}) == {'title': 'Other'}


def test_numbers():
    B = 'Ascendance of a Bookworm'; b = [(f'p{i}', f'{B}: Part 1, Volume {i}', str(i), '', [(B, f'1.{i}')]) for i in (1, 2, 3)]
    P = lambda rows: {k: v[1] for k, v in E.number_plan880(rows).items()}
    assert P(b + [('p4', 'Four', '4', '', [(B, '4')]), ('p5', 'Five', '5', '', [(B, '5')])]) == {'p1': '1', 'p2': '2', 'p3': '3'}
    assert P(b + [('p4', 'Four', '4', '', [(B, '2.1')]), ('p5', 'Five', '5', '', [(B, '2.2')])]) == {}  # the whole series counts like that
    k = ('k', 'Elfenkönigin', '5', '5.0', [('Die Elfen', '4')]); l = ('l', 'Elfenlied', '4', '', [('Die Elfen', '4')])
    assert P([k, l]) == {'k': '5'} and P([k]) == {} and P([k, l, ('m', 'Drachenelfen', '5', '', [('Die Elfen', '5')])]) == {}
    R = 'The Lord of the Rings'; v = [('f', 'The Fellowship of the Ring', '1', '1', [(R, '1')]), ('t', 'The Two Towers', '2', '2', [(R, '2')]), ('r', 'The Return of the King', '3', '3', [(R, '3')])]
    assert P(v + [('a', R, '1', '1-3', [(R, '1')])]) == {'a': None} and P(v[1:] + [('a', R, '1', '1-3', [(R, '1')])]) == {}
    assert P(v + [('a', R, '1', '', [(R, '1')])]) == {}  # nobody says it is a collected edition: 'Die Zwerge' #1 beside 'The Dwarves' #1 is a single volume
    F = 'First Law World'; w = [('b', 'The Blade Itself', '1', '', [(F, '1')]), ('c', 'Before They Are Hanged', '2', '', [(F, '2')]), ('d', 'Last Argument of Kings', '3', '', [(F, '3')])]
    assert P(w + [('a', 'Collected Joe Abercrombie', '1', '1-6', [(F, '1')])]) == {'a': None}


def test_number_guard(monkeypatch):
    monkeypatch.setattr(A, 'NUMBER880', {'k': {'n': 'Die Elfen', 'q': '5', 'bad': '4'}}); s = lambda q: [{'name': 'Die Elfen', 'sequence': q}]
    assert A.guard867('k', {'series': s('4')}, {'series': s('5')}) == {} and A.guard867('k', {'series': s('6')}, {'series': s('5')}) == {'series': s('6')}
    assert A.guard867('k', {'series': s('4') + [{'name': 'X', 'sequence': '1'}]}, {'series': s('5')}) == {'series': s('5') + [{'name': 'X', 'sequence': '1'}]}


def _stock(monkeypatch, tmp_path, books):
    """books: {id: (library, title, authors, seriesName, year, path)} -> (list, writes); the real abs_update guard, no other source."""
    its = {i: {'id': i, 'path': b[5], 'media': {'tags': [], 'metadata': {'title': b[1], 'authorName': ', '.join(b[2]), 'seriesName': b[3], 'publishedYear': b[4], 'language': 'English'}}} for i, b in books.items()}; w = []
    def full(i):
        m = its[i]['media']['metadata']; return {'media': {'tags': its[i]['media']['tags'], 'metadata': {**m, 'authors': [{'name': a} for a in books[i][2]], 'series': [{'name': n, 'sequence': q or None} for n, q in A.split_series_name(m['seriesName'], None)]}}}
    def upd(i, k, t, up, old, src):
        up = up if src in ('number880', 'clean_title879', 'year_pair877') else A.guard867(k, up, old, t)
        if up: w.append((i, up)); m = its[i]['media']['metadata']; m.update({x: y for x, y in up.items() if x != 'series'}); m['seriesName'] = ', '.join(x['name'] + (f" #{x['sequence']}" if x['sequence'] else '') for x in up['series']) if 'series' in up else m['seriesName']
        return True
    for n in ('NUMBER880', 'CLEAN_TITLE879', 'YEAR_PAIR877', 'SAME_TITLE867', 'MANUAL_FIELDS', 'RESULTS', 'HC_CACHE', '_UNDONE_VAL'): monkeypatch.setattr(A, n, {})
    monkeypatch.setattr(E, 'full', full); monkeypatch.setattr(A, 'abs_update', upd); monkeypatch.setattr(A, 'journal_last', lambda *a: None); monkeypatch.setattr(A, 'user_year666', lambda *a: False)
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'LIBRARY_IDS', ['L']); monkeypatch.setattr(E, 'lib_series_names732', lambda l: None)
    monkeypatch.setattr(E, '_OPF871', {'d': None, 'new': 0, 'changed': False}); monkeypatch.setattr(E, 'read_opf731', lambda i: '')
    return [(b[0], its[i]) for i, b in books.items()], w


def test_cleaned_title_fits_its_series_folder():
    p = '/data/media/books/ebooks/Jakob Tanner/Arcane Kingdom Online/03 - Arcane Kingdom Online'
    M = lambda t, s, a='Jakob Tanner', path=p: E.folder_mismatch({'path': path, 'media': {'metadata': {'title': t, 'seriesName': s, 'authorName': a}}})
    assert M('The Fallen City', 'Arcane Kingdom Online #3') == ''            # the OPF repair wiped year, genres and text of the cleaned book
    for x in (('The Fallen City', 'Arcane Kingdom Online #2'), ('The Fallen City', ''), ('The Fallen City', 'Arcane Kingdom Online #3', 'Some Body'), ('Season of Storms', 'The Witcher #3')): assert M(*x), x


def test_clean_title_keeps_the_volume():
    C = lambda t, ser, folder, hc: E.clean_title879(t, ser, ['X Y'], folder, hc, lambda: '', 'English')
    assert C('Blessed Time 2', [('Blessed Time', '2')], 'Blessed Time', 'Blessed Time') is None                          # only the series name would stay
    assert C('Dark Road 4', [('X', '2')], 'Dark Road', 'Dark Road') is None                                              # not this volume's number
    assert C('The Way of Kings Part II', [('X', '1')], 'The Way of Kings', 'The Way of Kings') is None
    assert C('Rivers of London (Midnight Riot)', [('Rivers of London', '1')], 'Rivers of London', 'Rivers of London') == 'Rivers of London'


def test_clean_title_pass(monkeypatch, tmp_path):
    p = '/x/ebooks/M S/Arch/%s'; b, w = _stock(monkeypatch, tmp_path, {
        'a': ('E', 'Arch Magus 5 Storm', ['M S'], 'Arch Magus #5', '2020', p % '05 - x'), 'b': ('E', 'Storm', ['M S'], 'Arch Magus #7', '2020', p % '07 - y'),  # two volumes would have one title
        'c': ('E', 'Arch Magus 8 Rain', ['M S'], 'Arch Magus #8', '2020', p % '08 - z'), 'g': ('E', 'Genghis: Birth of an Empire', ['C I'], 'Conqueror #1', '2007', '/x/ebooks/C I/Conqueror/01 - Genghis')})
    A.HC_CACHE['E_g'] = {'id': 1, 't': 'Genghis'}; A.SAME_TITLE867['E_g'] = {'t': 'Genghis: Birth of an Empire', 'b': 'Genghis', 's': 'Birth of an Empire'}
    for _ in range(2): E.clean_titles_pass879(b, False, {})
    assert w == [('c', {'title': 'Rain'})] and A.rw_json(str(tmp_path / 'clean_title879.json')) == {'E_c': {'t': 'Rain', 'b': 'Arch Magus 8 Rain'}}
    b[2][1]['media']['tags'] = ['lock_title']; b[2][1]['media']['metadata']['title'] = 'Arch Magus 8 Rain'; E.clean_titles_pass879(b, False, {}); assert len(w) == 1


def test_clean_title_guard_between(monkeypatch):
    monkeypatch.setattr(A, 'CLEAN_TITLE879', {'k': {'t': 'The Fallen City', 'b': 'Arcane Kingdom Online: The Fallen City (A LitRPG Adventure, Book 3)'}, 'b': {'t': 'The Bacta War', 'b': 'the Bacta War'}})
    G = lambda k, t, o: A.guard867(k, {'title': t}, {'title': o})
    assert G('k', 'Arcane Kingdom Online: The Fallen City', 'The Fallen City') == {} and G('k', 'The Fallen City of Rome', 'The Fallen City') and G('k', 'the fallen city', 'The Fallen City')
    assert G('b', 'the Bacta War', 'The Bacta War') == {} and G('b', 'The Bacta War', 'the Bacta War') == {'title': 'The Bacta War'}


def test_number_pass_keeps_entry(monkeypatch, tmp_path):
    R = 'The Lord of the Rings'; n = lambda i, t, q: ('E', t, ['J. R. R. Tolkien'], f'{R} #{q}', '1954', f'/x/ebooks/T/{R}/0{q} - {t}')
    b, w = _stock(monkeypatch, tmp_path, {'a': n('a', R, 1), 'f': n('f', 'The Fellowship of the Ring', 1), 't': n('t', 'The Two Towers', 2), 'r': n('r', 'The Return of the King', 3)})
    A.HC_CACHE['E_a'] = {'id': 9}; kept = {E.key863(9): {'b': [R, f'{R} #1-3']}}; monkeypatch.setattr(E, 'answer_get855', kept.get)
    E.number_pass880(b, False, {}); assert w == [('a', {'series': [{'name': R, 'sequence': None}]})]
    kept.clear(); E.number_pass880(b, False, {})                                  # Hardcover's answer has expired: the entry stays, the guard with it
    assert len(w) == 1 and A.NUMBER880['E_a'] == {'n': R, 'q': None, 'bad': '1'} == A.rw_json(str(tmp_path / 'number880.json'))['E_a']
    assert A.guard867('E_a', {'series': [{'name': R, 'sequence': '1.0'}]}, {'series': [{'name': R, 'sequence': None}]}) == {}


def test_year_pass_does_not_turn_back(monkeypatch, tmp_path):
    s = lambda l, t, y, q: (l, t, ['RinoZ'], f'Chrysalis #{q}', y, f'/x/{l}/{q}'); b, w = _stock(monkeypatch, tmp_path, {'a1': s('L', 'One', '2004', 1), 'e1': s('E', 'One', '2022', 1), 'a2': s('L', 'Two', '2022', 2), 'e2': s('E', 'Two', '2022', 2)})
    b[0][1]['media']['duration'] = b[2][1]['media']['duration'] = 9
    st = {}; [E.year_pair_pass877(b, True, st) for _ in range(2)]; assert st == {'year_pair': 1} and not w and not list(tmp_path.iterdir()); A.YEAR_PAIR877.clear()  # a dry run plans it once and writes nothing
    for _ in range(2): E.year_pair_pass877(b, False, {})
    assert w == [('a1', {'publishedYear': '2022'})]
    b[1][1]['media']['metadata']['publishedYear'] = b[2][1]['media']['metadata']['publishedYear'] = b[3][1]['media']['metadata']['publishedYear'] = '2004'; E.year_pair_pass877(b, False, {}); assert len(w) == 1


def test_joined_without_comma():
    K = {'Wolfe Locke', 'Mike Caliban', 'Emily St. John Mandel'}
    assert E.split_authors872(['Wolfe Locke Mike Caliban'], ['Wolfe Locke Mike Caliban'], K) == ['Wolfe Locke', 'Mike Caliban']
    assert E.split_authors872(['Wolfe Locke Mike Caliban'], [], {'Wolfe Locke'}) is None and E.split_authors872(['Emily St. John Mandel'], [], K) is None


def test_file_kept(monkeypatch, tmp_path):
    x = '<dc:title>Rama Revealed</dc:title><dc:creator>Arthur C. Clarke &amp; Gentry Lee</dc:creator>'; asked, ans = [], {'a': x}; now = [1e9]
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(E, '_OPF871', {'d': None, 'new': 0, 'changed': False}); monkeypatch.setattr(E.time, 'time', lambda: now[0])
    monkeypatch.setattr(E, 'read_opf731', lambda i: asked.append(i) or ans.get(i, '')); it = lambda i, s=1: {'id': i, 'size': s, 'mtimeMs': 1}
    for _ in range(3): assert E.file_authors871(it('a')) == ['Arthur C. Clarke', 'Gentry Lee'] and E.file_authors871(it('b')) is None; E.save_opf871(False)
    assert asked == ['a', 'b']                                                     # an unread file is no 'names nobody' and is not asked again in every run
    for _ in range(2): now[0] += 90000; r = E.file_authors871(it('b'))
    assert r == [] and asked == ['a', 'b', 'b', 'b']; E.file_authors871(it('b')); assert len(asked) == 4
    E.file_authors871(it('a', 2)); assert asked[-1] == 'a' and len(asked) == 5      # another file
    monkeypatch.setattr(E, 'OPF_MAX871', 0); assert E.file_authors871(it('c')) is None and len(asked) == 5
    E.save_opf871(True); assert set(A.rw_json(str(tmp_path / 'ebook_opf871.json'))) == {'a', 'b'}


def test_narrator_is_a_person():
    for n in ('X {Unabridged Edition}.m4b', 'X {Audio Book}.m4b', 'X {Retail Version}.m4b'): assert E.file_narrator873([n]) is None, n


def test_own_passes_are_not_guarded():
    s = inspect.getsource(A.abs_update); i = s.index('guard867(key'); assert all(x in s[:i] for x in ('title_spelling875', 'clean_title879', 'number880', 'year_pair877'))


def test_year_pair_before_the_twin_step():
    s = inspect.getsource(E.run_task); assert s.index('year_pair_pass877([*audio.values(), *all_]') < s.index('twin_step(lid, it, audio') < s.rindex('year_pair_pass877(')


def test_titles_open_their_files_first():
    s = inspect.getsource(E.people_pass871); assert s.index('better_title875(t, t_') < s.index('for l_, it, t, au_, ours in same_') < s.index('own = file_authors871(it); add')
