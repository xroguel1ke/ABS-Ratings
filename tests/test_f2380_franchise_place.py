"""F2380 - F2385: the publisher's line of books, the number of a sub-series, 'Warcraft' beside 'World of Warcraft', one number on two books, old hand-set years."""
import json, os, sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abs_ratings as A, brake as BR, ebook_meta as E, franchise_place as F  # noqa: E402
from test_f1570_audio_rules import aud, book, one, w  # noqa: E402,F401

W = 'World of Warcraft'; S = f'{W}: War of the Ancients'; B = 'Blizzard Entertainment'; LAB = f'{S}, Book 2 (Blizzard Legends)'; TRI = ['war of the ancients trilogy', 2.0]
yes, no = lambda n, q: True, lambda n, q: False


# ---- F2380 / F2381: the publisher's line, labels
@pytest.mark.parametrize('text, pub, want', [
    ('The Well of Eternity: Blizzard Legends', B, 'The Well of Eternity'), ('The Well of Eternity: Blizzard Legends', '', 'The Well of Eternity'), (LAB, B, f'{S}, Book 2'), ('Blizzard Legends', B, ''), ('Penguin Classics', 'Penguin Audio', ''),
    ('Crime and Punishment (Recorded Books Edition)', 'Recorded Books', 'Crime and Punishment'), ('A Tale - Osho Classics', 'Osho International', 'A Tale'),
    ('Young Readers Edition', 'Young Readers', None), ('Marvel Novels, Book 6', 'Marvel', None), ('Dune: The Graphic Novel', 'Dune Press', None), ('Halo', 'Halo', None), ('A Novel', 'Novel Audio', None), ('X: The Storyland Collection', 'Storyland', None),
    ('Audible Lessons: A History', 'Audible Originals', None)])
def test_a_line_of_books(text, pub, want): assert F.cut2380(text, pub) == (text if want is None else want)


def test_the_own_series_is_no_line(): assert F.cut2380('X: Blizzard Legends', B, ['Blizzard Legends']) == 'X: Blizzard Legends'


@pytest.mark.parametrize('text, want', [
    (LAB, (S, '2')), (f'{S}, Book One', (S, '1')), (f'{S} - Book Three', (S, '3')), (f'{S} (Blizzard Legends), Book 2', None), ('Book 2: The Long Road', ('The Long Road', '2')), ('Flammengeküsst, Band drei', ('Flammengeküsst', '3')),
    ('A Novel, Book 2', None), ('Rise of the Lich King', None), ('The Trilogy, Book 1', None)])
def test_a_label(text, want): assert F.label2381(text, B) == want


# ---- F2382: the sub-series and its number
AU2, AU1, AU3 = ('The Demon Soul', LAB, []), ('The Well of Eternity: Blizzard Legends', f'{S}, Book One', []), (f'{S} - Book Three', 'The Sundering', [])


def test_the_demon_soul():
    for ser, hc, cl in (([(W, '2')], TRI, no), ([(W, '2')], None, yes), ([(W, '')], TRI, no)): assert F.judge('The Demon Soul', LAB, ser, B, AU2, hc, cl) == {'series': [(S, '2')], 'subtitle': ''}, (ser, hc)
    assert F.judge('The Demon Soul', LAB, [(W, '2')], B, AU2, None, no) == {'subtitle': f'{S}, Book 2'}  # nobody confirms it: the series stays
    assert F.judge('The Demon Soul', '', [(W, '2')], B, AU2, [W.lower(), 2.0], yes) == {} == F.judge('The Demon Soul', '', [(W, '4')], B, AU2, TRI, yes) == F.judge('The Demon Soul', '', [('Other', '2')], B, AU2, TRI, yes)
    assert F.judge('The Demon Soul', '', [(W, '2')], B, ('The Demon Soul', LAB, [W]), TRI, yes) == {}  # Audible names a series: the other rules


def test_the_well_of_eternity(): assert F.judge(AU1[0], '', [(S, '1')], B, AU1) == {'title': 'The Well of Eternity'}


def test_the_sundering():
    for t, ser in ((AU3[0], []), (AU3[0], [(W, '3')]), ('The Sundering', [(W, '3')]), (S, [(S, '3')]), ('War of the Ancients', [(W, '3')])):
        up = F.judge(t, 'The Sundering', ser, B, AU3, None, no, ['The Sundering']); assert (up.get('title', t), up['subtitle'], up.get('series', ser)) == ('The Sundering', '', [(S, '3')]), (t, ser)
    assert F.judge(AU3[0], 'The Sundering', [], B, AU3) == {}  # only Audible's product says so: 'Doctor Who: Tenth Doctor Novels Volume 5' + '10th Doctor Novels' looks the same


