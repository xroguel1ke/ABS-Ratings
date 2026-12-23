"""F990-F994: what the imports of 2026-12-23 had wrong - the author from the folder, a series number Hardcover has, the omnibus, a quoted review as subtitle, names. The stock steps run
through the real MF.run / number_pass880 / hc_step."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import abs_ratings as A
import ebook_meta as E
import main_fields as MF
from tests.test_f924_main_fields import AU, EB, lib  # noqa: F401 (the small library)


# ------------------------------------------------------------------------------------------------ F990 author
def book(lib, title='Thunderbolt from Navarone', author='Alistair MacLean', file=('Sam Llewellyn',), monkeypatch=None, i='t', **k):
    key = lib.add(EB, i, title, [author], series=[('Guns of Navarone', '4')], folder=f'{author}/Guns of Navarone/04 - {title}', **k)
    monkeypatch.setattr(E, 'file_opf871', lambda it: None if file is None else {'t': '', 'a': list(file)}); E._AUDIO_BY750.clear(); E._CTX759.clear()
    return key, lib.its[i]


HC = {'id': 7, 'title': 'Thunderbolt from Navarone', 'authors': ['Sam Llewellyn'], 'series': [('Guns of Navarone', 4)]}


def test_f990_file_and_hardcover_against_the_folder(lib, monkeypatch):
    k, it = book(lib, monkeypatch=monkeypatch); f = lambda hc=HC, tags=(): E.file_author990(k, lib.md(k), hc, it, tags)
    assert f() == ['Sam Llewellyn']
    assert f({**HC, 'authors': ['Alistair MacLean', 'Sam Llewellyn']}) is None  # Hardcover names ours too: no error (co-authors are F889's)
    assert f({**HC, 'title': 'Storm Force from Navarone'}) is None and f({**HC, 'authors': []}) is None and f(None) is None
    assert f(tags={'lock_authors'}) is None
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {k: {'authors': 1}}); assert f() is None
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); lib.last[(k, 'authors')] = {'source': 'manual_web', 'new': ['Alistair MacLean']}; assert f() is None
    lib.last[(k, 'authors')] = {'source': 'ebook_opf731', 'new': ['Alistair MacLean']}; assert f() == ['Sam Llewellyn']


@pytest.mark.parametrize('title,ours,file,hc', [
    ('Eclipses', 'Frank Close', ['Frank Close'], ['Celeste Moore']),  # a namesake: the file has our author
    ('Entropy', 'James Binney', None, ['Somebody Else']),  # the file is not read yet
    ('Entropy', 'James Binney', [], ['Somebody Else']), ('Growth', 'S. L. Winter', ['HarperCollins'], ['Somebody Else']),
    ('Growth', 'S. L. Winter', ['Third Person'], ['Somebody Else']),  # three names: nobody knows
    ("Werewolf Standoff", 'JKSManga', ['Jack Sherwin'], ['Jack Sherwin']),  # a handle on the cover
    ('Silver', 'Andrew Motion', ['Motion Andrew'], ['Motion Andrew']), ('Burn', 'Herman Pontzer', ['Herman Pontzer PhD'], ['Herman Pontzer PhD']),
    ('The Talisman', 'Alistair MacLean', ['Sam Llewellyn', 'Alistair MacLean'], ['Sam Llewellyn'])])
def test_f990_no_second_source(lib, monkeypatch, title, ours, file, hc):
    k, it = book(lib, title, ours, file, monkeypatch); assert E.file_author990(k, lib.md(k), {'title': title, 'authors': hc}, it) is None


def test_f990_the_audiobook_has_our_author(lib, monkeypatch):
    k, it = book(lib, monkeypatch=monkeypatch); lib.add(AU, 'a', 'Thunderbolt from Navarone', ['Alistair MacLean'], folder='Alistair MacLean/Guns of Navarone/04 - Thunderbolt from Navarone {X Y}')
    tw = lib.list(AU)[0]; monkeypatch.setattr(E, '_AUDIO_BY750', {('__folder__', E.folder_key739(it['path'])): tw})
    assert E.file_author990(k, lib.md(k), HC, it) is None
    tw[1]['media']['metadata']['authorName'] = 'Sam Llewellyn'; assert E.file_author990(k, lib.md(k), HC, it) == ['Sam Llewellyn']


def test_f990_the_book_step_takes_the_record(lib, monkeypatch):
    k, it = book(lib, monkeypatch=monkeypatch); asked = []; seen = []; navarone(monkeypatch)
    monkeypatch.setattr(E, 'hc_match762', lambda *a: (dict(HC), False, 'author differs')); monkeypatch.setattr(E, 'hc_book759', lambda i: asked.append(i) or {**HC, 'count': 12, 'rating': 4.0, 'contributions': []})
    monkeypatch.setattr(E, 'hc_same_book', lambda eb, hc: ([a['name'] for a in eb['authors']] == hc['authors'], 'x')); monkeypatch.setattr(E, 'no_hc734', lambda *a: 'refused')
    monkeypatch.setattr(A, 'hc_cache_entry', lambda key, hc: {'id': hc['id']}); monkeypatch.setattr(A, 'build_description', lambda b, *a, **kw: b); monkeypatch.setattr(E, 'year_step766', lambda *a: seen.append(a[2]['authors']) or True)
    monkeypatch.setattr(A, 'hc_subtitle_fill666', lambda *a: '')
    E._HCF760['failed'] = False; E.hc_step(EB, 't', st := {})
    assert [a['name'] for a in lib.md(k)['authors']] == ['Sam Llewellyn'] and A.HC_CACHE[k] == {'id': 7} and asked == [7] and st['hc_found'] == 1 and seen == [[{'name': 'Sam Llewellyn'}]]
    # not taken: no request for the record, the author stays
    lib.md(k)['authors'] = [{'name': 'Alistair MacLean'}]; A.HC_CACHE.clear(); asked.clear(); monkeypatch.setattr(E, 'file_opf871', lambda i: {'t': '', 'a': ['Alistair MacLean']})
    assert E.hc_step(EB, 't', {}) == 'refused' and not asked and lib.md(k)['authors'] == [{'name': 'Alistair MacLean'}]


def navarone(monkeypatch, first=('Alistair MacLean',)):
    E._CTX759['sib'] = {E.series_key732('Guns of Navarone'): {('maclean', 1, '1', 'english'), ('maclean', 7, '4', 'english')}}
    monkeypatch.setattr(E, 'hc_books871', lambda ids: ({i: ['The Guns of Navarone', list(first)] for i in ids}, True))


def test_f990_only_the_series_tells_the_author_from_a_wrong_file(lib, monkeypatch):
    k, it = book(lib, monkeypatch=monkeypatch); navarone(monkeypatch); f = lambda **c: E.series_ours990(lib.md(k), {**HC, **c}, ['Sam Llewellyn'])
    assert f() and not f(series=[]) and not f(series=[('Guns of Navarone', 5)]) and not f(series=[('Other', 4)])  # another book under this title: the file is wrong, not the folder
    navarone(monkeypatch, ['Sam Llewellyn']); assert not f()  # Hardcover gives the whole series to the other name: a pen name (J. K. Rowling / Robert Galbraith)
    navarone(monkeypatch, ['Alistair MacLean', 'Sam Llewellyn']); assert not f()
    navarone(monkeypatch); lib.md(k)['series'] = []; assert not f()


def test_f990_a_wrong_download_keeps_the_folders_author(lib, monkeypatch):
    k, it = book(lib, 'Eclipses', 'Frank Close', ['Celeste Moore'], monkeypatch); lib.md(k)['series'] = []; why = []
    h = {'id': 7, 'title': 'Eclipses', 'authors': ['Celeste Moore'], 'series': []}; monkeypatch.setattr(E, 'hc_match762', lambda *a: (dict(h), False, 'author differs')); monkeypatch.setattr(E, 'hc_book759', lambda i: h)
    monkeypatch.setattr(E, 'hc_same_book', lambda *a: (True, 'x')); monkeypatch.setattr(E, 'no_hc734', lambda *a: 'refused'); monkeypatch.setattr(E, 'review758', lambda key, kind, r=None, *a: why.append(r)); E._HCF760['failed'] = False
    assert E.hc_step(EB, 't', {}) == 'refused' and lib.md(k)['authors'] == [{'name': 'Frank Close'}] and 'author differs' in why[0] and 'Celeste Moore too' in why[0]


def test_f990_the_stock_once_per_title_and_author(lib, monkeypatch):
    k, it = book(lib, monkeypatch=monkeypatch); rv = {f'{k}|hardcover': {'reason': "no sure Hardcover match (candidate 'Thunderbolt from Navarone': author differs (lists read))"}}
    monkeypatch.setattr(A, 'rw_json', lambda *a, **kw: rv); st = {'t': {'t': 5}}
    assert E.author_due990([(EB, it)], st) == [(EB, it)] and E.author_due990([(EB, it)], st) == []
    lib.md(k)['authorName'] = 'Another Author'; assert E.author_due990([(EB, it)], st) == [(EB, it)]
    assert E.author_due990([(EB, it)], {}) == [] and E.author_due990([(EB, it)], {'t': {'t': 5}}, {k}) == []
    rv[f'{k}|hardcover']['reason'] = 'no sure Hardcover match (another title)'; assert E.author_due990([(EB, it)], {'t': {'t': 5}}) == []


# ------------------------------------------------------------------------------------------------ F991 series number
def hc(k, name, no, t='x'): A.HC_CACHE[k] = {'id': 1, 't': t, 'sp': [name, no]}


def threshold(lib, no2='2', no4='4'):
    a = lib.add(AU, 'a', 'Dead Moon', ['Peter Clines'], series=[('Threshold Universe', '')]); hc(a, 'threshold', 3.0, 'Dead Moon')
    b = lib.add(AU, 'b', 'The Fold', ['Peter Clines'], series=[('Threshold Universe', no2)]); hc(b, 'threshold', 2.0, 'The Fold')
    c = lib.add(EB, 'c', 'Terminus', ['Peter Clines'], series=[('Threshold Universe', no4)]); hc(c, 'threshold', 4.0, 'Terminus')
    return a, b, c


def test_f991_two_volumes_prove_the_counting(lib):
    a, *_ = threshold(lib); d = lib.add(AU, 'd', '14', ['Peter Clines'], series=[('Threshold Universe', '')]); hc(d, 'threshold', 1.0, '14')
    assert lib.run() == [(a, 'series', [('Threshold Universe', '3')]), (d, 'series', [('Threshold Universe', '1')])] and lib.run() == []


def test_f991_a_new_audiobook_in_its_first_run(lib):
    a, *_ = threshold(lib); assert lib.run(only={'x'}) == [] and lib.run(only={'a'}) == [(a, 'series', [('Threshold Universe', '3')])]


def test_f991_another_counting_proves_nothing(lib):
    threshold(lib, no4='5'); hc(lib.add(EB, 'z', 'Fifth', ['Peter Clines'], series=[('Threshold Universe', '1')]), 'threshold', 1.0); assert lib.run() == []  # Terminus is #5 here, #4 there ('Jack Ryan' / 'Jack Ryan Universe', 'Elric Saga')


def test_f991_one_volume_is_not_enough_but_the_other_edition_helps(lib):
    a, b, c = threshold(lib); del lib.its['c']; assert lib.run() == []
    lib.add(EB, 'e', 'Dead Moon', ['Peter Clines'], series=[('Threshold Universe', '3')]); assert lib.run() == [(a, 'series', [('Threshold Universe', '3')])]


def test_f991_never(lib, monkeypatch):
    a, *_ = threshold(lib); x = lib.add(AU, 'x', 'The Witness for the Dead', ['Peter Clines'], series=[('Threshold Universe', '3')])
    assert lib.run() == []  # the number is taken ('The Goblin Emperor')
    del lib.its['x']; lib.its['a']['media']['tags'] = ['lock_series']; assert lib.run() == []
    lib.its['a']['media']['tags'] = []; lib.last[(a, 'series')] = {'source': 'manual_web'}; assert lib.run() == []  # you left it without
    lib.last.clear(); lib.md(a)['series'].append({'name': 'Threshold', 'sequence': '3'}); lib.sync('a'); assert lib.run() == []  # 'Solar Cycle' beside 'The Book of the New Sun' #1
    lib.md(a)['series'].pop(); lib.sync('a'); hc(a, 'threshold', 2.5, 'Dead Moon'); assert lib.run() == []  # between two volumes only with the folder
    hc(a, 'threshold', 0, 'Dead Moon'); assert lib.run() == []
    hc(a, 'threshold', 3.0, 'Dead Moon'); A.RESULTS[a]['compare']['Reihe'] = ['', '', 'Threshold #3-4']; assert lib.run() == []  # Hardcover: two volumes in one
    del A.RESULTS[a]['compare']['Reihe']; lib.md(a)['title'] = 'Dead Moon: The Complete Collection'; assert lib.run() == []; lib.md(a)['title'] = 'Dead Moon'
    hc(a, 'threshold', 3.0, 'Dead Moon'); assert lib.run() == [(a, 'series', [('Threshold Universe', '3')])]


def test_f991_an_umbrella_and_a_collection_stay(lib):
    for i, t in enumerate(('One', 'Two', 'Three'), 1): hc(lib.add(AU, f'u{i}', t, ['B S'], series=[('Star Wars', '' if i == 1 else str(i))]), 'star wars', float(i), t)
    for i in range(1, 8): hc(lib.add(AU, f'c{i}', f'Cosmere Title {i}', ['B S'], series=[('The Cosmere', str(i) if i in (2, 3) else '')]), 'the cosmere', float(i), 'x')  # most of its books have no number
    assert lib.run() == []


def test_f991_a_series_without_any_number(lib):
    a = lib.add(AU, 'a', 'Sapiens', ['Y H'], series=[('Sapiens', '')]); hc(a, 'homo', 1.0, 'Sapiens: A Brief History')
    b = lib.add(AU, 'b', 'Homo Deus', ['Y H'], series=[('Sapiens', '')]); hc(b, 'homo', 2.0, 'Homo Deus'); e = lib.add(EB, 'e', 'Homo Deus', ['Y H'], series=[('Sapiens', '')])  # without a Hardcover book of its own
    c = lib.add(EB, 'c', 'Nexus', ['Y H'], series=[('Sapiens', '')]); assert lib.run() == []  # one of them Hardcover does not count
    del lib.its['c']; assert lib.run() == [(a, 'series', [('Sapiens', '1')]), (b, 'series', [('Sapiens', '2')]), (e, 'series', [('Sapiens', '2')])] and lib.run() == []


def test_f991_behind_the_last_common_volume(lib):
    """'Rincewind' #1, #2 are Discworld #1, #2, its #3 is Discworld #5; 'The Ballad of Songbirds and Snakes' is Hardcover's #4 and #0 here."""
    a, b, c = threshold(lib); hc(b, 'threshold', 1.0, 'The Fold'); hc(c, 'threshold', 2.0, 'Terminus'); lib.md(b)['series'][0]['sequence'] = '1'; lib.md(c)['series'][0]['sequence'] = '2'; lib.sync('b'); lib.sync('c')
    assert lib.run() == []
    e = lib.add(EB, 'e', 'Dead Moon', ['Peter Clines'], series=[('Threshold Universe', '3')]); assert lib.run() == [(a, 'series', [('Threshold Universe', '3')])]  # its e-book has it


