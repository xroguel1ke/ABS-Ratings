"""F1351: an anthology whose only author is one of its contributors gets its editor (or the contributors) from Hardcover's record - only with proof.
Run: python -m pytest tests/test_f1351_anthologies.py"""
import os, sys, tempfile
import pytest
os.environ.setdefault('CONFIG_DIR', tempfile.mkdtemp()); os.environ.setdefault('DATA_DIR', tempfile.mkdtemp())
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E, anthologies as AN
E.A = A
CATS = 'Legendary editor Ellen Datlow collects forty stories about cats in this anthology.'
DARK = 'Stephen King, Kelley Armstrong, Bill Pronzini, Simon Clark, and Ramsey Campbell are the first contributors to a mind-bending new series of short-story collections. THE PRICE YOU PAY by Kelley Armstrong. WEEDS by Stephen King.'
FIVE = ['Kelley Armstrong', 'Bill Pronzini', 'Ramsey Campbell', 'Simon Clark', 'Stephen King']
C = lambda *names, role='contributor': [[n, role] for n in names]


def D(ours, cred, desc='', title='X', hd='', genres=(), main=False, page=None):
    return AN.decide([ours] if isinstance(ours, str) else ours, title, '', list(genres), desc, {'t': title, 's': '', 'd': hd, 'c': cred}, E.same_person889, main, page)


def test_the_editor():
    assert D('Stephen King', C('Ellen Datlow', role='editor'), hd=CATS) == ['Ellen Datlow']
    assert D('Seth Dickinson', C('Elizabeth Schaefer', role='editor') + C('Mark Oshiro', 'Rob Hart', 'Seth Dickinson', 'Hank Green', 'Martha Wells'), 'features contributions by bestselling authors') == ['Elizabeth Schaefer']
    assert D('A B', C('Assaf Gavron', 'Etgar Keret', role='editor') + C('A B'), 'an anthology') == ['Assaf Gavron', 'Etgar Keret']


def test_contributors_without_an_editor():
    assert D('Kelley Armstrong', C(*FIVE, role='author'), DARK) == FIVE
    assert D('Simon Clark', C(*FIVE, 'Joe Hill', role='author'), DARK) == ['Simon Clark', 'Kelley Armstrong', 'Bill Pronzini', 'Ramsey Campbell', 'Stephen King']  # five at most, ours stays in front


def test_what_stays():
    ed = lambda n: C(n, role='editor')
    assert D('J.R.R. Tolkien', C('J.R.R. Tolkien', role='author') + ed('Christopher Tolkien'), 'an anthology of tales') is None  # its author
    assert D('J.R.R. Tolkien', ed('Christopher Tolkien'), 'an anthology of his writings') is None  # Hardcover knows only the son
    assert D('H.P. Lovecraft', ed('S. T. Joshi'), 'edited by S. T. Joshi') is None  # an editor alone proves nothing
    assert D('Edgar Allan Poe', ed('Jane Doe'), 'An anthology of stories by Edgar Allan Poe.') is None and D('Edgar Allan Poe', ed('Jane Doe'), "This anthology holds Poe's best tales") is None
    assert D('Jim Butcher', ed('Jim Butcher') + ed('Kerrie Hughes') + C('Jim Butcher'), 'an anthology') is None  # he edits it himself
    assert D('Stephen King', ed('Bev Vincent'), 'An anthology. Stephen King hates to fly, and King and co-editor Bev Vincent share it') is None
    assert D('Jim Butcher', ed('Kerrie Hughes') + C('Jim Butcher'), 'an anthology', main=True) is None  # the world of his own series
    assert D('Neal Shusterman', C('Neal Shusterman', 'David Yoon', 'Jarrod Shusterman', 'Joelle Shusterman', 'Michael H. Payne', role='author'), 'stories that span the timeline, along with collaborators David Yoon and Michael H. Payne') is None
    assert D('Hamuo', C('Hamuo', 'Mo', 'Adam Haffen', 'Jason Muell', 'Piyo', role='author'), 'A gamer is summoned') is None
    assert D('Shawn Speakman', C('Tad Williams', 'Naomi Novik', 'John Gwynne', 'Terry Brooks', 'Lev Grossman'), 'an anthology with Williams, Novik and Brooks') is None  # Hardcover forgot the editor
    assert D('Miya Kazuki', C('Miya Kazuki', role='author') + ed('Kieran Redgewell') + C('Quof', role='translator'), 'short story collection') is None
    assert D(['Robert Galbraith', 'J.K. Rowling'], ed('X Y'), 'an anthology') is None and D('A B', [], CATS) is None and AN.decide(['A B'], 'X', '', [], CATS, None, E.same_person889) is None  # pen name + real name; nothing known
    assert D('A B', C('C D', 'E F', role='author') + C('A B'), 'an anthology') is None  # two others only, no editor
    assert D('A B', C(*'Ab Cd|Ef Gh|Ij Kl|Mn Op'.split('|'), role='editor'), 'an anthology') is None  # the staff of a publisher