def test_drizzt_keeps_its_counting():
    s = 'Legend of Drizzt: Dark Elf Trilogy, Book 2'; assert F.judge('Exile', s, [('Legend of Drizzt', '2')], 'Wizards', ('Exile', s, []), ['the legend of drizzt', 2.0]) == {} == F.judge('Exile', s, [('Legend of Drizzt', '2')], 'Wizards', ('Exile', s, []), None)


def test_an_old_label_stays_a_new_one_goes(): assert F.judge('X', 'Dune, Book 2', [('Dune', '2')], '', label=False) == {} and F.judge('X', 'Dune, Book 2', [('Dune', '2')], '') == {'subtitle': ''} and F.judge('X', 'Dune, Book 3', [('Dune', '2')], '') == {}


def test_over_the_finished_audiobooks(w):
    w.mp.setitem(A.HC_CACHE, 'L_a', {'id': 7, 't': 'The Demon Soul', 'sp': TRI}); b = dict(title='The Demon Soul', authors='Richard A. Knaak', sub=LAB, series=f'{W} #2', publisher=B)
    w.mp.setattr(__import__('audio_rules').Book, 'ser', lambda self: [{'name': n, 'sequence': q} for n, q in self.m['series']])
    R = __import__('audio_rules'); bk = type('B', (), {})(); bk.__dict__.update(A=A, E=E, lib='L', key='L_a', it={'path': '/b/Richard A. Knaak/The Demon Soul {X}'}, m={'title': 'The Demon Soul', 'subtitle': LAB, 'series': [(W, '2')], 'publisher': B}, pub='', recent=False,
                                        aud={'title_raw': 'The Demon Soul', 'subtitle_raw': LAB, 'meta_raw': {'series': []}}); bk.held = lambda f: False; bk.ser = lambda: [{'name': W, 'sequence': '2'}]
    assert R.place(bk)[0] == {'series': [(S, '2')], 'subtitle': ''} and R.place in R.RULES
    bk.held = lambda f: f == 'series'; assert R.place(bk)[0] == {}


# ---- F2383: 'Warcraft' beside 'World of Warcraft'
same = lambda a, b: E.series_key732(a) == E.series_key732(b) or E.same_series859(a, b); shut = lambda n: 'star wars' in n.lower()


def R_(k, q='', hc=None, w_=None, n=W, lib='a', **x): return {'k': k, 'lib': lib, 'w': w_ or (k, 'x'), 'ser': [(n, q)], 'au': [], 'hc': hc, 'sn': None, 'free': True, 'fo': None, 'la': 'English', **x}


STOCK = [R_(f'v{q}', q, (W.lower(), q)) for q in ('2', '4', '6', '8', '11')]; LG, LC = R_('last', '', ('warcraft', '3')), R_('lord', '', ('warcraft', '2'))
place = lambda rows, by=lambda *a: False: F.places2383(rows, same, shut, by)[0]


@pytest.fixture(autouse=True)
def mod(monkeypatch): monkeypatch.setattr(E, 'A', A, raising=False)


def test_warcraft():
    assert place([*STOCK, LG, LC]) == {'last': [('Warcraft', '3')], 'lord': [('Warcraft', '2')]} and place([*STOCK, {**LG, 'ser': [(W, '5')]}, {**LC, 'ser': [(W, '9')]}]) == {'last': [('Warcraft', '3')], 'lord': [('Warcraft', '2')]}
    after = [*STOCK, {**LG, 'ser': [('Warcraft', '3')]}, {**LC, 'ser': [('Warcraft', '2')]}]; assert place(after) == {}
    assert place([*STOCK, LG]) == {} and place([*STOCK, {**LG, 'sn': 3}]) == {'last': [('Warcraft', '3')]} == place([*STOCK, LG, R_('dragon', '1', ('warcraft', '1'), n='Warcraft')])  # one book alone is no series; the library's spelling counts


@pytest.mark.parametrize('rows', [
    [*STOCK[:4], LG, LC], [*STOCK, {**LG, 'free': False}], [*STOCK, {**LG, 'fo': '5', 'ser': [(W, '5')], 'sn': 9}], [*STOCK, {**LG, 'au': [(W, '5')], 'ser': [(W, '5')], 'sn': 9}],
    [*STOCK, R_('azeroth', '', ('exploring azeroth', '1'), sn=5)], [*STOCK, {**LG, 'ser': [(W, ''), ('Other', '1')], 'sn': 9}], [*STOCK, {**LG, 'sn': 9}, R_('else', '3', None, n='Warcraft')],
    [R_(f'v{q}', q, ('star wars', q), n='Star Wars') for q in '12345'] + [R_('s', '', ('wars', '1'), n='Star Wars', sn=9)]])
