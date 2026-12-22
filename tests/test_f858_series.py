"""F858: an e-book's missing series from its folder, its number from the audiobook of the same book."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A


def test_audiobook_series_with_brackets_is_no_junk():
    n = 'Woolsey-Ferriday [chronological order]'; idx = {'kelly': {n: 2}}
    assert E.series_fix732('Lilac Girls', ['Martha Hall Kelly'], [(n, '3')], idx, {}, [(n, '3')])[0] is None
    assert E.series_fix732('X', ['A Smith'], [('avax [1]', '3')], idx, {})[0] == []


def test_twin_numbers():
    f = E.twin_numbers858
    assert f([('The Witcher', '0.5')], [('The Witcher', '0.1')], '0.1') == [('The Witcher', '0.1')]
    assert f([('Conqueror', '3')], [('Conqueror', '1')], '3') is None and f([('A B C D', '1')], [('Other', '2')], None) is None and f([('Pern', '')], [('Pern', '')], None) is None


def test_folder_number():
    f = lambda p: E.folder_number858({'path': '/x/' + p})
    assert (f('05 - T'), f('.5 - T'), f('00 - T'), f('T'), f('1-02 - T'), f('2.5 - T')) == ('5', '0.5', '0', None, None, '2.5')


def test_folder_series(monkeypatch):
    w = []; monkeypatch.setattr(A, 'abs_update', lambda *a, **k: w.append(a[3]) or True)
    it = lambda p: {'id': 'i', 'path': '/data/media/books/ebooks/' + p}; em = {'title': 'T', 'authors': [{'name': 'Pirateaba'}]}
    monkeypatch.setattr(A, 'journal_last', lambda k, f: None)
    k = E.series_key732; c = {'idx': {}, 'eb_counts': {k('The Wandering Inn'): 4, k('Marvel Classics Comics'): 9}, 'names858': {(k('The Wandering Inn'), 'pirateaba'): {'The Wandering Inn': {'english': 4}}, (k('Marvel Classics Comics'), 'pirateaba'): {'Marvel Classics Comics': {'english': 9}}}}
    assert E.folder_series858('L', it('Pirateaba/The Wandering Inn (Serial)/05 - T'), em, c, False, {}) and w == [{'series': [{'name': 'The Wandering Inn', 'sequence': '5'}]}]
    for p in ('Pirateaba/Marvel Classics Comics/06 - T', 'Pirateaba/Lone Name/01 - T', 'Other Man/The Wandering Inn/05 - T', 'Pirateaba/05 - T', 'Pirateaba/The Wandering Inn/T'): assert not E.folder_series858('L', it(p), em, c, False, {}), p


def test_number_from_the_audiobook_in_the_same_folder(monkeypatch):
    w = []; monkeypatch.setattr(A, 'abs_update', lambda *a, **k: w.append(a[3]) or True)
    md = lambda t, q: {'title': t, 'language': 'English', 'authors': [{'name': 'Andrzej Sapkowski'}], 'series': [{'name': 'The Witcher', 'sequence': q}]}
    def run(eq, aq, folder, at='The Last Wish'):
        w.clear(); it = {'id': 'e', 'path': f'/data/media/books/ebooks/Andrzej Sapkowski/The Witcher/{folder}'}; au = {'id': 'a', 'path': f'/data/media/books/audiobooks/Andrzej Sapkowski/The Witcher/{folder} {{Peter Kenny}}'}
        monkeypatch.setattr(E, 'full', lambda i: {'media': {'tags': [], 'metadata': md('The Last Wish', eq) if i == 'e' else md(at, aq)}})
        E.series_step732('L', it, {'idx': {'sapkowski': {'The Witcher': 5}}, 'eb_counts': {}, 'only': (), 'by_title': {('__folder__', E.folder_key739(au['path'])): ('AU', au)}}, False, {})
        return [x['sequence'] for u in w for x in u['series']]
    assert run('0.5', '0.1', '0.1 - The Last Wish') == ['0.1']
    assert run('0.5', '0.1', '0.5 - The Last Wish') == [] and run('0.5', '0.1', 'The Last Wish') == [] and run('0.5', '0.1', '0.1 - The Last Wish', 'Blood of Elves') == []


# ---- review of package 22
from collections import Counter
import pytest


def test_numbers_of_another_series_or_a_collection():
    f = E.twin_numbers858
    assert f([('Riyria Universe', '1')], [('The Riyria Chronicles', '3')], None) is None and f([('Night Angel (Deutsch)', '1')], [('Night Angel', '2')], None) is None
    assert f([('X', '1-3')], [('X', '1')], None) is None and f([('X', '0.1-0.5')], [('X', '0.1')], '0.1') == [('X', '0.1')]
    assert f([('Pern Novels', '')], [('Pern Novels', '7'), ('Pern Novels', '11')], None) is None
    assert f([('Star Wars', ''), ('X', '2'), ('Y', '9')], [('X', '1'), ('Star Wars', '')], '1') == [('Star Wars', ''), ('X', '1'), ('Y', '9')]    # the others stay
    assert E.folder_number858({'path': '/x/1984 - T'}) is None


@pytest.fixture
def stock(monkeypatch):
    """Two libraries in memory; run() = the pass over them."""
    AU, EB, w = [], [], []; J = {}
    monkeypatch.setattr(A, 'LIBRARY_IDS', ['A']); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'HC_CACHE', {}); monkeypatch.setattr(A, 'journal_last', lambda k, f: J.get(k))
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: set()); monkeypatch.setattr(E, '_EB_NAMES741', {}); monkeypatch.setattr(E, '_EB_AUTH858', {})
    def add(l, path, ser, au='Brent Weeks', lang='English', title=None, tags=()):
        t = title or path.split(' - ')[-1]; root = 'audiobooks' if l == 'A' else 'ebooks'
        it = {'id': f'{l}{len(AU) + len(EB)}', 'path': f'/data/{root}/{path}', 'media': {'tags': list(tags), 'metadata': {'title': t, 'authorName': au, 'language': lang, 'seriesName': ser}}}
        (AU if l == 'A' else EB).append(it); return it
    def full(i):
        it = next(x for x in AU + EB if x['id'] == i); m = it['media']['metadata']
        return {'media': {'tags': it['media']['tags'], 'metadata': {**m, 'authors': [{'name': a} for a in m['authorName'].split(', ')], 'series': [{'name': n, 'sequence': q} for n, q in A.split_series_name(m['seriesName'], set())]}}}
    def upd(i, key, title, u, *a, **k):
        it = next(x for x in AU + EB if x['id'] == i); it['media']['metadata']['seriesName'] = ', '.join(x['name'] + (f" #{x['sequence']}" if x.get('sequence') else '') for x in u['series']); w.append(it['media']['metadata']['seriesName']); return True
    monkeypatch.setattr(E, 'full', full); monkeypatch.setattr(A, 'abs_update', upd)
    def run():
        w.clear(); by = {}
        for it in AU: m = it['media']['metadata']; by.setdefault((E.core_title(m['title']), E.surname(m['authorName'])), []).append(('A', it))
        E.series_pass858([('E', i) for i in EB], [('A', i) for i in AU], {'idx': {'weeks': {'Old Name': 9}}, 'eb_counts': Counter(), 'by_title': by, 'only': ()}, False, {}); return list(w)
    return type('S', (), {'add': staticmethod(add), 'run': staticmethod(run), 'J': J})


def test_language_and_author_choose_the_series(stock):
    for n in (1, 2, 3): stock.add('A', f'Brent Weeks/Night Angel/0{n} - E{n}', f'Night Angel #{n}')
    stock.add('E', 'Brent Weeks/Night Angel (Deutsch)/01 - Der Weg in die Schatten', '', lang='German'); assert stock.run() == []            # only the English series is known
    for n in (2, 3): stock.add('E', f'Brent Weeks/Night Angel (Deutsch)/0{n} - D{n}', f'Night Angel (Deutsch) #{n}', lang='German')
    for n in (2, 3): stock.add('A', f'Brent Weeks/Night Angel (Deutsch)/0{n} - D{n}', f'Night Angel (Deutsch) #{n}', lang='German')
    assert stock.run() == ['Night Angel (Deutsch) #1'] and stock.run() == []
    for n in (1, 2, 3, 4): stock.add('E', f'Christopher Paolini/The Inheritance Cycle/0{n} - P{n}', f'The Inheritance Cycle #{n}', au='Christopher Paolini')
    j = stock.add('E', 'N. K. Jemisin/Inheritance Trilogy/01 - J1', '', au='N. K. Jemisin'); assert stock.run() == []                          # another author's series of the same key
    for n in (2, 3): stock.add('E', f'N. K. Jemisin/Inheritance Trilogy/0{n} - J{n}', f'Inheritance Trilogy #{n}', au='N. K. Jemisin')
    assert stock.run() == ['Inheritance Trilogy #1'] and stock.run() == []


def test_what_the_twin_step_took_off_stays_off(stock):
    for n in (2, 3): stock.add('E', f'Brent Weeks/Lightbringer/0{n} - B{n}', f'Lightbringer #{n}')
    e = stock.add('E', 'Brent Weeks/Lightbringer/01 - B1', ''); a = stock.add('A', 'Brent Weeks/Lightbringer/01 - B1 {X}', '')
    assert stock.run() == []                                              # its audiobook has no series
    a['media']['metadata']['seriesName'] = 'Lightbringer #4'; assert stock.run() == []      # ... or another number: twin_step writes that
    a['media']['metadata']['seriesName'] = 'Lightbringer #1'; assert stock.run() == ['Lightbringer #1'] and stock.run() == []


def test_yours_stays(stock):
    for n in (2, 3): stock.add('E', f'Brent Weeks/Lightbringer/0{n} - B{n}', f'Lightbringer #{n}')
    e = stock.add('E', 'Brent Weeks/Lightbringer/01 - B1', '', tags=['lock_series']); assert stock.run() == []
    e['media']['tags'] = []; A.MANUAL_FIELDS[f"E_{e['id']}"] = {'series': ''}; assert stock.run() == []
    A.MANUAL_FIELDS.clear(); stock.J[f"E_{e['id']}"] = {'source': E.TWIN_SOURCE, 'new': []}; assert stock.run() == []
    stock.J.clear(); assert stock.run() == ['Lightbringer #1']


def test_names_of_now_not_of_the_start_of_the_run(stock):
    """series_spelling788 renamed 'Lilac [chronological order]' a moment ago: the old name must not come back."""
    stock.add('A', 'Brent Weeks/Lilac [chronological order]/03 - Girls', 'Lilac #3'); stock.add('E', 'Brent Weeks/Lilac [chronological order]/03 - Girls', '')
    assert stock.run() == ['Lilac #3'] and stock.run() == [] and E.clean_series818('Lilac [chronological order]') == 'Lilac'


def test_a_volume_is_not_the_audiobook_of_the_series_name(stock):
    stock.add('A', 'Brent Weeks/The Harbour Inn/The Harbour Inn', 'The Harbour Inn', title='The Harbour Inn')
    for n in (1, 2): stock.add('E', f'Brent Weeks/The Harbour Inn (Serial)/{n} - The Harbour Inn Volume {n}', f'The Harbour Inn #{n}', title=f'The Harbour Inn: Volume {n}')
    stock.add('E', 'Brent Weeks/The Harbour Inn (Serial)/5 - The Harbour Inn Volume 5', '', title='The Harbour Inn: Volume 5'); assert stock.run() == ['The Harbour Inn #5'] and stock.run() == []


def test_spelling_of_another_author_is_not_taken(monkeypatch):
    a, b = 'Inheritance Trilogy', 'The Inheritance Cycle'; monkeypatch.setattr(E, '_EB_NAMES741', {E.series_key732(a): Counter({a: 2, b: 4})})
    monkeypatch.setattr(E, '_EB_AUTH858', {a: {'jemisin'}, b: {'paolini'}}); f = lambda au: E.series_fix732('T', [au], [(a, '1')], {}, {E.series_key732(a): 6})[0]
    assert f('N. K. Jemisin') is None and f('Christopher Paolini') == [(b, '1')]
