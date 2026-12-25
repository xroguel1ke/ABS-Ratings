"""F1500 - F1502 (2026-12-25, 'The Lost Stories' came as Ranger's Apprentice #11 beside 'The Royal Ranger: A New Beginning' #11): two books of one series on one number, because two sources count it differently."""
import os, time

import pytest

import abs_ratings as A
import abs_series as Q
import ebook_meta as E
import main_fields as MF
import test_f871_people as P

E.A = A
RA, NB, LS = "Ranger's Apprentice", 'The Royal Ranger: A New Beginning', 'The Lost Stories'
NOVELS = {'8': 'The Kings of Clonmel', '9': "Halt's Peril", '10': 'The Emperor of Nihon-Ja', '11': NB, '12': 'The Royal Ranger: The Red Fox Clan', '13': 'Duel at Araluen'}
OLD, NEW = 1.6e12, lambda: time.time() * 1000


def members(d, s='S1'): return {f'v2|api.audible.com|{s}': {'members': [{'asin': f'{s}{i}', 'num': q, 'title': t} for i, (t, q) in enumerate(d)]}}


@pytest.fixture
def lib(monkeypatch, tmp_path):
    """lib(books, lists): books {id: (library, title, number, extra)} of one series -> run() = the writes of one pass"""
    def make(books, lists=None, series=RA, author='John Flanagan', lang='English'):
        b, w = P._stock(monkeypatch, tmp_path, {i: (x[0], x[1], [author], f'{series} #{x[2]}' if x[2] else series, '2011', f'/x/{x[0]}/{author}/{series}/{x[2]} - {i}') for i, x in books.items()})
        for i, it in b:
            x = books[it['id']]; e = x[3] if len(x) > 3 else {}
            it['addedAt'] = e.get('added', OLD); it['media']['tags'] = e.get('tags', []); it['media']['metadata'].update(asin=e.get('asin'), language=e.get('lang', lang), subtitle=e.get('sub'))
            if 'hc' in e: A.HC_CACHE[f"{i}_{it['id']}"] = {'id': e.get('hid', it['id']), 'sp': [series, e['hc']]}
        for n in ('SOURCE_STATE', 'OVERRIDES'): monkeypatch.setattr(A, n, {})
        monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', ['E']); monkeypatch.setattr(A, 'NEW_BOOK_DAYS', 30); make.lists = lists or {}
        monkeypatch.setattr(A, '_members_file_cache', lambda: make.lists); monkeypatch.setattr(E, 'answer_get855', lambda k: None); make.books = b; make.by = {i['id']: i for _, i in b}

        def run(only=None):
            w.clear(); E.number_pass880(b, False, {}, only); return {i: u['series'][0]['sequence'] for i, u in w}
        return run
    return make


def stock(**more): return {**{f'a{q}': ('L', t, q) for q, t in NOVELS.items()}, **more}


LIST = members([(t, q) for q, t in NOVELS.items()] + [("Ranger's Apprentice: The Lost Stories", '')])


# ------------------------------------------------------------------------------------------------ F1500
def test_the_book_the_list_does_not_count_loses_the_number_in_both_editions(lib):
    run = lib(stock(ls=('L', LS, '11', {'hc': 11.0}), e=('E', LS, '11', {'hc': 11.0}), e12=('E', NOVELS['12'], '12')), LIST)
    assert run() == {'ls': None, 'e': None}
    assert A.NUMBER880['E_e'] == {'n': RA, 'q': None, 'bad': '11', 'f': 1500}
    assert run() == {} == run()                                                    # stable
    lib.lists = {}; assert run() == {} and 'L_ls' in A.NUMBER880                    # the kept list is gone for a while: no way back
    G = lambda q: A.guard867('L_ls', {'series': [{'name': RA, 'sequence': q}]}, {'series': [{'name': RA, 'sequence': None}]}, LS)
    assert G('11') == {} and G('10.5')                                              # Hardcover's number is not written back, another one may come


