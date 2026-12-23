"""F924-F938: the main fields against what the library and the stored answers prove (main_fields.py). Stock steps run through the real MF.run / twin_step."""
import copy, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import abs_ratings as A
import abs_series as S
import ebook_meta as E
import main_fields as MF

AU, EB = 'audlib', 'eblib'


@pytest.fixture
def lib(monkeypatch, tmp_path):
    """A small library whose writes go through the real abs_update. lib.add(...) -> key; lib.run() -> [(key, field, new)]"""
    class L:
        its, out = {}, []

        def add(self, l_, i_, title, authors, series=(), folder=None, narrators=(), aud=None, status='ok', tags=(), **m):
            md = {'title': title, 'subtitle': m.pop('subtitle', ''), 'authors': [{'name': a} for a in authors], 'narrators': list(narrators), 'series': [{'name': n, 'sequence': q} for n, q in series], 'language': 'English', 'genres': [],
                  'description': m.pop('description', ''), 'asin': m.pop('asin', None), 'isbn': m.pop('isbn', None), 'publishedYear': m.pop('year', None)}
            root = 'audiobooks' if l_ == AU else 'ebooks'; key = f'{l_}_{i_}'
            self.its[i_] = {'id': i_, 'libraryId': l_, 'path': f"/data/media/books/{root}/{folder or authors[0] + '/' + title}", 'relPath': folder or f'{authors[0]}/{title}', 'addedAt': 0, 'media': {'tags': list(tags), 'duration': m.pop('duration', 36000), 'metadata': md}}
            if l_ == AU: A.RESULTS[key] = {'status': status, 'compare': {'Titel': [title, m.pop('aud_title', title), '']}}
            if aud: A.SOURCE_STATE[key] = {'aud': {'asin': md['asin'], 'runtime_sec': 36000, **aud}}
            return self.sync(i_) or key

        def sync(self, i_):
            m = self.its[i_]['media']['metadata']; m['authorName'] = ', '.join(a['name'] for a in m['authors']); m['narratorName'] = ', '.join(m['narrators']); m['seriesName'] = ', '.join(s['name'] + (f" #{s['sequence']}" if s.get('sequence') else '') for s in m['series'])

        def list(self, l_): return [(l_, x) for x in self.its.values() if x['libraryId'] == l_]

        def run(self, only=None):
            self.out.clear(); MF.run(A, E, self.list(EB), self.list(AU), False, {}, only=only); return list(self.out)

        def md(self, key): return self.its[key.split('_')[1]]['media']['metadata']
    x = L(); x.its, x.out = {}, []

    def journal(iid, key, title, field, old, new, source, extra=None):
        v = copy.deepcopy(new); x.its[iid]['media']['metadata'][field] = [a if isinstance(a, dict) else {'name': a} for a in v] if field == 'authors' else v; x.sync(iid)
        x.out.append((key, field, [a['name'] for a in v] if field == 'authors' else [(s['name'], s.get('sequence')) for s in v] if field == 'series' else v))
    names = lambda l_: {s['name'].lower() for _, i in x.list(l_) for s in i['media']['metadata']['series']}
    for n, v in dict(RESULTS={}, SOURCE_STATE={}, HC_CACHE={}, GR_CACHE={}, MANUAL_FIELDS={}, LIBRARY_IDS=[AU], DRY_RUN=True, SCRIPT_DIR=str(tmp_path), journal_change=journal, journal_last=lambda k, f: x.last.get((k, f)), _UNDONE_VAL={}, brake922=lambda *a: False,
                     CLEAN_TITLE879={}, NUMBER880={}, SAME_TITLE867={}, CO_AUTHORS889={}, SIDE_CREDIT868={}, YEAR_PAIR877={}).items(): monkeypatch.setattr(A, n, v)
    x.last = {}
    for n, v in dict(A=A, full=lambda i: copy.deepcopy(x.its[i]), lib_series_names732=names, review758=lambda *a, **k: None).items(): monkeypatch.setattr(E, n, v)
    MF.STATE.clear(); MF.NO_NUMBER.clear(); MF.WORLDS.clear()
    yield x
    MF.STATE.clear(); MF.NO_NUMBER.clear(); MF.WORLDS.clear()


# ------------------------------------------------------------------------------------------------ authors
RAW = ['Christopher Golden - editor', 'Brian Keene - editor', 'Stephen King - introduction', 'Stephen King']