def test_the_book_itself_as_proof():
    seen = []; p = lambda eds: seen.append(eds) or True
    assert D('Stephen King', C('Ellen Datlow', role='editor'), page=p) == ['Ellen Datlow'] and seen == [['Ellen Datlow']]
    assert D('Stephen King', C('Ellen Datlow', role='editor'), page=lambda e: False) is None
    seen.clear(); D('J.R.R. Tolkien', C('Christopher Tolkien', role='editor'), page=p); D('A B', C('C D', role='author'), page=p); D('A B', [], page=p); assert not seen


def it(iid, title, author, desc='', **kw):
    md = {'title': title, 'authorName': author, 'description': desc, 'genres': [], 'language': 'English', **kw}
    return ('E', {'id': iid, 'size': 1, 'path': f'/data/media/books/ebooks/{author}/{title}', 'media': {'tags': [], 'metadata': md}})


@pytest.fixture
def lib(monkeypatch):
    books = [it('1', 'Tails', 'Stephen King'), it('2', 'Dark Screams', 'Kelley Armstrong', DARK), it('3', 'Dune', 'Frank Herbert', 'A desert.'), it('4', 'Locked Tales', 'A B'), it('5', 'Mine Tales', 'A B'), it('6', 'Twin Tales', 'A B')]
    books[3][1]['media']['tags'] = ['lock_authors']; by = {b['id']: b for _, b in books}
    HC = {1: ('Tails', CATS, C('Ellen Datlow', role='Editor')), 2: ('Dark Screams: Volume One', '', C(*FIVE, role=None)), 3: ('Dune', '', C('Frank Herbert', role='Author'))}
    for i in (4, 5, 6): HC[i] = (by[str(i)]['media']['metadata']['title'], 'an anthology', C('Ellen Datlow', role='Editor'))
    w = type('W', (), dict(books=books, HC=HC, asked=[], wrote=[], kept={}, roles={1: ([], None)}))
    def live(q, v): w.asked.append(v['i']); return {'books': [{'id': i, 'title': HC[i][0], 'subtitle': None, 'description': HC[i][1], 'contributions': [{'contribution': r, 'author': {'name': n}} for n, r in HC[i][2]]} for i in v['i'] if i in HC]}
    def full(iid): m = by[iid]['media']; return {'media': {**m, 'metadata': {**m['metadata'], 'authors': [{'name': n} for n in E.author_list732(m['metadata']['authorName'])]}}}
    for k, v in dict(HC_CACHE={f'E_{i}': {'id': i} for i in HC}, MANUAL_FIELDS={'E_5': {'authors': {}}}, OVERRIDES={}, HARDCOVER_ENABLED=True, HC_STATE={}, DRY_RUN=False, _UNDONE_VAL={}, USER_DROPS={}, journal_last=lambda k, f: None,
                     abs_update=lambda i, k, t, up, em, src: w.wrote.append((k, [a['name'] for a in up['authors']], src)) or True).items(): monkeypatch.setattr(A, k, v)
    for k, v in dict(full=full, _hc_live855=live, answer_get855=w.kept.get, answer_put855=lambda k, d, spread=None: w.kept.__setitem__(k, d), kept_roles1351=w.roles.get, lib_series_names732=lambda l: set(), hc_twin834=lambda k, m: None,
                     _same_twin=lambda m, *a: (('A', {}), 'folder') if m['title'] == 'Twin Tales' else (None, '')).items(): monkeypatch.setattr(E, k, v)
    return w


