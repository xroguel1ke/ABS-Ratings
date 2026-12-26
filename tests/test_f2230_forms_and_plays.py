"""F2230 - F2234 (2026-12-26): characters nobody sees, genres from the drama of the book, one form for an ISBN, a subtitle that is half of the series' name."""
import json, os, sys, time
os.environ['CONFIG_DIR'] = __import__('tempfile').mkdtemp()
os.environ['DATA_DIR'] = __import__('tempfile').mkdtemp()

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_f773_authors import A, E, M, BIO, LIB, Resp, author, env, item  # noqa: E402,F401
import abs_series as Q, author_sources as S  # noqa: E402

S.bind(M); E.A = A
SHY, ZW = chr(0xad), chr(0x200b)
TEXT = 'The strongest foe of the kingdom waits behind the wall, and nobody of the small village knows what he wants from them this winter.'


# ---- F2230
def test_unseen_characters_in_a_description():
    d = TEXT.replace('strongest', f'stron{SHY}gest').replace('wall,', f'wall,{ZW}') + chr(0xfeff)
    assert A.tidy940(d) == TEXT == A.tidy940(A.tidy940(d)) and A.build_description(d, {}, {}) == TEXT
    assert A.tidy940('di' + SHY + 'fferent') == 'different'                                   # a short text, too
    assert Q.unseen2230(f'one{ZW}two') == f'one{ZW}two' and Q.unseen2230('a\u200cb \u200d') == 'a\u200cb \u200d' and Q.unseen2230('') == '' and Q.unseen2230(None) is None
    assert A.build_description(d, {}, {}, tidy=False) == d                                     # locked


def test_descriptions_of_the_stock_once(monkeypatch):
    m = {'title': 'Overlord, Vol. 13', 'authorName': 'Kugane Maruyama', 'language': 'English', 'description': TEXT.replace('strongest', f'stron{SHY}gest')}
    its = [('e', {'id': 'e1', 'path': '/x/ebooks/K/O', 'media': {'tags': [], 'metadata': m}})]; out = []
    up = lambda i, k, t, u, *a, **kw: out.append(u) or m.update(u) or True
    for k, v in (('LIBRARY_IDS', ['a']), ('RESULTS', {}), ('MANUAL_FIELDS', {}), ('DRY_RUN', False), ('HC_CACHE', {}), ('undone_before', lambda *a: False), ('abs_update', up)): monkeypatch.setattr(A, k, v)
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: None); monkeypatch.setattr(E, 'full', lambda i: its[0][1])
    assert E.texts_pass940(its, {'e1': {'t': 1}}) == 1 and out == [{'description': TEXT}] and not E.texts_pass940(its, {'e1': {'t': 1}})


def test_biography(monkeypatch, tmp_path):
    M.A, M.E = A, E
    raw = 'Myke Cole is a secu' + SHY + 'rity con' + SHY + 'tractor and a novelist who served three tours in Iraq and writes about it.'
    want = raw.replace(SHY, ''); assert M.clean_bio(raw) == want == M.clean_bio(want)
    amp = 'Jane Doe wrote Sword & Backpack and lives in Ohio.'                                   # ABS stores '&' as '&amp;' and shows it as HTML: one text, never written again
    assert M._norm(amp.replace('&', '&amp;')) == M._norm(amp) == M._norm(M.clean_bio(amp.replace('&', '&amp;')))


def revise(monkeypatch, d, own):
    M.A, M.E = A, E; a = {'id': 'x', 'name': 'Myke Cole', 'description': d, 'imagePath': '/p', 'asin': ''}; out = []
    monkeypatch.setattr(M, 'own_writes', lambda: {('x', 'description'): own}); monkeypatch.setattr(M, 'undone', lambda *x: False); monkeypatch.setattr(A, 'DRY_RUN', False)
    monkeypatch.setattr(M, 'write_author', lambda l, a_, f, new, src, old=None: out.append(new) or True)
    st = {'mended': 0, 'refused': 0}; M.revise({LIB: [a]}, {'aud': {}, 'eb': {}, 'wdp': {}}, {}, st, ()); return out, a