def test_f924_the_second_editor_of_an_anthology(lib):
    k = lib.add(AU, 'a', 'The End of the World', ['Christopher Golden'], asin='B0A', aud={'authors_raw': RAW, 'title_raw': 'The End of the World'})
    lib.add(AU, 'b', 'Unfinished', ['J.R.R. Tolkien'], asin='B0B', aud={'authors_raw': ['J.R.R. Tolkien', 'Christopher Tolkien - editor']})
    lib.add(AU, 'c', 'Another Match', ['Somebody Else'], asin='B0C', aud={'authors_raw': RAW})  # none of the editors on the book: another product
    lib.add(AU, 'd', 'Locked', ['Christopher Golden'], asin='B0D', aud={'authors_raw': RAW}, tags=['lock_authors'])
    lib.add(AU, 'e', 'Unconfirmed', ['Christopher Golden'], asin='B0E', aud={'authors_raw': RAW}, status='not_found')
    assert lib.run() == [(k, 'authors', ['Christopher Golden', 'Brian Keene'])] and lib.run() == []


def test_f924_the_library_task_leaves_the_editor(monkeypatch):
    monkeypatch.setattr(A, 'RESULTS', {'l_a': {'status': 'ok', 'compare': {'Titel': ['The End of the World']}}}); monkeypatch.setattr(A, 'SOURCE_STATE', {'l_a': {'aud': {'authors_raw': RAW, 'title_raw': 'The End of the World'}}})
    out = []; ctx = {'abs_update': lambda *a: out.append((a[0], [x['name'] for x in a[3]['authors']])) or True, 'dry_run': True, 'new_rules_library': True, 'aud_authors': {}, 'lead_editors': MF.lead_editors(A)}
    rec = lambda i, t: {'id': i, 'lib': 'l', 'title': t, 'authors': ['Christopher Golden', 'Brian Keene'], 'tags': set(), 'added': 0}
    S.remove_role_credits(ctx, [rec('a', 'The End of the World'), rec('b', 'Another Book')], ['Brian Keene'])
    assert out == [('b', ['Christopher Golden'])]  # on a book he did not edit he is still no author


def twins(lib, eb_authors, **k):
    a = lib.add(AU, 'a', 'The End of the World', ['Christopher Golden', 'Brian Keene'], folder='Stephen King/The End of the World {X}', asin='B0A', aud={'authors_raw': RAW})
    e = lib.add(EB, 'e', 'The End of the World', eb_authors, folder='Stephen King/The End of the World', **k); tw = lib.list(AU)[0]
    return a, e, tw, {('__folder__', E.folder_key739(tw[1]['path'])): tw}


def test_f925_the_ebook_under_a_contributor_is_the_same_book(lib, monkeypatch):
    a, e, tw, by = twins(lib, ['Stephen King']); monkeypatch.setattr(E, '_AUDIO_BY750', by); it = lib.its['e']
    assert E.twin_differs926(EB, it, e, tw, a, 'folder')
    E.twin_step(EB, it, {}, by, {}, {}, False, {})
    assert [x['name'] for x in lib.md(e)['authors']] == ['Christopher Golden', 'Brian Keene']
    assert not E.twin_differs926(EB, it, e, tw, a, 'folder')
    assert E.twin_back886(EB, it, lib.md(e), {'authors': ['Stephen King']}) == ['authors']  # the folder's author does not come back
    lib.its.clear(); a, e, tw, by = twins(lib, ['Dean Koontz'])  # no credit in this audiobook: another book
    E.twin_step(EB, lib.its['e'], {}, by, {}, {}, False, {}); assert [x['name'] for x in lib.md(e)['authors']] == ['Dean Koontz']


def test_f926_a_twin_that_changed_later(lib, monkeypatch):
    monkeypatch.setattr(A, 'authors_off917', lambda k: {A.name_key('Sharon Gelman')})
    a = lib.add(AU, 'a', 'Factfulness', ['Hans Rosling', 'Ola Rosling'], folder='Hans Rosling/Factfulness {X}'); e = lib.add(EB, 'e', 'Factfulness', ['Hans Rosling'])
    d = lambda: E.twin_differs926(EB, lib.its['e'], e, lib.list(AU)[0], a, 'folder')
    assert 'Ola Rosling' in d()
    lib.md(e)['authors'].insert(0, {'name': 'Ola Rosling'}); lib.sync('e'); assert d() == ''  # the order alone
    lib.md(e)['authors'].pop(0); lib.md(a)['authors'].append({'name': 'Sharon Gelman'}); lib.sync('e'); lib.sync('a'); assert d() == ''  # taken off by us: first corrected there
    lib.md(a)['authors'].pop(); lib.sync('a'); lib.its['e']['media']['tags'] = ['lock_all']; assert d() == ''


def test_f938_the_title_is_the_audiobooks_subtitle(monkeypatch):
    am = {'title': 'The Romanovs', 'subtitle': 'The Final Chapter', 'authorName': 'Robert K. Massie', 'seriesName': 'The Romanovs #4', 'language': 'English'}; m = {**am, 'title': 'The Final Chapter', 'subtitle': None}
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(A, 'HC_CACHE', {'e': {'id': 7, 'slug': 'the-romanovs-the-final-chapter'}}); monkeypatch.setattr(E, '_AUDIO_ITEM834', {'7': ('l', {'media': {'metadata': am}})})
    assert E.hc_twin834('e', m)
    assert not E.hc_twin834('e', {**m, 'seriesName': 'The Romanovs #3'}) and not E.hc_twin834('e', {**m, 'title': 'The Last Chapter'})


