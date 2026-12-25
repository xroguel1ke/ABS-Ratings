"""F1190: a further author named by the e-book's own file and carried by two other volumes of the series ('White Wasteland': Jeff Kirkham + Jason Ross; Hardcover knows one)."""
import time
import pytest
import abs_ratings as A
import ebook_meta as E
E.A = A
from test_f924_main_fields import AU, EB, lib  # noqa: F401 (the small library)
from test_f1105_new_ebook_complete import task  # noqa: F401 (one e-book task over it)

K, R, G = 'Jeff Kirkham', 'Jason Ross', 'Beatrix Grinn'
STACKED = '<h1>Title Page</h1><h2>Jeff Kirkham</h2><h2>Jason Ross</h2>'
WHITE = STACKED + '<p>Copyright</p><p>by Jeff Kirkham, Fmr. Army Green Beret</p><p>&amp; Jason Ross</p><p>Chapter 1</p>'


def opf(title, *names, role='aut'):
    c = lambda n: n if n.startswith('<') else f'<dc:creator opf:role="{role}">{n}</dc:creator>'
    return f'<dc:title>{title}</dc:title>' + ''.join(map(c, names))


@pytest.fixture
def files(lib, monkeypatch):  # noqa: F811
    """lib.file(id, opf, first pages) and lib.go2() = the pass over the stock -> [(key, authors)]; lib.read = what was opened."""
    texts, lib.read, lib.hc = {}, [], {}
    monkeypatch.setattr(A, 'ONLY1105', None); monkeypatch.setattr(A, 'ROLE_NAMES', set()); monkeypatch.setattr(A, 'HARDCOVER_ENABLED', False); monkeypatch.setattr(A, 'USER_DROPS', {}); monkeypatch.setattr(A, 'OVERRIDES', {}); monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', [EB])
    monkeypatch.setattr(E, '_OPF871', {'d': None, 'new': 0, 'changed': False}); monkeypatch.setattr(E, '_CTX759', {}); monkeypatch.setattr(E, '_AUDIO_BY750', {})
    monkeypatch.setattr(E, 'read_opf731', lambda i: lib.read.append(('opf', i)) or texts.get(i, ('', ''))[0]); monkeypatch.setattr(E, 'epub_text889', lambda i: lib.read.append(('page', i)) or texts.get(i, ('', None))[1])
    monkeypatch.setattr(E, 'library_authors872', lambda x: set()); monkeypatch.setattr(E, 'hc_books871', lambda ids: ({i: lib.hc[i] for i in ids if i in lib.hc}, True))
    monkeypatch.setattr(E, 'night1190', lambda: lib.night); monkeypatch.setattr(E, 'MAX1820', 0); lib.night = False; real = lib.add  # by day; every book of the small library is new
    def add(l_, i_, *a, **k): key = real(l_, i_, *a, **k); lib.its[i_]['addedAt'] = int(time.time() * 1000); return key
    lib.add = add
    save = E.save_opf871
    def kept(dry, keep=None):  # as in a real run, although the small library runs dry
        monkeypatch.setattr(A, 'DRY_RUN', False); save(dry, keep); monkeypatch.setattr(A, 'DRY_RUN', True)
    monkeypatch.setattr(E, 'save_opf871', kept)
    lib.file = lambda i, o, page='': texts.__setitem__(i, (o, page))
    def go2():
        lib.out.clear(); lib.read.clear(); E._AUDIO_BY750.clear(); E._AUDIO_BY750.update(E.audio_index1092({x['path']: (l_, x) for l_, x in lib.list(AU)}))
        E.people_pass871(lib.list(EB), lib.list(AU), False, {}); return [(k, v) for k, f, v in lib.out if f == 'authors']
    lib.go2 = go2; return lib


def black_autumn(lib, title='White Wasteland', au=(K,), names=(K, R), page=WHITE, n=2, series='BA'):
    for i in range(n): lib.add(EB, f's{i}', ['Black Autumn', 'Travelers', 'Conquistadors'][i], [K, R], [(series, str(i + 1))])
    k = lib.add(EB, 'w', title, list(au), [(series, '5')]); lib.file('w', opf(title, *names), page); return k


