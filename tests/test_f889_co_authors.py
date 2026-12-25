import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E


def test_title_page(monkeypatch):
    monkeypatch.setattr(E, 'A', A); T = E.title_page889
    assert T('<p>By B.T. Narro and Beatrix Grinn</p>', ['B.T. Narro'], 'Beatrix Grinn') == 1 and T('Mary Ann Shaffer &amp; Annie Barrows', ['Annie Barrows'], 'Mary Ann Shaffer') == -1
    assert T('Authors Robyn Wideman Waldo Rodriguez 1 2', ['Robyn Wideman'], 'Waldo Rodriguez') == 1 and T('ARTHUR C. CLARKE AND GENTRY LEE', ['Arthur C. Clarke'], 'Gentry Lee') == 1
    assert not T('V.A. Lewis / Melas Delta', ['V.A. Lewis'], 'Melas Delta') and not T('by Kanata Yanagino Translated by James Rushton', ['Kanata Yanagino'], 'James Rushton')
    assert not T('Written by AlwaysRollsAOne Erick Thiemke', ['Always RollsAOne'], 'Erick Thiemke') and not T('A B and C D (Illustrator)', ['A B'], 'C D') and not T(None, ['A B'], 'C D')


def test_co_authors(monkeypatch):
    monkeypatch.setattr(E, 'A', A); R = lambda k, t, o, hc, own=(), au=(), s=(), side=(): (k, t, o, hc, list(own), list(au), set(s), set(side)); no = lambda *a: 0
    H, C = 'Bernhard Hennen', 'Robert Corvus'
    assert E.co_authors889([R('a', 'Totenmeer', [H], [H, C], au=[H, C])], no) == {'a': [H, C]}
    lib = [R('b', 'Dead Acre', ['Rhett C. Bruno', 'Jaime Castle'], [], s=['bb']), R('c', 'Vein Pursuits', ['Rhett C. Bruno', 'Jaime Castle'], [], s=['bb'])]; x = R('d', 'Cold as Hell', ['Rhett C. Bruno'], ['Rhett C. Bruno', 'Jaime Castle'], s=['bb'])
    assert E.co_authors889([*lib, x], no) == {'d': ['Rhett C. Bruno', 'Jaime Castle']} and not E.co_authors889([lib[0], x], no)  # one other title is no proof
    assert not E.co_authors889([*lib, (*x[:7], {A.name_key('Jaime Castle')})], no)  # removed before as an illustrator
    tc = [R(str(i), f'Jack Ryan {i}', ['Tom Clancy'], [], s=['jr']) for i in range(3)]
    assert not E.co_authors889([*tc, R('w', 'The Coldest War', ['M.P. Woodward'], ['M.P. Woodward', 'Tom Clancy'], s=['jr'])], no)  # never together with this author
    assert not E.co_authors889([R('u', 'Unfettered', ['A B'], ['A B', 'C D', 'E F', 'G H', 'I J'], own=['C D'])], lambda *a: 1)  # an anthology
    # title pages of two volumes prove the third by the series
    w = [R(str(i), f'New Realm {i} X', ['Robyn Wideman'], ['Robyn Wideman', 'Waldo Rodriguez'], own=['Waldo Rodriguez'], s=['nr']) for i in range(3)]
    assert set(E.co_authors889(w, lambda k, o, n: int(k != '2'))) == {'0', '1', '2'}
    g = R('g', 'Guernsey', ['Annie Barrows'], ['Mary Ann Shaffer', 'Annie Barrows'], own=['Mary Ann Shaffer']); assert E.co_authors889([g], lambda *a: -1) == {'g': ['Mary Ann Shaffer', 'Annie Barrows']}


def test_guard(monkeypatch):
    monkeypatch.setattr(A, 'CO_AUTHORS889', {'k': {'a': ['Gentry Lee']}}); L = lambda *n: [{'name': x} for x in n]; old = {'title': 'Rama Revealed', 'authors': L('Arthur C. Clarke', 'Gentry Lee')}
    assert not A.guard867('k', {'authors': L('Arthur C. Clarke')}, old) and A.guard867('k', {'authors': L('Somebody Else')}, old) and A.guard867('k', {'authors': L('Gentry Lee', 'Arthur C. Clarke')}, old)