def test_the_number_in_between_a_source_names(lib):
    d = [(t, q) for q, t in NOVELS.items()] + [(LS, '10.5')]
    run = lib(stock(ls=('L', LS, '11')), members(d)); assert run() == {'ls': '10.5'} and run() == {}
    lib.lists = LIST; assert run() == {}                                            # Audible is silent about it later: the number stays, no to and fro
    assert lib(stock(ls=('L', LS, '11', {'hc': 10.0})), members(d))() == {'ls': None}  # Hardcover names a third number: nothing proven
    assert lib(stock(ls=('L', LS, '11')), members(d[:-1] + [(LS, '0')]))() == {'ls': None} == lib(stock(ls=('L', LS, '11')), members(d[:-1] + [(LS, '9')]))()  # 0 = none known; 9 is another book's


def test_the_older_book_may_be_the_wrong_one(lib):
    run = lib(stock(ls=('L', LS, '11', {'added': OLD - 1}), **{'a11': ('L', NB, '11', {'added': NEW()})}), LIST)
    assert run({'a11'}) == {} and run() == {'ls': None}                             # its own run writes the new book only, and that one is right


def test_what_decides_nothing(lib):
    ls = {'ls': ('L', LS, '11', {'hc': 11.0})}
    assert lib(stock(**ls))() == {}                                                 # no list: two books of the stock stay for a look
    assert lib(stock(**ls), members([(t, q) for q, t in NOVELS.items()]))() == {}   # the list does not know the book
    assert lib(stock(**ls), members([(NB, '1'), (LS, '')] + [(t, q) for q, t in NOVELS.items() if q != '11']))() == {}  # nor gives the number to one of them
    assert lib(stock(**ls), members([(t, str(int(q) + (int(q) > 11))) for q, t in NOVELS.items()] + [(LS, '')]))() == {}  # counts the later volumes otherwise
    two = {**LIST, **members([(t, q) for q, t in NOVELS.items() if t != NB] + [(NB, ''), (LS, '11')], 'S2')}
    assert lib(stock(**ls), two)() == {}                                            # two lists contradict each other
    assert lib({k: v for k, v in stock(**ls).items() if k not in ('a8', 'a9', 'a10')}, LIST)() == {}  # only two other volumes agree


@pytest.mark.parametrize('extra', [{'tags': ['lock_series']}, {'tags': ['lock_all']}, 'manual', 'ignore', 'journal'])
def test_your_own_number_stays(lib, monkeypatch, extra):
    run = lib(stock(ls=('L', LS, '11', extra if isinstance(extra, dict) else {})), LIST)
    if extra == 'manual': A.MANUAL_FIELDS['L_ls'] = {'series': {}}
    if extra == 'ignore': A.OVERRIDES['L_ls'] = {'ignore': True}
    if extra == 'journal': monkeypatch.setattr(A, 'journal_last', lambda k, f=None, *a: {'source': 'manual', 'old': [], 'new': [{'name': RA, 'sequence': '11'}]} if k == 'L_ls' else None)
    assert run() == {}


def test_the_number_is_free_again(lib):
    run = lib(stock(ls=('L', LS, '11')), LIST); assert run() == {'ls': None}
    lib.by['a11']['isMissing'] = True; run(); assert 'L_ls' in A.NUMBER880           # a drive that is away for an hour is no proof
    lib.by['a11']['media']['metadata']['seriesName'] = f'{RA} #14'; run(); assert 'L_ls' not in A.NUMBER880