def test_the_real_case_and_a_second_run(files):
    k = black_autumn(files); assert files.go2() == [(k, [K, R])] and files.read == [('opf', 'w'), ('page', 'w')] and A.CO_AUTHORS889[k]['a'] == [R]
    assert files.go2() == [] and files.read == []
    # what comes with the first author only does not take him off again (twin, Audible, fields step)
    for src in ('audible_meta', 'ebook_twin725', 'ebook_fields733', 'ebook_authors826', 'file_author990'):
        A.abs_update('w', k, 'White Wasteland', {'authors': [{'name': K}]}, files.md(k), src); assert [a['name'] for a in files.md(k)['authors']] == [K, R], src


def test_hardcover_knows_only_one(files):
    k = black_autumn(files); A.HC_CACHE[k] = {'id': 7}; files.hc[7] = ['White Wasteland', [K]]; assert files.go2() == [(k, [K, R])]
    files.its.clear(); A.CO_AUTHORS889.clear(); E._OPF871['d'] = None; k = black_autumn(files); files.hc[7] = ['White Wasteland', [K, R, 'A B', 'C D', 'E F']]; A.HC_CACHE[k] = {'id': 7}
    assert files.go2() == []  # an anthology at Hardcover


def test_two_other_titles_are_needed_with_one_of_ours(files):
    black_autumn(files, n=1); files.add(AU, 'x', 'Black Autumn', [K, R], [('BA', '1')]); assert files.go2() == [] and files.read == []  # audiobook and e-book of one title are one
    files.add(AU, 'y', 'Travelers', [K, R], [('BA', '2')]); assert files.go2() == [('%s_w' % EB, [K, R])]  # an audiobook's volume counts
    files.its.clear(); black_autumn(files, au=('Somebody Else',), names=('Somebody Else', R)); assert files.go2() == []  # never together with this author


@pytest.mark.parametrize('title, ours, x, names, page', [
    ('Skyward', 'Brandon Sanderson', 'Janci Patterson', ['Brandon Sanderson'], '<p>Skyward</p><p>Brandon Sanderson</p>'),
    ('Starsight', 'Brandon Sanderson', 'Janci Patterson', ['Brandon Sanderson'], ''),
    ('Cytonic', 'Brandon Sanderson', 'Janci Patterson', ['Brandon Sanderson'], ''),
    ('Defiant', 'Brandon Sanderson', 'Janci Patterson', ['Brandon Sanderson'], '<p>Brandon Sanderson</p><p>Defiant</p><p>with Janci Patterson</p><p>Skyward Flight</p>'),
    ('Defiant', 'Brandon Sanderson', 'Janci Patterson', ['Brandon Sanderson', 'Janci Patterson'], '<p>Books by Brandon Sanderson</p><p>Defiant</p><p>with Janci Patterson</p><p>Skyward Flight</p>'),
    ('Rendezvous with Rama', 'Arthur C. Clarke', 'Gentry Lee', ['Clarke, Arthur C.'], ''),
    ('Rendezvous with Rama', 'Arthur C. Clarke', 'Gentry Lee', ['Clarke, Arthur C.', 'Lee, Gentry'], '<p>Rendezvous with Rama</p><p>Arthur C. Clarke</p>'),
    ("Gwendy's Magic Feather", 'Richard Chizmar', 'Stephen King', ['Richard Chizmar'], "<p>GWENDY'S BUTTON BOX BY STEPHEN KING AND RICHARD CHIZMAR</p>"),
    ("Gwendy's Magic Feather", 'Richard Chizmar', 'Stephen King', ['Richard Chizmar', 'Stephen King'], '<p>Richard Chizmar</p><p>Foreword</p><p>by Stephen King</p>'),
    ("Gwendy's Magic Feather", 'Richard Chizmar', 'Stephen King', ['Richard Chizmar', 'Stephen King'], "<p>GWENDY'S BUTTON BOX BY STEPHEN KING AND RICHARD CHIZMAR</p><head><title>Foreword</title></head><body><section><h2>HOW GWENDY ESCAPED OBLIVION</h2><p>by Stephen King</p><p>Writing</p>"),
    ('Apocalypse Tamer 4', 'Maxime J. Durand', 'Void Herald', ['Maxime J. Durand'], ''),
    ('Apocalypse Tamer 4', 'Maxime J. Durand', 'Void Herald', ['Maxime J. Durand', 'Void Herald'], '<p>Maxime J. Durand (Void Herald)</p>'),
    ('Apocalypse Tamer 4', 'Maxime J. Durand', 'Void Herald', ['Maxime J. Durand', 'Void Herald'], '<p>Maxime J. Durand</p><p>Void Herald</p>'),
    ('Apocalypse Tamer 4', 'Maxime J. Durand', 'Void Herald', ['Maxime J. Durand', 'Void Herald'], '<img src="1.jpg"/>'),
    ('Re-Roll', 'Robyn Wideman', 'Waldo Rodriguez', ['Robyn Wideman'], ''),
    ('Dragonsblood', 'Todd McCaffrey', 'Anne McCaffrey', ['Anne McCaffrey', 'Todd McCaffrey'], '<p>TODD McCAFFREY</p><p>BALLANTINE</p><p>INTRODUCTION</p><p>Anne McCaffrey</p>'),
    ('Commander-in-Chief', 'Mark Greaney', 'Tom Clancy', ['Mark Greaney', 'Tom Clancy'], '<p>Tom Clancy Full Force and Effect (by Mark Greaney)</p><p>Tom Clancy Under Fire (by Grant Blackwood)</p>')])