def test_f991_a_part_and_the_same_name(lib):
    a, *_ = threshold(lib); lib.md(a)['title'] = 'Dead Moon 1'; hc(a, 'threshold', 3.0, 'Dead Moon'); assert lib.run() == []  # 'Die Furcht des Weisen 1'
    lib.md(a)['title'] = 'Dead Moon'
    for k in ('a', 'b', 'c'): hc(f"{AU if k != 'c' else EB}_{k}", 'threshold universe', {'a': 3.0, 'b': 2.0, 'c': 4.0}[k], lib.its[k]['media']['metadata']['title'])
    assert lib.run() == []  # the same name: number_pass859 judges it


def test_f991_the_first_books_of_a_sub_series(lib):
    for i, t in enumerate(('Ship of Magic', 'The Mad Ship', 'Ship of Destiny'), 1): hc(lib.add(AU, f's{i}', t, ['Robin Hobb'], series=[('The Realm of the Elderlings', '')]), 'liveship traders', float(i), t)
    for i, t in enumerate(('Lilac Girls', 'Lost Roses'), 1): hc(lib.add(AU, f'l{i}', t, ['M H K'], series=[('Woolsey-Ferriday', '')]), 'lilac girls', float(i), t)
    assert lib.run() == []


def test_f991_audible_does_not_take_the_number_off(lib):
    a, *_ = threshold(lib); assert lib.run(); up = lambda src, n='', name='Threshold Universe': (lib.out.clear(), A.abs_update('a', a, 'Dead Moon', {'series': [{'name': name, 'sequence': n}]}, lib.md(a), src), list(lib.out))[2]
    assert up('audible_meta') == [] and up('audible_meta', '4') and lib.run() == []  # another number is a new statement
    lib.md(a)['series'] = [{'name': 'Threshold Universe', 'sequence': '3'}]; lib.sync('a'); assert up('manual_web')  # yours is written


