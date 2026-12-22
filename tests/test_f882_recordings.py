import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A


def test_foreign_recording():
    F = lambda n, r, m=1370, a=1415: A.foreign_recording882(m * 60, n, {'narrators_raw': r, 'runtime_sec': a * 60})
    assert F(['George Guidall', 'Davina Porter'], ['Dylan Reilly Fitzpatrick', 'Imani Jade Powers', 'Scott Brick'])
    assert not F(['George Guidall'], ['George Guidall', 'Scott Brick']) and not F(['Full Cast'], ['Scott Brick']) and not F([], ['Scott Brick'])
    assert not F(['George Guidall'], ['Scott Brick'], 1370, 1372) and not A.foreign_recording882(100, ['X Y'], None)


def test_missing_series_shared_and_umbrella(monkeypatch):
    import ebook_meta as E; monkeypatch.setattr(E, 'A', A)
    n = 'Star Wars: From a Certain Point of View'
    lib = [('a', 'From a Certain Point of View', ['Renée Ahdieh'], [(n, '1')]), ('b', 'From a Certain Point of View: Return of the Jedi', ['Olivie Blake'], [(n, '3')])]
    t = 'From a Certain Point of View: The Empire Strikes Back'; own = ('c', t, ['Seth Dickinson'], [])
    assert E.missing_plan865({'c': (t, 'star wars: from a certain point of view #2')}, [*lib, own]) == {'c': (n, '2')}
    assert not E.missing_plan865({'c': (t, 'star wars: from a certain point of view #2')}, [lib[0], own])  # one other author only
    U = lambda *b: E.umbrella_plan884([('k', *b)]).get('k')
    assert U('The Last Jedi: Expanded Edition', '', '2018', 'this official adaptation of <em>Star Wars: The Last Jedi </em>expands') == 'Star Wars'
    assert U('Battlefront: Twilight Company (Star Wars)', '', '2015', '') == 'Star Wars' and U('I, Jedi: Star Wars Legends', '', '1998', '') == 'Star Wars Legends'
    assert not U('Heir to the Empire (Star Wars)', '', '1991', '') and not U('Dune', '', '2020', 'for fans of Star Wars') and not U('X (Star Wars)', 'Star Wars', '2020', '')
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(A, 'HC_CACHE', {'L_1': {'t': 'Rubicon', 'sp': ['history of rome', 1.0]}, 'L_2': {'sp': ['x', None]}})
    it = lambda i, **k: ('L', {'id': i, 'media': {'metadata': {'title': 'Rubicon', **k}}})
    assert E.audio_series883([it('1'), it('2')]) == {'L_1': ('Rubicon', 'history of rome #1')} and not E.audio_series883([it('1', seriesName='History of Rome #1')])


def test_same_reader_is_no_foreign_recording():
    F = lambda n, r, **k: A.foreign_recording882(1442 * 60, n, {'narrators_raw': r, 'runtime_sec': 1453 * 60, **k})
    assert not F(['Mark Williams'], ['Mark Williams DPhil']) and not F(['Paul M. Sutter'], ['Paul M. Sutter PhD'])       # 'The Dawn of Everything', 'How to Die in Space'
    assert not F(['Steven Kaplan'], ['Stephen Kaplan']) and not F(['Dylan Fitzpatrick'], ['Dylan Reilly Fitzpatrick']) and not F(['Ichika Isshiki'], ['Isshiki Ichika'])
    assert not F(['Random House Audio'], ['Marc Thompson'], meta_raw={'publisher': 'Random House Audio'}) and F(['George Guidall'], ['Scott Brick']) and F(['Dan Stevens'], ['Dan Brown'])


def test_wrong_asin_entry_stays_on_the_list():
    from datetime import datetime, timezone
    x = lambda why: {'key': 'L_1', 'kind': 'asin', 'candidate': 'B01', 'reason': why}; it = lambda a: {'id': '1', 'media': {'metadata': {'title': 'Dune', 'asin': a}}}
    R = lambda why, a: A._revalidate_entry698(x(why), it(a), {}, datetime.now(timezone.utc)); bad = 'ASIN belongs to another recording (other narrator and runtime) and no safe replacement was found'
    assert R(bad, 'B01') is None and R(bad, 'B02')[0] == 'resolved'            # was closed in the next run: 'ABS has the proposed ASIN now'
    assert R('weak evidence for an ASIN change', 'B01')[0] == 'resolved' and R('weak evidence for an ASIN change', 'B02') is None


