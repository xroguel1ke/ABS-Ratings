"""F1092: an e-book follows its audiobook in every run, not only when it is due itself (the real twin_pass1092 / twin_step / abs_update). F1093: a number between two volumes the other edition holds."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pytest
import abs_ratings as A
import brake as BR
import ebook_meta as E
from test_f924_main_fields import AU, EB, lib  # noqa: F401 (fixture)

G = ['Fantasy', 'Epic Fantasy']


class Session:
    ok, asked = True, 0

    def patch(self, *a, **k): self.asked += 1; return type('R', (), {'status_code': 200 if self.ok else 500, 'text': '', 'json': lambda s: {}})()
    def get(self, *a, **k): return type('R', (), {'status_code': 200, 'text': '', 'json': lambda s: {}})()


@pytest.fixture
def two(lib, monkeypatch):
    """An audiobook and its e-book in the same folder; two.run() = the pass -> [(field, new)] written."""
    lib.a = lib.add(AU, 'a', 'The End', ['Ann Lee'], folder='Ann Lee/The End {X}'); lib.e = lib.add(EB, 'e', 'The End', ['Ann Lee'], folder='Ann Lee/The End')
    for k in (lib.a, lib.e): lib.md(k)['genres'] = list(G)
    lib.state, lib.reads, lib.s, full = {'e': {'t': 1}}, [], Session(), E.full
    for n, v in dict(DRY_RUN=False, abs_session=lib.s, _AUTHORS_OFF917={}, _GENRES_EB1092=set(), HC_CACHE={}).items(): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', [EB]); monkeypatch.setattr(E, 'full', lambda i: lib.reads.append(i) or full(i)); monkeypatch.setattr(E, 'items', lambda l_: [x for _, x in lib.list(l_)])
    monkeypatch.setattr(A.BR, 'held', lambda *a: False)

    def run(faulty=(), only=None, dry=False):
        lib.out.clear(); lib.reads.clear(); audio = {x['path']: (l_, x) for l_, x in lib.list(AU)}; by = E.audio_index1092(audio); E._AUDIO_BY750.clear(); E._AUDIO_BY750.update(by); E.index_hc833(audio.values()); E.genre_index1092(audio, lib.list(EB))
        E.twin_pass1092(lib.list(EB), audio, by, {}, {}, lib.state, set(faulty), dry, {}, only); return [(f, v) for _, f, v in lib.out]
    lib.go = run
    yield lib
    E._AUDIO_BY750.clear(); E._AUDIO_GENRES752.clear(); E._AUDIO_GENRE_NAMES755.clear(); E._ORDERS1092.clear()


def test_the_audiobook_changed_later(two):
    assert two.go() == [] and two.reads == []  # the same values: no book is read
    two.md(two.a).update(genres=[*G, 'LitRPG'], subtitle='A Tale of Two'); assert sorted(two.go()) == [('genres', [*G, 'LitRPG']), ('subtitle', 'A Tale of Two')]
    assert two.go() == [] and two.reads == []


def test_your_values_and_locks_stay(two, monkeypatch):
    two.md(two.a).update(genres=['LitRPG'], subtitle='A Tale of Two'); it = two.its['e']['media']
    it['tags'] = ['lock_genres', 'lock_subtitle']; assert two.go() == [] and not two.reads
    it['tags'] = ['lock_all']; assert two.go() == []
    it['tags'] = []; monkeypatch.setattr(A, 'MANUAL_FIELDS', {two.e: {'genres': {}, 'subtitle': {}}}); assert two.go() == [] and not two.reads


@pytest.mark.parametrize('why', ['new', 'faulty', 'missing', 'unchecked', 'other language', 'other volume'])
def test_not_for(two, why):
    two.md(two.a)['genres'] = [*G, 'LitRPG']; bad = ()
    if why == 'new': two.state.clear()
    if why == 'faulty': bad = [two.e]
    if why == 'missing': two.its['e']['isMissing'] = True
    if why == 'unchecked': A.RESULTS[two.a] = {}
    if why == 'other language': two.md(two.a)['language'] = 'German'
    if why == 'other volume':
        two.md(two.a)['series'], two.md(two.e)['series'] = [{'name': 'Ends', 'sequence': '1'}], [{'name': 'Ends', 'sequence': '2'}]; two.md(two.a)['title'] = 'Ends 1'; two.md(two.e)['title'] = 'Ends 2'; two.sync('a'); two.sync('e')
    assert two.go(bad) == []


def test_one_difference_once_but_not_lost(two, monkeypatch):
    two.md(two.a)['genres'] = [*G, 'LitRPG']; two.s.ok = False; assert two.go() == [] and two.s.asked and 'tg' not in two.state['e']  # an error of ABS: again next run
    two.s.ok = True; monkeypatch.setattr(A, 'brake922', lambda *a: True); monkeypatch.setattr(A.BR, 'held', lambda *a: True); assert two.go() == [] and 'tg' not in two.state['e']  # the brake holds it: again
    monkeypatch.setattr(A.BR, 'held', lambda *a: False); monkeypatch.setattr(A, 'brake922', lambda *a: False); monkeypatch.setattr(A, '_UNDONE_VAL', {(two.e, 'genres'): {A.listing_value('genres', [*G, 'LitRPG'])}})
    assert two.go() == [] and two.reads and two.go() == [] and not two.reads  # you undid it: looked at once
    monkeypatch.setattr(A, '_UNDONE_VAL', {}); two.md(two.a)['genres'] = [*G, 'Horror']; assert two.go() == [('genres', [*G, 'Horror'])]  # another difference
    assert 'ebook_twin725' in BR.EVERY_RUN


def test_a_dry_run_notes_nothing(two):
    two.md(two.a)['genres'] = [*G, 'LitRPG']; two.go(dry=True); assert 'tg' not in two.state['e']


def test_a_name_our_run_took_off_the_audiobook(two, monkeypatch):
    two.md(two.a)['authors'] = [{'name': 'Ann Lee'}, {'name': 'Sharon Gelman'}]; two.sync('a'); monkeypatch.setattr(A, '_AUTHORS_OFF917', {two.a: {A.name_key('Sharon Gelman')}})
    two.md(two.a)['genres'] = [*G, 'LitRPG']; assert two.go() == [('genres', [*G, 'LitRPG'])]
    monkeypatch.setattr(A, '_AUTHORS_OFF917', {}); assert two.go() == [('authors', ['Ann Lee', 'Sharon Gelman'])]  # a real co-author comes


def test_a_copy_of_the_ebooks_genres_is_no_witness(two, monkeypatch):
    """'D-Day', 'Stalingrad': filled from the e-book (F812), then the library's genre step took 'History' off the audiobook"""
    monkeypatch.setattr(A, '_GENRES_EB1092', {two.a}); two.md(two.a)['genres'] = ['Fantasy']; assert two.go() == []
    two.md(two.a)['genres'] = [*G, 'LitRPG']; assert two.go() == [('genres', [*G, 'LitRPG'])]  # a gain is taken