def test_f991_a_gap_is_no_order(lib):
    for i, n in (('a', 1.0), ('b', 3.0)): hc(lib.add(AU, i, f'Title {i}', ['A B'], series=[('Great Lives', '')]), 'the romanovs', n)
    assert lib.run() == []


# ------------------------------------------------------------------------------------------------ F992 omnibus
V = [('v1', 'The Guns of Navarone', '', [('Guns of Navarone', '1')]), ('v2', 'Force 10 from Navarone', '', [('Guns of Navarone', '2')]), ('v3', 'Storm Force from Navarone', '', [('Guns of Navarone', '3')]), ('v5', 'Salt & Iron', '', [('Guns of Navarone', '5')])]


@pytest.mark.parametrize('title,no,want', [
    ('The Guns of Navarone/Force 10 from Navarone', '0', '1-2'), ('Force 10 from Navarone & Storm Force from Navarone', '', '2-3'), ('Guns of Navarone: The Guns of Navarone, Force 10 from Navarone and Storm Force from Navarone', '1', '1-3'),
    ('The Guns of Navarone / Storm Force from Navarone', '0', None), ('The Guns of Navarone / Storm Force from Navarone', '7', 'stays'),  # a gap: no range, only the 0 goes
    ('The Guns of Navarone/Force 10 from Navarone', '1-2', 'stays'), ('Before Navarone', '0', 'stays'), ('Salt & Iron', '5', 'stays'), ('The Guns of Navarone / Partisans', '0', 'stays')])