# ------------------------------------------------------------------------------------------------ wanted cases
def test_wanted_doubles_stay(lib):
    new = {'added': NEW()}; L_ = lambda *t: members([(x, q) for x, q in t])
    hp = {f'v{q}': ('L', f'Harry Potter {q}x', q) for q in '34567'}
    assert lib({**hp, 'en': ('L', "Harry Potter and the Philosopher's Stone", '1'), 'de': ('L', 'Harry Potter und der Stein der Weisen', '1', {**new, 'lang': 'German'}), 'us': ('L', 'Harry Potter and the Sorcerer’s Stone', '1', new)}, series='Harry Potter', author='J.K. Rowling')() == {}
    assert lib({'a': ('L', 'The Wandering Inn', '1'), 'r': ('L', 'The Wandering Inn (Rewrite)', '1', new), 'c': ('L', 'Fae and Fare', '2')}, series='The Wandering Inn', author='pirateaba')() == {}
    assert lib(stock(two=('L', 'Duel at Araluen', '13', new)), LIST)() == {}         # a second narrator
    assert lib({'a': ('L', 'Northern Lights', '1', {'hc': 1.0, 'hid': 7}), 'b': ('L', 'The Golden Compass', '1', {'hc': 1.0, 'hid': 7, **new}), 'c': ('L', 'The Subtle Knife', '2')})() == {}  # one work at Hardcover
    for t, s in (('The Royal Ranger Collection', None), ('A / B / C', None), ('The First Adventures', 'Books 1-3')): assert lib(stock(o=('L', t, '11', {**new, 'sub': s})), LIST)() == {}, t  # an omnibus
    assert lib({'a': ('L', 'Die Furcht des Weisen 1', '2'), 'b': ('L', 'Das Lied des Windes 2', '2.0', new), 'c': ('L', 'Der Name des Windes', '1')}, series='Die Königsmörder-Chronik', author='Patrick Rothfuss', lang='German')() == {}
    assert lib({'a': ('L', 'Heir to the Empire', '1'), 'b': ('L', 'Dark Force', '1', new), 'c': ('L', 'The Last Command', '3')}, series='Star Wars Legends: Thrawn', author='Timothy Zahn')() == {}


def test_split_german_volume(lib, monkeypatch):
    b = {'a': ('L', 'Der Engelsturm', '3', {'hc': 3.0}), 'b': ('L', 'Die Nornenkönigin', '3', {'added': NEW()}), 'c': ('L', 'Der Abschiedsstein', '2')}
    kw = dict(series='Osten Ard', author='Tad Williams', lang='German'); assert lib(b, **kw)() == {'b': None}
    run = lib(b, **kw); monkeypatch.setattr(E, 'edition1484', lambda k, t, la: 'split'); assert run() == {}


def test_two_authors_with_one_series_name(lib):
    run = lib({'a': ('L', 'Eragon', '1', {'hc': 1.0}), 'b': ('L', 'The Hundred Thousand Kingdoms', '1', {'added': NEW()})}, series='Inheritance'); lib.by['b']['media']['metadata']['authorName'] = 'N.K. Jemisin'; assert run() == {}


# ------------------------------------------------------------------------------------------------ F1501
def test_a_new_book_without_proof_does_not_get_a_taken_number(lib):
    new = {'added': NEW()}
    run = lib(stock(ls=('L', LS, '11', {'hc': 11.0, **new}), **{'a11': ('L', NB, '11', {'hc': 11.0})}))
    assert run({'ls'}) == {}                                                        # Hardcover gives both the number: two forms of one book, or its own muddle
    run = lib(stock(ls=('L', LS, '11', new), **{'a11': ('L', NB, '11', {'hc': 11.0})})); assert run({'ls'}) == {'ls': None} and run() == {}
    assert lib(stock(ls=('L', LS, '11', new)))() == {'ls': None}                     # nobody names it: the older book keeps it
    assert lib(stock(ls=('L', LS, '11', {'hc': 11.0, **new})))() == {}               # only the new one's number is named: nothing guessed
    both = stock(ls=('L', LS, '11', new), **{'a11': ('L', NB, '11', new)}); assert lib(both)() == {}
    both['a11'] = ('L', NB, '11', {'hc': 11.0, **new}); assert lib(both)() == {'ls': None}
    assert lib(stock(e=('E', LS, '11', new)))() == {}                                # the other kind of library: no two books on one number there