def test_counter_cases(files, title, ours, x, names, page):
    for i in range(3): files.add(EB, f's{i}', f'Volume{"abc"[i]} of it', [ours, x], [('S', f'2.{i + 1}')])
    files.add(EB, 'w', title, [ours], [('S', '4')]); files.file('w', opf(title, *names), page)
    if title in ('Dragonsblood', 'Commander-in-Chief', "Gwendy's Magic Feather"): files.add(EB, 'own', 'A Book of His Own', [x])  # no pen name: the title page alone decides
    assert files.go2() == []


def test_honor_road_and_unfettered(files):
    k = black_autumn(files, 'Honor Road', (R, 'Adam Fullman'), (R, 'Adam Fullman'), '<p>Also by Jason Ross, Adam Fullman &amp; Jeff Kirkham</p>'); assert files.go2() == []
    files.file('w', opf('Honor Road', R, 'Adam Fullman', K), '<p>Title Page</p><p>Jason Ross</p><p>Adam Fullman</p><p>Also by Jason Ross, Adam Fullman &amp; Jeff Kirkham</p>'); E._OPF871['d'] = None
    (A.rw_json(E.os.path.join(A.SCRIPT_DIR, E.OPF_FILE871), {})); assert files.go2() == []
    files.its.clear(); many = ['Shawn Speakman', 'Terry Brooks', 'Naomi Novik', 'Peter Brett', 'Robert Jordan']
    for i in range(3): files.add(EB, f's{i}', f'Tales {"abc"[i]}', many, [('U', str(i + 1))])
    files.add(EB, 'w', 'Unfettered', many[:1], [('U', '9')]); files.file('w', opf('Unfettered', *many), 'Shawn Speakman and Terry Brooks'); assert files.go2() == [] and files.read == []


def test_roles_in_the_file_and_the_record_of_another_volume(files):
    for role in ('trl', 'ill', 'edt', 'aui', 'pbl'):
        files.its.clear(); E._OPF871['d'] = None; A.rw_json(E.os.path.join(A.SCRIPT_DIR, E.OPF_FILE871), {})
        black_autumn(files, names=(K, f'<dc:creator opf:role="{role}">{R}</dc:creator>')); assert files.go2() == [], role
    E._OPF871['d'] = None; A.rw_json(E.os.path.join(A.SCRIPT_DIR, E.OPF_FILE871), {}); files.file('w', opf('Travelers', K, R), WHITE); assert files.go2() == []  # volume 2's file
    E._OPF871['d'] = None; A.rw_json(E.os.path.join(A.SCRIPT_DIR, E.OPF_FILE871), {}); files.file('w', opf('White Wasteland: A Thriller', f'<dc:creator>{K}</dc:creator>', f'<dc:creator>{R}</dc:creator>'), WHITE); assert files.go2()  # no role = author