# ------------------------------------------------------------------------------------------------ values of another book
def test_f927_the_asin_of_another_book(lib):
    k = lib.add(EB, 'a', "The Assassin's Blade", ['Sarah J. Maas'], [('Throne of Glass', '0.1')], asin='B09J1H9W49', subtitle='Stone King'); lib.add(EB, 'b', 'Empire of Storms', ['Sarah J. Maas'], [('Throne of Glass', '5')], asin='B01ANM7GJC')
    lib.add(EB, 'c', 'Nova Terra: Stone King', ['Seth Ring'], [('The Titan', '8')], asin='B09J1H9W49')
    assert sorted(lib.run()) == [(k, 'asin', ''), (k, 'subtitle', '')] and lib.run() == []
    h = lib.add(EB, 'd', 'House of Sky and Breath', ['Sarah J. Maas'], [('Crescent City', '2')], asin='B07YD1X1PL'); lib.add(EB, 'e', 'Nova Terra: Kingbreaker', ['Seth Ring'], [('The Titan', '3')], asin='B07YD1X1PL')
    assert lib.run() == []  # nothing says whose it is
    lib.add(AU, 'f', 'Nova Terra: Kingbreaker', ['Seth Ring'], asin='B0F'); lib.last[(f'{AU}_f', 'isbn')] = {'old': 'B07YD1X1PL', 'new': '9781774246962'}
    assert lib.run() == [(h, 'asin', '')]


def test_f927_two_editions_of_one_author_share_an_asin(lib):
    lib.add(EB, 'a', 'Dune', ['Frank Herbert'], asin='B09J1H9W49'); lib.add(EB, 'b', 'Dune (Rewrite)', ['Frank Herbert'], asin='B09J1H9W49', subtitle='Dune Rewrite x'); assert lib.run() == []


def test_f927_an_asin_is_no_isbn(lib):
    k = lib.add(AU, 'a', 'Imaginary Friends', ['X Y'], isbn='B00629AUZS', status='not_found'); lib.add(AU, 'b', 'Not Looked At', ['X Y'], isbn='B00629AUZT', status='error')
    lib.add(AU, 'c', 'Real', ['X Y'], isbn='9781442027503', status='not_found'); lib.add(AU, 'd', 'Locked', ['X Y'], isbn='B00629AUZU', status='not_found', tags=['lock_isbn'])
    assert lib.run() == [(k, 'isbn', '')] and lib.run() == []


def test_f929_the_link_of_another_volume():
    u = 'https://www.goodreads.com/book/show/'; V = MF.other_volume; s = [('Heretical Fishing', '1')]
    assert V(u + '239151811-heretical-fishing-6', 'Heretical Fishing', s) and not V(u + '1-heretical-fishing', 'Heretical Fishing', s) and not V(u + '1-heretical-fishing-1', 'Heretical Fishing', s) and not V(u + '1-heretical-fishing-6', 'Heretical Fishing 6', [('Heretical Fishing', '6')])
    assert V(u + '13431827-the-remaining', 'Trust', [('The Remaining', '7')], {'13431827'})
    assert not V(u + '20347415-high-druid-of-shannara', 'Straken', [('High Druid of Shannara', '3')], {'13431827'})  # Goodreads: 'High Druid of Shannara: Straken'
    assert not V(u + '1-ultimate-level-1', 'New Dreams', [('Ultimate Level 1', '4')]) and not V(u + '1-mickey-7', 'Mickey 7', [('Mickey', '1')]) and not V(None, 'X', s)


def test_f929_link_and_rating_go(lib):
    d = '<a href="https://www.goodreads.com/book/show/239151811-heretical-fishing-6">x</a>'
    k = lib.add(EB, 'a', 'Heretical Fishing', ['Haylock Jobson'], [('Heretical Fishing', '1')], description='Text'); A.GR_CACHE[k] = 'https://www.goodreads.com/book/show/239151811-heretical-fishing-6'
    lib.run(); assert k not in A.GR_CACHE and lib.run() == []


