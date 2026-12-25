"""F1590 - F1599: the kinds of error 243 fresh books showed after their first run (bench frisch5). Each rule with its real example and the books it must leave alone."""
from collections import Counter
import pytest
import abs_ratings as A, ebook_meta as E, first_kinds as FK, first_run as FR, abs_series as Q, year_source as YS


E.A = A; FR.A = A


def test_language1590():
    f = FK.e_language1590
    assert f('The Covenant of Water', None, [], None, 'English')[0] == 'English'
    assert f('Evil Under the Sun', None, ['English'] * 20, '9780062073938', None)[0] == 'English'
    assert f('Das Spiel', None, ['English'] * 20, None, None) is None               # review: a German volume beside the owner's English ones (Tad Williams, Tolkien)
    assert f('Reckless', None, ['English'] * 3, None, None) is None and f('Reckless', None, ['English'] * 3, '9783791504858', None) is None
    assert f('Feuerherz', None, [], '9781477848999', None) is None and f('Quantum Mechanics', None, [], '9783540585794', None) is None   # AmazonCrossing's German, Springer's English books
    assert f('Imperium', None, ['English', 'English'], None, None) is None          # the German edition has the same title, two volumes are no proof
    assert f('Imperium', None, ['German'] * 3, '9783641108328', None)[0] == 'German'
    assert f('Imperium', 'German', [], '9780743293877', None) is None               # two witnesses, two languages
    assert f('X', None, ['English', 'English', 'German'], None, None) is None


def test_language1590_caller(monkeypatch):
    monkeypatch.setattr(A, 'journal_last', lambda *a, **k: None); monkeypatch.setattr(A, 'BOOK_LANGUAGES', ['English', 'German'])
    it = {'id': 'i', 'libraryId': 'l', 'path': '/data/media/books/ebooks/Abraham Verghese/The Covenant of Water', 'media': {'metadata': {}}}
    f = lambda lang, t='The Covenant of Water', d=None: E.junk_language1590(lang, t, d, [], it)
    assert f('ar-SA')[0] == 'English' and f('UND')[0] == 'English' and f('')[0] == 'English'
    assert f('es') is None and f('Spanish') is None and f('en-US') is None          # a language we know stays what it is
    assert f('UND', 'Imperium') is None
    monkeypatch.setattr(A, 'journal_last', lambda *a, **k: {'new': 'x'})            # a text we wrote proves nothing
    assert f('UND', 'Imperium', '<p>' + 'the house and the man of the town was in it with you and that he had to go ' * 4) is None


def test_read_language1594():
    f = FK.read_language1594
    assert f('German', [Counter(English=10)], 'English', 'English') == 'English'
    assert f('German', [Counter(English=10)], None, None) is None                   # the reader alone does not say it
    assert f('German', [Counter(English=10)], 'English', 'German') is None
    assert f('German', [Counter(English=10, German=1)], 'English', 'English') is None and f('German', [Counter(English=2)], 'English', 'English') is None
    assert f('English', [Counter(English=10)], 'English', 'English') is None and f(None, [Counter(English=9)], 'English', None) is None


def test_two_names1594():
    a = [{'name': 'Die Zehn Reiche [Ten Realms]', 'sequence': '1'}]; own = [{'name': 'The Ten Realms - A Military Portal Fantasy LitRPG Series', 'sequence': '1'}]
    assert FK.two_names1594(a, own, 'English') == [] and FK.two_names1594(a, [{'name': 'The Ten Realms', 'sequence': '1'}], 'English') == []
    assert FK.two_names1594(a, own, 'German') == a and FK.two_names1594(a, [{'name': 'The Ten Realms', 'sequence': '2'}], 'English') == a and FK.two_names1594(a, [], 'English') == a and FK.two_names1594(a, own, None) == a
    b = [{'name': 'Drenai [publication order]', 'sequence': '1'}]
    assert FK.two_names1594(b, [{'name': 'Drenai', 'sequence': '1'}], 'English') == b


def test_named_world1591():
    w = {'The Cosmere': (32, 0), 'Secret Projects': (6, 5)}; s = [('Secret Projects', '5')]
    assert FK.named_world1591(['A Cosmere Novel'], s, w) == 'The Cosmere'
    assert FK.named_world1591(['A Cosmere Novel'], [('The Cosmere', '')], w) is None and FK.named_world1591(['A Secret Projects Novel'], [], w) is None
    assert FK.named_world1591(['A Novel', None, 'A Cosmere Novel of Ghosts'], s, w) is None and FK.named_world1591(['A Cosmere Novel'], s, {'The Cosmere': (2, 0)}) is None