def test_no_proof_no_move(rows): assert place(rows) == {}


def test_what_you_or_we_wrote_stays(): assert place([*STOCK, {**LG, 'ser': [(W, '5')], 'sn': 9}], lambda k, n, q: k == 'last') == {}


# ---- F2384: one number on two books
def test_only_the_one_nobody_confirms_gives_way():
    d = R_('demon', '2', ('war of the ancients trilogy', '2')); assert place([*STOCK, d]) == {'demon': [(W, '')]} == place([d, *STOCK])
    assert place([R_('v2', '2'), d]) == {} == place([*STOCK, {**d, 'w': ('v2', 'x')}]) == place([*STOCK, {**d, 'lib': 'e'}]) == place([*STOCK, {**d, 'fo': '2'}])  # nobody proven; the same work; the e-book


def test_a_translation_shares_the_number():  # review
    d = R_('demon', '2', ('war of the ancients trilogy', '2')); assert place([*STOCK, {**d, 'la': 'German'}]) == {} == place([*STOCK, {**d, 'la': None}]) == place([{**x, 'la': 'German'} for x in STOCK] + [d])


def test_a_row_without_a_number_is_no_fault():  # review: the main series stays
    s = 'Legend of Drizzt: Legacy of the Drow, Book 3'; au = ('Siege of Darkness', s, []); go = lambda q, hc: F.judge('Siege of Darkness', '', [('Legend of Drizzt', q)], 'Wizards', au, hc, yes)
    assert go('', None) == {} == go('9', None) and go('3', None) == {'series': [('Legend of Drizzt: Legacy of the Drow', '3')]} == go('', ['legacy of the drow', 3.0])


def test_who_holds_the_number(monkeypatch):  # review
    it = lambda i, t, la: {'id': i, 'media': {'metadata': {'title': t, 'language': la, 'seriesName': 'Legend of Drizzt #2'}}}; its = [it('a', 'Exile', 'English'), it('b', 'Exil', 'German')]
    monkeypatch.setattr(E, 'items', lambda l: its); monkeypatch.setattr(E, 'lib_series_names732', lambda l: {'legend of drizzt'}); f = lambda la: E.place_taken2384('L', 'L_a', 'Exile', 'Legend of Drizzt', '2', la)
    assert not f('English') and f('German') and f(None)


def test_rise_of_the_horde_keeps_its_number(monkeypatch):
    lib = 'l2384'; k = (lib, W.lower(), '2', 'English'); monkeypatch.setitem(A.SEQ_WORKS, k, {'rise of the horde', 'the demon soul'}); go = lambda i: A.series_cleanup(lib, {'id': i, 'relPath': 'X/Y', 'addedAt': 0}, [{'name': W, 'sequence': '2'}], [], ['Christie Golden'], None, True, 'English')
    monkeypatch.setitem(A.HC_CACHE, f'{lib}_rise', {'id': 1, 'sp': [W.lower(), 2.0]}); monkeypatch.setitem(A.HC_CACHE, f'{lib}_demon', {'id': 2, 'sp': TRI}); q = lambda r: str(((r or ([],))[0] or [{'sequence': '2'}])[0].get('sequence') or '')
    assert A.proven2384(f'{lib}_rise', W, '2') and not A.proven2384(f'{lib}_rise', W, '3') and not A.proven2384(f'{lib}_demon', W, '2') and not A.proven2384(f'{lib}_none', W, '2')
    assert q(go('rise')) == '2' and q(go('demon')) == ''


def test_a_lost_number_comes_back():
    row = lambda i, q, hc: (i, [(W, q)], [], [hc], None); rest = [row(f'v{q}', q, (W, q)) for q in ('4', '6', '8', '11', '12')]
    assert E.number_plan859([row('rise', '', (W, '2')), row('demon', '2', ('War of the Ancients Trilogy', '2')), *rest]) == {}  # as long as the other book has it
    assert E.number_plan859([row('rise', '', (W, '2')), ('demon', [(S, '2')], [], [], None), ('sund', [(S, '3')], [], [], None), *rest]) == {'rise': [(W, '2')]}