def test_where_the_audiobooks_genres_came_from(monkeypatch, tmp_path):
    p = tmp_path / 'changes.jsonl'; j = lambda src, old, new: json.dumps({'run': 'r', 'ts': '2026-12-22T12:00:00+00:00', 'item': 'a', 'key': 'L_a', 'field': 'genres', 'old': old, 'new': new, 'source': src, 'dry_run': False})
    def go(*rows):
        p.write_text('\n'.join(rows) + '\n'); A._JOURNAL_LAST.clear(); A._GENRES_EB1092.clear(); return A.genres_from_ebook1092('L_a')
    monkeypatch.setattr(A, 'CHANGES_FILE', str(p)); monkeypatch.setattr(A, '_undone_ids', lambda: set()); monkeypatch.setattr(A, '_JOURNAL_LAST', {}); monkeypatch.setattr(A, '_GENRES_EB1092', set())
    fill = j('ebook_fill812', ['Audiobook'], ['History', 'War'])
    assert go(fill) and go(fill, j('genre_cleanup', ['History', 'War'], ['War'])) and not go(fill, j('audible_meta', ['War'], ['Military'])) and not go(fill, j('applied:book-1', ['War'], ['Military'])) and not go(j('genre_series', [], ['War']))


@pytest.mark.parametrize('case,kept', [('nothing known', False), ('Hardcover', True), ('series', True), ('led', True), ('elsewhere', True), ('both ways', False)])
def test_the_order_of_the_authors(two, monkeypatch, case, kept):
    """'Guernsey' (F889), 'Threat Vector', 'Bastille vs. the Evil Librarians', 'Black Holes' keep theirs; 'Soonish' takes the audiobook's"""
    own, other, s = ['Tom Clancy', 'Mark Greaney'], ['Mark Greaney', 'Tom Clancy'], [('Jack Ryan', '13')]
    for k, au in ((two.a, other), (two.e, own)): two.md(k).update(authors=[{'name': x} for x in au], series=[{'name': n, 'sequence': q} for n, q in s] if case in ('series', 'led') else []); two.sync(k.split('_')[1])
    if case == 'Hardcover': monkeypatch.setattr(A, 'CO_AUTHORS889', {two.e: {'a': ['Tom Clancy'], 't': 'The End'}})
    if case == 'series': two.add(AU, 'b', 'Locked On', own, [('Jack Ryan', '12')])
    if case == 'led': two.add(AU, 'b', 'Patriot Games', ['Tom Clancy'], [('Jack Ryan', '1')]); two.add(AU, 'c', 'Red Rabbit', ['Tom Clancy'], [('Jack Ryan', '2')])
    if case in ('elsewhere', 'both ways'): two.add(AU, 'b', 'Locked On', own)
    if case == 'both ways': two.add(AU, 'c', 'Command', other)
    assert two.go() == ([] if kept else [('authors', other)])