def test_the_pass(lib, monkeypatch):
    run = lambda **k: AN.run(A, E, lib.books, False, {}); run()
    assert lib.asked == [[1, 2]]  # one request; no question for a novel, a locked book, your own value, a book whose audiobook is here
    assert lib.wrote == [('E_1', ['Ellen Datlow'], 'anthology1351'), ('E_2', FIVE, 'anthology1351')]
    run(); assert len(lib.asked) == 1 and len(lib.wrote) == 2  # settled


def test_requests_are_spread_and_no_answer_changes_nothing(lib, monkeypatch):
    monkeypatch.setattr(AN, 'PER_RUN', 1); AN.run(A, E, lib.books, False, {}); AN.run(A, E, lib.books, False, {}); assert lib.asked == [[1], [2]]
    lib.kept.clear(); lib.wrote.clear(); monkeypatch.setattr(E, '_hc_live855', lambda *a: None); AN.run(A, E, lib.books, False, {}); assert not lib.kept and not lib.wrote
    monkeypatch.setattr(A, 'HC_STATE', {'disabled': 'x'}); monkeypatch.setattr(E, '_hc_live855', lambda *a: 1 / 0); AN.run(A, E, lib.books, False, {})


def test_yours_and_another_book_stay(lib, monkeypatch):
    monkeypatch.setattr(A, 'journal_last', lambda k, f: {'source': 'undo'} if k == 'E_2' else None); lib.HC[1] = ('Whiskers in Space', *lib.HC[1][1:])
    AN.run(A, E, lib.books, False, {}); assert not lib.wrote


def test_roles_are_kept_with_every_new_answer(monkeypatch):
    kept = {}; monkeypatch.setattr(E, 'answer_get855', kept.get); monkeypatch.setattr(E, 'answer_put855', lambda k, d, spread=None: kept.__setitem__(k, d))
    monkeypatch.setattr(E, '_hc_live855', lambda q, v: {'books': [{'id': 7, 'title': 'Tails', 'contributions': [{'contribution': 'Editor', 'author': {'name': 'Ellen  Datlow'}}, {'contribution': None, 'author': {'name': 'A B'}}, None]}]})
    assert E.hc_books871([7, 8]) == ({7: ['Tails', ['A B']]}, True) and E.kept_roles1351(7) == (['A B'], [['Ellen Datlow', 'editor'], ['A B', 'author']]) and E.kept_roles1351(8) is None and E.kept_roles1351(9) is None
    k = next(x for x in kept if x.endswith(':7')); kept[k] = {'b': ['Tails', []]}; assert E.kept_roles1351(7) == ([], None) and E.hc_books871([7])[0] == {7: ['Tails', []]}  # an answer from before


def test_looks_like():
    L = AN.looks_like; assert L('Tails', '', [], '', ([], None)) and L('X', '', [], '', (['A', 'B', 'C'], None)) and L('X', '', [], '', (['A'], [['E', 'editor']])) and L('X', '', ['Anthologies'], '', None) and L('Road', 'Tales of', [], '', (['A'], None))
    assert not L('Dune', '', ['Fantasy'], '<p>A desert.</p>', (['Frank Herbert'], [['Frank Herbert', 'author']])) and not L('Dune', None, None, None, None)