def test_f992_a_title_made_of_volumes(title, no, want):
    r = E.omnibus992([*V, ('o', title, '', [('Guns of Navarone', no)])]); assert set(r) <= {'o'} and (r['o'][1] if r else 'stays') == want


def test_f992_a_new_omnibus_in_the_quick_run(lib):
    for k, t, _, s in V: lib.add(EB, k, t, ['Alistair MacLean'], series=s)
    o = lib.add(EB, 'o', 'The Guns of Navarone/Force 10 from Navarone', ['Alistair MacLean'], series=[('Guns of Navarone', '0')]); f = lambda *k: E.new_omnibus992(lib.list(EB), set(k))
    assert f(o) and not f(f'{EB}_v1') and not f(f'{EB}_v5') and not f(); lib.md(o)['series'] = [{'name': 'Guns of Navarone', 'sequence': '1-2'}]; lib.sync('o'); assert not f(o)


def test_f992_through_the_pass(lib):
    for k, t, _, s in V: lib.add(EB, k, t, ['Alistair MacLean'], series=s)
    o = lib.add(EB, 'o', 'The Guns of Navarone/Force 10 from Navarone', ['Alistair MacLean'], series=[('Guns of Navarone', '0')]); st = {}
    E.number_pass880(lib.list(EB), False, st); assert lib.out == [(o, 'series', [('Guns of Navarone', '1-2')])]
    lib.out.clear(); E.number_pass880(lib.list(EB), False, st); assert not lib.out