def test_your_decisions(files, monkeypatch):
    k = black_autumn(files); monkeypatch.setattr(A, 'USER_DROPS', {k: {'authors': [R]}}); assert files.go2() == [] and files.read == []
    monkeypatch.setattr(A, 'USER_DROPS', {}); monkeypatch.setattr(A, 'MANUAL_FIELDS', {k: {'authors': {'value': K}}}); assert files.go2() == []
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); files.its['w']['media']['tags'] = ['lock_authors']; assert files.go2() == []
    files.its['w']['media']['tags'] = []; monkeypatch.setattr(A, 'ROLE_NAMES', {R}); assert files.go2() == []  # an illustrator elsewhere: the library task would take him off again


def test_hardcovers_role_for_this_very_book(files, monkeypatch):
    k = black_autumn(files); A.HC_CACHE[k] = {'id': 7}; files.hc[7] = ['White Wasteland', [K]]; monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'HC_STATE', {}); monkeypatch.setattr(A, 'DRY_RUN', False)
    who = lambda r: {'contributions': [{'contribution': None, 'author': {'name': K}}, {'contribution': r, 'author': {'name': R}}]}
    monkeypatch.setattr(E, 'hc_book759', lambda i: files.read.append(('hc', i)) or who('Illustrator')); assert files.go2() == [] and ('hc', 7) in files.read and files.go2() == [] and files.read == []  # asked once


def pair(lib, eb, au):
    for i, t in ((1, 'Resistance'), (2, 'Magic Two')):
        for l_ in (EB, AU): lib.add(l_, f'{l_}{i}', t, ['B.T. Narro', G], [('RAM', str(i))], folder=f'N/RAM/{i} - {t}')
    lib.file('e4', opf('Resistance Four', 'B.T. Narro', G), '<h1>Resistance Four</h1><p>By B.T. Narro and Beatrix Grinn</p><p>COVER BY BEATRIX GRINN</p>')
    return lib.add(EB, 'e4', 'Resistance Four', eb, [('RAM', '4')], folder='N/RAM/4 - Resistance Four'), lib.add(AU, 'a4', 'Resistance Four', au, [('RAM', '4')], folder='N/RAM/4 - Resistance Four')


def test_both_editions_together(files):
    N = 'B.T. Narro'; e, a = pair(files, [N], [N]); assert files.go2() == [(a, [N, G]), (e, [N, G])] and set(A.CO_AUTHORS889) == {e, a} and files.go2() == []
    files.its.clear(); A.CO_AUTHORS889.clear(); e, a = pair(files, [N, G], [N]); assert files.go2() == [(a, [N, G])] and files.go2() == []  # the chain wrote both into the e-book
    files.its.clear(); A.CO_AUTHORS889.clear(); e, a = pair(files, [N], [N]); files.its['a4']['media']['tags'] = ['lock_authors']; assert files.go2() == [] and not A.CO_AUTHORS889  # never two answers for one work


def test_the_other_volumes_order(files):
    for i in range(3): files.add(EB, f's{i}', f'Volume{"abc"[i]}', [R, K], [('BA', str(i + 1))])
    k = files.add(EB, 'w', 'White Wasteland', [K], [('BA', '5')]); files.file('w', opf('White Wasteland', K, R), WHITE); assert files.go2() == [(k, [R, K])]


def test_title_page():
    f = E.title_page1190; assert f(WHITE, [K], R) == 1 and f(STACKED, [K], R) == 2 and f('<p>Jeff Kirkham, Jason Ross</p>', [K], R) == 2
    assert f('<p>chapter one</p>', [K], R) == f('', [K], R) == f(STACKED, [R], K) == 0  # nobody is named: no proof; in front of ours: may be the brand
    for t in ('by Jeff Kirkham', 'by Jeff Kirkham, illustrated by A B and Jason Ross', 'Jeff Kirkham, Jason Ross (Illustrator)', 'Jeff Kirkham / Jason Ross', 'Translated by Jeff Kirkham, Jason Ross'): assert f(f'<p>{t}</p>', [K], R) == 0, t


def test_the_newest_book_is_read_first_although_the_limit_is_used_up(files, monkeypatch):
    monkeypatch.setattr(E, 'OPF_MAX871', 0); monkeypatch.setattr(E, 'MORE1190', 1); monkeypatch.setattr(E, 'TP_MAX889', 1); k = black_autumn(files)
    for i in range(3): files.add(EB, f'o{i}', f'Older {"abc"[i]}', [K], [('BA', f'1{i}')]); files.file(f'o{i}', opf(f'Older {"abc"[i]}', K, R), WHITE)
    files.its['w']['addedAt'] += 99; assert files.go2() == [(k, [K, R])]
    assert len(files.go2()) == 1 and len(files.go2()) == 1 and len(files.go2()) == 1 and files.go2() == []  # the rest in the next runs


