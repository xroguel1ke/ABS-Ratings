"""F865 missing series of e-books, F866 a title that is only the series label, F867 several volumes with one title, F868 the illustrator as an author, F869 one spelling."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, abs_series as Q, ebook_meta as E
E.A = A


def test_missing_series():
    tol = ['J. R. R. Tolkien']; lib = [('a', "Morgoth's Ring", tol, [('The History of Middle-Earth', '10')]), ('b', 'The Treason of Isengard', tol, [])]
    P = lambda src, t='The Treason of Isengard', books=lib: E.missing_plan865({'b': (t, src)}, books)
    assert P('The History of Middle-Earth #7') == {'b': ('The History of Middle-Earth', '7')}
    assert P('The History of Middle-Earth #10') == {'b': ('The History of Middle-Earth', None)}     # the number is taken
    assert P('The History of Middle-Earth #0') == {'b': ('The History of Middle-Earth', None)}
    assert P('The History of Middle-Earth') == {} and P('The History of Middle-Earth #1-3') == {}    # no volume of it / an omnibus
    assert P('Middle Earth #4.5') == {}                                                              # a series the library does not hold
    assert P('The History of Middle-Earth #7', t='Quite Another Book') == {}
    assert P('The History of Middle-Earth #7', books=[('a', 'X', ['Someone Else'], [('The History of Middle-Earth', '10')]), lib[1]]) == {}
    assert P('The History of Middle-Earth #7', books=[lib[0], ('b', 'The Treason of Isengard', tol, [('Mine', '1')])]) == {}


def test_bare_title(monkeypatch):
    for t in ('The High Republic (Phase III)', 'Star Wars: The High Republic (Phase I)', 'The High Republic'): assert Q.franchise_bare_title696(t, [{'name': 'Star Wars'}]), t
    for t in ('A Valiant Vow', 'Thrawn', 'Phase III'): assert not Q.franchise_bare_title696(t, [{'name': 'Star Wars'}]), t
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: []); monkeypatch.setattr(A, 'MANUAL_FIELDS', {})
    m = {'title': 'The High Republic (Phase III)', 'seriesName': 'Star Wars'}; T = lambda aud, st='ok': monkeypatch.setattr(A, 'RESULTS', {'k': {'status': st, 'compare': {'Titel': [m['title'], aud, '']}}})
    T('Star Wars: The High Republic: A Valiant Vow'); assert E.bare_title866('k', m, 'L') == 'A Valiant Vow'
    assert E.bare_title866('k', {**m, 'title': 'Into the Dark'}, 'L') is None
    T('Star Wars: The High Republic: A Valiant Vow', 'other_edition'); assert E.bare_title866('k', m, 'L') is None
    T('Star Wars: The High Republic (Phase III)'); assert E.bare_title866('k', m, 'L') is None


def test_same_title():
    R = lambda k, sub, q, t='Genghis', l='L': (k, l, t, sub, [('Conqueror', q)])
    g = [R('1', 'Birth of an Empire', '1'), R('2', 'Lords of the Bow', '2')]
    assert E.same_title_plan867(g) == {'1': ('Genghis: Birth of an Empire', 'Genghis', 'Birth of an Empire'), '2': ('Genghis: Lords of the Bow', 'Genghis', 'Lords of the Bow')}
    assert E.same_title_plan867([g[0], R('2', None, '2')]) == {}                       # one volume cannot be told apart
    assert E.same_title_plan867([g[0], R('2', 'A Novel of Rome', '2')]) == {}
    assert E.same_title_plan867([g[0], R('2', 'Book 2', '2')]) == {}
    assert E.same_title_plan867([g[0], R('2', 'Lords of the Bow', '1')]) == {}         # two copies of one volume
    assert E.same_title_plan867([g[0], R('2', 'Lords of the Bow', '2', l='M')]) == {}


def test_side_credit():
    S = lambda n, extra=(): (str(n), 'L', f'Slime, Vol. {n}', ['Fuse', *extra], [('Slime', str(n))])
    rows = [S(n, ['Mitz Vah'] if n in (3, 4) else ()) for n in range(1, 11)]
    assert E.side_credit_plan868(rows) == {'3': ['Mitz Vah'], '4': ['Mitz Vah']}
    assert E.side_credit_plan868([S(n, ['Mitz Vah'] if n < 6 else ()) for n in range(1, 11)]) == {}       # half the series: a real co-author
    assert E.side_credit_plan868(rows[:4]) == {}
    wot = [(str(n), 'L', f'Own Title {n}', ['Robert Jordan', *(['Brandon Sanderson'] if n > 12 else [])], [('The Wheel of Time', str(n))]) for n in range(1, 16)]
    assert E.side_credit_plan868(wot) == {}


def test_guard(monkeypatch):
    monkeypatch.setattr(A, 'SAME_TITLE867', {'k': {'t': 'Genghis: Lords of the Bow', 'b': 'Genghis', 's': 'Lords of the Bow'}}); monkeypatch.setattr(A, 'SIDE_CREDIT868', {'k': [A.name_key('Mitz Vah')]})
    old = {'title': 'Genghis: Lords of the Bow', 'subtitle': '', 'authors': [{'name': 'Fuse'}]}
    assert A.guard867('k', {'title': 'Genghis', 'subtitle': 'Lords of the Bow'}, old) == {}
    assert A.guard867('k', {'title': 'Another Title', 'subtitle': 'Lords of the Bow'}, old) == {'title': 'Another Title', 'subtitle': 'Lords of the Bow'}
    assert A.guard867('k', {'title': 'Genghis'}, {'title': 'Something Else'}) == {'title': 'Genghis'}
    assert A.guard867('k', {'authors': [{'name': 'Fuse'}, {'name': 'Mitz Vah'}]}, old) == {}
    assert A.guard867('k', {'authors': [{'name': 'Mitz Vah'}]}, old) == {}                                       # the illustrator alone never replaces the author
    assert A.guard867('k', {'authors': [{'name': 'Mitz Vah'}]}, {**old, 'authors': []}) == {'authors': [{'name': 'Mitz Vah'}]}   # never a book without an author
    assert A.guard867('x', {'title': 'Genghis'}, old) == {'title': 'Genghis'}


def _lib(monkeypatch, tmp_path, books):
    w = []
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'SAME_TITLE867', {}); monkeypatch.setattr(A, 'SIDE_CREDIT868', {})
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: []); its = {i['id']: i for _, i in books}
    def full(i):
        m = its[i]['media']['metadata']; return {'media': {'tags': [], 'metadata': {**m, 'authors': [{'name': a} for a in E.author_list732(m['authorName'])]}}}
    def upd(i, k, t, up, old, src):
        m = its[i]['media']['metadata']; w.append((i, up)); m.update({a: b for a, b in up.items() if a != 'authors'})
        if 'authors' in up: m['authorName'] = ', '.join(x['name'] for x in up['authors'])
        return True
    monkeypatch.setattr(E, 'full', full); monkeypatch.setattr(A, 'abs_update', upd); return w


def _it(i, t, sub, au, ser): return ('L', {'id': i, 'path': f'/x/{i}', 'media': {'metadata': {'title': t, 'subtitle': sub, 'authorName': au, 'seriesName': ser}}})


def test_passes_settle(monkeypatch, tmp_path):
    books = [_it('1', 'Genghis', 'Birth of an Empire', 'Conn Iggulden', 'Conqueror #1'), _it('2', 'Genghis', 'Lords of the Bow', 'Conn Iggulden', 'Conqueror #2'),
             *[_it(f's{n}', f'Slime, Vol. {n}', None, 'Fuse' + (', Mitz Vah' if n == 3 else ''), f'Slime #{n}') for n in range(1, 8)]]
    w = _lib(monkeypatch, tmp_path, books)
    for _ in range(2): E.side_credit_pass868(books, False, {}); E.same_title_pass867(books, False, {})
    assert w == [('s3', {'authors': [{'name': 'Fuse'}]}), ('1', {'title': 'Genghis: Birth of an Empire', 'subtitle': ''}), ('2', {'title': 'Genghis: Lords of the Bow', 'subtitle': ''})]
    assert json.load(open(tmp_path / 'side_credit868.json')) == {'L_s3': [A.name_key('Mitz Vah')]} and set(json.load(open(tmp_path / 'same_title867.json'))) == {'L_1', 'L_2'}


def test_one_spelling(monkeypatch):
    monkeypatch.setattr(A, 'SERIES_ALIASES', {'L': {'Dark Imperium - Warhammer 40,000': 'Dark Imperium: Warhammer 40,000'}})
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: {'dark imperium: warhammer 40,000'})
    eb = {'title': 'Plague War', 'series': [{'name': 'Dark Imperium: Warhammer 40,000', 'sequence': '2'}], 'authors': [{'name': 'Guy Haley'}]}; ab = {**eb, 'series': [{'name': 'Dark Imperium - Warhammer 40,000', 'sequence': '2'}]}
    assert 'series' not in E.ebook_updates(eb, ab, 'k', {}, 'L')[0] and 'series' in E.ebook_updates(eb, ab, 'k', {})[0]


def test_user_alias(monkeypatch, tmp_path):
    assert A.alias862('any', 'Midnight Library') == A.alias862('x', 'The Midnight Library Series') == 'The Midnight World' and A.alias862('any', 'Midnight Sun') is None
    b = _it('t', 'The Midnight Train', None, 'Matt Haig', 'Midnight Library'); b[1]['path'] = '/x/Matt Haig/The Midnight World/02 - The Midnight Train'
    c = _it('o', 'Other', None, 'Matt Haig', ''); w = _lib(monkeypatch, tmp_path, [b, c])
    monkeypatch.setattr(E, 'full', lambda i: {'media': {'tags': [], 'metadata': {'title': 'The Midnight Train', 'series': [{'name': 'Midnight Library', 'sequence': None}]}}})
    E.user_alias_pass870([b, c], False, {}); assert w[0][1] == {'series': [{'name': 'The Midnight World', 'sequence': '2'}]} and len(w) == 1


# ---- review of the package
def test_missing_series_review(monkeypatch, tmp_path):
    au = ['Michael J. Sullivan']; P = lambda src, *more: E.missing_plan865({'b': ('Hollow World', src), 'c': ('Other World', src)}, [*more, ('b', 'Hollow World', au, [])])
    assert P('Riyria Universe #7', ('a', 'Age of Myth', au, [('The Riyria Chronicles', '1')])) == {}                                       # another series with the same key
    assert P('Riyria Chronicles #7', ('a', 'X', au, [('The Riyria Chronicles (Dramatized Adaptation)', '1')]))['b'][0] == E.ebook_series_name748('The Riyria Chronicles (Dramatized Adaptation)')
    two = P('Riyria Chronicles #7', ('a', 'X', au, [('Riyria Chronicles', '1')]), ('c', 'Other World', au, []))
    assert sorted(str(q) for _, q in two.values()) == ['7', 'None']                                                                          # two books, one number
    assert P('Riyria Chronicles #7', ('a', 'Hollow World', au, [('Riyria Chronicles', '7')])) == {'b': ('Riyria Chronicles', '7')}            # a second copy of the same volume
    b = [_it('a', 'X', None, 'Michael J. Sullivan', 'Riyria Chronicles #1'), _it('b', 'Hollow World', None, 'Michael J. Sullivan', '')]; hc = {'L_b': ('Hollow World', 'Riyria Chronicles #7')}
    w = _lib(monkeypatch, tmp_path, b); monkeypatch.setattr(A, 'USER_DROPS', {'L_b': {'series': ['riyria chronicles']}}); assert E.missing_series865(hc, b, [], False, {}) == set() and not w
    monkeypatch.setattr(A, 'USER_DROPS', {}); monkeypatch.setattr(E, 'hc_twin834', lambda k, m: ('L', {})); assert E.missing_series865(hc, b, [], False, {}) == set() and not w  # twin_step takes it off
    monkeypatch.setattr(E, 'hc_twin834', lambda k, m: None); assert E.missing_series865(hc, b, [], False, {}) == {'L_b'}
    assert b[1][1]['media']['metadata']['seriesName'] == 'Riyria Chronicles #7'                                                             # number_pass859 sees the number


def test_old_alias_is_no_name(monkeypatch):
    """'The Bound and the Broken' -> 'The Bound and The Broken' in the alias table: the twin step and series_step732 wrote 7 e-books to and fro."""
    monkeypatch.setattr(A, 'SERIES_ALIASES', {'L': {'The Bound and the Broken': 'The Bound and The Broken', 'Old': 'Gone', 'A Name': 'B Name', 'C Name': 'B Name'}})
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: {'the bound and the broken', 'b name'})
    assert E.own_names869('L', [('The Bound and the Broken', '1')]) == [('The Bound and the Broken', '1')] and E.own_names869('L', [('Old', '1')]) == [('Old', '1')]
    assert E.own_names869('L', [('A Name', ''), ('C Name', '2')]) == [('B Name', '2')] and E.own_names869('L', [('Midnight Library', '2')]) == [('The Midnight World', '2')]


def test_twin_of_a_retitled_audiobook():
    ab = {'title': 'Genghis: Birth of an Empire', 'subtitle': '', 'authors': [{'name': 'Conn Iggulden'}], 'series': [{'name': 'Conqueror', 'sequence': '1'}], 'language': 'English'}
    up = E.ebook_updates({**ab, 'title': 'Genghis', 'subtitle': 'Birth of an Empire'}, ab, 'k', {})[0]
    assert (up['title'], up['subtitle']) == ('Genghis: Birth of an Empire', '')
    assert 'subtitle' not in E.ebook_updates({**ab, 'title': 'Genghis', 'subtitle': 'A Novel of Khan'}, ab, 'k', {})[0]
    assert E.ebook_updates(ab, ab, 'k', {})[0] == {} and E.title_rules755(ab['title'], [('Conqueror', '1')], ['Conn Iggulden'], 'English', '')[0] == {}


def test_same_title_review(monkeypatch, tmp_path):
    R = lambda k, sub, q: (k, 'L', 'Mistborn', sub, [('Mistborn', q)])
    assert E.same_title_plan867([R('1', 'The Final Empire', '1'), R('2', 'The Well of Ascension', '2')])['1'] == ('The Final Empire', 'Mistborn', 'The Final Empire')
    mk = lambda: [_it('1', 'Genghis', 'Birth Of An Empire', 'Conn Iggulden', 'Conqueror #1'), _it('2', 'Genghis', 'Lords of the Bow', 'Conn Iggulden', 'Conqueror #2')]
    b = mk(); w = _lib(monkeypatch, tmp_path, b); upd = A.abs_update
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, old, src: upd(i, k, t, {**up, **({'title': up['title'].replace(' Of An ', ' of an ')} if 'title' in up else {})}, old, src))
    for _ in range(3): E.same_title_pass867(b, False, {})
    assert len(w) == 2 and b[0][1]['media']['metadata']['title'] == 'Genghis: Birth of an Empire'     # abs_update's small words: no change in every run
    b[1][1]['media']['metadata']['subtitle'] = 'Lords of the Bow'; E.same_title_pass867(b, False, {}); assert w[2:] == [('2', {'subtitle': ''})]                # it came back
    full = E.full; tag = lambda i: {'media': {**full(i)['media'], 'audioFiles': [{'metaTags': {'tagSubtitle': 'Lords of the Bow'}}]}}
    b[1][1]['media']['metadata']['subtitle'] = 'Lords of the Bow'; monkeypatch.setattr(E, 'full', tag); E.same_title_pass867(b, False, {}); assert len(w) == 3   # from the audio tags: no ping-pong
    b2 = mk(); os.remove(tmp_path / 'same_title867.json'); w2 = _lib(monkeypatch, tmp_path, b2); monkeypatch.setattr(A, '_UNDONE_VAL', {('L_2', 'title'): {'genghis: lords of the bow'}})
    monkeypatch.setattr(A, 'journal_last', lambda *a: None); E.same_title_pass867(b2, False, {}); assert [i for i, _ in w2] == ['1']                                  # undone: the subtitle stays too


def test_real_coauthor_stays():
    S = lambda n, extra=(): (str(n), 'L', f'Casual Farming {n}', ['Wolfe Locke', *extra], [('Casual Farming', str(n))])
    late = [S(n, ['Mike Caliban'] if n > 11 else ()) for n in range(1, 14)]; mid = [S(n, ['Mike Caliban'] if n in (4, 5) else ()) for n in range(1, 14)]
    assert E.side_credit_plan868(late) == {}                                                             # joined for the last volumes
    assert set(E.side_credit_plan868(mid)) == {'4', '5'} and E.side_credit_plan868([*mid, ('x', 'L', 'His Own', ['Mike Caliban'], [])]) == {}   # a writer of his own books
    assert E.side_credit_plan868([S(n, ['Art'] if n == 13 else ()) for n in range(1, 14)], {'4': [A.name_key('Art')]}) == {'13': ['Art']}      # removed on #4 before


def test_guard_review(monkeypatch):
    monkeypatch.setattr(A, 'SAME_TITLE867', {'k': {'t': 'Genghis: Lords of the Bow', 'b': 'Genghis', 's': 'Lords of the Bow'}}); monkeypatch.setattr(A, 'SIDE_CREDIT868', {})
    assert A.guard867('k', {'subtitle': 'Lords of the Bow'}, {'subtitle': ''}, 'Genghis: Lords of the Bow') == {}    # the caller's old_meta names no title
    old = {'title': 'Genghis: Lords of the Bow'}
    assert A.guard867('k', {'title': 'Genghis Lords of The Bow', 'subtitle': 'Lords of the Bow (Conqueror, Book 2)'}, old) == {}      # Audible's own title of #2
    assert A.guard867('k', {'subtitle': ''}, old) == {'subtitle': ''} and A.guard867('k', {'subtitle': 'A Novel'}, old) == {'subtitle': 'A Novel'}


def test_user_alias_without_table(monkeypatch):
    monkeypatch.setattr(A, 'SERIES_ALIASES', {}); assert A.lib_series818('Midnight Library') == 'The Midnight World'


def test_bare_title_takes_its_subtitle(monkeypatch, tmp_path):
    b = [_it('1', 'The High Republic (Phase III)', 'A Valiant Vow', 'Justina Ireland', 'Star Wars')]; w = _lib(monkeypatch, tmp_path, b)
    monkeypatch.setattr(A, 'RESULTS', {'L_1': {'status': 'ok', 'compare': {'Titel': ['', 'Star Wars: The High Republic: A Valiant Vow', '']}}})
    for _ in range(2): E.fixed_series_pass860(b, False, {})
    assert w[0] == ('1', {'title': 'A Valiant Vow', 'subtitle': ''}) and sum('title' in u for _, u in w) == 1


def test_bare_title_of_the_ebook(monkeypatch, tmp_path):
    """The e-book beside the audiobook gets the title in the same run (it is due again only after 90 days)."""
    b = [_it('1', 'The High Republic (Phase III)', None, 'Justina Ireland', 'Star Wars'), _it('2', 'The High Republic (Phase III)', None, 'Justina Ireland', 'Star Wars'), _it('3', 'The High Republic (Phase III)', None, 'Someone Else', 'Star Wars')]
    b = [('L' if n == 0 else 'EB', i) for n, (_, i) in enumerate(b)]; w = _lib(monkeypatch, tmp_path, b); monkeypatch.setattr(A, 'LIBRARY_IDS', ['L'])
    for (_, i), r in zip(b, ('audiobooks', 'ebooks', 'ebooks')): i['path'] = f'/data/media/books/{r}/Justina Ireland/Star Wars/08 - The High Republic (Phase III)'
    monkeypatch.setattr(A, 'RESULTS', {'L_1': {'status': 'ok', 'compare': {'Titel': ['', 'Star Wars: The High Republic: A Valiant Vow', '']}}})
    E.fixed_series_pass860(b, False, {}); assert [(i, u['title']) for i, u in w if 'title' in u] == [('1', 'A Valiant Vow'), ('2', 'A Valiant Vow')]


def test_joined_series_gets_its_number(monkeypatch, tmp_path):
    b = _it('t', 'The Midnight Train', None, 'Matt Haig', 'The Midnight World'); b[1]['path'] = '/x/Matt Haig/The Midnight World/02 - The Midnight Train'; w = _lib(monkeypatch, tmp_path, [b]); ser = [{'name': 'The Midnight World', 'sequence': None}]
    monkeypatch.setattr(E, 'full', lambda i: {'media': {'tags': [], 'metadata': {'title': 'The Midnight Train', 'series': ser}}})
    E.user_alias_pass870([b], False, {}); assert w == [('t', {'series': [{'name': 'The Midnight World', 'sequence': '2'}]})]
    ser[0]['sequence'] = '2'; E.user_alias_pass870([b], False, {}); assert len(w) == 1