def _row(k, t, ser, no, fresh=False, au='Orson Scott Card', fs='The Ender Saga'):
    r = FR.row(k, t, [au], 'English', ser, f'{au}/{fs}/{no} - {t}', True, A, False, False); r['fresh'], r['omni'] = fresh, False
    return r


def _off(new, mates, **kw):
    rows = [new, *mates]; FR.series_plan(rows, Q.umbrella_series692, E.clean_series818)
    kw = {'facts': lambda k: {'id': 312}, 'lists': lambda ids: {312: ('Ender in Exile', [("Ender's Saga", '6'), ('Enderverse: Publication Order', '11')])}, **kw}
    return {k: v[0] for k, v in FK.file_name1592(rows, {}, umbrella=Q.umbrella_series692, **kw).items()}


def test_file_name1592():
    mates = [_row(f'e_{i}', t, [('The Ender Saga', str(i))], f'{i:02}') for i, t in ((1, "Ender's Game"), (2, 'Speaker for the Dead'), (3, 'Xenocide'))]; ser = [('Ender Wiggin', '5'), ('The Ender Saga', '11')]
    assert _off(_row('e_11', 'Ender in Exile', ser, '11', True), mates) == {'e_11': [('The Ender Saga', '11')]}
    assert _off(_row('e_11', 'Ender in Exile', ser, '11'), mates) == {}             # a finished book keeps what it has
    assert _off(_row('e_11', 'Ender in Exile', ser, '11', True), mates[:1]) == {}
    assert _off(_row('e_11', 'Ender in Exile', ser, '11', True), mates, facts=lambda k: {'id': 312, 'sp': ['ender wiggin', 5.0]}) == {}
    assert _off(_row('e_11', 'Ender in Exile', [('Formic Wars', '5'), ser[1]], '11', True), mates) == {}
    assert _off(_row('e_11', 'Ender in Exile', ser, '11', True), [*mates, _row('e_9', 'Other', [('Ender Wiggin', '4')], '01', fs='Ender Wiggin')]) == {}


def test_file_name1592_review():
    """The first book of a real part of a series: 'Discworld Witches' #2 on 'Wyrd Sisters', nobody else has the name yet."""
    T = lambda i, t, ser, no, fresh=False: _row(f'e_{i}', t, ser, no, fresh, 'Terry Pratchett', 'Discworld')
    mates = [T(i, t, [('Discworld', str(i))], f'{i:02}') for i, t in ((1, 'The Colour of Magic'), (2, 'The Light Fantastic'), (4, 'Mort'))]; new = lambda: T(6, 'Wyrd Sisters', [('Discworld Witches', '2'), ('Discworld', '6')], '06', True)
    for l in ([('Discworld', '6'), ('Discworld: Witches', '2')], [('Discworld', '6'), ('Witches', '2')], [('Discworld', '6'), ('Lancre', '2')], []): assert _off(new(), mates, lists=lambda ids: {312: ('Wyrd Sisters', l)}) == {}
    assert _off(new(), mates, lists=lambda ids: {}) == {} and _off(new(), mates, lists=None) == {} and _off(new(), mates, facts=lambda k: {}) == {}   # Hardcover silent: both stay


def test_split_title1593():
    m = [('Sword Art Online 16', 'Alicization Exploding'), ('Sword Art Online 18', 'Alicization Lasting')]; s = [('Sword Art Online', '17')]; g = 'Sword Art Online 17: Alicization Awakening'
    assert FK.split_title1593(g, 'Sword Art Online 17', 'Alicization Awakening', s, m) == ('Sword Art Online 17', 'Alicization Awakening')
    assert FK.split_title1593(g, 'Sword Art Online 17', 'Alicization Awakening', s, m[:1]) is None and FK.split_title1593(g, 'Sword Art Online 17', None, s, m) is None
    assert FK.split_title1593(g, 'Sword Art Online 17', 'Alicization Awakening', s, [*m, ('Sword Art Online 15: Alicization Invading', '')]) is None
    assert FK.split_title1593('The Remaining: Trust', 'The Remaining', 'Trust', [('The Remaining', '7')], m) is None