def test_no_franchise_name_as_genre(two):
    two.md(two.a)['genres'] = ['Star Wars Canon', *G, 'LitRPG']; assert two.go() == [('genres', [*G, 'LitRPG'])]


def test_an_import_brings_only_its_own_ebook_in_line(two, monkeypatch, tmp_path):
    two.add(AU, 'b', 'Another', ['Bo Ek'], folder='Bo Ek/Another {Y}'); e2 = two.add(EB, 'f', 'Another', ['Bo Ek'], folder='Bo Ek/Another'); p = tmp_path / 'ebook_state.json'
    for i_ in 'ab': two.its[i_]['media']['metadata']['genres'] = [*G, 'LitRPG']
    p.write_text(json.dumps({'e': {'t': 5}, 'f': {'t': 5}})); monkeypatch.setattr(E, 'load_year_journal', dict); monkeypatch.setattr(E, 'plan_links', dict); monkeypatch.setattr(A, 'EBOOK_FAULTS_FILE', str(tmp_path / 'none.json'))
    two.its['e']['updatedAt'] = 3; orig = A.abs_update
    monkeypatch.setattr(A, 'abs_update', lambda i, *a, **k: two.its[i].update(updatedAt=9) or orig(i, *a, **k))
    two.out.clear(); E.twins_now1092(A, {two.a}, str(p), False); st = json.loads(p.read_text())
    assert [(k, f) for k, f, _ in two.out] == [(two.e, 'genres')] and st['e']['t'] == 1009 and st['f'] == {'t': 5} and e2  # our own write makes the e-book not due
    two.out.clear(); E.twins_now1092(A, {two.e}, str(p), False); assert two.out == []


# ------------------------------------------------------------------------------------------------ review: a right value of the e-book is not lost to a poorer one
@pytest.fixture
def hist(two, monkeypatch):
    """two.h(key, **sets): where the genres came from"""
    src = {}; monkeypatch.setattr(A, 'genre_history1092', lambda k: src.get(k) or {}); monkeypatch.setattr(A, '_LIB_NF756', {'_loaded': True, AU: False, EB: False}); monkeypatch.setattr(A, 'GENRE_MAX', 6)
    two.h = lambda k, **v: src.__setitem__(k, {f: set(x) for f, x in v.items()}); return two


@pytest.mark.parametrize('case,want', [('volume 1 has it', ['Fantasy', 'Horror', 'LitRPG']), ('no volume has it', ['Horror']), ('a guess of ours', ['Horror']), ('the series rule took it off', ['Horror', 'LitRPG'])])
def test_a_genre_the_file_names_and_the_series_has(hist, case, want):
    """'Invasion' (Viceroy's Pride #2) keeps LitRPG, 'The One Tree' does not keep Science Fiction"""
    two = hist; s = [('Pride', '2')]
    for k, g in ((two.a, ['Horror']), (two.e, ['Fantasy', 'LitRPG'])): two.md(k).update(genres=g, series=[{'name': n, 'sequence': q} for n, q in s]); two.sync(k.split('_')[1])
    b = two.add(AU, 'b', 'Twilight', ['Ann Lee'], [('Pride', '1')]); two.md(b)['genres'] = ['Romance'] if case == 'no volume has it' else ['Fantasy', 'LitRPG']
    two.h(two.e, given=['fantasy', 'litrpg'] if case == 'a guess of ours' else [], file=[] if case == 'a guess of ours' else ['fantasy', 'litrpg'])
    if case.startswith('the series rule'): two.h(two.a, off=['fantasy'])
    assert two.go() == [('genres', want)] and two.go() == [] and two.md(two.e)['genres'] == want
    two.state['e'].pop('tg'); assert two.go() == [] and not two.reads  # the second look says the same without the mark