# ------------------------------------------------------------------------------------------------ narrators
def test_f928_a_narrator_audible_and_the_folder_name(lib):
    raw = {'narrators_raw': ['Will Patton', 'Maggie Siff', 'Stephen King'], 'runtime_sec': 36600}; f = 'Stephen King/You Like It Darker {Will Patton, Maggie Siff}'; h = ['Will Patton', 'Stephen King']
    k = lib.add(AU, 'a', 'You Like It Darker', ['Stephen King'], folder=f, narrators=h, asin='B0A', aud=raw)
    lib.add(AU, 'b', 'Folder Silent', ['Stephen King'], folder='Stephen King/Folder Silent {Will Patton}', narrators=h, asin='B0B', aud=raw)
    lib.add(AU, 'c', 'Other Length', ['Stephen King'], folder=f + ' ', narrators=h, asin='B0C', aud={**raw, 'runtime_sec': 50000})
    lib.add(AU, 'd', 'Shadow of the Fox', ['Julie Kagawa'], folder='J/S {Joy Osmanksi, Joy Osmanski}', narrators=['Joy Osmanski'], asin='B0D', aud={'narrators_raw': ['Joy Osmanksi', 'Joy Osmanski']})
    lib.add(AU, 'e', 'Other Reader', ['Stephen King'], folder=f + '  ', narrators=['Ann Other'], asin='B0E', aud=raw)
    assert lib.run() == [(k, 'narrators', ['Will Patton', 'Maggie Siff', 'Stephen King'])] and lib.run() == []


def test_f928_a_studio_is_no_narrator(lib):
    k = lib.add(AU, 'a', 'Stain', ['N I'], narrators=['Jeff Hays', 'Soundbooth Theater', 'Full Cast']); lib.add(AU, 'b', 'Alone', ['N I'], narrators=['Soundbooth Theater'])
    assert lib.run() == [(k, 'narrators', ['Jeff Hays', 'Full Cast'])] and lib.run() == []
    lib.out.clear(); A.abs_update('a', k, 'Stain', {'narrators': ['Jeff Hays', 'Soundbooth Theater', 'Full Cast']}, lib.md(k), 'audible_meta'); assert lib.out == []  # Audible's list does not bring it back


def test_f932_one_person_two_spellings(lib):
    P = MF.same_people; r = lambda k, ns, s='', a='x': (k, ns, {s} - {''}, {a})
    big = [r(f'b{i}', ['Will Watt', 'Annie Ellicott', 'Jeff Hays'], 'loot') for i in range(4)]
    assert P([*big, r('m', ['Will M. Watt', 'Annie Ellicott', 'Jeff Hays'], 'bones', 'y')]) == {'m': {'Will M. Watt': 'Will Watt'}}
    assert P([*big, r('m', ['Will M. Watt', 'Annie Ellicott'], 'bones', 'y')]) == {} == P([*big, r('m', ['Will M. Watt'], 'loot')])  # one colleague / the series alone prove nothing
    assert P([*big, r('m', ['Will M. Watt', 'Will Watt', 'Annie Ellicott', 'Jeff Hays'])]) == {}  # both on one book: two people
    two = [r(f'm{i}', ['Will M. Watt', 'Annie Ellicott', 'Jeff Hays'], 'bones', 'y') for i in range(2)]
    assert P([*big, *two, r('z', ['Will M. Watt'], 'flame', 'z')])['z'] == {'Will M. Watt': 'Will Watt'}  # the full name proved twice
    jj = [r(f'j{i}', ['Justin Thomas James', 'Annie Ellicott', 'Jeff Hays'], 'loot') for i in range(4)] + [r(f'k{i}', ['Justin James', 'Annie Ellicott', 'Jeff Hays'], 'loot') for i in range(2)] + [r('z', ['Justin James'], 'q', 'q')]
    assert set(P(jj)) == {'k0', 'k1'}  # a Justin James elsewhere may be somebody else
    s = [r('g1', ['Gary Sinise', 'Tim Curry'], 'night'), r('g2', ['Gary Sinise'], 'stand')]
    assert P([*s, r('g', ['Gary Sinese'], 'night')]) == {'g': {'Gary Sinese': 'Gary Sinise'}} and P([*s, r('g', ['Gary Sinese'], 'other', 'y')]) == {}
    assert P([r('a', ['Natalie Naudus'], 's'), r('b', ['Natalie Naudus'], 's'), r('c', ['Nathalie Naudus'], 's')]) == {}


def test_f932_audible_does_not_write_the_other_spelling_back(lib):
    for i in range(3): lib.add(AU, f'b{i}', f'Loot {i}', ['N I'], narrators=['Will Watt', 'Annie Ellicott', 'Jeff Hays'])
    k = lib.add(AU, 'm', 'Bones', ['J S'], narrators=['Will M. Watt', 'Annie Ellicott', 'Jeff Hays']); assert lib.run() == [(k, 'narrators', ['Will Watt', 'Annie Ellicott', 'Jeff Hays'])] and lib.run() == []
    lib.out.clear(); A.abs_update('m', k, 'Bones', {'narrators': ['Will M. Watt', 'Annie Ellicott', 'Jeff Hays']}, lib.md(k), 'audible_meta'); assert lib.out == []