def test_own_biography_is_mended_once_yours_never(monkeypatch):
    raw = f'Myke Cole is a secu{SHY}rity contractor and a novelist who served three tours in Iraq and writes long books about it. He lives in New York with his family and his dog.'
    out, a = revise(monkeypatch, raw, (raw, 'Audible', '')); assert out == [raw.replace(SHY, '')]
    assert revise(monkeypatch, a['description'], (a['description'], 'own text', raw))[0] == []
    assert revise(monkeypatch, raw + ' Yours.', (raw, 'Audible', ''))[0] == []                   # you changed it


# ---- F2231
def P(title, seq='2', sub='Shadow Saga, Book 2', ladders=(('Science Fiction & Fantasy', 'Fantasy', 'Epic'),), ser='Shadow', author='Jon Sprunk', lang='english'):
    return {'asin': 'B0', 'title': title, 'subtitle': sub, 'language': lang, 'authors': [{'name': author}], 'series': [{'title': ser, 'sequence': seq}],
            'category_ladders': [{'ladder': [{'name': n} for n in l]} for l in ladders]}


def ask(monkeypatch, prods, title="Shadow's Lure", series=(('Shadow', '2'),), author='Jon Sprunk'):
    monkeypatch.setattr(E, 'audible_search1070', lambda *a, **k: (prods, 200)); return E.audible_genres825(title, author, 'english', 'api.audible.com', 'www.audible.com', '', series)[0]


def test_genres_from_the_play_of_the_book(monkeypatch):
    play = ('Arts & Entertainment', 'Audio Performances & Dramatizations', 'Dramatizations')
    assert ask(monkeypatch, [P("Shadow's Lure [Dramatized Adaptation]")]) == ['Fantasy', 'Epic Fantasy']
    g = ask(monkeypatch, [P("Shadow's Lure (Dramatized Adaptation)", ladders=(play, ('Science Fiction & Fantasy', 'Fantasy', 'Dramatizations')))]); assert g == ['Fantasy']
    assert ask(monkeypatch, [P("Shadow's Lure [Dramatized Adaptation]", ladders=(play,))]) == []
    assert ask(monkeypatch, [P("The Conqueror's Shadow (1 of 2) [Dramatized Adaptation]", 'Book 1, Part 1', 'Corvis Rebaine, Book 1, Part 1', ser='Corvis Rebaine [Dramatized]', author='Ari Marmell')],
               "The Conqueror's Shadow", (('Corvis Rebaine', '1'),), 'Ari Marmell') == ['Fantasy', 'Epic Fantasy']


@pytest.mark.parametrize('p', [P("Shadow's Master [Dramatized Adaptation]", '3'), P("Shadow's Lure [Dramatized Adaptation]", '3'), P("Shadow's Lure [Dramatized Adaptation]", author='Ann Other'),
                               P("Shadow's Lure [Dramatized Adaptation]", lang='german'), P("Shadow's Lure: The Return [Dramatized Adaptation]"), P("Shadow's Lure 2 [Dramatized Adaptation]")])
def test_play_of_another_book(monkeypatch, p): assert ask(monkeypatch, [p]) == []


def test_reading_goes_first_and_the_text_never_from_a_play(monkeypatch):
    r = P("Shadow's Lure", ladders=(('Mystery, Thriller & Suspense', 'Mystery'),)); p = P("Shadow's Lure [Dramatized Adaptation]")
    assert ask(monkeypatch, [p, r])[0] == 'Mystery' and E.audible_books829("Shadow's Lure", 'Jon Sprunk', 'english', 'h', '', (('Shadow', '2'),))[0] == [r]


def test_old_empty_answers_are_asked_once_more(monkeypatch):
    it = ('L', {'id': 'e', 'media': {'metadata': {'title': 'T', 'authorName': 'A B', 'language': 'English', 'genres': []}}}); asked = []
    monkeypatch.setattr(E, 'audible_genres825', lambda *a: asked.append(1) or ([], True)); st = {'e': {'t': 1, 'sv': E.SERIES_VERSION732, 'ag': int(time.time() * 1000)}}
    for _ in range(3): E.genre_audible825([it], st, set(), False, {})
    assert asked == [1]