def test_no_edition1595():
    e = {'ey': [2023] * 26 + [2024, 2024, 2025], 'tr': False, 'ln': False}
    assert FK.no_edition1595(2022, 2023, e) == 2023 and FK.no_edition1595(2022, None, e) is None and FK.no_edition1595(2022, 2023, {**e, 'tr': True}) is None
    assert FK.no_edition1595(2022, 2023, {**e, 'ey': [2022, *e['ey']]}) is None and FK.no_edition1595(2021, 2023, e) is None
    assert YS.decide([], 2022, {'y': 2023}, 2023, eds=e)[:2] == (2023, 'year_hc_ed840') and YS.decide([], 2022, {'y': 2023}, 2022, eds=e)[0] is None
    assert YS.decide([], 2017, None, 2018, eds={'ey': [2018] * 3 + [2019, 2019, 2022]})[0] is None  # 'Dungeon Calamity'
    assert FK.no_edition1595(2019, 2020, {'ey': [2020] * 3 + [2021] * 2}) is None   # review: a self-published book's new edition by a house, few entries
    assert YS.decide([], 2022, None, None, eds=e, cur='2023')[:2] == (None, 'unclear840')   # Open Library silent on the finished book: no way back
    assert YS.decide([], 2022, None, None, eds=e, cur='2022')[1] is None and YS.decide([], 2022, {'y': 2022}, 2022, eds=e, cur='2023')[0] == 2022


def test_framed1596():
    f = FK.framed1596; H = ([2000, 2012, 2014], {2012, 2014}); S = ([2021, 2021, 2022, 2022, 2022], {2021, 2022})
    assert f(2012, *H, 2012, 2014, 2009)[0] == 2012 and f(2021, *S, 2021, 2022)[0] == 2021
    assert f(2012, *H, None, 2014, 2009) is None and f(2012, [2000, 2001, 2012], {2012}, 2012, None, 2009) is None
    assert f(2015, [2015, 2015] + [2016] * 20, {2015, 2016}, 2014, 2018) is None
    assert f(2021, *S, 2021, None) is None and f(2021, [2021, 2021, 2022], {2021}, 2022, 2023) is None


def test_framed1596_review():
    f = FK.framed1596
    assert f(2012, [2008, 2012, 2014], {2008, 2012}, 2011, 2014, 2010) is None      # written before volume 1, a real day: 2012 is the re-edition
    assert f(2012, [2010, 2012, 2014], {2012}, 2011, 2014, 2009) is None            # only a year, but the series was running already
    assert f(2012, [2000, 2012, 2014], {2014}, 2012, 2014, 2009) is None and f(2021, [2021, 2021, 2022], {2022}, 2021, 2022) is None   # no real day of the year itself
    assert f(2021, [2021, 2021, 2022], {2021}, 2021, 2022, 2019, 2020) is None and f(2021, [2021, 2021, 2022], {2021}, 2021, 2022, 2019, 2022)[0] == 2021   # Open Library knows an earlier one
    r = A.hc_result({'id': 1, 'title': 'Hellifax', 'release_year': 2012, 'editions': [{'release_date': d} for d in ('2000-01-01', '2012-12-26', '2014', None)]}, 'x'); assert r['edition_days'] == [2012]


def test_framed_caller1596(monkeypatch):
    monkeypatch.setattr(E, '_YEARS1596', {('mountain man', 'english'): {1: {('mountain man', 2011)}, 2: {('safari', 2012)}, 3: {('hellifax', 2012)}, 4: {('well fed', 2014)}}})
    em = {'title': 'Hellifax', 'language': 'English', 'genres': ['Horror'], 'series': [{'name': 'Mountain Man', 'sequence': '3'}]}; hc = {'year': 2012, 'edition_years': [2000, 2012, 2014], 'edition_days': [2012, 2014], 'contributions': []}
    assert E.framed_year1596(em, hc)[0] == 2012 and E.framed_year1596(em, hc, 2011) is None and E.framed_year1596(em, {**hc, 'edition_days': None}) is None
    assert E.framed_year1596({**em, 'language': 'German'}, hc) is None and E.framed_year1596({**em, 'series': []}, hc) is None and E.framed_year1596(em, {**hc, 'compilation': True}) is None
    assert E.framed_year1596(em, {**hc, 'contributions': [{'contribution': 'Translator'}]}) is None


def test_worlds1591_language(monkeypatch):
    """Review: a German e-book gets no English name of the wider series."""
    w = lambda *t: (set(), {E.surname('Brandon Sanderson'): set(t)}); monkeypatch.setattr(E, '_WORLD1591', {('The Cosmere', 'english'): w('a', 'b', 'c'), ('Der Kosmeer', 'german'): w('x')})
    assert E.worlds1591('l', ['Brandon Sanderson']) == {'The Cosmere': (3, 0)} and E.worlds1591('l', ['Brandon Sanderson'], 'german') == {}


def test_omnibus_year1597():
    hc = {'compilation': True, 'edition_years': [2009, 2010, 2010, 2010, 2010, 2011, 2011, 2012]}
    assert FK.omnibus_year1597(hc, '2010', '2011', 2011)
    assert not FK.omnibus_year1597({**hc, 'compilation': False}, '2010', '2011', 2011) and not FK.omnibus_year1597(hc, '2010', '2011', None) and not FK.omnibus_year1597(hc, '2010', '', 2011) and not FK.omnibus_year1597(hc, '2010', '2013', 2013)