# ------------------------------------------------------------------------------------------------ series
def test_f930_a_collection_without_an_order(lib):
    for i in range(8): lib.add(EB, f'c{i}', f'Book {"ABCDEFGH"[i]}', ['Brandon Sanderson'], [('The Cosmere', None)])
    k = lib.add(EB, 'n', 'The Eleventh Metal', ['Brandon Sanderson'], [('The Cosmere', '9')], folder='Brandon Sanderson/The Cosmere/09 - The Eleventh Metal')
    for i in range(1, 9): lib.add(EB, f's{i}', f'Saga {"ABCDEFGH"[i - 1]}', ['X Y'], [('Real Saga', str(i) if i < 3 else None)])  # has a volume 1: gaps, no collection
    assert lib.run() == [(k, 'series', [('The Cosmere', None)])] and lib.run() == [] and 'series' not in E.polish736('The Eleventh Metal', '', [('The Cosmere', None)], lib.its['n'], ('Brandon Sanderson', 'The Eleventh Metal'))[0]
    lib.out.clear(); A.abs_update('n', k, 'x', {'series': [{'name': 'The Cosmere', 'sequence': '9'}]}, lib.md(k), 'folder_number'); assert lib.out == []
    A.abs_update('n', k, 'x', {'series': [{'name': 'The Cosmere', 'sequence': '9'}]}, lib.md(k), 'manual'); assert lib.out == [(k, 'series', [('The Cosmere', '9')])]  # you may


def test_f931_a_series_that_is_only_the_title(lib):
    a = lib.add(AU, 'a', 'Cold Comfort Farm', ['Stella Gibbons'], [('Cold Comfort Farm', None)]); e = lib.add(EB, 'e', 'Cold Comfort Farm', ['Stella Gibbons'], [('Cold Comfort Farm', None)])
    lib.add(AU, 'j', 'Jaws', ['Peter Benchley'], [('Jaws', '1')]); lib.add(AU, 'd', 'Dune', ['Frank Herbert'], [('Dune', None)]); lib.add(AU, 'd2', 'Dune Messiah', ['Frank Herbert'], [('Dune', '2')])
    assert sorted(lib.run()) == [(a, 'series', []), (e, 'series', [])] and lib.run() == []
    lib.out.clear(); A.abs_update('a', a, 'Cold Comfort Farm', {'series': [{'name': 'Cold Comfort Farm', 'sequence': None}]}, lib.md(a), 'audible_meta'); assert lib.out == []
    lib.add(AU, 'n', 'Conference at Cold Comfort Farm', ['Stella Gibbons'], [('Cold Comfort Farm', '2')]); lib.run(); assert 'so' not in MF.STATE.get(a, {})  # a second volume: a real series again
    lib.out.clear(); A.abs_update('a', a, 'Cold Comfort Farm', {'series': [{'name': 'Cold Comfort Farm', 'sequence': None}]}, lib.md(a), 'audible_meta'); assert lib.out


def test_f934_the_ebook_follows_the_audiobooks_umbrella():
    def go(series, twin):
        out = []; r = {'id': 'a', 'lib': 'l', 'title': 'Episode III: Revenge of the Sith', 'subtitle': None, 'series': [{'name': n, 'sequence': q} for n, q in series], 'authors': ['Matthew Stover'], 'tags': set(), 'asin': None, 'year': '2005', 'genres': []}
        S.franchise_books692({'abs_update': lambda *a: out.append(a[3]) or True, 'dry_run': True, 'twin_kinds': twin}, [r]); return [s['name'] for s in r['series']]
    t = {('title', 'episode iii: revenge of the sith', S.author_key('Matthew Stover')): {('Star Wars', 'canon')}}
    assert go([('Star Wars Legends', None)], t) == ['Star Wars'] == go([('Star Wars', None)], t) and go([('Star Wars', None)], {}) == ['Star Wars Legends']


def test_f935_the_range_of_an_omnibus():
    sub = 'An omnibus collection of Legion, Legion: Skin Deep and Legion: Lies of the Beholder'; t = 'The Many Lives of Stephen Leeds'; O = E.omnibus935
    r = O([('a', t, sub, [('Legion', '4')]), ('e', t, None, [('Legion', '4')]), ('x', 'Other', None, [('Legion', '4')])])
    assert {k: v[:2] for k, v in r.items()} == {'a': ('Legion', '1-3'), 'e': ('Legion', '1-3')}
    assert O([('a', t, sub, [('Legion', '2')])]) == {} == O([('a', t, 'A collection of stories, poems and letters', [('Legion', '4')])]) == O([('a', t, 'An omnibus of Legion and Elantris', [('Legion', '3')])])