@pytest.mark.parametrize('new_only', [True, False])
def test_right_after_the_first_run_as_the_only_new_book(files, task, new_only):  # noqa: F811
    k = black_autumn(files); task.known('s0', 's1'); out = task.go(new_only=new_only)
    assert [x for x in out if x[1] == 'authors'] == [(k, 'authors', [K, R])] and A.ONLY1105 is None and task.go(new_only=False) == []


def test_quick_mode_opens_no_other_file(files, task):  # noqa: F811
    k = black_autumn(files); files.add(EB, 'old', 'An Older One', [K], [('BA', '7')]); files.file('old', opf('An Older One', K, R), WHITE); task.known('s0', 's1', 'old'); files.read.clear()
    out = task.go(new_only=True); assert (k, 'authors', [K, R]) in out and not [x for x in out if x[0] != k] and ('opf', 'old') not in files.read
    assert (f'{EB}_old', 'authors', [K, R]) in task.go(new_only=False)


GB, SK, RC = "Gwendy's Button Box", 'Stephen King', 'Richard Chizmar'


@pytest.mark.parametrize('page, want', [
    ('<p>White Wasteland</p><p>by Jeff Kirkham and Jason Ross</p>', 1), ('<p>White Wasteland</p><p>Copyright 2021 by Jeff Kirkham and Jason Ross</p>', 0), ('<p>White Wasteland by Jeff Kirkham and Jason Ross</p>', 1),
    ('<p>White Wasteland</p><p>A Black Autumn Novel by Jeff Kirkham and Jason Ross</p>', 1), ('<p>White Wasteland</p><p>Travelers</p><p>White Wasteland</p><p>by Jeff Kirkham and Jason Ross</p>', 1),
    ('<h1>JEFF KIRKHAM &amp; JASON ROSS</h1><h1>W HITE</h1><h1>WASTELAND</h1>', 1), ('<h1>Title Page</h1><img/><p>Jeff Kirkham and Jason Ross</p>', 1), ('<p>Jeff Kirkham and Jason Ross</p>', 0),
    ('<p>White Wasteland</p><p>by Jeff Kirkham</p><p>and Jason Ross</p>', 1), ('<p>White Wasteland</p><p>by Jeff Kirkham</p><p>Jason Ross</p>', 2), ('<p>By Jeff Kirkham</p><p>White Wasteland</p><p>By Jeff Kirkham and Jason Ross</p><p>Unknown Work</p>', 0),
    ('<p>By Jason Ross</p><p>White Wasteland</p><p>Nonfiction</p><p>By Jeff Kirkham and Jason Ross</p><p>TRAVELERS</p>', 0), ('<p>White Wasteland</p><p>Travelers</p><p>Jeff Kirkham and Jason Ross</p>', 0),
    ('<p>White Wasteland</p><p>Travelers by Jeff Kirkham and Jason Ross</p>', 0), ('<p>TRAVELERS</p><p>BY JEFF KIRKHAM AND JASON ROSS</p>', 0), ('<p>White Wasteland</p><p>An Unknown Work by Jeff Kirkham and Jason Ross</p>', 0),
    ('<p>White Wasteland</p><p>Excerpt from Something copyright 2019 by Jeff Kirkham and Jason Ross</p>', 0), ('<p>White Wasteland</p><p>Thanks to Jeff Kirkham and Jason Ross</p>', 0), ('<p>White Wasteland</p><p>' + 'He went on and on through the snow. ' * 7 + 'Then Jeff Kirkham and Jason Ross came.</p>', 0),
    ('<p>White Wasteland</p><p>Series created by Jeff Kirkham and Jason Ross</p>', 0), ('<p>White Wasteland</p><p>Edited by Jeff Kirkham and Jason Ross</p>', 0), ('<p>JASON ROSS</p><p>JEFF KIRKHAM</p><p>WHITE WASTELAND</p>', 0),
    ('<p>White Wasteland</p><p>Jeff Kirkham</p><p>Jason Ross</p><p>Series Creator</p>', 0), ('<p>White Wasteland</p><p>he met Jeff Kirkham</p><p>Jason Ross</p>', 0), ('<p>White Wasteland</p><p>Jeff Kirkham</p><p>Translated from the German by</p><p>Jason Ross</p>', 0),
    ('<p>White Wasteland</p><p>Jeff Kirkham</p><p>Jason Ross</p><p>Created with Vellum</p>', 2)])