@pytest.mark.parametrize('order', [('demon', 'rise', 'sund', 'tides'), ('rise', 'demon', 'tides', 'sund'), ('sund', 'tides', 'demon', 'rise')])
def test_both_orders(order):
    """The imports one after the other, each judged once with the library as it is, then the full run's passes: the same result."""
    raw = {'demon': ('The Demon Soul', LAB, [(W, '2')], AU2, None), 'sund': (AU3[0], 'The Sundering', [(W, '3')], AU3, None), 'rise': ('Rise of the Horde', '', [(W, '2')], ('Rise of the Horde', '', []), (W, '2')), 'tides': ('Tides of Darkness', '', [(W, '3')], ('Tides of Darkness', '', []), (W, '3'))}
    fold = {'sund': 'The Sundering'}; lib = {}
    def judge(i):
        t, s, ser, au, hc = lib.get(i) or raw[i]; up = F.judge(t, s, ser, B, au, hc, lambda n, q: any(j != i and (n, q) in x[2] for j, x in lib.items()), [fold.get(i, t)]); lib[i] = (up.get('title', t), up.get('subtitle', s), up.get('series', ser), au, hc)
    for i in order: judge(i)
    for _ in range(2):
        for i in order: judge(i)
        rows = [*STOCK[1:], *(R_(i, x[2][0][1], x[4], n=x[2][0][0]) for i, x in lib.items())]
        for i, ser in place(rows).items(): lib[i] = (*lib[i][:2], ser, *lib[i][3:])
        for i, ser in E.number_plan859([(r['k'], r['ser'], [], [r['hc']] if r['hc'] else [], None) for r in [*STOCK[1:], *(R_(i, x[2][0][1], x[4], n=x[2][0][0]) for i, x in lib.items())]]).items(): lib[i] = (*lib[i][:2], ser, *lib[i][3:])
    assert {i: x[2] for i, x in lib.items()} == {'demon': [(S, '2')], 'sund': [(S, '3')], 'rise': [(W, '2')], 'tides': [(W, '3')]} and lib['sund'][:2] == ('The Sundering', '')


def test_the_pass_writes(monkeypatch, tmp_path):
    its, wrote = {}, []; log = tmp_path / 'c.jsonl'; log.write_text('')
    def add(l, i, t, q, sp): its[i] = (l, {'id': i, 'path': f'/b/W/{t}', 'media': {'tags': [], 'metadata': {'title': t, 'authorName': 'W', 'series': [{'name': W, 'sequence': q}], 'seriesName': f'{W} #{q}' if q else W}}}); A.HC_CACHE[f'{l}_{i}'] = {'id': 1, 't': t, 'sp': sp}
    def upd(i, k, t, up, md, src, **x): wrote.append((k, up['series'], src)); m = its[i][1]['media']['metadata']; m['series'] = up['series']; m['seriesName'] = ', '.join(s['name'] + (f" #{s['sequence']}" if s['sequence'] else '') for s in up['series']); return True
    for n, v in dict(LIBRARY_IDS=['a'], EBOOK_LIBRARY_IDS=['e'], RESULTS={}, HC_CACHE={}, SOURCE_STATE={}, OVERRIDES={}, MANUAL_FIELDS={}, CHANGES_FILE=str(log), DRY_RUN=False, abs_update=upd).items(): monkeypatch.setattr(A, n, v)
    for n, v in dict(lib_series_names732=lambda l: {W.lower(), 'warcraft'}, full=lambda i: json.loads(json.dumps(its[i][1])), left1900=lambda k, s, m, src: s, left_alone915=lambda k: False).items(): monkeypatch.setattr(E, n, v)
    for l in 'ae':
        for q, t in (('2', 'Rise of the Horde'), ('4', 'Beyond the Dark Portal'), ('8', 'The Shattering'), ('13', 'War Crimes'), ('18', 'Sylvanas')): add(l, l + q, t, q, [W.lower(), float(q)])
        add(l, l + 'last', 'The Last Guardian', '' if l == 'a' else '5', ['warcraft', 3.0]); add(l, l + 'lord', 'Lord of the Clans', '' if l == 'a' else '9', ['warcraft', 2.0])
    st = {}; assert E.place_pass2383(list(its.values()), False, st) == 4 == st['places2383'] and {k: s for k, s, _ in wrote} == {f'{l}_{l}{i}': [{'name': 'Warcraft', 'sequence': q}] for l in 'ae' for i, q in (('last', '3'), ('lord', '2'))}
    assert E.place_pass2383(list(its.values()), False, {}) == 0 and wrote[0][2] in BR.EVERY_RUN
    its['alast'][1]['media']['metadata'].update(series=[{'name': W, 'sequence': None}], seriesName=W); its['alast'][1]['media']['tags'] = ['lock_series']; assert E.place_pass2383(list(its.values()), False, {}) == 0