def test_wrong_asin_entry_is_no_applied_proposal(monkeypatch, tmp_path):
    f = str(tmp_path / 'q.json'); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'REVIEW_FILE', f)
    A.rw_json(f, [{'key': 'L_1', 'kind': 'asin', 'candidate': 'B01', 'status': 'open', 'reason': 'ASIN belongs to another recording (other narrator and runtime) and no safe replacement was found'},
                  {'key': 'L_1', 'kind': 'asin', 'candidate': 'B01', 'status': 'open', 'reason': 'weak evidence for an ASIN change'}])
    assert A.review_drop_applied('L', [{'id': '1', 'media': {'metadata': {'asin': 'B01'}}}]) == 1 and [x['status'] for x in A.rw_json(f)] == ['open', 'obsolete']


def _pair(monkeypatch, books, **state):
    """books {id: (library, title, author, seriesName, year, description, path)} -> (audio, ebooks, writes); library A = audiobooks."""
    import ebook_meta as E; monkeypatch.setattr(E, 'A', A); w = []
    its = {i: {'id': i, 'path': b[6], 'media': {'tags': [], 'metadata': {'title': b[1], 'authorName': b[2], 'seriesName': b[3], 'publishedYear': b[4], 'description': b[5], 'language': 'English', 'genres': ['Science Fiction']}}} for i, b in books.items()}
    def full(i):
        m = its[i]['media']['metadata']; return {'media': {'tags': its[i]['media']['tags'], 'metadata': {**m, 'series': [{'name': n, 'sequence': q or None} for n, q in A.split_series_name(m['seriesName'], None)]}}}
    monkeypatch.setattr(E, 'full', full); monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, old, src: w.append((i, [(s['name'], s['sequence']) for s in up['series']])) or True)
    for n in ('HC_CACHE', 'MANUAL_FIELDS', 'OVERRIDES', 'USER_DROPS'): monkeypatch.setattr(A, n, state.get(n, {}))
    au, eb = ([(b[0], its[i]) for i, b in books.items() if (b[0] == 'A') == x] for x in (True, False))
    by = {('__folder__', E.folder_key739(it['path'])): (l, it) for l, it in au}
    monkeypatch.setattr(E, '_AUDIO_BY750', by); monkeypatch.setattr(E, '_CTX759', {}); monkeypatch.setattr(E, 'lib_series_names732', lambda l: None)
    E.index_hc833(au); return E, au, eb, w


def test_series_for_audiobook_and_its_ebook(monkeypatch):
    p = '/data/media/books/%s/Tom Holland/%s'; H = 'History of Rome'
    b = {'r': ('A', 'Rubicon', 'Tom Holland', '', '2003', '', p % ('non_fiction_audiobooks', 'Rubicon {Mark Meadows}')), 'd': ('A', 'Dynasty', 'Tom Holland', H + ' #2', '2015', '', p % ('non_fiction_audiobooks', 'Dynasty')),
         'e': ('E', 'Rubicon: The Triumph and Tragedy', 'Tom Holland', '', '2003', '', p % ('non_fiction_books', 'Rubicon'))}
    hc = {'A_r': {'id': 5, 't': 'Rubicon', 'sp': ['history of rome', 1.0]}, 'E_e': {'id': 5}}
    E, au, eb, w = _pair(monkeypatch, b, HC_CACHE=hc)
    for _ in range(2): E.missing_series865(E.audio_series883(au), eb, au, False, {})  # the audiobook was taken for its own twin and skipped
    assert w == [('r', [(H, '1')]), ('e', [(H, '1')])]
    for st in ({'MANUAL_FIELDS': {'A_r': {'series': 1}}}, {'OVERRIDES': {'A_r': {'ignore': True}}}, {'USER_DROPS': {'A_r': {'series': [H.lower()]}}}):
        E, au, eb, w = _pair(monkeypatch, b, HC_CACHE=hc, **st); E.missing_series865(E.audio_series883(au), eb, au, False, {}); assert not w, st  # nor its e-book: twin_step would take it off