def test_title_page_roles(monkeypatch):
    monkeypatch.setattr(E, 'A', A); T = E.title_page889
    assert T('by B.T. Narro and Beatrix Grinn Cover design by C D', ['B.T. Narro'], 'Beatrix Grinn') == 1 and T('A B and C D Translated by E F', ['A B'], 'C D') == 1
    assert not T('Edited by George R. R. Martin and Gardner Dozois', ['George R. R. Martin'], 'Gardner Dozois') and not T('A B and C D, translator', ['A B'], 'C D') and not T('Cover art by A B and C D', ['A B'], 'C D')


def test_same_surname(monkeypatch):
    monkeypatch.setattr(E, 'A', A); S = E.same_person889
    assert S('Erick Thiemke', 'Eric Thiemke') and S('E. Thiemke', 'Erick Thiemke') and S('Thiemke, Erick', 'Erick Thiemke') and not S('Jesse Kellerman', 'Jonathan Kellerman')
    assert not E.co_authors889([('a', 'T', ['A B'], ['A B', 'Jesse Kellerman'], [], ['A B', 'Jonathan Kellerman'], set(), set())], lambda *a: 0)


L1, L2 = 'e', 'a'
def _stock(monkeypatch, tmp_path, eb, au, hc, page='', undone=(), tags=None, manual=None, drops=None, roles=(), refuse=()):
    """one e-book and its audiobook in the same folder; -> (run, items, log of reads)"""
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'CO_AUTHORS889', {}); monkeypatch.setattr(A, 'SIDE_CREDIT868', {})
    monkeypatch.setattr(A, 'LIB_SERIES_NAMES', {L1: set(), L2: set()}); monkeypatch.setattr(A, 'MANUAL_FIELDS', manual or {}); monkeypatch.setattr(A, 'USER_DROPS', drops or {}); monkeypatch.setattr(A, 'OVERRIDES', {}); monkeypatch.setattr(A, 'HC_CACHE', {})
    monkeypatch.setattr(A, '_JOURNAL_LAST', {'_': True}); monkeypatch.setattr(A, '_UNDONE_VAL', {k: {v} for k, v in undone}); monkeypatch.setattr(A, 'ROLE_NAMES', set(roles))
    mk = lambda i, d, a: {'id': i, 'path': f'/data/media/books/{d}/X/01 - Rama Revealed', 'media': {'tags': (tags or {}).get(i, []), 'metadata': {'title': 'Rama Revealed', 'authorName': ', '.join(a), 'seriesName': ''}}}
    e, a = mk('1', 'ebooks', eb), mk('2', 'audiobooks', au); by, log = {'1': e, '2': a}, []
    monkeypatch.setattr(E, '_AUDIO_BY750', {('__folder__', E.folder_key739(a['path'])): (L2, a)}); monkeypatch.setattr(E, '_CTX759', {}); monkeypatch.setattr(E, '_OPF871', {'d': {'1': {'a': list(hc)}}, 'new': 0, 'changed': False})
    monkeypatch.setattr(E, 'file_opf871', lambda it: E._OPF871['d'].get(it['id']))
    def full(i): log.append(('full', i)); return {'media': {'tags': by[i]['media']['tags'], 'metadata': {'title': 'Rama Revealed', 'authors': [{'name': x} for x in E.author_list732(by[i]['media']['metadata']['authorName'])]}}}
    def text(i): log.append(('page', i)); return page
    monkeypatch.setattr(E, 'full', full); monkeypatch.setattr(E, 'epub_text889', text)
    monkeypatch.setattr(E, 'night1190', lambda: False)  # F1820 opens a file of the stock at night
    def put(it, k, up, src, what): log.append(('put', it['id'])); return it['id'] not in refuse
    return lambda: (log.clear(), E.co_pass889([(L1, e)], [(L2, a)], {f'{L1}_1': list(hc)}, put, False), [x['media']['metadata']['authorName'] for x in (e, a)])[2], by, log