# ------------------------------------------------------------------------------------------------ titles
def test_f936_subtitles():
    C = MF.clean_subtitle; vs = ['Very Short Introductions']
    assert C('A Very Short Introduction (Very Short Introductions)', 'Entropy', vs) == 'A Very Short Introduction' == C('A Very Short Introduction', 'Entropy', vs)
    assert C('ein Roman aus Zamonien von Hildegunst von Mythenmetz ; ungekürzte Lesung', '', ['Zamonien']) == 'ein Roman aus Zamonien von Hildegunst von Mythenmetz'
    for s in ('A Novel (With Pictures)', 'Die ungekürzte Lesung eines Lebens', 'Tales from Alagaësia, Volume 1: Eragon'): assert C(s, '', vs) == s
    assert E.sub_series761("Old Man's War, Book 5", [{'name': 'Old Man’s War'}]) and not E.sub_series761('A Companion to Seraphina', [{'name': 'Seraphina'}])


def test_f936_a_subtitle_that_repeats_the_title(lib):
    k = lib.add(EB, 'a', 'Nova Terra: Greymane', ['Seth Ring'], [('The Titan', '2')], subtitle='Greymane'); lib.add(EB, 'b', 'Homeland', ['R. A. Salvatore'], subtitle='Legend of Drizzt: Dark Elf Trilogy, Book 1')
    assert lib.run() == [(k, 'subtitle', '')] and lib.run() == []


def test_f937_titles(lib):
    T = MF.clean_title
    assert T('Human Evolution, 2nd Edition', ['Human Evolution'], [], 'English') == 'Human Evolution' and T('Human Evolution, 2nd Edition', ['Human Evolution, 2nd Edition'], [], 'English') is None and T('World Tour Edition', ['World Tour'], [], 'English') is None
    s = ['Three Men']; t = 'Three men on the bummel'
    assert T(t, ['three men on the bummel'], s, 'English') == 'Three Men on the Bummel' and T(t, [], s, 'English') is None and T(t, [t], [], 'English') is None and T('Drei Mann auf dem Bummel', ['Drei Mann auf dem Bummel'], ['Drei Mann'], 'German') is None
    k = lib.add(AU, 'a', 'Human Evolution, 2nd Edition', ['Bernard Wood'], aud_title='Human Evolution'); lib.add(AU, 'b', 'Just Visiting, 2nd Edition', ['N T'], tags=['lock_title'], aud_title='Just Visiting')
    assert lib.run() == [(k, 'title', 'Human Evolution')] and lib.run() == []


def test_quick_mode_writes_only_the_new_book_and_your_values_stay(lib):
    lib.add(EB, 'a', 'Nova Terra: Greymane', ['Seth Ring'], subtitle='Greymane'); k = lib.add(EB, 'b', 'Nova Terra: Titan', ['Seth Ring'], subtitle='Titan'); lib.add(EB, 'c', 'Nova Terra: Hero', ['Seth Ring'], subtitle='Hero')
    A.MANUAL_FIELDS[f'{EB}_a'] = {'subtitle': 'Greymane'}
    assert lib.run(only={'b'}) == [(k, 'subtitle', '')] and lib.run() == [(f'{EB}_c', 'subtitle', '')]


def test_the_module_is_in_the_image():
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    assert ' main_fields.py ' in open('Dockerfile').read() and ' main_fields.py ' in open('.github/workflows/docker.yml').read()


def test_a_new_audiobook_is_right_before_its_metadata_go_into_the_file(lib, monkeypatch):
    k = lib.add(AU, 'a', 'The End of the World', ['Christopher Golden'], asin='B0A', aud={'authors_raw': RAW}); old = lib.add(AU, 'b', 'The End of the World 2', ['Christopher Golden'], asin='B0B', aud={'authors_raw': RAW})
    monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', [EB]); monkeypatch.setattr(E, 'items', lambda l_: [x for _, x in lib.list(l_)])
    MF.new_audio(A, [k, f'{EB}_b']); assert lib.out == [(k, 'authors', ['Christopher Golden', 'Brian Keene'])] and len(lib.md(old)['authors']) == 1  # only the book of this run
    s = open(A.__file__, encoding='utf-8').read(); assert s.index('abs_series.run({') < s.index('MF.new_audio(') < s.index('try: embed_new_books()')


# ------------------------------------------------------------------------------------------------ review 2026-12-23: books the rules must not hit
def test_f924_editors_never_push_in_front_of_a_real_author(lib):
    raw = ['Ann Editor - editor', 'Bob Editor - editor', 'The Author']
    lib.add(AU, 'a', 'Letters', ['The Author', 'Ann Editor'], asin='B0A', aud={'authors_raw': raw}); lib.add(AU, 'b', 'Diaries', ['The Author'], asin='B0B', aud={'authors_raw': raw})
    A.SOURCE_STATE['x'] = {'aud': {'authors_raw': [7]}}; A.RESULTS['x'] = {'status': 'ok', 'compare': ['odd']}
    assert lib.run() == [] and 'letters' in MF.lead_editors(A)  # an odd entry stops nothing


