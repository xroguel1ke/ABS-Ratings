"""F1370-F1375 (2026-12-24, the check of 10,169 books): one person in two spellings, label / advertising subtitles, shop reviews and visible tags in descriptions, subject codes as genres, the year of a pair,
the order of the authors ABS does not hold. The texts and names are the real ones."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import abs_ratings as A
import abs_series as S
import ebook_meta as E
import main_fields as MF
from test_f924_main_fields import lib, AU, EB  # noqa: F401
from test_f944_description_source import World, once, WHOLE, OTHER, BLOCK
from test_f960_open_pairs import P as pair
from test_f983_genres import lib as glib  # noqa: F401
E.A = A


# ---------------------------------------------------------------- F1370
def fixes(*books): return S.find_author_fixes([{'title': t, 'authors': a, 'series': [{'name': s, 'sequence': '1'}] if s else [], 'narrators': []} for t, a, s in books], initials=True)[0]


def test_f1370_the_same_co_author_proves_the_initial(monkeypatch):
    b = [('Paranormal Payback', ['Jim Butcher', 'Kerrie L. Hughes'], ''), ('Heroic Hearts', ['Jim Butcher', 'Kerrie Hughes'], '')]
    assert fixes(*b) == {'Kerrie Hughes': 'Kerrie L. Hughes'}
    monkeypatch.setattr(S, '_role_names', lambda: {'kerrie hughes', 'kerrie l hughes'}, raising=False)
    assert fixes(b[0], ('Heroic Hearts', ['Jim Baen', 'Kerrie Hughes'], '')) == {}                                       # nobody in common
    assert fixes(('A', ['X Y', 'John A. Smith'], ''), ('B', ['X Y', 'John B. Smith'], ''), ('C', ['X Y', 'John Smith'], '')) == {}   # father and son: two initials
    assert fixes(('A', ['X Y', 'John A. Smith', 'John Smith'], ''), ('B', ['X Y', 'John Smith'], '')) == {}               # both on one book: two people
    assert fixes(('A', ['Christopher Golden', 'Brian Greene'], ''), ('B', ['Christopher Golden', 'Brian Keene'], '')) == {}


def test_f1370_the_editor_of_the_anthology_is_not_removed():
    calls = []; ctx = {'abs_update': lambda i, k, t, up, *a: calls.append([x['name'] for x in up['authors']]) or True, 'dry_run': True, 'new_rules_library': True, 'new_book_days': 30}
    S.remove_role_credits(ctx, [{'id': '1', 'lib': 'L', 'title': 'Heroic Hearts', 'authors': ['Jim Butcher - editor', 'Kerrie L. Hughes - editor'], 'tags': set(), 'added': 0}]); assert calls in ([], [['Jim Butcher', 'Kerrie L. Hughes']])
    assert S.mid_key1370('kerrie l hughes') == 'kerrie hughes' and S.mid_key1370('j k rowling') == 'j rowling' and S.mid_key1370('hughes') == 'hughes'


def test_f1370_narrators_who_read_alone():
    R = lambda k, n, s, a='haldeman', p='recordedbooks': (k, [n], {s}, {a}, p); f = MF.same_people
    fw = [R('1', 'George K. Wilson', 'forever war'), R('2', 'George Wilson', 'forever war'), R('3', 'George K. Wilson', 'x', 'other')]
    assert f(fw) == {'2': {'George Wilson': 'George K. Wilson'}}
    assert f([fw[0], (*fw[1][:4], 'tantor'), fw[2]]) == {} == f([fw[0], R('2', 'George Wilson', 'other series'), fw[2]]) == f([r[:4] for r in fw])     # another publisher / series / no publisher known
    st = [R(str(i), 'Philip Stevens', 'arthurian tales', 'kristian', 'transworld') for i in range(2)]
    assert f([*st, R('c', 'Phillip Stevens', 'arthurian tales', 'kristian', 'transworld')]) == {'c': {'Phillip Stevens': 'Philip Stevens'}}
    for a, b in (('Jennifer Kim', 'Jennifer Lim'), ('Dean Robertson', 'Robertson Dean'), ('Tom Holland', 'Tom Hollander'), ('Brian Greene', 'Brian Keene')):
        assert f([*(R(str(i), a, 's') for i in range(3)), R('z', b, 's')]) == {}, (a, b)


def test_f1370_the_publishers_own_cast_list():
    casts = MF.cast_texts1370([('Random House Audio', '<p>Rod Reyes, read by Henry Leyva</p>'), ('Other', 'narrated by William DeMeritt. Running from'), (None, 'read by Nobody Known')]); assert casts[S.spell_key790('Random House Audio')] == {'Henry Leyva'}
    assert 'William DeMeritt' in casts[S.spell_key790('Other')] and len(casts) == 2
    p = S.spell_key790('Random House Audio'); R = lambda k, n, p_=p: (k, [n], {k}, {k}, p_); r = [R('u', 'Henry Levya'), R('v', 'Henry Leyva', 'x')]
    assert MF.same_people(r, casts=casts) == {'u': {'Henry Levya': 'Henry Leyva'}}
    assert MF.same_people(r) == {} == MF.same_people([R('u', 'Henry Levya', 'x'), r[1]], casts=casts) == MF.same_people([*r, R('w', 'Maria Levya')], casts=casts)   # no list / another publisher's / the surname exists


# ---------------------------------------------------------------- F1371
def test_f1371_subtitles():
    c = lambda s, *ser: MF.clean_subtitle(s, 'T', ser)
    assert c('A breathtaking fantasy adventure') == ''
    for s in ('A LitRPG Adventure', 'An epic fantasy adventure', 'A thrilling LitRPG adventure', 'A gripping first contact novel', 'An Epic Portal Fantasy', 'Legend of Drizzt: Neverwinter Saga, Book 2'): assert c(s) == s, s   # the last one: kept on purpose (F1166)


def test_f1371_series_line_with_the_invented_author(lib):
    z = [{'name': 'Zamonien', 'sequence': '4'}]; s = 'ein Roman aus Zamonien von Hildegunst von Mythenmetz'
    assert E.sub_series761(s, z) and not E.sub_series761(s, [{'name': 'Andere', 'sequence': '1'}])
    for x in ('Ein Märchen aus Zamonien', 'Eine Erzählung aus Zamonien', 'Ein Roman aus Zamonien und der Welt danach'): assert not E.sub_series761(x, z), x
    k = lib.add(AU, 'a', 'Die Stadt der Träumenden Bücher', ['Walter Moers'], [('Zamonien', '4')], subtitle=s); lib.add(AU, 'b', 'Ensel und Krete', ['Walter Moers'], [('Zamonien', '2')], subtitle='Ein Märchen aus Zamonien')
    assert lib.run() == [(k, 'subtitle', '')] and lib.run() == []


# ---------------------------------------------------------------- F1372
REVIEW = 'From Publishers Weekly: ' + OTHER
UR = "Since his first novel was published in 1974, Stephen King has stretched the boundaries of the storyteller as a writer who constantly redefines his readers' experience by working in various genres and formats. As quickly as a spider spins its web, King reminds us why he's the master of the novella."


def test_f1372_visible_tags_are_written(monkeypatch):
    w = World(monkeypatch, [('e', 'EB', 'F', 'The Martyr', BLOCK + '<p>&lt;b&gt;' + WHOLE + '&lt;/b&gt;</p>'), ('x', 'EB', 'G', 'Hearts', '<p>I &lt;3 you. ' + WHOLE + '</p>')]); once(w, 'e')
    assert w['e'] == BLOCK + '<p><b>' + WHOLE + '</b></p>'


def test_f1372_our_own_kept_review_goes(monkeypatch):
    w = World(monkeypatch, [('e', 'EB', 'F', 'The Wizard Hunters', WHOLE + '<br /><br />' + REVIEW), ('q', 'EB', 'G', 'Quote', WHOLE + ' "Great fun." -From Publishers Weekly')]); once(w, 'e'); assert w['e'] == WHOLE


def test_f1372_the_amazon_review_behind_a_real_blurb(monkeypatch):
    w = World(monkeypatch, [('e', 'EB', 'F', 'Carrie', WHOLE + '<br /><br />From Amazon.com: Why read Carrie? ' + OTHER + ' --Simon Leake')]); once(w, 'e'); assert w['e'] == WHOLE    # our own form of it was no header: only the signature went
    for t in (WHOLE + ' He got it From Amazon.com: a lamp. ' + OTHER, WHOLE + ' She read a letter From Booklist: the end. ' + OTHER): assert A.desc_tidy940(t) == t                        # in the middle of a sentence


def test_f1372_only_reviews_take_the_other_edition(monkeypatch):
    rev = 'Gene Wolfe has stymied and delighted smart readers for years. ' + WHOLE + ' Wolfe has added another masterpiece to a shelf full of them. --Therese Littleton'
    w = World(monkeypatch, [('e', 'EB', 'F', 'In Green', rev + '<br /><br />' + REVIEW), ('h', 'HB', 'F', 'In Green', '<p>It is again narrated by Horn, who has embarked on a quest. ' + OTHER + '</p>')]); once(w, 'e'); assert 'narrated by Horn' in w['e'] and 'Littleton' not in w['e']
    w = World(monkeypatch, [('e', 'EB', 'F', 'In Green', rev + '<br /><br />' + REVIEW)]); once(w, 'e'); assert w['e'].endswith('a shelf full of them.')    # nothing else is stored: one review stays, unsigned
    w = World(monkeypatch, [('e', 'EB', 'F', 'UR', UR + '<br /><br />' + REVIEW), ('h', 'HB', 'F', 'UR', '<b>FIRST TIME ON AUDIO...An Unabridged Novella Unavailable In Any Collection! </b>' + WHOLE)]); once(w, 'e'); assert w['e'] == WHOLE
    w = World(monkeypatch, [('e', 'EB', 'F', 'UR', UR + '<br /><br />' + REVIEW + ' ' + WHOLE)]); once(w); assert REVIEW in w['e']                                           # who the author is says nothing about the book


def test_f1372_the_review_of_a_tape_set(monkeypatch):
    line, tape = "Grade 7-12-Louisa May Alcott's story about the four March sisters who learn the hard lessons of poverty and of growing up in New England during the Civil War.", 'How would one describe this latest recording of the classic story? The tapes will not grab the attention of the casual listener. ' + OTHER
    w = World(monkeypatch, [('e', 'EB', 'F', 'Little Women', line + '<br /><br />From Library Journal: ' + tape)]); once(w, 'e'); assert w['e'] == line
    w = World(monkeypatch, [('e', 'EB', 'F', 'Little Women', line + '<br /><br />From Library Journal: ' + tape), ('h', 'HB', 'F', 'Little Women', 'The book gives listeners a glimpse into another century. ' + OTHER)]); once(w, 'e'); assert w['e'].startswith('The book gives readers')


@pytest.mark.parametrize('t', ['"Fantastic, funny, ferocious." -- Sam Sykes', 'Fantastic. --Sam Sykes', WHOLE + ' "A great read for fans young and old." -- Kirkus Reviews', '<b>' + WHOLE + '</b> --Sam Sykes'])
def test_f1372_a_quote_with_its_source_stays(t): assert A.desc_tidy940(t) == t


# ---------------------------------------------------------------- F1373
def test_f1373_subject_codes(glib, monkeypatch):
    monkeypatch.setattr(A, 'AUD_GENRES', {'Science', 'Cosmology', 'Fantasy', 'Science Fiction'}); f = E.bisac1373
    assert f('SCI015000') == ['Science', 'Cosmology'] and f('FIC009020') == ['Fantasy'] and f('FIC000000') == [] == f('JUV000000') and f('Science') is None and f('ABC12') is None
    assert E.ebook_genres752(['SCI015000', 'Science']) == ['Science', 'Cosmology'] and E.ebook_genres752(['FIC028010']) == ['Science Fiction'] and E.ebook_genres752(['FIC000000'], ['Fantasy']) == ['Fantasy']
    mk, out = glib; j = {'n': ('ebook_fields733', ['SCI015000'], []), 'o': ('ebook_fields733', ['Baseball & Softball'], []), 'p': ('manual', ['SCI015000'], [])}
    monkeypatch.setattr(A, 'journal_last', lambda k, f_: dict(zip(('source', 'old', 'new'), j[k[-1]])) if k[-1] in j and f_ == 'genres' else None)
    assert E.codes_here1373(['FIC014000', 'HIS027110', 'Fantasy'], 'nobody knows') == ['FIC014000', 'HIS027110', 'Fantasy']
    with monkeypatch.context() as c:                                                                                                                          # a code of the other kind says nothing
        c.setattr(A, 'library_fiction756', lambda l: l == 'EB'); c.setattr(A, 'library_nonfiction1103', lambda l: l == 'NF'); g_ = ['FIC014000', 'HIS027110', 'History']
        assert E.codes_here1373(g_, 'EB') == ['FIC014000', 'History'] and E.codes_here1373(g_, 'NF') == ['HIS027110', 'History'] and E.codes_here1373(None, 'EB') == []
    b = [mk('n', 'The Cosmic Landscape', []), mk('o', 'Faithful', []), mk('p', 'Yours', [])]
    E.genre_pass985(b, False, {}); assert out == [('n', ['Science', 'Cosmology'], 'ebook_genres985')]; out.clear(); E.genre_pass985(b, False, {}); assert out == []


# ---------------------------------------------------------------- F1374
def page(**yr): return {'page': yr}


def test_f1374_copyright_and_date_of_the_file():
    r = {'last': ('', '')}; n = dict(h=r, aud='2024')
    assert pair('2024', '2023', {2024: 1}, e=page(c=[2023]), **n) == {'h': '2023'} and not pair('2024', '2023', {2024: 1}, **n)                                                                  # Way to the North
    assert not pair('2024', '2023', {2024: 2}, e=page(c=[2023]), **n) and pair('2024', '2023', {}, e=page(c=[2023]), **n) == {'h': '2023'} == pair('2024', '2023', {2023: 1, 2024: 2}, e=page(c=[2023]), **n)   # an edition of 2024 beside the recording's own: a book of January?
    assert not pair('2024', '2023', {2024: 1}, e=page(c=[2023]), file='2024', **n) and not pair('2024', '2023', {2024: 1}, e=page(c=[2022]), **n) and not pair('2024', '2023', {2024: 1}, e=page(p=[2023]), **n)   # the file is of 2024 / another year / not the author's
    assert not pair('2024', '2023', {2024: 1}, e=page(c=[2023]), h=r, aud='2025') and not pair('2024', '2023', {2024: 1}, e=page(c=[2023]), wd=2024, **n) and pair('2024', '2023', {2022: 1, 2024: 3}, e=page(c=[2023]), **n) != {'h': '2023'}
    for x in (dict(t=[2023]), dict(x=1), dict(o=[2019]), dict(f=[2020]), dict(n=[2023])): assert not pair('2024', '2023', {2024: 1}, e=page(c=[2023], **x), **n), x
    assert pair('2024', '2025', {2024: 1, 2025: 4}, e=page(c=[2024]), aud='2025', file='2024') == {'e': '2024'}                                                                                # Moonfall
    assert not pair('2018', '2019', {2018: 1, 2019: 3}, e=page(c=[2019]), aud='2019', file='2018') and not pair('2012', '1991', {2019: 1}, h=r, e=page(c=[1991, 2001, 2011]), aud='2012')      # World Unbound; Stephen Hawking


def test_f1374_hardcovers_own_year_and_the_recordings_open_library():
    d = {2019: 4, 2022: 1}; assert pair('2018', '2019', d, hc=2018, e=page(p=[2018]), aud='2019') == {'e': '2018'}                                                                              # Dungeon Desolation
    assert not pair('2018', '2019', d, hc=2018, aud='2019') and not pair('2018', '2019', d, hc=2018, e=page(p=[2019]), aud='2019') and pair('2018', '2019', d, hc=2018, ol=2019, e=page(p=[2018]), aud='2019') != {'e': '2018'}
    r = {'last': ('', '')}; assert pair('2021', '2020', {2020: 2}, h=r, ol=2021, aud='2021') == {'h': '2020'}                                                                                      # Teresa
    assert not pair('2021', '2020', {2020: 1}, h=r, ol=2021, aud='2021') and not pair('2021', '2020', {2020: 2, 2021: 1}, h=r, ol=2021, aud='2021') and not pair('2021', '2020', {2020: 2}, h=r, ol=2021, aud='2022')


# ---------------------------------------------------------------- F1375
C, F, B, J = 'Brian Cox', 'Jeff Forshaw', 'Rhett C. Bruno', 'Jaime Castle'


def test_f1375_other_books_of_the_same_authors():
    R = lambda i, au, fo, t, s=(), l='A': (l, i, list(au), list(s), fo, l == 'E', t)
    two = [R(1, (C, F), C, 'the quantum universe'), R(2, (C, F), C, 'black holes')]; new = R(9, (F, C), C, 'why does e mc2', l='E')
    assert E.author_plan856([*two, new]) == {('E', 9): [C, F]} and E.author_plan856([two[0], R(2, (C, F), C, 'the quantum universe', l='E'), new]) == {}    # one other work only
    assert E.author_plan856([*two, R(3, (F, C), F, 'third'), new]) == {} == E.author_plan856([*two, (*new[:4], F, *new[5:])])                                    # they differ / the folder's author leads already


@pytest.fixture
def links(monkeypatch, tmp_path):
    B_, log = {}, []
    for n, v in dict(LIBRARY_IDS=['A'], MANUAL_FIELDS={}, DRY_RUN=False, SCRIPT_DIR=str(tmp_path), RESULTS={}, journal_last=lambda k, f: X.journal.get(k), _UNDONE_VAL={}, brake922=lambda *a: False, LAST_WRITTEN={}, OUR_WRITTEN=set()).items(): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(A, 'journal_change', lambda i, k, t, f, o, n, s, *a: (log.append((i, [x['name'] for x in n])), X.journal.__setitem__(k, {'source': s})))
    class Net:
        def patch(s, url, json=None, **k):
            i = url.split('/')[-2]; n_ = len(json['metadata']['authors'])
            if X.fail and X.fail[0] == n_: X.fail.pop(0) if len(X.fail) > 1 else None; raise A.requests.exceptions.ConnectionError('down')
            if X.stop == n_: raise KeyboardInterrupt
            X.sent.append((i, [a['name'] for a in json['metadata']['authors']])); B_[i][1]['media']['metadata']['authors'] = json['metadata']['authors']; return type('R', (), {'status_code': 200, 'text': ''})()
    monkeypatch.setattr(A, 'abs_session', Net()); monkeypatch.setattr(E, 'lib_series_names732', lambda l: {'black badge'}); monkeypatch.setattr(E, 'full', lambda i: __import__('copy').deepcopy(B_[i][1]))
    class X:
        journal, sent, fail, stop = {}, [], [], 0
        def add(l, i, t, listing, book=None, series='Black Badge #1', folder=B, age=30):
            B_[i] = (l, {'id': i, 'path': f'/data/{l}/{folder}/{t}', 'relPath': f'{folder}/{t}', 'addedAt': (time.time() - age * 86400) * 1000, 'media': {'tags': [], 'metadata': {'title': t, 'authorName': ', '.join(listing), 'seriesName': series, 'authors': [{'name': a} for a in book or listing]}}})
        def run(): log.clear(); X.sent.clear(); E.author_pass856(list(B_.values()), {}, False); return list(log)
    monkeypatch.setattr(A.time, 'sleep', lambda s: None); X.journal, X.sent, X.fail, X.stop, X.books, X.log = {}, [], [], 0, B_, log; return X


def names(x, i): return [a['name'] for a in x.books[i][1]['media']['metadata']['authors']]


def later(tmp_path):
    p = tmp_path / A.RELINK_FILE1375; d = __import__('json').loads(p.read_text()); p.write_text(__import__('json').dumps({k: {**v, 'ts': v['ts'] - 3600} for k, v in d.items()}))


def test_f1375_three_authors_one_call_each(links):
    T = 'Third Man'; links.add('A', 'n', 'New', (B, J, T), age=0); assert links.run() == [] and links.sent == [('n', [B]), ('n', [B, J]), ('n', [B, J, T])]   # two in one call could share their millisecond again


def test_f1375_a_run_stopped_in_between_loses_nobody(links, tmp_path):
    links.add('A', 'n', 'New', (B, J), age=0); links.add('A', 'x', 'Ace', (J, B), (B, J), series='', age=0); links.stop = 2
    with pytest.raises(KeyboardInterrupt): links.run()
    assert names(links, 'n') == [B] and 'A_n' in A.rw_json(str(tmp_path / A.RELINK_FILE1375)); links.stop = 0
    links.books['n'][1]['media']['metadata']['authorName'] = B; links.run(); assert names(links, 'n') == [B]                       # another process may be at it: not before ten minutes
    later(tmp_path); assert links.run() == [] and names(links, 'n') == [B, J] and A.rw_json(str(tmp_path / A.RELINK_FILE1375)) == {}   # nothing visible changed: no journal line
    links.sent.clear(); links.books['n'][1]['media']['metadata']['authorName'] = f'{B}, {J}'; links.run(); links.run(); assert links.sent == []


def test_f1375_abs_does_not_take_the_co_author(links, tmp_path):
    links.add('A', 'n', 'New', (B, J), age=0); links.fail = [2]; assert links.run() == [('n', [B])] and names(links, 'n') == [B]      # journaled as the loss it is
    links.fail = []; links.books['n'][1]['media']['metadata']['authorName'] = B; later(tmp_path)
    monkey = A.journal_last; links.journal['A_n'] = {'source': 'author_order856', 'new': [{'name': B}]}; assert links.run() == [('n', [B, J])] and names(links, 'n') == [B, J] and monkey('A_n', 'authors')
    links.add('A', 'm', 'Mine', (B, J), age=0); links.fail = [2]; links.run(); links.fail = []; later(tmp_path); links.books['m'][1]['media']['metadata']['authors'] = [{'name': 'Somebody Else'}]
    links.run(); assert names(links, 'm') == ['Somebody Else'] and A.rw_json(str(tmp_path / A.RELINK_FILE1375)) == {}                # changed since: left alone, the note goes


def test_f1375_the_first_call_fails(links, tmp_path):
    links.add('A', 'n', 'New', (B, J), age=0); links.fail = [1]; assert links.run() == [] and names(links, 'n') == [B, J] and A.rw_json(str(tmp_path / A.RELINK_FILE1375)) == {} == A.rw_json(str(tmp_path / E.LINKS_FILE1375))


def test_f1375_what_is_yours_stays(links):
    links.add('A', 'l', 'Locked', (B, J), age=0); links.books['l'][1]['media']['tags'] = ['lock_authors']; links.add('A', 'h', 'Hand', (B, J), age=0); A.MANUAL_FIELDS['A_h'] = {'authors': 1}
    links.add('A', 'c', 'Changed', (B, J), (J, B), age=0); links.books['c'][1]['updatedAt'] = 5; keep = links.books['c']; import copy; old = copy.deepcopy(keep[1]); old['updatedAt'] = 4
    E.author_pass856([links.books['l'], links.books['h'], ('A', old)], {}, False); assert links.sent == []                             # the order was changed after the listing was read
    links.run(); assert links.sent == [('c', [B]), ('c', [B, J])]
    links.sent.clear(); A._UNDONE_VAL[('A_u', 'authors')] = {A.listing_value('authors', [B, J])}; links.add('A', 'u', 'Undone', (B, J), age=0); links.run(); assert links.sent == []


def test_f1375_dry_run_writes_no_note(links, tmp_path, monkeypatch):
    monkeypatch.setattr(A, 'DRY_RUN', True); links.add('A', 'n', 'New', (B, J), age=0); links.run(); assert links.sent == [] and not list(tmp_path.iterdir())


def test_f1375_the_listing_and_the_book_name_two_orders(links):
    for i in '12': links.add('A', i, f'V{i}', (B, J))
    links.add('A', 'x', 'Ace in the Hole', (J, B), (B, J)); links.run(); assert links.sent == [('x', [B]), ('x', [B, J])]   # the same names again: linked one after the other


def test_f1375_a_new_book_is_linked_firmly_once(links):
    links.add('A', 'n', 'New', (B, J), age=0); links.add('A', 'o', 'Old', (B, J)); links.add('A', 'f', 'Else', (J, B), age=0, series='', folder='Nobody Known'); links.add('A', 's', 'Single', (B,), age=0)
    assert links.run() == [] and links.sent == [('n', [B]), ('n', [B, J])]; assert links.run() == [] == links.sent                                                                        # right as it is: no journal line, never twice


def test_f1375_our_own_run_read_another_order(links):
    A.RESULTS['A_x'] = {'compare': {'Autor': [f'{J}, {B}', '', '']}}; links.add('A', 'x', 'X', (B, J)); links.run(); assert links.sent == [('x', [B]), ('x', [B, J])]
    links.run(); assert links.sent == []
    links.journal['A_y'] = {'source': 'author_order856'}; A.RESULTS['A_y'] = {'compare': {'Autor': [f'{J}, {B}', '', '']}}; links.add('A', 'y', 'Y', (B, J)); links.run(); assert links.sent == []   # we wrote it since