def test_audibles_umbrella_does_not_come_back(monkeypatch):
    """Review: at the book's next turn 'The Last Guardian' got Audible's 'World of Warcraft', without a number, beside 'Warcraft' #3."""
    lib = 'l2383'; monkeypatch.setitem(A.HC_CACHE, f'{lib}_last', {'id': 1, 'sp': ['warcraft', 3.0]}); monkeypatch.setitem(A.HC_CACHE, f'{lib}_x', {'id': 1, 'sp': ['other', 3.0]})
    go = lambda i: [(x['name'], x['sequence']) for x in A.series_cleanup(lib, {'id': i, 'relPath': 'X/Y', 'addedAt': 0}, [{'name': 'Warcraft', 'sequence': '3'}], [{'name': W, 'sequence': None}], ['Jeff Grubb'], set(), True, 'English')[0]]
    assert go('last') == [('Warcraft', '3')] and (W, None) in go('x')  # not proven: as before


# ---- F2386: the complete edition of a serial
DA = 'Dawn of the Aspects'; CH = lambda *r: [{'title': t} for x in r for t in (f'Part {x}', 'One: Wyrmrest', 'Two: Among the Dead')]; FIVE = CH('I', 'II', 'III', 'IV', 'V')


@pytest.mark.parametrize('ch, n', [(FIVE, 5), (CH('One', 'Two', 'Three'), 3), (CH('1', '2', '4'), 0), (CH('II', 'III'), 0), (CH('I', 'II', 'I', 'II'), 0), ([{'title': 'Particles'}, {'title': 'Part of the Ship'}], 0), ([], 0), (None, 0)])
def test_the_parts_of_a_recording(ch, n): assert F.parts2386(ch) == n


def test_the_complete_serial_is_not_its_part_1():
    go = lambda t=f'{W}: {DA}', ser=((DA, '1'),), au=(), hc=(DA.lower(), 1.0), sn=5, um=lambda u: W if u == W else '', ch=FIVE: F.complete2386(t, list(ser), list(au), hc, sn, um, lambda: ch)
    assert go() == (W, DA)
    for x in (dict(t=DA), dict(t=f'{W}: {DA}: Part I'), dict(ser=[(DA, '2')]), dict(ser=[(DA, '1'), (W, '')]), dict(au=[(DA, '1')]), dict(hc=None), dict(hc=(W.lower(), 1.0)), dict(sn=None), dict(sn=6), dict(sn=3, ch=CH('I', 'II', 'III')), dict(um=lambda u: ''), dict(ch=[])): assert go(**x) is None, x


def test_the_live_cases_of_the_26th(monkeypatch, tmp_path):
    """Audiobook 'Dawn of the Aspects', e-book 'The Demon Soul' (#2, its number is another book's), 'Rise of the Horde' keeps #2; twice = nothing more."""
    its, wrote = {}, []; log = tmp_path / 'c.jsonl'; log.write_text(''); SS = {}
    def add(l, i, t, ser, sp, ch=None, sn=None): m = {'title': t, 'authorName': 'K', 'language': 'English', 'asin': 'B' + i, 'series': [{'name': n, 'sequence': q} for n, q in ser]}; its[i] = (l, {'id': i, 'path': f'/b/K/{t}', 'media': {'tags': [], 'chapters': ch or [], 'metadata': m}}); sync(i); A.HC_CACHE[f'{l}_{i}'] = {'id': 1, 't': t, 'sp': sp, 'sn': sn}; SS[f'{l}_{i}'] = {'aud': {'asin': 'B' + i, 'meta_raw': {'series': []}}}
    def sync(i): m = its[i][1]['media']['metadata']; m['seriesName'] = ', '.join(s['name'] + (f" #{s['sequence']}" if s['sequence'] else '') for s in m['series'])
    def upd(i, k, t, up, md, src, **x): wrote.append((i, up)); its[i][1]['media']['metadata'].update(up); sync(i); return True
    for n, v in dict(LIBRARY_IDS=['a'], EBOOK_LIBRARY_IDS=['e'], RESULTS={}, HC_CACHE={}, SOURCE_STATE=SS, OVERRIDES={}, MANUAL_FIELDS={}, CHANGES_FILE=str(log), DRY_RUN=False, abs_update=upd).items(): monkeypatch.setattr(A, n, v)
    for n, v in dict(lib_series_names732=lambda l: {W.lower(), DA.lower()}, full=lambda i: json.loads(json.dumps(its[i][1])), left1900=lambda k, s, m, src: s, left_alone915=lambda k: False).items(): monkeypatch.setattr(E, n, v)
    add('a', 'dawn', f'{W}: {DA}', [(DA, '1')], [DA.lower(), 1.0], FIVE, 5); add('e', 'rise', 'Rise of the Horde', [(W, '2')], [W.lower(), 2.0]); add('e', 'demon', 'The Demon Soul', [(W, '2')], TRI); add('a', 'illi', 'Illidan', [(W, '14')], [W.lower(), 14.0])
    assert E.place_pass2383(list(its.values()), False, {}) == 2 and dict(wrote) == {'demon': {'series': [{'name': W, 'sequence': None}]}, 'dawn': {'series': [{'name': W, 'sequence': None}], 'title': DA}}
    assert E.place_pass2383(list(its.values()), False, {}) == 0
    # the e-book then follows its audiobook
    eb = {'title': 'The Demon Soul', 'subtitle': LAB, 'authors': [{'name': 'K'}], 'genres': ['Fantasy'], 'series': [{'name': W, 'sequence': None}]}; am = {**eb, 'subtitle': '', 'series': [{'name': S, 'sequence': '2'}]}; assert E.series_key732(S) != E.series_key732(W)
    monkeypatch.setitem(A.RESULTS, 'a_demon', {'status': 'ok'}); up, _ = E.twin_up1092('e', its['demon'][1], eb, am, 'a_demon', {}); assert up.get('series') == [{'name': S, 'sequence': '2'}] and up.get('subtitle') == ''