def test_f925_an_audiobook_under_its_translator_takes_no_author_off(lib, monkeypatch):
    a = lib.add(AU, 'a', 'Meditations', ['Gregory Hays'], folder='M/Meditations {X}', asin='B0A', aud={'authors_raw': ['Marcus Aurelius', 'Gregory Hays - translator']}); e = lib.add(EB, 'e', 'Meditations', ['Marcus Aurelius'], folder='M/Meditations')
    tw = lib.list(AU)[0]; by = {('__folder__', E.folder_key739(tw[1]['path'])): tw}; monkeypatch.setattr(E, '_AUDIO_BY750', by)
    em = lib.md(e); assert MF.credited(A, em, lib.md(a), a) is em


def test_f926_an_unchecked_audiobook_changes_no_ebook(lib, monkeypatch):
    monkeypatch.setattr(A, 'authors_off917', lambda k: set())
    a = lib.add(AU, 'a', 'Factfulness', ['Hans Rosling', 'Ola Rosling'], folder='Hans Rosling/Factfulness {X}'); e = lib.add(EB, 'e', 'Factfulness', ['Hans Rosling'])
    d = lambda how: bool(E.twin_differs926(EB, lib.its['e'], e, lib.list(AU)[0], a, how))
    assert d('folder') and d('hardcover')
    A.RESULTS[a]['status'] = 'no_ratings_yet'; assert d('folder') and not d('hardcover')  # the twin step takes nothing over the Hardcover id then: not noted as done
    for s in ('not_found', 'error', None): A.RESULTS[a]['status'] = s; assert not d('folder') and not d('hardcover')
    A.RESULTS.pop(a); assert not d('folder')


def test_f927_the_same_book_under_another_spelling_of_its_author():
    s = lambda t, k: [(f'{k}{i}', f'{t} {i}', ['x'], [k], f'B00000000{i}', '') for i in range(4)]; F = MF.foreign_asins; asin = 'B09J1H9W49'
    a, b = ('a', 'Night Watch', ['sergei lukyanenko'], ['watch'], asin, ''), ('b', 'Nochnoi Dozor', ['somebody else'], ['dozor'], asin, '')
    assert F([a, b, *s('Watch', 'watch')]) == {'b': 'Night Watch'}
    for x in (('b', 'Night Watch', *b[2:]), (*b[:3], ['watch'], *b[4:]), ('b', 'Nochnoi Dozor', ['s v lukyanenko'], *b[3:])): assert F([a, x, *s('Watch', 'watch')]) == {}


def test_f927_an_audiobook_never_loses_its_asin(lib):
    for i, t in enumerate(('Harry Potter: Stone King', "The Assassin's Blade")): lib.add(AU, f'a{i}', t, [f'Author {i}x'], [(f'S{i}', '1')], asin='B09J1H9W49', subtitle='Stone King' if i else '')
    assert not [x for x in lib.run() if x[1] == 'asin']


def test_f929_a_second_series_with_that_number_and_no_endless_search(lib, monkeypatch):
    u = 'https://www.goodreads.com/book/show/239151811-heretical-fishing-6'
    assert not MF.other_volume(u, 'Tides', [('Heretical Fishing', '1'), ('Heretical Fishing', '6')])
    k = lib.add(EB, 'a', 'Heretical Fishing', ['Haylock Jobson'], [('Heretical Fishing', '1')], description='Text'); calls = []; real = E.goodreads_step779
    monkeypatch.setattr(E, 'goodreads_step779', lambda *a, **q: calls.append(a[0]) or real(*a, **q)); monkeypatch.setattr(A, 'DRY_RUN', False)
    for _ in range(3): A.GR_CACHE[k] = u; MF.run(A, E, lib.list(EB), lib.list(AU), False, {})  # the search finds the same page each time
    assert calls == [k] and A.GR_CACHE[k] == u
    A.GR_CACHE[k] = u.replace('239151811', '5'); lib.run(); assert len(calls) == 2  # another page is another case


def test_f930_a_series_audible_numbers_keeps_its_numbers(lib):
    for i in range(9): lib.add(EB, f'w{i}', f'Tale {"ABCDEFGHI"[i]}', ['X Y'], [('Old World', '7' if i == 3 else None)])
    lib.add(AU, 'a', 'Tale D', ['X Y'], [('Old World', '7')], asin='B0A', aud={'meta_raw': {'series': [{'name': 'Old World', 'part': '7'}]}})
    assert lib.run() == [] and not MF.NO_NUMBER
    A.SOURCE_STATE.clear(); assert len(lib.run()) == 2