def test_pages_read_once(monkeypatch):
    kept, n = {}, []; text = ['<p>Edited by <b>Ellen Datlow</b></p><p>An anthology of cats</p>']; i = it('1', 'Tails', 'Stephen King')[1]
    monkeypatch.setattr(E, 'answer_get855', kept.get); monkeypatch.setattr(E, 'answer_put855', lambda k, d, spread=None: kept.__setitem__(k, d)); monkeypatch.setattr(E, 'epub_text889', lambda x: n.append(x) or text[0])
    monkeypatch.setattr(E, 'fresh1190', lambda x: False); monkeypatch.setattr(E, 'night1190', lambda: False); assert not AN.pages(A, E, i, 'E_1', ['Ellen Datlow']) and not n
    monkeypatch.setattr(E, 'night1190', lambda: True); assert AN.pages(A, E, i, 'E_1', ['Ellen Datlow']) and AN.pages(A, E, i, 'E_1', ['Ellen Datlow']) and len(n) == 1
    text[0] = '<p>The Silmarillion</p><p>Edited by Christopher Tolkien</p>'; assert not AN.pages(A, E, i, 'E_1', ['Christopher Tolkien']) and not AN.pages(A, E, i, 'E_1', ['Christopher Tolkien']) and len(n) == 2


def test_wired_in():
    s = open(E.__file__, encoding='utf-8').read(); assert s.index('try: people_pass871([') < s.index('try: AN.run(A') < s.index('try: author_pass856([')
    import brake; assert AN.SOURCE in brake.EVERY_RUN


# ---------------------------------------------------------------- the review (2026-12-24)
def F(ours, cred, desc, sisters, title='X'): return AN.decide([ours], title, '', [], desc, {'t': title, 's': '', 'd': '', 'c': cred}, E.same_person889, False, None, sisters)


def test_the_form_of_the_other_volumes():
    ed, some = C('Elizabeth Schaefer', role='editor'), C('Mark Oshiro', 'Rob Hart', 'Michael Moreci', 'Mike Chen', 'Beth Revis', 'Seth Dickinson'); t = 'features contributions by bestselling authors'
    one, three = ['Renée Ahdieh', 'Meg Cabot', 'Pierce Brown', 'Nnedi Okorafor', 'Sabaa Tahir'], ['Olivie Blake', 'Saladin Ahmed', 'Fran Wilde', 'Mary Kenney', 'Mike Chen']
    assert F('Seth Dickinson', ed + some, t, [one, three, three]) == ['Seth Dickinson', 'Mark Oshiro', 'Rob Hart', 'Michael Moreci', 'Mike Chen']  # 'From a Certain Point of View' 2: as 1 and 3, never more names
    assert F('Seth Dickinson', ed + some, t, [one[:3], three]) == ['Seth Dickinson', 'Mark Oshiro', 'Rob Hart']
    assert F('Seth Dickinson', ed + some, t, []) == F('Seth Dickinson', ed + some, t, [['Elizabeth Schaefer'], one]) == F('Seth Dickinson', ed + some, t, [['Hank Green']]) == ['Elizabeth Schaefer']  # no form, two forms, a single name
    s = ['Shawn Speakman', 'Terry Brooks', 'Robert Jordan', 'Naomi Novik']; assert F('Mark Lawrence', C('Shawn Speakman', role='editor') + C('Jim Butcher', 'Janny Wurts', 'Mark Lawrence'), 'an anthology', [s, s]) == ['Shawn Speakman', 'Mark Lawrence', 'Jim Butcher', 'Janny Wurts']
    assert F('Kelley Armstrong', C(*FIVE, role='author'), DARK, [['A B', 'C D', 'E F']]) == FIVE[:3]
    assert F('Stephen King', C('Ellen Datlow', role='editor'), CATS, [one]) is None  # that form is wanted, but Hardcover names no contributor


