"""F2210 - F2219 (control set 4 and 200 fresh foreign books, 2026-12-26)."""
import pytest
from test_f1160_reader_cases import shelf  # noqa: F401
import abs_ratings as A, ebook_meta as E, first_proofs as FP, first_run as FR
E.A = A
LIB = 'eb'


def fix(title, series, folder='', no=None, real='', author='Miriam Georg'): return E.series_fix732(title, [author], series, {}, {}, None, (), False, 'german', folder, no, real)[0]


# ---- F2210 'Die Sturmland-Saga' is no single novel
def test_series_word_with_a_number():
    assert fix('Sturmland', [('Die Sturmland-Saga', '1')], 'Die Sturmland-Saga', '1') is None and fix('Sturmland', [('Die Sturmland-Saga', '1')]) is None
    assert fix('Niflheim', [('The Niflheim Trilogy', '')], 'The Niflheim Trilogy', '1') is None and fix('Legend: Rising', [('Legend Trilogy', '1')]) is None
    for t, s in (('Tigana', ('Tigana', '1')), ('Sturmland', ('Die Sturmland-Saga', '')), ('The Forsyte Saga', ('The Forsyte Saga', '1')), ('Dracula', ('Dracula', '1.0'))): assert fix(t, [s]) == [], (t, s)


@pytest.mark.parametrize('name', ['America at 250 Series', 'The America at 250 Series', 'America at 250 (US) Series'])
def test_plain_series_needs_a_second_sign(name):
    f = lambda told='', q='1', cnt=None: E.series_fix732('America at 250', ['R. D. Swartz'], [(name, q)], {}, cnt or {}, told=told)[0]
    assert f() == [] == f('America at 250 is the first novel in ten years by R. D. Swartz. The book is one of the best.') == f('Book one of the week.') == f('America at 250 Series, Book 1')
    for t in ('The first book in the thrilling new series by R. D. Swartz.', '<p>Der erste Band der neuen Reihe.</p>', 'Der Auftakt einer großen Trilogie', 'Series starter.', 'Book one in the America at 250 series.'): assert f(t) is None, t
    assert f(cnt={E.series_key732(name): 2}) is None and f(q='') == []


@pytest.mark.parametrize('sn, name, kept', [(2, 'Holes Series', True), (1, 'Holes Series', False), (2, 'Holes', False), (3, 'Holes', True)])
def test_hardcover_as_the_second_sign(monkeypatch, sn, name, kept):
    monkeypatch.setattr(A, 'HC_CACHE', {'eb_i': {'id': 7, 'sp': ['holes', 1.0], 'sn': sn}}); monkeypatch.setattr(E, '_STAGE2082', {})
    real = E.real_series2082('eb', item('/media/ebooks/Louis Sachar/Holes'), [(name, '1')]); assert bool(real) is kept
    assert (fix('Holes', [(name, '1')], real=real) is None) is kept


# ---- F2211 called like its first volume, but three and more at Hardcover
def item(path): return {'id': 'i', 'path': path}


@pytest.mark.parametrize('sp, sn, series, kept', [(['freakonomics', 1.0], 4, ('Freakonomics', '1'), True), (['freakonomics', 1.0], 2, ('Freakonomics', '1'), False), (['freakonomics', 1.0], None, ('Freakonomics', '1'), False), (None, 4, ('Freakonomics', '1'), False),
                                                  (['freakonomics', 1.0], 4, ('Freakonomics', '2'), False)])
def test_more_volumes_at_hardcover(monkeypatch, sp, sn, series, kept):
    monkeypatch.setattr(A, 'HC_CACHE', {'eb_i': {'id': 7, **({'sp': sp} if sp else {}), **({'sn': sn} if sn else {})}}); monkeypatch.setattr(E, '_STAGE2082', {})
    assert bool(E.real_series2082('eb', item('/media/non_fiction_books/Steven D. Levitt/Freakonomics'), [series])) is kept
    assert A.volumes2211(A.hc_facts('eb_i'), *series) is kept


def test_waits_for_hardcover_without_a_folder(monkeypatch):
    monkeypatch.setattr(A, 'HC_CACHE', {}); monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(E, '_STAGE2082', {'i': 'first'})
    it = item('/media/ebooks/Marissa Meyer/Cinder'); assert E.real_series2082('eb', it, [('Cinder', '1')]) == 'cinder' and E._STAGE2082['i'] == 'wait'
    monkeypatch.setitem(E._STAGE2082, 'i', 'asked'); monkeypatch.setitem(A.HC_STATE, 'disabled', False); monkeypatch.setitem(E._HCF760, 'failed', False); assert E.real_series2082('eb', it, [('Cinder', '1')]) == ''