def test_whose_credit_it_is(page, want): assert E.title_page1190(page, [K], R, 'White Wasteland', {'travelers', 'conquistadors'}) == want


def test_a_page_without_names_is_no_proof(files):
    files.add(EB, 'own', 'A Book of His Own', [R]); black_autumn(files, page='<img src="1.jpg"/>'); assert files.go2() == [] == files.go2() and files.read == []
    files.file('w', opf('White Wasteland', K, R), None); E._OPF871['d'] = None; A.rw_json(E.os.path.join(A.SCRIPT_DIR, E.OPF_FILE871), {}); assert files.go2() == []  # not readable


def test_two_editions_or_a_box_set_are_not_two_volumes(files):
    k = black_autumn(files, n=1); files.add(AU, 'x', 'Schwarzer Herbst', [K, R], [('BA', '1')]); assert files.go2() == [] and files.read == []  # one number, two titles
    files.add(EB, 'b', 'Black Autumn Box Set', [K, R], [('BA', '1-3')]); files.add(EB, 'b2', 'Autumn Collected', [K, R], [('BA', '1-3')]); assert files.go2() == [] and files.read == []
    files.add(AU, 'y', 'Weisse Wueste', [K, R], [('BA', '5')]); assert files.go2() == [] and files.read == []  # this very volume under another title
    files.add(EB, 'z', 'Travelers', [K, R], [('BA', '2')]); assert (k, [K, R]) in files.go2()


def test_the_stock_is_read_in_the_night_window_only(files, monkeypatch):
    old = lambda: [files.its[i].update(addedAt=1) for i in files.its if i[0] in 'wo']
    k = black_autumn(files)
    for i in range(3): files.add(EB, f'o{i}', f'Older {"abc"[i]}', [K], [('BA', f'1{i}')]); files.file(f'o{i}', opf(f'Older {"abc"[i]}', K, R), WHITE.replace('White', 'Older'))
    old(); assert files.go2() == [] and files.read == []  # by day
    monkeypatch.setattr(E, 'STOCK1190', 4); files.night = True; assert len(files.go2()) == 2 and len(files.read) == 4  # two files, record and pages, a run
    files.night = False; assert files.go2() == [] and files.read == []
    files.night = True; assert len(files.go2()) == 2 and files.go2() == [] and files.read == []
    files.its.clear(); A.CO_AUTHORS889.clear(); E._OPF871['d'] = None; A.rw_json(E.os.path.join(A.SCRIPT_DIR, E.OPF_FILE871), {}); files.night = False
    black_autumn(files); files.its['w']['addedAt'] -= 47 * 3600000; assert files.go2() == [(k, [K, R])]  # two days counts as new
    files.its['w']['media']['metadata']['authors'].pop(); files.sync('w'); A.CO_AUTHORS889.clear(); E._OPF871['d'] = None; A.rw_json(E.os.path.join(A.SCRIPT_DIR, E.OPF_FILE871), {})
    files.its['w']['addedAt'] -= 2 * 3600000; files.its['w']['mtimeMs'] = int(time.time() * 1000); assert files.go2() == [] and files.read == []  # an old book whose file was written to


def test_what_is_known_needs_no_window(files, monkeypatch):
    k = black_autumn(files); files.its['w']['addedAt'] = 1; monkeypatch.setattr(E, 'STOCK1190', 1); files.night = True; assert files.go2() == [] and files.read == [('opf', 'w')]
    assert files.go2() == [(k, [K, R])] and files.read == [('page', 'w')]  # the record is kept, the limit is one file a run