def test_what_audible_said_about_the_ebook(hist):
    """'The Scarlet Pimpernel' keeps Historical Fiction and Romance; 'Classics' (own rule) and Fantasy / Science Fiction (series check) do not count"""
    two = hist; two.md(two.a)['genres'] = ['Literary Fiction', 'Drama']; x = ['Classics', 'Historical Fiction', 'Fantasy', 'Romance', 'Espionage']; two.md(two.e)['genres'] = x; two.add(AU, 'b', 'Other', ['Bo Ek'], genres=[])
    two.md('audlib_b')['genres'] = x; two.h(two.e, audible=['classics', 'historicalfiction', 'fantasy', 'romance', 'espionage'])
    assert two.go() == [('genres', ['Historical Fiction', 'Romance', 'Literary Fiction', 'Drama', 'Espionage'])] and two.go() == []


def test_non_fiction_topics_and_series(hist, monkeypatch):
    two = hist; monkeypatch.setattr(A, '_LIB_NF756', {'_loaded': True, AU: True, EB: True}); both = lambda i, t, q, g: [two.md(two.add(l_, i + l_[0], t, ['Ann Lee'], [('Lives', q)])).update(genres=g) for l_ in (AU, EB)]
    two.md(two.a)['genres'] = ['Murder']; two.md(two.e)['genres'] = ['United States', 'Humorous', 'History']; both('x', 'Words', '9', ['United States', 'Humorous', 'History'])
    assert two.go() == [('genres', ['Humorous', 'History', 'Murder'])] and two.go() == []  # 'Assassination Vacation': the file names them
    both('p', 'My Bondage', '1', ['History', 'Slavery']); both('q', 'My Freedom', '2', ['Slavery', 'History']); two.its.pop('xa'); two.its.pop('xe')
    for k, g in ((two.a, ['Murder']), (two.e, ['Slavery', 'Poetry'])): two.md(k).update(genres=g, series=[{'name': 'Lives', 'sequence': '3'}]); two.sync(k.split('_')[1])
    two.h(two.e, given=['slavery', 'poetry']); assert two.go() == [('genres', ['Murder', 'Slavery'])]  # 'Frederick Douglass': every other volume has it


def test_a_shelf_the_series_lent_is_not_taken(hist):
    """'Die Spur der Bücher': Dystopian comes from the other volumes, which are Science Fiction, this one is not"""
    two = hist; two.md(two.a)['genres'] = [*G, 'Dystopian']; two.h(two.a, lent=['dystopian']); assert two.go() == [] and not two.reads
    two.h(two.a); assert two.go() == [('genres', [*G, 'Dystopian'])]  # Audible's own


def test_where_genres_came_from(monkeypatch, tmp_path):
    p = tmp_path / 'changes.jsonl'; j = lambda k, src, old, new: json.dumps({'run': 'r', 'ts': '2026-12-22T12:00:00+00:00', 'item': k, 'key': 'L_' + k, 'field': 'genres', 'old': old, 'new': new, 'source': src, 'dry_run': False})
    p.write_text('\n'.join([j('e', 'ebook_fields733', ['litrpg', 'Fiction'], ['LitRPG']), j('e', 'ebook_twin725', ['LitRPG'], ['LitRPG', 'Horror']), j('f', 'ebook_genres825', [], ['Romance']), j('g', 'ebook_series_genres761', [], ['War']), j('g', 'ebook_fields733', ['War'], ['War']), j('h', 'ebook_twin725', ['Western'], ['Horror']),
                             j('a', 'audible_meta', ['Adventure'], ["Children's Audiobooks", 'Fantasy']), j('a', 'genre_cleanup', ["Children's Audiobooks", 'Fantasy'], ['Fantasy']), j('a', 'genre_series', ['Fantasy'], ['Dystopian']), j('b', 'genre_series', [], ['Dystopian']), j('b', 'audible_meta', ['Dystopian'], ['Dystopian', 'War'])]) + '\n')
    monkeypatch.setattr(A, 'CHANGES_FILE', str(p)); monkeypatch.setattr(A, '_undone_ids', lambda: set())
    for n in ('_JOURNAL_LAST', '_GENRES_SRC1092'): monkeypatch.setattr(A, n, {})
    h = lambda k, f: A.genre_history1092('L_' + k)[f]
    assert 'litrpg' in h('e', 'file') and h('e', 'given') == {'horror'} and h('f', 'audible') == {'romance'} and not h('f', 'file') and not h('g', 'file') and h('h', 'file') == {'western'}
    assert h('a', 'off') == {'childrensbooks', 'fantasy'} and h('a', 'lent') == {'dystopian'} and not h('b', 'lent') and A.genre_history1092('L_z') == {}