def test_the_sub_series_in_one_go(monkeypatch, tmp_path):
    """F2387 ('The Demon Soul', dry run of package 255: the series pass wrote 'World of Warcraft' without a number, the audiobook step the right row): audiobook and e-book, together, alone, in any order -> #2 of the sub-series at once, nothing in between"""
    its, wrote, SS = {}, [], {}; log = tmp_path / 'c.jsonl'; log.write_text('')
    def add(l, i, t, sub_, ser, sp): m = {'title': t, 'subtitle': sub_, 'authorName': 'K', 'language': 'English', 'asin': 'B' + i, 'series': [{'name': n, 'sequence': q} for n, q in ser]}; its[i] = (l, {'id': i, 'path': f'/b/K/{t}', 'media': {'tags': [], 'metadata': m}}); sync(i); A.HC_CACHE[f'{l}_{i}'] = {'id': 1, 't': t, 'sp': sp}
    def sync(i): m = its[i][1]['media']['metadata']; m['seriesName'] = ', '.join(s['name'] + (f" #{s['sequence']}" if s['sequence'] else '') for s in m['series'])
    def upd(i, k, t, up, md, src, **x): wrote.append((i, up)); its[i][1]['media']['metadata'].update(up); sync(i); return True
    for n, v in dict(LIBRARY_IDS=['a'], EBOOK_LIBRARY_IDS=['e'], RESULTS={}, HC_CACHE={}, SOURCE_STATE=SS, OVERRIDES={}, MANUAL_FIELDS={}, CHANGES_FILE=str(log), DRY_RUN=False, abs_update=upd).items(): monkeypatch.setattr(A, n, v)
    for n, v in dict(lib_series_names732=lambda l: {W.lower(), S.lower()}, full=lambda i: json.loads(json.dumps(its[i][1])), items=lambda l: [i for x, i in its.values() if x == l], left1900=lambda k, s, m, src: s, left_alone915=lambda k: False).items(): monkeypatch.setattr(E, n, v)
    good = {'series': [{'name': S, 'sequence': '2'}], 'subtitle': ''}
    for who in (('a', 'e'), ('e', 'a'), ('e',), ('a',)):
        its.clear(); wrote.clear(); SS.clear()
        for l in who: add(l, 'demon' + l, 'The Demon Soul', LAB, [(W, '2')], TRI); add(l, 'rise' + l, 'Rise of the Horde', '', [(W, '2')], [W.lower(), 2.0])
        SS['a_demona'] = {'aud': {'asin': 'Bdemona', 'title_raw': 'The Demon Soul', 'subtitle_raw': LAB, 'meta_raw': {'series': []}}}
        assert E.place_pass2383(list(its.values()), False, {}) == len(who) and dict(wrote) == {'demon' + l: good for l in who} and len(wrote) == len(who), (who, wrote)
        assert E.place_pass2383(list(its.values()), False, {}) == 0
    # the audiobook step first, the series pass and the twin after it: nothing left to do
    its.clear(); wrote.clear(); add('a', 'demona', 'The Demon Soul', '', [(S, '2')], TRI); add('a', 'risea', 'Rise of the Horde', '', [(W, '2')], [W.lower(), 2.0]); assert E.place_pass2383(list(its.values()), False, {}) == 0 and not wrote