def test_a_new_volume_of_a_trilogy_gets_the_number_the_list_names(lib):
    b = {'a': ('L', 'Longshadow', '3'), 'b': ('L', 'Ten Thousand Stitches', '2'), 'n': ('L', 'Half a Soul', '3', {'added': NEW()})}; l = members([('Half a Soul', '1'), ('Ten Thousand Stitches', '2'), ('Longshadow', '3')])
    assert lib(b, l)() == {'n': '1'}; b['n'] = b['n'][:3]; assert lib(b, l)() == {}   # a book of the stock needs three witnesses


def test_the_new_audiobook_is_written_in_its_own_run(monkeypatch):
    seen = []; monkeypatch.setattr(A, 'LIBRARY_IDS', ['L']); monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', ['E']); monkeypatch.setattr(E, 'items', lambda l: [])
    for n in ('run', 'isbn_volumes1311', 'nobody1017', 'publishers'): monkeypatch.setattr(MF, n, lambda *a, **k: None)
    monkeypatch.setattr(E, 'number_pass880', lambda b, dry, st, only=None: seen.append(only)); MF.new_audio(A, ['L_x', 'E_y']); MF.new_audio(A, ['E_y']); assert seen == [{'x'}]


def test_the_folder_does_not_bring_it_back(monkeypatch):
    monkeypatch.setattr(A, 'NUMBER880', {'E_e': {'n': RA, 'q': None, 'bad': '11', 'f': 1500}}); monkeypatch.setattr(A, 'DRY_RUN', True)
    assert A.abs_update('e', 'E_e', LS, {'series': [{'name': RA, 'sequence': '11'}]}, {'series': [{'name': RA, 'sequence': None}]}, 'folder_number') is False


# ------------------------------------------------------------------------------------------------ F1502
def test_the_number_of_the_other_series_of_the_book():
    D, W = 'Discworld', 'Discworld: Ankh-Morpork City Watch'
    rows = [('a', 'Thud!', '34', '34', [(W, '8'), (D, '34')]), ('b', 'Snuff', '39', '39', [(W, '8'), (D, '39')]), ('c', 'Jingo', '21', '21', [(W, '4'), (D, '21')])]
    assert E.number_plan880(rows) == {}
    assert E.number_plan880([('a', 'Elfenkönigin', '5', '5', [('Die Elfen', '4')]), ('b', 'Elfenlied', '4', '4', [('Die Elfen', '4')])]) == {'a': ('Die Elfen', '5', 'another book is #4; folder and Hardcover say #5')}


def test_the_solved_number_is_no_second_book(lib):
    """'Elfenkönigin' keeps its entry {bad: 4, q: 5}: seen with its old 4 it took the number off 'Elfenlied'."""
    run = lib({'k': ('L', 'Elfenkönigin', '5'), 'l': ('L', 'Elfenlied', '4', {'added': NEW()}), 'z': ('L', 'Elfenwinter', '2')}, series='Die Elfen', author='Bernhard Hennen', lang='German')
    A.rw_json(os.path.join(A.SCRIPT_DIR, 'number880.json'), {'L_k': {'n': 'Die Elfen', 'q': '5', 'bad': '4'}}); assert run() == {}


def test_audibles_own_answers_are_a_source_without_a_kept_list(lib):
    """The product pages of the audiobooks name series, number and the series' ASIN; of 'The Lost Stories' the series without a number. Only a verified edition speaks."""
    run = lib(stock(ls=('L', LS, '11', {'hc': 11.0}))); ser = lambda q: {'meta_raw': {'series': [{'name': f'{RA} (published order)', 'part': q, 'asin': 'S1'}]}}
    for i, it in lib.by.items():
        q = '' if i == 'ls' else i[1:]; it['media']['metadata']['asin'] = f'B{i}'; A.SOURCE_STATE[f'L_{i}'] = {'aud': {'asin': f'B{i}', **ser(q)}}; A.RESULTS[f'L_{i}'] = {'status': 'ok'}
    A.RESULTS['L_ls']['status'] = 'not found'; assert run() == {}
    A.RESULTS['L_ls']['status'] = 'ok'; lib.by['ls']['media']['metadata']['asin'] = 'other'; assert run() == {}
    lib.by['ls']['media']['metadata']['asin'] = 'Bls'; assert run({'ls'}) == {'ls': None} and run() == {}