def test_count_of_the_answer_is_kept(monkeypatch):
    b = {'id': 7, 'title': 'Freakonomics', 'cached_featured_series': {'position': 1, 'featured': True, 'details': '1', 'series': {'name': 'Freakonomics', 'primary_books_count': 4}}}
    monkeypatch.setattr(A, 'HC_CACHE', {'k_1': {'id': 7}}); monkeypatch.setattr(A, 'DRY_RUN', False); A.note849({7: b}); assert A.HC_CACHE['k_1']['sn'] == 4 and A.hc_result(b, 'x')['series_n'] == 4


def test_audiobook_keeps_it(monkeypatch):
    monkeypatch.setattr(A, 'NEW_RULES_LIBRARY', True); monkeypatch.setattr(A, 'HC_CACHE', {'l_i': {'id': 7, 'sp': ['freakonomics', 1.0], 'sn': 4}}); it = {'id': 'i', 'relPath': 'Steven D. Levitt/Freakonomics', 'media': {'metadata': {'title': 'Freakonomics'}}}
    f = lambda: [x['name'] for x in A.series_cleanup('l', it, [{'name': 'Freakonomics', 'sequence': '1'}], [], ['Steven D. Levitt'], set(), True)[0]]
    assert f() == ['Freakonomics']; A.HC_CACHE['l_i']['sn'] = 2; assert f() == []


# ---- F2212 a short main title
N = A.normalize_title_text


def test_only_book_of_the_name():
    f = lambda t, *rows: FP.sole_short2212([t], [(str(i), x) for i, x in enumerate(rows)], N)
    assert f('Trump', 'Trump: The Art of the Deal') == '0' and f('Patton', 'Rommel', 'Patton: The Pursuit of Destiny') == '1'
    for rows in (('Trump: The Art of the Deal', 'Trump: Surviving at the Top'), ('Trump', 'Trump: The Art of the Deal'), ('Trump: Volume 2',), ('Trump: The Complete Collection of It',), ('Trumped: The Art of the Deal',), ('Trump: A Novel',)): assert f('Trump', *rows) is None, rows
    assert f('Trump: Think Big', 'Trump: The Art of the Deal') is None


def test_search_hit_is_taken(monkeypatch):
    b = {'id': 7, 'title': 'Trump: The Art of the Deal', 'author_names': ['Donald J. Trump'], 'contributions': [{'author': {'name': 'Donald J. Trump'}}]}
    monkeypatch.setattr(A, 'HC_CTX', {'lang': 'English', 'ebook': True, 'sole2212': '7'}); assert A.hc_acceptable(['Trump'], ['Donald J. Trump'], b, 0.85, pure=True)[0]
    A.HC_CTX['sole2212'] = None; assert not A.hc_acceptable(['Trump'], ['Donald J. Trump'], b, 0.85, pure=True)[0]


# ---- F2213 a publisher's row
def test_row_of_a_publisher():
    f = lambda n, q='', folder='': E.series_fix732('Deep', ['James Nestor'], [(n, q)], {}, {}, None, (), False, 'english', folder)[0]
    assert f('DuMont True Tales') == [] and f('Penguin Modern Classics') == []
    for n, q, d in (('DuMont True Tales', '3', ''), ('Very Short Introductions', '', 'Very Short Introductions'), ('Macmillan Readers', '', 'Macmillan Readers'), ('Penguin Bloom', '', ''), ('Star Wars', '', ''), ("Diogenes's Lantern", '', ''), ('Oxford Time Travel', '', '')): assert f(n, q, d) is None, n


# ---- F2214 a year no edition carries
def test_year_of_no_edition(monkeypatch):
    monkeypatch.setattr(A, 'hc_fill_year', lambda hc, *a, **k: hc['year'])
    y = lambda year, eds, cur='2017', **m: E.hc_year767({'id': 1, 'year': year, 'edition_years': eds}, {'language': 'English', 'publishedYear': cur, 'genres': [], **m})
    assert y(2012, [2016, 2017]) is None and y(2012, [2016, 2017], '2018') is None and y(2016, [2016, 2017], '2018') == '2016'
    half = {'language': 'German', 'title': 'Die Furcht des Weisen 2', 'series': [{'name': 'Die Königsmörder-Chronik', 'sequence': '2.2'}]}
    assert y(2011, [2013], '', **half) == '2011' and y(2011, [2013], '', **{**half, 'language': 'English'}) is None and y(2011, [2013], '', **{**half, 'title': 'Das Licht', 'series': [{'name': 'X', 'sequence': '2.5'}]}) is None
    assert y(2011, [2013], '', **{**half, 'series': [{'name': 'X', 'sequence': '2'}]}) is None and y(1911, [1995], '') is None