# ---- F2388: a title is never cut down to the name of its umbrella
@pytest.mark.parametrize('h,r,aud,here,alone,cut', [
    (W, DA, f'{W}: {DA}', 1, 0, 1), (W, DA, f'{W}: {DA}', 0, 1, 1), (W, DA, None, 1, 0, 1), ('Dragonlance', 'Dragons of Autumn Twilight', None, 1, 0, 1), ('Doctor Who', 'Shada', None, 1, 0, 1), ('Star Wars', 'Bloodline', None, 0, 0, 1), ('Padmé', "Queen's Peril", "Star Wars: Padmé: Queen's Peril", 0, 1, 1),
    ('Hogfather', 'Discworld', 'Hogfather: Discworld', 0, 0, 0), ('Legend', 'Drenai', 'Legend', 1, 1, 0), ('Red Rising', 'Red Rising Saga', None, 1, 0, 0), ('Azarinth Healer', 'Book One', 'Azarinth Healer: Book One', 1, 1, 0), ('Dungeon Crawler Carl', 'A LitRPG Adventure', None, 1, 0, 0),
    ('Mage Errant', "Publisher's Pack 2", None, 1, 0, 0), ('Dune', 'Special Edition', None, 1, 0, 0), ('What If?', 'What If?, Book 1', None, 1, 0, 0), ('Mistborn', 'The Final Empire', 'Mistborn: The Final Empire', 1, 0, 1), ('A Song of Ice and Fire', 'The World of Ice and Fire', None, 1, 0, 1), ("Love's Academic", "The Geographer's Map to Romance", None, 1, 0, 1), ('Jack Reacher', 'A Jack Reacher Thriller', None, 1, 0, 0)])
def test_an_umbrella_is_no_title(h, r, aud, here, alone, cut): assert F.bare2388(h, r, aud, lambda n: bool(here), lambda: bool(alone), lambda n: n == 'Star Wars') == bool(cut)


def test_no_step_leaves_the_umbrella_alone(monkeypatch):
    """The one place for every step: abs_update; the twin, your own values and a title whose rest becomes the subtitle are not touched."""
    k = 'l_dawn'; monkeypatch.setattr(A, 'SERIES_BOOKS', {('l', W.lower()): [{'key': 'l_x', 'title': 'Illidan', 'author_name': 'William King'}, {'key': 'l_y', 'title': 'Stormrage', 'author_name': 'Richard A. Knaak'}]}); monkeypatch.setattr(A, 'SIB849', {}); monkeypatch.setattr(A, 'HC_CACHE', {}); monkeypatch.setattr(A, 'SOURCE_STATE', {})
    f = lambda new, **x: A.umbrella_title2388(k, x.pop('old', f'{W}: {DA}'), new, x.pop('sub', ''), x.pop('aud', f'{W}: {DA}'), 'Richard A. Knaak', [{'name': DA, 'sequence': '1'}])
    assert A.umbrella_title2388('l_t', 'Mistborn: The Final Empire', 'Mistborn', '', 'Mistborn: The Final Empire', 'Brandon Sanderson', [{'name': 'Mistborn', 'sequence': '1'}])  # the first book of its series here
    assert f(W) and f(W, old=f'{W} - {DA}') and not f(DA) and not f(W, sub=DA) and not f(W, aud=W) and not f(W, old=W)
    sent = []; monkeypatch.setattr(A, 'DRY_RUN', True); monkeypatch.setattr(A, 'journal_change', lambda *a, **x: sent.append((a[3], a[6])))
    m = {'title': f'{W}: {DA}', 'subtitle': '', 'authors': [{'name': 'Richard A. Knaak'}], 'series': [{'name': DA, 'sequence': '1'}]}
    A.abs_update('dawn', k, m['title'], {'title': W}, m, 'own_title810'); assert not sent
    A.abs_update('dawn', k, m['title'], {'title': W, 'publishedYear': '2013'}, m, 'audible_meta'); assert [f for f, _ in sent] == ['publishedYear']
    sent.clear(); A.abs_update('dawn', k, m['title'], {'title': DA}, m, 'franchise_place2383'); A.abs_update('dawn', k, m['title'], {'title': W}, m, 'manual'); assert [f for f, _ in sent] == ['title', 'title']