def test_the_proof_came_later_and_says_the_opposite(lib):
    """F1501 took the number off the new book; now the list says that the older one had it wrongly. The new one must be free to get it."""
    run = lib(stock(n=('L', NB, '11', {'added': NEW()}), **{'a11': ('L', LS, '11')})); assert run() == {'n': None}
    lib.lists = LIST; assert run() == {'a11': None} and 'L_n' not in A.NUMBER880 and 'L_a11' in A.NUMBER880
    lib.by['n']['media']['metadata']['seriesName'] = f'{RA} #11'; assert run() == {} == run()  # Audible's number, written by the book step


def test_a_library_that_did_not_answer_keeps_its_entries(lib):
    run = lib(stock(ls=('L', LS, '11', {'added': NEW()})), LIST); A.rw_json(os.path.join(A.SCRIPT_DIR, 'number880.json'), {'E_e': {'n': RA, 'q': None, 'bad': '11', 'f': 1500}})
    assert run({'ls'}) == {'ls': None} and set(A.NUMBER880) == {'E_e', 'L_ls'}


# ------------------------------------------------------------------------------------------------ review
DAY, X = 86400e3, dict(series='Zorn', author='X Y')
def rest(*q): return {f'v{i}': ('L', f"Quite Different {'abcdefgh'[int(i)] * 7}", i) for i in q}


@pytest.mark.parametrize('old, new', [('Overlord: The Undead King', 'Overlord, Vol. 1'), ('The Undead King', 'Overlord 1'), ('Red Country', 'Red Country: A First Law Novel'), ('Eragon', 'Eragon (Dramatized Adaptation)'),
                                      ('Der Drachenbeinthron', 'Das Geheimnis der Schwerter 1: Der Drachenbeinthron'), ('Colour of Magic', 'The Color of Magic'), ('Elantris (1 of 3)', 'Elantris (2 of 3)')])
def test_one_book_under_two_titles_keeps_its_number(lib, old, new): assert lib({**rest('2', '3', '4'), 'o': ('L', old, '1'), 'n': ('L', new, '1', {'added': NEW()})}, **X)() == {}


def test_two_books_with_one_head_are_two(lib): assert lib(stock(n=('L', 'The Royal Ranger: The Red Fox Clan', '11', {'added': NEW()})))() == {'n': None}


def test_the_new_ebook_with_a_longer_title_goes_with_its_audiobook(lib):
    """The e-book of the right book counted as a third one and lost the number, too."""
    assert lib({**rest('2', '3'), 'o': ('L', 'Red Country', '1'), 'e': ('E', 'Red Country: A First Law Novel', '1', {'added': NEW()}), 'n': ('L', 'Sharp Ends', '1', {'added': NEW()})}, **X)() == {'n': None}


def test_the_order_of_one_import_decides_nothing(lib):
    """The first of two books of one import is 30 days old a moment before the second one: that made it 'the older book'."""
    n = NEW(); run = lambda a, b: lib(stock(ls=('L', LS, '11', {'added': n - b * DAY}), **{'a11': ('L', NB, '11', {'added': n - a * DAY})}))()
    assert run(30.05, 29.9) == {} == run(29.9, 30.05) == run(35, 29) == run(1, 0)
    assert run(50, 1) == {'ls': None} and run(1, 50) == {'a11': None} and run(20, 1) == {}  # a real older book; 19 days apart: the same answer today and when the first one is 30 days old


def test_the_older_book_named_by_one_source_the_new_one_by_another(lib):
    """Hardcover gives it to the older one, Audible's list to the new one alone, too few other volumes for F1500: nobody loses."""
    l = members([(NB, '11'), (LS, ''), (NOVELS['12'], '12')]); assert lib({'o': ('L', LS, '11', {'hc': 11.0}), 'n': ('L', NB, '11', {'added': NEW()}), 'z': ('L', NOVELS['12'], '12')}, l)() == {}