# ------------------------------------------------------------------------------------------------ F993 a quoted review
@pytest.mark.parametrize('s', ["'An excellent short study'", '"A gripping, brilliant read"', '“Unputdownable”', "'Hugely enjoyable' - The Guardian", '"One of the books of the year" (Sunday Times)', '„Ein meisterhaft erzählter Roman“', "'Brilliant.'", "'It's a stunning debut' Daily Mail", "'A treat for book lovers everywhere!' HEIDI SWAIN"])
def test_f993_praise_is_no_subtitle(s): assert MF.blurb993(s) and MF.clean_subtitle(s, 'The Story of Russia', []) == ''


@pytest.mark.parametrize('s', ['"The Music Room"', '"The Magnificent Seven"', "A Tor.Com Original Prequel to 'Vicious'", "Includes 'Duel' and 'Throttle'", "'Duel' and 'Throttle'", 'Includes bonus story "The Music Room"', 'An Excellent Short Study', '"The Magnificent Seven" - A NOVEL', '"Dead End" - BOOK ONE', "'Hello' - THE BIG STORY", '"Triumph"', '"Heroes" - A Novel', "'Tis a Gripping Tale", "'My Struggle' and Other Essays", '', None])
def test_f993_a_name_in_quotation_marks_stays(s): assert not MF.blurb993(s) and MF.clean_subtitle(s, 'X', []) == (s or '')