@pytest.mark.parametrize('aud,hc,kept', [('Frank Verstraete, Céline Broeckaert', 'Frank Verstraete, Céline Broeckaert', True), ('Frank Verstraete, Céline Broeckaert', '', True), ('Céline Broeckaert, Frank Verstraete', 'Frank Verstraete, Céline Broeckaert', False), ('', '', False)])
def test_the_order_the_sources_give(two, aud, hc, kept):
    """'Why Nobody Understands Quantum Physics': Audible and Hardcover name Verstraete first like the e-book; only the audiobook in ABS does not"""
    own = ['Frank Verstraete', 'Céline Broeckaert']
    for k, au in ((two.a, own[::-1]), (two.e, own)): two.md(k)['authors'] = [{'name': x} for x in au]; two.sync(k.split('_')[1])
    A.RESULTS[two.a]['compare']['Autor'] = [', '.join(own), aud, hc]; assert two.go() == ([] if kept else [('authors', own[::-1])])


def test_abs_gone_in_the_middle_and_a_deleted_book(two, monkeypatch):
    for i in range(9): two.md(two.add(AU, f'a{i}', f'Tale {i}x', ['Bo Ek'], folder=f'Bo Ek/T{i}'))['genres'] = [*G, 'LitRPG']; two.md(two.add(EB, f'e{i}', f'Tale {i}x', ['Bo Ek'], folder=f'Bo Ek/T{i}'))['genres'] = list(G); two.state[f'e{i}'] = {'t': 1}
    full, asked = E.full, []; monkeypatch.setattr(E, 'full', lambda i: asked.append(i) or (_ for _ in ()).throw(OSError('gone'))); assert two.go() == [] and len(asked) == 5 and not any('tg' in s for s in two.state.values())  # not a time-out for every book
    monkeypatch.setattr(E, 'full', lambda i: (_ for _ in ()).throw(ValueError('404')) if i == 'e3' else full(i)); assert len(two.go()) == 8 and 'tg' not in two.state['e3']  # one book deleted meanwhile: the others go on


def test_a_changed_year_alone_wakes_a_run_with_nothing_due(two, monkeypatch):
    two.md(two.a)['publishedYear'], two.md(two.e)['publishedYear'] = '2005', '2004'; monkeypatch.setattr(E, 'plan_links', dict); monkeypatch.setattr(E, 'load_year_journal', lambda: {two.a: [{'new': '2005', 'source': 'year_wikidata'}]})
    audio = {x['path']: (l_, x) for l_, x in two.list(AU)}; by = E.audio_index1092(audio); E._AUDIO_BY750.update(by); go = lambda: E.twins_waiting1092(two.list(EB), audio, by, two.state, {})
    assert go(); E.twin_pass1092(two.list(EB), audio, by, {}, E.load_year_journal(), two.state, set(), False, {}); assert two.out[-1][1:] == ('publishedYear', '2005') and not go()
    two.md(two.e)['publishedYear'] = '2004'; assert not go()  # written back by another step: dealt with, no run for it every time