@pytest.mark.parametrize('t, v', [('Plague War Warhammer 40,000', set()), ('Dark Imperium: Warhammer 40,000, Book 2', {'2'}), ('Vol. 12', {'12'}), ('Book 3,5', {'5'}), ('Dark Imperium Warhammer 40.000', set()), ('Warhammer 40.000 Band 2', {'2'}), ('Warhammer 40 000', set()), ('Vol. 4.5', {'4.5'}), ('Warhammer 40,000: Book 3', {'3'}), ('Overlord 2', {'2'})])
def test_no_thousands1598(t, v):
    if t != 'Book 3,5': assert A.extract_volume(t) == v
    else: assert FK.no_thousands1598(t) == t


def test_own_label1599():
    assert FK.own_label1599('Mountaindale Press', 'J.L.Mullins', ['J.L. Mullins'])
    assert not FK.own_label1599('Mountaindale Press', 'Podium Audio', ['J.L. Mullins']) and not FK.own_label1599('', 'J.L.Mullins', ['J.L. Mullins']) and not FK.own_label1599('J. L. Mullins', 'J.L.Mullins', ['J.L. Mullins'])


def test_other_edition1594():
    aud = {'title': 'Der Zwei-Wochen-Fluch [The Two Week Curse]', 'narrators': ['Felix Borrmann'], 'language': 'German'}
    f = lambda tag='German', d='English', t='The Two Week Curse: Ten Realms, Book 1', r=('Todd Menesses',), a=aud: FK.other_edition1594(tag, d, t, r, a)
    assert f() == 'English'
    assert f(r=('Felix Borrmann',)) is None and f(r=()) is None and f(d='German') is None and FK.other_edition1594('German', 'English', 'The Two Week Curse', ['Michael Chatfield'], aud, ['Michael Chatfield']) is None and f(d=None) is None                     # the German recording itself, or nothing says so
    assert f(t='Der Zwei-Wochen-Fluch') is None and f(a={**aud, 'title': 'Der Zwei-Wochen-Fluch'}) is None and f(a={**aud, 'language': 'English'}) is None and f(a=None) is None


def test_language_caller1594(monkeypatch):
    w = []; monkeypatch.setattr(A, 'journal_last', lambda *a, **k: None); monkeypatch.setattr(A, 'BOOK_LANGUAGES', ['English', 'German']); monkeypatch.setattr(A, 'NARR_LANG801', {A.name_key('Todd Menesses'): {'German': 1}}); monkeypatch.setattr(A, 'KEY_LANG', {'k': 'German'})
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, m, s, written=None: (w.append((up, s)), written.update(up))); ask = []
    monkeypatch.setattr(A, 'get_audible_data', lambda a, l=None: ask.append(a) or {'title_raw': 'Der Zwei-Wochen-Fluch [The Two Week Curse]', 'subtitle_raw': 'Die Zehn Reiche 1 [The Ten Realms, Book 1]', 'narrators_raw': ['Felix Borrmann'], 'meta_raw': {'language': 'german'}})
    text = 'Thrust into an unknown, unwanted situation, most would feel panic, fear anger, and fall into chaos. Erik and Rugrat are not immune to those feelings, but they have stepped into chaos so many times, it is simply a different challenge.'
    m = {'language': 'German', 'asin': 'B0BYPH5WW8', 'narrators': ['Todd Menesses'], 'description': text}
    assert A.read_language1594('i', 'k', 'The Two Week Curse: Ten Realms, Book 1', m, set(), 'German') == 'English' and w == [({'language': 'English'}, 'language_consensus')] and m['language'] == 'English'
    m2 = {**m, 'language': 'German', 'subtitle': 'Die Zehn Reiche 1 [The Ten Realms, Book 1]'}; A.KEY_LANG['k'] = 'German'
    assert A.read_language1594('i', 'k', 'The Two Week Curse', m2, set(), 'German') == 'English' and w.pop()[0] == {'language': 'English', 'subtitle': ''} and m2['subtitle'] == ''   # the other edition's subtitle goes with its language
    A.KEY_LANG['k'] = 'German'; m = {**m, 'language': 'German'}; assert A.read_language1594('i', 'k', 'The Two Week Curse', m, {'lock_language'}, 'German') == 'German' and len(w) == 1
    ask.clear(); assert A.read_language1594('i', 'k', 'The Two Week Curse', {**m, 'language': 'English'}, set(), 'English') == 'English' and not ask   # nothing contradicts: no request