# ---- F2215 the volume has a name of its own
def test_volume_with_its_own_name():
    f = lambda t, n, no='1', q='1': fix(t, [(n, q)], n, no)
    assert f('Archaios - Monster in der Dunkelheit', 'Archaios') is None and f('Lage, Lage, Leiche - Mörderische Nachbarschaft', 'Lage, Lage, Leiche') is None and f("Yesterday's Gone: Season One", "Yesterday's Gone", '0', '0') is None
    for t, n, no in (('Archaios - Monster in der Dunkelheit', 'Archaios', None), ('Sapiens: A Brief History of Humankind', 'Sapiens', '1'), ('Ayla - Historischer Roman', 'Ayla', '1'), ('Archaios', 'Archaios', '1')): assert f(t, n, no) == [], t


# ---- F2216 - F2218 kinds of books and formats behind the title
@pytest.mark.parametrize('t, want', [('Mord in schottischer Gesellschaft. Ein schottischer Cosy Crime', 'Mord in schottischer Gesellschaft'), ('Einsame Entscheidung. Ein Portugal-Krimi', 'Einsame Entscheidung'), ('Schönes Geld. Ein Sylt Krimi', 'Schönes Geld'),
                                     ('Mörderisches Rendezvous. Ein Krimi aus Südtirol', 'Mörderisches Rendezvous'), ('Passagier 23 / Psychothriller', 'Passagier 23'), ('Mord vor der Premiere - Historischer Roman', 'Mord vor der Premiere'),
                                     ('Berserk of Gluttony (Light Novel) Vol. 4', 'Berserk of Gluttony, Vol. 4'), ('The Eminence in Shadow, (Light Novel), Vol. 2', 'The Eminence in Shadow, Vol. 2'), ('The Saga of Tanya the Evil, Vol. 2 (Light Novel) : Plus Ultra', 'The Saga of Tanya the Evil, Vol. 2: Plus Ultra'),
                                     ('Das Ziel. Ein Roman über Prozessoptimierung', None), ('Robert Enke. Ein allzu kurzes Leben', None), ('Das feinmaschige Netz. Ein Fall für Gunnar Barbarotti', None), ('Overlord, Vol. 4', None)])
def test_kind_behind_the_title(t, want): assert (FR.title1320(t, []) or (None,))[0] == want


def test_kind_is_no_subtitle(monkeypatch):
    monkeypatch.setattr(FR, 'title1320', lambda *a, **k: ('Mord vor der Premiere', 'Historischer Roman')); it = {'id': 'i', 'path': '/media/ebooks/Edmund Crispin/Mord vor der Premiere', 'media': {'metadata': {'title': 'x', 'authorName': 'Edmund Crispin'}}}
    assert E.tail1320('eb', it, 'x', []) == {'title': 'Mord vor der Premiere'}
    monkeypatch.setattr(FR, 'title1320', lambda *a, **k: ('Mythos', 'A Retelling of the Myths')); assert E.tail1320('eb', it, 'x', [])['subtitle'] == 'A Retelling of the Myths'


def test_audiobook_line_after_a_full_stop():
    f = lambda t: (A.title_tagline647(t) or (None,))[0]
    assert f('Gischtgrab. Ein Föhr-Krimi') == 'Gischtgrab' and f('Tod im Teeladen. Ein britischer Cosy Crime') == 'Tod im Teeladen' and not f('Robert Enke. Ein allzu kurzes Leben') and not f('Das Netz. Ein Fall für Gunnar')


# ---- F2219 one row under two names
KOS, LAN = 'King of Scars Duology', 'The Nikolai Lantsov Duology'


def bardugo(mk, ans, src=(('Grishaverse', 6), ('King of Scars', 1)), own=((LAN, '1'),), more=(), title='King of Scars'):
    A.LIBRARY_IDS[:] = ['a']; A.HC_CACHE.clear()
    eb = [mk('e', 'e1', title, list(own), author='Leigh Bardugo'), mk('e', 'e2', 'Rule of Wolves', [(KOS, '2')], author='Leigh Bardugo'), *(mk('e', f'm{i}', t, s, author='Leigh Bardugo') for i, (t, s) in enumerate(more))]
    au = [mk('a', 'a2', 'Rule of Wolves', [(KOS, '2')], author='Leigh Bardugo')]; ans[A.HC_CACHE['e_e1']['id']] = (title, list(src)); return eb, au