# ------------------------------------------------------------------------------------------------ F1093
@pytest.mark.parametrize('twin,want', [([('Ashen', '2.5')], '2.5'), ([('Ashen', '2')], None), ([('Embers', '2.5')], None), ([], None)])
@pytest.mark.parametrize('where', ['folder', 'title', 'elsewhere'])
def test_f1093_the_other_editions_number(two, monkeypatch, twin, want, where):
    """'Roots of Darkness': Hardcover and the e-book say 2.5, the audiobook's folder nothing"""
    who = ['Laura Thalassa' if where != 'elsewhere' else 'Somebody Else']; t = 'Roots of Darkness'; path = 'Laura Thalassa/Ashen/Roots of Darkness'
    a = two.add(AU, 'r', t, ['Laura Thalassa'], [('Ashen', None)], folder=path + ' {X}'); two.add(EB, 'q', t, who, twin, folder={'folder': path}.get(where, 'Other/' + t))
    monkeypatch.setattr(A, 'SERIES_BOOKS', {(AU, 'ashen'): [{'key': 'x', 'num': '1', 'title': 'Ashes', 'lang': 'English'}, {'key': 'y', 'num': '2', 'title': 'Embers', 'lang': 'English'}]}); monkeypatch.setattr(A, 'NUM_TAKEN915', {}); monkeypatch.setattr(A, 'hc_own910', lambda h: True)
    hc = {'title': t, 'series': [('Ashen', 2.5)], 'authors': ['Laura Thalassa']}; go = lambda: A.hc_number915(two.md(a)['series'], hc, t, '', AU, a, (), two.its['r']['path'], two.md(a)['authors'], 'English')
    want = want if where != 'elsewhere' else None
    assert (go() or [{}])[0].get('sequence') == want
    A.RESULTS[a] = {'status': 'ok', 'compare': {'Titel': [t, t, t], 'Reihe': ['Ashen', 'Ashen', 'Ashen #2.5']}}; two.add(AU, 's', 'Ashes', ['Laura Thalassa'], [('Ashen', '1')]); two.out.clear()
    E.number_pass859(AU, [x for _, x in two.list(AU)], False, {}); assert [v for k, _, v in two.out if k == a] == ([[('Ashen', '2.5')]] if want else [])


def test_f1093_another_book_with_the_number_or_another_folder_number_blocks(two, monkeypatch):
    t, path = 'Roots of Darkness', 'Laura Thalassa/Ashen/Roots of Darkness'; a = two.add(AU, 'r', t, ['Laura Thalassa'], [('Ashen', None)], folder=path + ' {X}'); two.add(EB, 'q', t, ['Laura Thalassa'], [('Ashen', '2.5')], folder=path)
    A.RESULTS[a] = {'status': 'ok', 'compare': {'Titel': [t, t, t], 'Reihe': ['Ashen', 'Ashen', 'Ashen #2.5']}}; two.add(AU, 's', 'Another Story', ['Laura Thalassa'], [('Ashen', '2.5')]); two.out.clear()
    E.number_pass859(AU, [x for _, x in two.list(AU)], False, {}); assert two.out == []
    d = lambda fo: E.number_doubt915('Ashen', '2.5', t, '', fo, t, '', (), 2, lambda: True); assert d('3') and not d(None) and not d('2.5')


def test_hardcovers_year_one_before_the_audiobooks_stays(monkeypatch):
    """F1106: 'Blood Song' 2011 / 2012 - the imprint names 2011; two years apart or a year of the file follow the audiobook as before."""
    last = {'source': 'year_hc767', 'new': '2011'}; monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(A, 'journal_last', lambda k, f: last if f == 'publishedYear' else None)
    monkeypatch.setattr(A, 'authors_off917', lambda k: set()); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); year = {'y': '2012'}
    monkeypatch.setattr(E, 'ebook_updates', lambda *a: ({'publishedYear': year['y']}, []))
    go = lambda y='2011': E.twin_up1092(EB, {'id': 'e', 'media': {'tags': []}}, {'title': 'Blood Song', 'publishedYear': y}, {'title': 'Blood Song', 'publishedYear': year['y']}, 'a', {})[0].get('publishedYear')
    assert go() is None
    last['source'] = 'ebook_fields733'; assert go() == '2012'
    last['source'] = 'year_hc767'; year['y'] = '2013'; assert go() == '2013'


def test_hardcovers_year_stays_when_the_ebook_is_due_too(monkeypatch):
    """F1106 review: the due e-book takes the audiobook's Wikidata year through year_step766, not through the twin step."""
    last, w = {'source': 'year_hc767', 'new': '2011'}, []; monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(A, 'journal_last', lambda k, f: last if f == 'publishedYear' else None)
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'origin_year851', lambda *a: ''); monkeypatch.setattr(A, 'user_year666', lambda *a: False)
    monkeypatch.setattr(E, 'twin_year766', lambda *a: ('2012', 'year_wikidata', 'x')); monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: w.append(up) or True)
    assert E.year_step766('e', 'k', {'title': 'Blood Song', 'publishedYear': '2011'}, set(), '/x') and not w
    last['source'] = 'ebook_fields733'; assert E.year_step766('e', 'k', {'title': 'Blood Song', 'publishedYear': '2011'}, set(), '/x') and w == [{'publishedYear': '2012'}]