# ---- F2385: hand-set years of finished audiobooks
def test_an_old_hand_set_year(monkeypatch):
    R, K = __import__('audio_rules'), __import__('kept_answers'); noted, asked = [], []; it = {'id': 'x', 'path': '/b/A/T', 'media': {'metadata': {'title': 'T', 'authorName': 'A B', 'publishedYear': '1987', 'narratorName': '', 'seriesName': ''}, 'tags': [], 'duration': 100}}
    monkeypatch.setattr(A, 'HAND2243', {}); monkeypatch.setattr(A, 'hand_only2243', lambda k, c, o=False: True); monkeypatch.setattr(A, 'hand_given2243', lambda k, t, y, s, w: noted.append((k, y, s))); monkeypatch.setattr(A, 'HC_CACHE', {}); monkeypatch.setattr(A, 'SOURCE_STATE', {}); monkeypatch.setattr(E, 'lib_series_names732', lambda l: set())
    says = {'y': '1987', 'src': 'year_wikidata', 'why': 'w'}
    def year(*a, _ask=None, live=True, **k): asked.append((live, k.get('contributions'))); _ask.update(says); return True
    monkeypatch.setattr(A, 'year690', year); assert R.year2385(A, 'L', it) and noted == [('L_x', '1987', 'year_wikidata')] and asked == [(False, None)]
    says['y'] = '1990'; noted.clear(); assert not R.year2385(A, 'L', it) and not noted
    says['y'] = '1987'; monkeypatch.setattr(K, 'record', lambda *a: {'contributions': [], 'known': False, 'year': 1987, 'title': 'T'}); monkeypatch.setattr(K, 'fits', lambda *a: True); monkeypatch.setattr(A, 'hc_weak697', lambda *a: None); asked.clear(); assert R.year2385(A, 'L', it) and len(asked) == 2  # with and without a translator
    it['media']['tags'] = ['lock_year']; noted.clear(); assert not R.year2385(A, 'L', it); it['media']['tags'] = []; monkeypatch.setattr(A, 'HAND2243', {'L_x': {'y': '1987'}}); assert not R.year2385(A, 'L', it) and not noted


def test_a_fault_in_the_title_check_stops_no_write(monkeypatch):
    monkeypatch.setattr(A, 'hc_facts', lambda k: None); monkeypatch.setattr(A, 'SOURCE_STATE', {}); assert A.umbrella_title2388('l_x', f'{W}: {DA}', W) is False


def test_the_subtitle_in_the_file_is_read_from_the_whole_book(monkeypatch, tmp_path):
    """review: the listing has no audio files, so the subtitle was emptied although Audiobookshelf puts it back from the file at every scan"""
    log = tmp_path / 'c.jsonl'; log.write_text(''); wrote = []
    m = {'title': 'The Demon Soul', 'subtitle': LAB, 'authorName': 'K', 'language': 'English', 'asin': 'B1', 'series': [{'name': W, 'sequence': '2'}], 'seriesName': f'{W} #2'}; it = {'id': 'd', 'path': '/b/K/D', 'media': {'tags': [], 'metadata': m}}
    whole = {**it, 'media': {**it['media'], 'audioFiles': [{'metaTags': {'tagSubtitle': LAB}}]}}
    for n, v in dict(LIBRARY_IDS=['a'], EBOOK_LIBRARY_IDS=['e'], RESULTS={}, HC_CACHE={'a_d': {'id': 1, 't': 'The Demon Soul', 'sp': TRI}}, SOURCE_STATE={'a_d': {'aud': {'asin': 'B1', 'title_raw': 'The Demon Soul', 'subtitle_raw': LAB, 'meta_raw': {'series': []}}}}, OVERRIDES={}, MANUAL_FIELDS={}, CHANGES_FILE=str(log), DRY_RUN=False,
                     embed_clears_subtitle=lambda *a: False, abs_update=lambda i, k, t, up, md, src, **x: wrote.append(up) or True).items(): monkeypatch.setattr(A, n, v)
    for n, v in dict(lib_series_names732=lambda l: {W.lower(), S.lower()}, full=lambda i: json.loads(json.dumps(whole)), items=lambda l: [it] if l == 'a' else [], left1900=lambda k, s, m, src: s, left_alone915=lambda k: False).items(): monkeypatch.setattr(E, n, v)
    E.place_pass2383([('a', it)], False, {}); assert wrote and wrote[0]['series'][0]['name'] == S and 'subtitle' not in wrote[0]


def test_title_and_series_of_a_first_volume(monkeypatch):
    """review: 'Songs of the Dead: Strata Wars' -> 'Songs of the Dead' was refused, because no other volume of the series is here"""
    st = lambda *n: {'l_x': {'aud': {'title_raw': 'Songs of the Dead: Strata Wars', 'meta_raw': {'series': [{'name': x} for x in n]}}}}; own = [{'name': 'Strata Wars', 'sequence': '1'}]
    for n, v in dict(SERIES_BOOKS={}, SIB849={}, HC_CACHE={}, SOURCE_STATE=st('Strata Wars')).items(): monkeypatch.setattr(A, n, v)
    f = lambda: A.umbrella_title2388('l_x', 'Songs of the Dead: Strata Wars', 'Songs of the Dead', '', None, 'Brandon Sanderson', own)
    assert not f(); monkeypatch.setattr(A, 'SOURCE_STATE', {}); assert not f(); monkeypatch.setattr(A, 'SOURCE_STATE', st()); assert f()  # Audible names no series: an umbrella this library does not know yet