def test_who_lost_the_number_has_no_claim_on_it(lib):
    """The list took it off the older book and is gone later: F1501 took it off the right (new) one as well, none had it."""
    run = lib(stock(n=('L', NB, '11', {'added': NEW()}), **{'a11': ('L', LS, '11')}), LIST); assert run() == {'a11': None}
    lib.lists = {}; assert run() == {} == run() and 'L_a11' in A.NUMBER880
    lib.by['a9']['addedAt'] = NEW(); lib.by['a9']['media']['metadata'].update(title='Something Else Wholly', seriesName=f'{RA} #11'); lib.by['n']['addedAt'] = OLD; assert run() == {'a9': None} and run() == {}  # a third one


def test_a_list_of_another_series_is_no_proof(lib):
    """'The Lost Stories' #11 of a list that counts our other volumes otherwise: no claim of the older book against the new one Hardcover names, and when both came together nobody loses. The new book it names keeps its number."""
    l = members([(LS, '11'), (NOVELS['12'], '4'), (NOVELS['13'], '5')], 'S9'); n = {'added': NEW()}
    assert lib(stock(ls=('L', LS, '11'), **{'a11': ('L', NB, '11', {'hc': 11.0, **n})}), l)() == {} == lib(stock(ls=('L', LS, '11', n), **{'a11': ('L', NB, '11', n)}), l)() == lib(stock(ls=('L', LS, '11', n)), l)()


def test_two_series_of_one_book_do_not_push_each_other_out(lib, monkeypatch):
    run = lib({'a': ('L', 'Alpha Centauri', '8'), 'n': ('L', 'Zebra Crossing', '8', {'added': NEW()}), 'c': ('L', 'Quite Other', '9')}, **X); s_ = A.split_series_name; monkeypatch.setattr(A, 'split_series_name', lambda x, n=None: s_(x, {'zorn', 'other row'}))
    for i in 'an': lib.by[i]['media']['metadata']['seriesName'] = 'Zorn #8, Other Row #3'
    assert run() == {'n': None} and A.NUMBER880['L_n']['n'] == 'Zorn'
    for _ in range(3):  # a source writes its two numbers again
        m = lib.by['n']['media']['metadata']; S = lambda x: [{'name': a, 'sequence': b or None} for a, b in A.split_series_name(x)]
        if up := A.guard867('L_n', {'series': S('Zorn #8, Other Row #3')}, {'series': S(m['seriesName'])}, 'Zebra Crossing'): m['seriesName'] = ', '.join(x['name'] + (f" #{x['sequence']}" if x['sequence'] else '') for x in up['series'])
        assert run() == {} and m['seriesName'] == 'Zorn, Other Row #3'


def test_the_entry_knows_its_series_in_the_glued_listing(lib):
    """'Elfhame, The Stolen Heir Duology #2': without the library's series names the entry went and the number came back every other run."""
    run = lib({'a': ('L', 'The Wicked King', '2'), 'n': ('L', "The Prisoner's Throne", '2', {'added': NEW()}), 'c': ('L', 'The Cruel Prince', '1')}, series='Elfhame', author='Holly Black')
    lib.by['n']['media']['metadata']['seriesName'] = 'Elfhame #2, The Stolen Heir Duology #2'; assert run() == {'n': None} and lib.by['n']['media']['metadata']['seriesName'] == 'Elfhame, The Stolen Heir Duology #2'
    for _ in range(3): assert run() == {} and A.NUMBER880['L_n']['q'] is None


def test_the_guard_knows_the_name_with_another_apostrophe(monkeypatch):
    monkeypatch.setattr(A, 'NUMBER880', {'E_e': {'n': RA, 'q': None, 'bad': '11', 'f': 1500}}); r = A.guard867('E_e', {'series': [{'name': RA.replace("'", '’'), 'sequence': '11'}]}, {'series': [{'name': RA, 'sequence': None}]}, LS)
    assert not any(x['sequence'] for x in r.get('series', []))