def test_what_was_read_at_night_is_written_by_day(files, monkeypatch):
    k = black_autumn(files); files.its['w']['addedAt'] = 1; files.night = True; A.HC_CACHE[k] = {'id': 7}; monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'HC_STATE', {}); say = [None]
    monkeypatch.setattr(E, 'hc_book759', lambda i: say[0]); assert files.go2() == [] and len(files.read) == 2 and E._OPF871['d'] is None
    files.night = False; say[0] = {'contributions': [{'contribution': None, 'author': {'name': K}}]}; assert files.go2() == [(k, [K, R])] and files.read == []


def test_the_window_is_the_one_of_the_text_check(monkeypatch):
    import ebook_content as C
    monkeypatch.setattr(C, 'night', lambda now=None: 'x'); assert E.night1190() == 'x'


def test_a_file_with_a_wrong_text_proves_nothing(files):
    k = black_autumn(files); p = E.os.path.join(A.SCRIPT_DIR, 'ebook_content.json'); A.rw_json(p, {'books': {k: {'v': 'wrong'}}}); assert files.go2() == []
    A.rw_json(p, {'books': {k: {'v': 'right'}}}); assert files.go2() == [(k, [K, R])]


def test_hardcover_gives_no_answer(files, monkeypatch):
    k = black_autumn(files); A.HC_CACHE[k] = {'id': 7}; files.hc[7] = ['White Wasteland', [K]]; monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'HC_STATE', {}); say = [None]
    monkeypatch.setattr(E, 'hc_book759', lambda i: say[0]); assert files.go2() == []  # waits: F783 may know him as the illustrator
    say[0] = {'contributions': [{'contribution': None, 'author': {'name': K}}, {'contribution': 'Illustrator', 'author': {'name': R}}]}; assert files.go2() == [] and files.read == []
    files.its.clear(); E._OPF871['d'] = None; A.rw_json(E.os.path.join(A.SCRIPT_DIR, E.OPF_FILE871), {}); black_autumn(files); say[0] = None
    assert files.go2() == [] and files.go2() == [] and files.go2() == [(k, [K, R])]  # never an answer: the third run writes


def test_the_audiobooks_own_hardcover_entry_counts_too(files, monkeypatch):
    N = 'B.T. Narro'; e, a = pair(files, [N], [N]); A.HC_CACHE[a] = {'id': 9}; monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'HC_STATE', {})
    monkeypatch.setattr(E, 'hc_book759', lambda i: {'contributions': [{'contribution': None, 'author': {'name': N}}, {'contribution': 'Illustrator', 'author': {'name': G}}]}); assert files.go2() == []


def test_no_file_but_an_epub_is_opened(files):
    black_autumn(files); files.its['w']['media']['ebookFormat'] = 'pdf'; assert files.go2() == [] and files.read == []


DRAGON = ('<p>DRAGONHEART</p><p>TODD McCAFFREY</p><p>Acknowledgments</p><p>None of this would be possible without Mum: Anne McCaffrey - love you!</p><p>By Todd McCaffrey</p><p>DRAGONSBLOOD</p><p>DRAGONHEART</p><p>Nonfiction</p><p>DRAGONHOLDER</p>'
          '<p>By Anne McCaffrey and Todd McCaffrey</p><p>DRAGON\u2019S KIN</p><p>DRAGON\u2019S FIRE</p><p>Dragonheart is a work of fiction.</p><p>Copyright 2008 by Todd McCaffrey and Anne McCaffrey</p><p>All rights reserved.</p>')


def test_dragonheart_is_todds_alone(files):
    """The preview over five real files, 2026-12-23: the file names Anne McCaffrey as author, the list of works and the copyright line name both."""
    T, M = 'Todd McCaffrey', 'Anne McCaffrey'
    for i, t in enumerate(("Dragon's Kin", "Dragon's Fire")): files.add(EB, f's{i}', t, [M, T], [('Pern', str(16 + i))])
    files.add(EB, 'own', 'Dragonflight', [M], [('Pern', '1')]); files.add(EB, 'w', 'Dragonheart', [T], [('Pern', '20')]); files.file('w', opf('Dragonheart', M, T), DRAGON); assert files.go2() == []
    ot = {E.core_title("Dragon's Kin"), E.core_title("Dragon\u2019s Fire")}; assert E.title_page1190(DRAGON.replace('<p>By Todd McCaffrey</p>', ''), [T], M, 'Dragonheart', ot) == 0  # each of the two signs is enough