def test_umbrella_for_both_editions(monkeypatch):
    p = '/data/media/books/%s/Alexander Freed/Battlefront%s'; t = 'Battlefront: Twilight Company'
    b = lambda s='', g='ebooks': {'a': ('A', t + ' (Star Wars)', 'Alexander Freed', s, '2015', '', p % ('audiobooks', ' {Jonathan Davis}')), 'e': ('E', t, 'Alexander Freed', '', '2015', '', p % ('ebooks', ''))}
    E, au, eb, w = _pair(monkeypatch, b())
    for _ in range(2): E.umbrella_pass884(eb, au, False, {})
    assert w == [('a', [('Star Wars', None)]), ('e', [('Star Wars', None)])]
    E, au, eb, w = _pair(monkeypatch, {'a': (*b()['a'][:1], t, *b()['a'][2:]), 'e': (*b()['e'][:5], f'the novel Star Wars: {t} tells', b()['e'][6])}); E.umbrella_pass884(eb, au, False, {})
    assert [x[0] for x in w] == ['a', 'e']                                          # only the e-book's text proves it: twin_step took it off again
    E, au, eb, w = _pair(monkeypatch, b(), MANUAL_FIELDS={'A_a': {'series': 1}}); E.umbrella_pass884(eb, au, False, {}); assert not w
    E, au, eb, w = _pair(monkeypatch, b()); au[0][1]['media']['metadata']['genres'] = eb[0][1]['media']['metadata']['genres'] = ['History']; E.umbrella_pass884(eb, au, False, {}); assert not w  # no novel
    monkeypatch.setenv('FRANCHISE_UMBRELLA_MODE', 'none'); E, au, eb, w = _pair(monkeypatch, b()); E.umbrella_pass884(eb, au, False, {}); assert not w


def test_shared_star_wars_series_brings_the_umbrella(monkeypatch):
    n = 'Star Wars: From a Certain Point of View'; f = 'From a Certain Point of View'; t = f + ': The Empire Strikes Back'; p = '/data/media/books/ebooks/%s/x'
    E, au, eb, w = _pair(monkeypatch, {'a': ('E', f, 'Renée Ahdieh', n + ' #1', '2017', '', p % 'a'), 'b': ('E', f + ': Return of the Jedi', 'Olivie Blake', n + ' #3', '2023', '', p % 'b'), 'c': ('E', t, 'Seth Dickinson', '', '2020', '', p % 'c')})
    E.missing_series865({'E_c': (t, 'star wars: from a certain point of view #2')}, eb, au, False, {}); assert w == [('c', [(n, '2'), ('Star Wars', None)])]


def test_audiobook_series_named_like_the_book(monkeypatch):
    b = {'a': ('A', 'Tigana', 'Guy Kay', '', '1990', '', '/x/audiobooks/Guy Kay/Tigana'), 'e': ('E', 'Second Tale', 'Guy Kay', 'Tigana #2', '1995', '', '/x/ebooks/Guy Kay/Second Tale')}
    E, au, eb, w = _pair(monkeypatch, b, HC_CACHE={'A_a': {'id': 1, 't': 'Tigana', 'sp': ['tigana', 1.0]}})
    E.missing_series865(E.audio_series883(au), eb, au, False, {}); assert not w      # the audiobook run takes such a series off (F315)


def test_swapped_author_and_narrator_prove_nothing():
    aud = {'narrators_raw': ['Michael Kramer'], 'authors_raw': ['Brandon Sanderson'], 'runtime_sec': 60000}
    assert not A.foreign_recording882(50000, ['Brandon Sanderson'], aud, ['Michael Kramer'])  # the fields are swapped: the product repairs them
    assert A.foreign_recording882(50000, ['Brandon Sanderson'], aud, ['Brandon Sanderson'])  # the author reads this one, another reader the product
    assert A.foreign_recording882(50000, ['Kate Reading'], aud, ['Brandon Sanderson'])