def test_f931_a_first_volume_waits_for_its_second(lib):
    lib.add(AU, 'a', 'Eragon', ['Christopher Paolini'], [('Eragon', None)], asin='B0A', aud={'meta_raw': {'series': [{'name': 'Eragon', 'part': '1'}]}})
    e = lib.add(EB, 'e', 'Mistborn', ['Brandon Sanderson'], [('Mistborn', None)]); A.HC_CACHE[e] = {'id': 1, 'sp': ['mistborn', 1.0]}
    assert lib.run() == []


def test_f932_two_people_with_similar_names():
    P = MF.same_people; r = lambda k, ns, s='', a='x': (k, ns, {s} - {''}, {a}); cast = ['Annie Ellicott', 'Jeff Hays']
    lee = [r(f'b{i}', ['John Lee', *cast]) for i in range(5)]
    assert P([*lee, *(r(f'r{i}', ['John Rafter Lee', *cast]) for i in range(3))]) == {}  # a full middle name is another person
    assert P([r('a', ['Gary Sinise', 'Tim Curry'], 'night'), r('b', ['Gary Sinese', 'Tim Curry'], 'night')]) == {}  # one against one: nobody knows which is right
    watt = [r(f'b{i}', ['Will Watt', *cast]) for i in range(4)]; known = {'Will M. Watt': 'Will Watt'}
    assert P([*watt, r('z', ['Will M. Watt'])], known) == {'z': known} and P([*watt, r('z', ['Will M. Watt']), r('y', ['Will M. Watt', 'Will Watt'])], known) == {}  # both on one book: two people after all


def test_f934_only_within_one_franchise(monkeypatch):
    monkeypatch.setenv('FRANCHISE_UMBRELLAS', 'Star Wars|Star Wars Legends|Star Trek'); out = []
    r = {'id': 'a', 'lib': 'l', 'title': 'Legacy', 'subtitle': None, 'series': [{'name': 'Star Trek', 'sequence': None}], 'authors': ['X Y'], 'tags': set(), 'asin': None, 'year': '2015', 'genres': []}
    S.franchise_books692({'abs_update': lambda *a: out.append(a[3]) or True, 'dry_run': True, 'twin_kinds': {('title', 'legacy', S.author_key('X Y')): {('Star Wars', 'legends')}}}, [r]); assert [s['name'] for s in r['series']] == ['Star Trek']


def test_f937_two_editions_side_by_side_keep_their_names(lib):
    lib.add(AU, 'a', 'Human Evolution, 2nd Edition', ['Bernard Wood'], aud_title='Human Evolution'); lib.add(AU, 'b', 'Human Evolution', ['Bernard Wood'])
    assert lib.run() == []


def test_the_state_file_may_be_broken(lib):
    p = os.path.join(A.SCRIPT_DIR, MF.FILE)
    for t in ('{"a', '[1, 2]', '{"no_number": [1], "x": 5, "%s_a": {"t": 3, "so": "x", "nar": ["y"]}}' % AU, '{"no_number": {"s": [1, "cosmere"]}, "%s_a": {"t": "Real", "nar": {"A": "B"}}}' % AU):
        open(p, 'w').write(t); MF.load(A); MF.guard(A, f'{AU}_a', {'series': [{'name': 'X', 'sequence': '1'}], 'narrators': ['A']}, {'title': 'Real'})
    assert MF.NO_NUMBER == {'cosmere'} and MF.STATE[f'{AU}_a'] == {'t': 'Real', 'nar': {'A': 'B'}}
    lib.add(AU, 'b', 'Other', ['X Y']); lib.run(); assert f'{AU}_a' in MF.STATE  # a book missing from one listing keeps its entry


def test_one_broken_book_does_not_stop_the_others(lib, monkeypatch):
    lib.add(EB, 'a', 'Nova Terra: Greymane', ['Seth Ring'], subtitle='Greymane'); k = lib.add(EB, 'b', 'Nova Terra: Titan', ['Seth Ring'], subtitle='Titan'); real = E.full
    monkeypatch.setattr(E, 'full', lambda i: 1 / 0 if i == 'a' else real(i)); assert lib.run() == [(k, 'subtitle', '')]


def test_what_you_undid_or_the_brake_holds_is_not_kept(lib, monkeypatch):
    for i in range(3): lib.add(AU, f'b{i}', f'Loot {i}', ['N I'], narrators=['Will Watt', 'Annie Ellicott', 'Jeff Hays'])
    k = lib.add(AU, 'm', 'Bones', ['J S'], narrators=['Will M. Watt', 'Annie Ellicott', 'Jeff Hays']); want = 'will watt, annie ellicott, jeff hays'
    monkeypatch.setattr(A, 'brake922', lambda *a: True); assert lib.run() == [] and k not in MF.STATE
    monkeypatch.setattr(A, 'brake922', lambda *a: False); A._UNDONE_VAL[(k, 'narrators')] = {want}; assert lib.run() == [] and k not in MF.STATE
    A._UNDONE_VAL.clear(); assert len(lib.run()) == 1 and k in MF.STATE