def test_f993_a_new_book(lib):
    assert A.new_book_subtitle("'An excellent short study'", [], [], 'English', 'The Story of Russia') == '' and A.new_book_subtitle('A Short History', [], [], 'English', 'The Story of Russia') == 'A Short History'
    f = lambda s: A.aud_label_only722({'subtitle_raw': s}, {'series': [{'name': 'Night Angel', 'sequence': '1'}]}, 'English', 'X')
    assert not f("'An excellent short study'") and f('Night Angel, Book 1')  # a review does not say that the book has no subtitle: Hardcover's may come


def test_f993_stock_and_every_source(lib):
    k = lib.add(AU, 'a', 'The Story of Russia', ['Orlando Figes'], subtitle="'An excellent short study'"); assert lib.run() == [(k, 'subtitle', '')] and lib.run() == []
    A.abs_update('a', k, 'The Story of Russia', {'subtitle': "'An excellent short study'"}, lib.md(k), 'audible_meta'); assert not lib.out  # Audible does not bring it back


# ------------------------------------------------------------------------------------------------ F994 names
@pytest.mark.parametrize('n,want', [('Patrick Mcenroe', 'Patrick McEnroe'), ('Patrick McEnroe',) * 2, ('Mckenna Grace',) * 2, ('Ian Macdonald',) * 2, ('Mcenroe',) * 2, ('Thando Mchunu',) * 2, ('John Mchugh', 'John McHugh'), ('Anna Mcqueen', 'Anna McQueen'), ('Ann Macey',) * 2, ('Shirley Maclean',) * 2, ('MC Gallup',) * 2, ('Seanan Mcguire Jr.', 'Seanan McGuire Jr.')])
def test_f994_mc(n, want): assert MF.mc_name994(n) == want


def test_f994_an_author_keeps_the_case(lib):
    lib.add(AU, 'a', 'Rosemary and Rue', ['Seanan Mcguire'], narrators=['Seanan McGuire']); assert lib.run() == []  # ABS finds authors case-blind: written again in every run


def test_f994_the_doctor_is_the_author(lib):
    a = lib.add(AU, 'a', 'Black Holes', ['Becky Smethurst'], narrators=['Dr Becky Smethurst', 'Patrick Mcenroe']); e = lib.add(EB, 'e', 'Black Holes', ['Dr Becky Smethurst'])
    b = lib.add(AU, 'b', 'Human Evolution', ['Dr. Elen Feuerriegel'], narrators=['Dr. Elen Feurriegel']); lib.add(EB, 'c', 'The Evolving Brain', ['Dr Paul Goldsmith']); lib.add(AU, 'd', 'Other', ['Paul Goldsmith'], narrators=['Dr. Seuss', 'Jon Meyer'])
    assert lib.run() == [(a, 'narrators', ['Becky Smethurst', 'Patrick McEnroe']), (b, 'narrators', ['Dr. Elen Feuerriegel']), (e, 'authors', ['Becky Smethurst'])] and lib.run() == []
    A.abs_update('a', a, 'Black Holes', {'narrators': ['Dr Becky Smethurst', 'Patrick Mcenroe']}, lib.md(a), 'audible_meta'); assert not lib.out  # Audible's spelling does not come back