def test_second_name_of_one_row(shelf, monkeypatch):  # noqa: F811
    monkeypatch.setattr(A, 'LIBRARY_IDS', ['a']); mk, out, ans, _ = shelf; mk.keep(); eb, au = bardugo(mk, ans); assert E.sub_series1161(eb, au, False, {}) == {'e_e1'} and out == [('e_e1', [(KOS, '1')], 'series_gap1161')]
    out.clear(); assert E.sub_series1161(eb, au, False, {}) == set() and out == []  # the second run has nothing to do


def test_second_name_that_stands_there_already(shelf, monkeypatch):  # noqa: F811
    monkeypatch.setattr(A, 'LIBRARY_IDS', ['a']); mk, out, ans, _ = shelf; mk.keep(); eb, au = bardugo(mk, ans, own=((LAN, '1'), (KOS, '1'))); E.hc_lists1161([A.HC_CACHE['e_e1']['id']]); E.sub_series1161(eb, au, False, {}); assert out == [('e_e1', [(KOS, '1')], 'series_gap1161')]


@pytest.mark.parametrize('kw', [{'src': (('King of Scars', 1), ('The Nikolai Lantsov Duology', 1))}, {'src': (('King of Scars', 1), ('Nikolai', 1))}, {'src': (('Grishaverse', 6),)}, {'src': ()}, {'own': ((LAN, '6'), (KOS, '1'))}, {'own': ((LAN, None), (KOS, '1'))},
                                {'more': (('The Lantsov Tales', [(LAN, '2')]),)}, {'own': (('King of Scars Duology: Nikolai', '1'), (KOS, '1'))}])
def test_two_real_rows_stay(shelf, monkeypatch, kw):  # noqa: F811
    monkeypatch.setattr(A, 'LIBRARY_IDS', ['a']); mk, out, ans, _ = shelf; mk.keep(); eb, au = bardugo(mk, ans, **{'own': ((LAN, '1'), (KOS, '1')), **kw}); E.hc_lists1161([A.HC_CACHE['e_e1']['id']]); E.sub_series1161(eb, au, False, {}); assert out == []


def test_the_audiobook_keeps_the_name(shelf, monkeypatch):  # noqa: F811
    monkeypatch.setattr(A, 'LIBRARY_IDS', ['a']); mk, out, ans, _ = shelf; mk.keep(); eb, au = bardugo(mk, ans, own=((LAN, '1'), (KOS, '1'))); au.append(mk('a', 'a1', 'King of Scars', [(LAN, '1')], author='Leigh Bardugo')); E.hc_lists1161([A.HC_CACHE['e_e1']['id']])
    E.sub_series1161(eb, au, False, {}); assert not any(k == 'e_e1' for k, *_ in out)


# ---- F2212 the subtitle of a one-word title
def test_both_authors_prove_the_book(monkeypatch):
    f = FP.both_people2212; assert f(['Donald J. Trump', 'Tony Schwartz'], ['Donald J. Trump', 'Tony Schwartz']) and not f(['Donald J. Trump'], ['Donald J. Trump']) and not f(['Donald J. Trump', 'Tony Schwartz'], ['Donald J. Trump', 'Charles Leerhsen'])
    for n in ('HC_CACHE', 'MANUAL_FIELDS', 'RESULTS'): monkeypatch.setattr(A, n, {})
    monkeypatch.setattr(A, 'library_nonfiction1103', lambda l: True); monkeypatch.setattr(E, '_same_twin', lambda *a, **k: (None, '')); monkeypatch.setattr(E, 'hc_twin834', lambda *a, **k: None); monkeypatch.setattr(A, 'sub_dropped672', lambda *a: False)
    au = [{'author': {'name': x}} for x in ('Donald J. Trump', 'Tony Schwartz')]; em = {'title': 'Trump', 'language': 'English', 'genres': ['Business'], 'series': [], 'description': 'He makes one phone call after the other, and he calls it an elegance of its own. Here he lets us in for a week.'}
    g = lambda who, hc: E.hc_sub_fill1411('nf', 'nf_x', hc, em, who, '/nf/Donald J. Trump/Trump'); hc = {'id': 5, 'title': 'Trump: The Art of the Deal', 'contributions': au}
    assert g(['Donald J. Trump', 'Tony Schwartz'], hc) == 'The Art of the Deal' and not g(['Donald J. Trump'], hc)