# ---- F2232
def isbns(monkeypatch, v, tags=(), manual=None, yours=False, dry=False):
    m = {'title': 'T', 'isbn': v}; it = {'id': 'e', 'media': {'tags': list(tags), 'metadata': m}}; out = []
    for k, x in (('MANUAL_FIELDS', {'L_e': manual or {}}), ('DRY_RUN', False), ('yours981', lambda *a: yours), ('abs_update', lambda i, k, t, u, *a, **kw: out.append(u) or True)): monkeypatch.setattr(A, k, x)
    monkeypatch.setattr(E, 'full', lambda i: json.loads(json.dumps(it)))
    E.isbn_form2232([('L', it)], dry, {}); E.isbn_form2232([('L', it)], dry, {}); return out


def test_one_form_for_an_isbn(monkeypatch):
    new = [{'isbn': '9780345519054'}]
    assert isbns(monkeypatch, '978-0-345-51905-4') == new == isbns(monkeypatch, '978 0 345 51905 4')
    for v in ('9780345519054', '978-0-345-51905-5', 'B012345678', '', None): assert isbns(monkeypatch, v) == []
    v = '978-0-345-51905-4'
    assert isbns(monkeypatch, v, ['lock_isbn']) == isbns(monkeypatch, v, ['lock_all']) == isbns(monkeypatch, v, manual={'isbn': v}) == isbns(monkeypatch, v, yours=True) == isbns(monkeypatch, v, dry=True) == []


def test_new_e_book_gets_the_form_at_once():
    assert E.isbn_pub755('978-0-345-51905-4', 'Spectra', None, 'English')[0] == {'isbn': '9780345519054'} and 'isbn' not in E.isbn_pub755('9780345519054', 'Spectra', None, 'English')[0]


# ---- F2234
T = Q.tail_label2234


def test_subtitle_is_half_of_the_series_name():
    s = [{'name': 'DemonWars: The Buccaneers', 'sequence': '1'}]
    assert T('The Buccaneers', s, "Pinquickle's Folly") and T('The Buccaneers, Book 1', s, "Pinquickle's Folly") and T('The Buccaneers', [{'title': 'DemonWars - The Buccaneers', 'sequence': '1'}], "Pinquickle's Folly")
    assert A.new_book_subtitle('A Tale of the Sea', s, s, 'English', "Pinquickle's Folly") == 'A Tale of the Sea'
    assert not T('The Buccaneers of Behr', s, 'X') and not T('DemonWars', s, 'X') and not T('', s, 'X') and not T('The Buccaneers', [], 'X') and not T('The Buccaneers', [{'name': 'DemonWars: The Buccaneers'}], 'X')


@pytest.mark.parametrize('sub, ser, title', [('From Hero-King to Extraordinary Squire', 'Reborn to Master the Blade: From Hero-King to Extraordinary Squire', 'Reborn to Master the Blade'),
                                             ('Endzeit-Thriller', 'The Death - Endzeit-Thriller', 'Vernichtung'), ('A Science fiction fantasy LitRPG Series', 'Emerilia: A Science fiction fantasy LitRPG Series', 'Time of Change'),
                                             ('The High Republic', 'Star Wars: The High Republic', 'Star Wars: Light of the Jedi')])
def test_subtitle_of_its_own_stays(sub, ser, title): assert not T(sub, [{'name': ser, 'sequence': '3'}], title)


def test_the_brake_does_not_count_another_form_of_the_same_isbn():
    import brake as B
    assert not B.loses(A, 'isbn', '978-0-345-51905-4', '9780345519054') and not B.loses(A, 'isbn', '0-345-51905-X', '9780345519054')
    assert B.loses(A, 'isbn', '978-0-345-51905-4', '9780345519061') and B.loses(A, 'isbn', '9780345519054', '') and not B.loses(A, 'isbn', '', '9780345519054')


def test_joiners_of_emoji_and_scripts_stay():
    fam = chr(0x1F469) + chr(0x200d) + chr(0x1F4BB); fa = chr(0x645) + chr(0x6cc) + chr(0x200c) + chr(0x62e) + chr(0x648); assert Q.unseen2230(fam + ' ' + fa) == fam + ' ' + fa