C, G = 'Arthur C. Clarke', 'Gentry Lee'
def test_pass(monkeypatch, tmp_path):
    run, by, log = _stock(monkeypatch, tmp_path, [C], [C], [C, G], 'Arthur C. Clarke and Gentry Lee')
    assert run() == [f'{C}, {G}'] * 2 and log == [('page', '1'), ('full', '2'), ('put', '2'), ('full', '1'), ('put', '1')] and set(A.CO_AUTHORS889) == {'e_1', 'a_2'} and (tmp_path / 'co_authors889.json').exists()
    run(); assert not log  # nothing asked again
    run, by, log = _stock(monkeypatch, tmp_path, [C], [G, C], [C, G]); assert run() == [f'{G}, {C}'] * 2  # the audiobook's order: twin_step would copy it


def test_pass_your_decisions(monkeypatch, tmp_path):
    t = 'Arthur C. Clarke and Gentry Lee'; both = f'{C}, {G}'.lower()
    for kw in ({'undone': [((k, 'authors'), both)]} for k in ('e_1', 'a_2')):  # undone on one of the two: on neither again, no request
        run, by, log = _stock(monkeypatch, tmp_path, [C], [C], [C, G], t, **kw); A.CO_AUTHORS889['e_1'] = {'a': [G], 't': 'Rama Revealed'}; assert run() == [C, C] and not log and not A.CO_AUTHORS889
    for kw in ({'drops': {'a_2': {'authors': [G]}}}, {'manual': {'a_2': {'authors': {'value': C}}}}, {'tags': {'2': ['lock_authors']}}, {'roles': [G]}):
        run, by, log = _stock(monkeypatch, tmp_path, [C], [C], [C, G], t, **kw); assert run() == [C, C] and not log, kw
    run, by, log = _stock(monkeypatch, tmp_path, [C], [C], [C, G], t, refuse=('2',)); (tmp_path / 'co_authors889.json').unlink(missing_ok=True)
    assert run() == [C, C] and not A.CO_AUTHORS889 and not (tmp_path / 'co_authors889.json').exists()  # nothing written: no state, the e-book waits for its audiobook
    run, by, log = _stock(monkeypatch, tmp_path, [C], [C], [C, G], t, tags={'1': ['lock_authors']}); assert run() == [C, f'{C}, {G}']


def test_unreadable_and_other_formats(monkeypatch, tmp_path):
    run, by, log = _stock(monkeypatch, tmp_path, [C], [C], [C, G], None); run(); assert log == [('page', '1')]; run(); assert not log
    e = E._OPF871['d']['1']; e['tpn'], e['tpf'] = 3, e['tpf'] - 2 * 86400; run(); assert not log  # three vain days: after 30
    run, by, log = _stock(monkeypatch, tmp_path, [C], [C], [C, G], ''); by['1']['media']['ebookFormat'] = 'cbz'; run(); assert not log


def test_guard_corrections(monkeypatch):
    monkeypatch.setattr(A, 'CO_AUTHORS889', {'k': {'a': ['Gentry Lee'], 't': 'Rama Revealed'}}); L = lambda *n: [{'name': x} for x in n]; old = {'title': 'Rama Revealed', 'authors': L('Arthur C Clarke', 'Gentry Lee')}
    assert A.guard867('k', {'authors': L('Arthur C. Clarke')}, old) == {'authors': L('Arthur C. Clarke', 'Gentry Lee')}  # the better spelling, the co-author stays
    assert A.guard867('k', {'authors': L('Arthur C Clarke'), 'title': 'Childhood\'s End'}, old)['authors'] == L('Arthur C Clarke')  # another book in this entry
    assert A.guard867('k', {'authors': L('Arthur C Clarke')}, {**old, 'title': 'Childhood\'s End'}) and A.guard867('k', {'authors': L('Arthur C Clarke')}, old, source='ebook_roles783')
    monkeypatch.setattr(A, 'CO_AUTHORS889', {'k': {'a': ['Mary Ann Shaffer']}}); assert not A.guard867('k', {'authors': ['Annie Barrows']}, {'authors': L('Mary Ann Shaffer', 'Annie Barrows')})