def test_attacks_on_the_editor_rule():
    ed = lambda n: C(n, role='editor'); au = lambda *n: C(*n, role='author')
    for text in ('This anthology gathers the very best of Lovecraft, the master of cosmic horror.', 'In this anthology Lovecraft leads us to Arkham.', 'One of the ten greatest horror writers.', 'A short story collection.', 'An anthology of letters by Lovecraft, edited by S. T. Joshi'):
        assert D('H.P. Lovecraft', ed('S. T. Joshi'), text) is None, text  # one author's works, Hardcover knows only their editor
    assert D('Stephen King', ed('Ellen Datlow'), 'An anthology with cats by Stephen King, Joe Hill and Neil Gaiman.') == D('Stephen King', ed('Ellen Datlow'), 'An anthology with cats by Joe Hill and Stephen King.') == ['Ellen Datlow']
    assert D('Fuse', au('Fuse') + ed('Jane Doe') + C('Mitz Vah', 'A B', 'C D', 'E F'), 'an anthology') is None  # the one author, his artists and the editor
    assert D('A B', C('A B') + au('Real Author') + ed('Jane Doe'), 'an anthology') is None  # he wrote the foreword of somebody else's book
    assert D('Larry Niven', au('Larry Niven', 'Jerry Pournelle') + ed('Jane Doe') + C('C D', 'E F', 'G H', 'I J'), 'an anthology') is None  # two real authors
    assert D('Kelley Armstrong', au(*FIVE, 'John Joseph Adams'), DARK + ' Edited by John Joseph Adams.') == ['John Joseph Adams']  # an editor Hardcover lists as author
    assert D('Kelley Armstrong', au(*FIVE) + C('Jane Doe', role='editor/translator'), DARK) is None
    assert D('Zadie Smith', au('Zadie Smith') + ed('Jane Doe'), 'An anthology of essays') is None and D('Neil Clarke', ed('Neil Clarke') + C('A B', 'C D', 'E F', 'G H'), 'magazine, contributors') is None
    assert D('Frank Herbert', au('Frank Herbert'), 'Ein Roman, edited by Jane Doe, author of the anthology Sand') is None
    assert D('Etgar Keret', C('Lisa Weiss', role='herausgeberin') + C('Etgar Keret', 'A B') + C('Q R', role='übersetzer'), 'Eine Anthologie') == ['Lisa Weiss']


def test_the_pass_follows_the_other_volumes_and_keeps_another_years_volume_out(lib, monkeypatch):
    five = lambda n: ', '.join(f'{x} {n}' for x in ('Ann', 'Bob', 'Cid', 'Dan', 'Eve'))
    row = lambda i, t, a, s, l_='E', d='': (l_, it(i, t, a, d, seriesName=s)[1])
    lib.HC[1] = ('Tails', CATS, C('Ellen Datlow', role='Editor') + C('Joe Hill', 'Neil Gaiman', 'Stephen King', 'Tad Williams'))
    lib.books[0][1]['media']['metadata']['seriesName'] = 'Cats #2, Star Wars'; more = [row('8', 'Star Novel', 'Solo Man', 'Star Wars'), row('9', 'Dogs', 'A B', 'Cats')]
    audio = [row('a1', 'Tails One', five('One'), 'Cats #1', 'A'), row('a2', 'Tails', 'Stephen King', 'Cats #2', 'A')]
    AN.run(A, E, lib.books + more, False, {}, audio); assert lib.wrote[0] == ('E_1', ['Stephen King', 'Joe Hill', 'Neil Gaiman', 'Tad Williams'], 'anthology1351')  # an audiobook shows the form; the umbrella series does not
    lib.wrote.clear(); lib.kept.clear(); m = lib.books[0][1]['media']['metadata']; m.update(title='Best Tales 12', authorName='Stephen King', seriesName=''); lib.HC[1] = ('Best Tales 13', *lib.HC[1][1:]); AN.run(A, E, lib.books, False, {}); assert 'E_1' not in [w[0] for w in lib.wrote]


def test_long_texts_are_fast():
    import time
    t0 = time.time(); long_ = 'Edited By Many Fine People And Others, ' * 400 + 'Anne Mary Bell ' * 400 + 'stories by the ' * 400
    D('Stephen King', C('Ellen Datlow', role='editor') + C(*(f'N{i} M{i}' for i in range(40))), long_ + 'King'); D('Stephen King', C('Ellen Datlow', role='editor'), 'anthology King ' + long_); assert time.time() - t0 < 2
