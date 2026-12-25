"""F1440 - F1449, F1455 (2026-12-24, set frisch2, 300 fresh books): a new book is right after its first run, part 3. Beside each rule the books it must leave alone."""
import json, time

import pytest
import requests

import abs_ratings as A
import abs_series as Q
import ebook_meta as E
import first_run as FR
import test_behaviour_r101 as R
from test_f924_main_fields import AU, EB, lib  # noqa: F401 (the small library)

E.A = A; FR.A = A


# ------------------------------------------------------------------------------------------------ F1440
LINE, OLD, NEW = 'A LitRPG Adventure', 'Turnip Farming 8: A LitRPG Adventure', 'Turnip Farming 8'


@pytest.fixture
def farm(monkeypatch, tmp_path):
    """One finished e-book, its title cut by an earlier run; go(lines, undone) reads a real journal."""
    it = {'id': 'e1', 'libraryId': 'e', 'path': '/data/ebooks/Wolf Moor/Turnip Farming/08 - Turnip Farming 8', 'media': {'tags': [], 'metadata': {'title': NEW, 'subtitle': '', 'authorName': 'Wolf Moor', 'language': 'English'}}}
    cut = {'ts': '2026-12-20T10:00:00', 'run': 'r1', 'item': 'e1', 'key': 'e_e1', 'field': 'title', 'old': OLD, 'new': NEW, 'source': 'ebook_fields733'}
    for n, v in (('SCRIPT_DIR', str(tmp_path)), ('CHANGES_FILE', str(tmp_path / 'changes.jsonl')), ('MANUAL_FIELDS', {}), ('HC_CACHE', {}), ('LIBRARY_IDS', ['a'])): monkeypatch.setattr(A, n, v)
    for n in ('_JOURNAL_LAST', '_UNDONE_VAL', '_LINE1440', '_OWN_TS'): monkeypatch.setattr(A, n, {})
    for n in ('_AUDIO_BY750', '_CTX759', '_AUDIO_ITEM834'): monkeypatch.setattr(E, n, {})

    def go(*lines, undone=(), title=NEW, item=it):
        (tmp_path / 'changes.jsonl').write_text('\n'.join(json.dumps(x) for x in (cut, *lines))); (tmp_path / 'undone.jsonl').write_text('\n'.join(json.dumps({'id': f"{x['run']}|{x['item']}|{x['field']}|{x['ts']}"}) for x in undone))
        for d in (A._JOURNAL_LAST, A._UNDONE_VAL, A._LINE1440): d.clear()
        return E.lost_line1440(item, title, [('Turnip Farming', '8')])
    go.it, go.cut = it, cut; return go


def _sub(**k): return {'ts': '2026-12-21T10:00:00', 'run': 'r2', 'item': 'e1', 'key': 'e_e1', 'field': 'subtitle', 'old': '', 'new': LINE, 'source': 'ebook_fields733', **k}


def test_genre_line_comes_back_once(farm):
    assert farm() == LINE
    assert E._fields_all733(NEW, ['Wolf Moor'], '2022', [('Turnip Farming', '8')], farm.it, subtitle='')[0].get('subtitle') == LINE  # through the fields step
    assert E._fields_all733(NEW, ['Wolf Moor'], '2022', [('Turnip Farming', '8')], farm.it, subtitle='My Own Words')[0].get('subtitle') is None
    assert farm(_sub()) == '' and farm(_sub(old=LINE, new='')) == ''  # written once, or taken off by a rule: over


def test_genre_line_not_after_an_undo(farm):
    s = _sub(); assert farm(s, undone=[s]) == ''
    assert farm(undone=[farm.cut]) == ''  # the cut itself was undone
    assert farm(s := _sub(new='A Litrpg Tale'), undone=[s]) == ''  # review: whatever stood in the undone subtitle, the owner decided about the field
    assert farm(_sub(field='publisher', new='X'), undone=[_sub(field='publisher', new='X')]) == LINE


def test_genre_line_not_over_your_value(farm, monkeypatch): monkeypatch.setattr(A, 'MANUAL_FIELDS', {'e_e1': {'subtitle': 1}}); assert farm() == ''


def test_genre_line_not_beside_an_audiobook(farm, monkeypatch):
    tw = ('a', {'id': 'a1', 'path': '/data/audiobooks/Wolf Moor/Turnip Farming/08 - Turnip Farming 8 {Bo Ray}', 'media': {'metadata': {'title': NEW, 'authorName': 'Wolf Moor'}}})
    monkeypatch.setattr(E, '_AUDIO_BY750', {('__folder__', E.folder_key739(farm.it['path'])): tw}); assert farm() == ''
    monkeypatch.setattr(E, '_AUDIO_BY750', {(E.core_title(NEW), E.surname('Wolf Moor')): [tw]}); assert farm() == ''  # it lies in another folder


def test_genre_line_of_another_book(farm): assert farm(title="Miller's Odyssey") == '' and farm(title='Turnip Farming') == LINE


# ------------------------------------------------------------------------------------------------ F1441
def _co(monkeypatch, title, have, audible, credits, off=0.005, new=True, narrator='Bo Ray', solo=(), roles=(), tags=()):
    """One audiobook through the real book step: Audible's product, Hardcover's credits [(name, role)]. -> the authors written last, or None"""
    iid = f'f1441-{time.time_ns()}'; key = f'{R.LIB}_{iid}'; asin = f'B0F{time.time_ns() % 10 ** 7:07d}'; got = []; mins = 1440; orig = A.abs_update
    md = {'title': title, 'subtitle': None, 'authors': [{'name': a} for a in have], 'narrators': ['Bo Ray'], 'asin': asin, 'genres': [], 'publisher': None, 'publishedYear': '2021', 'description': 'x' * 300, 'isbn': None, 'language': 'English', 'explicit': False,
          'abridged': False, 'series': []}
    it = {'id': iid, 'libraryId': R.LIB, 'relPath': f'{have[0]}/{title} {{Bo Ray}}', 'path': f'/data/audiobooks/{have[0]}/{title} {{Bo Ray}}', 'mediaType': 'book', 'tags': list(tags), 'addedAt': (time.time() - (3600 if new else 400 * 86400)) * 1000,
          'media': {'metadata': md, 'duration': mins * 60 * (1 + off), 'tags': list(tags), 'audioFiles': [], 'chapters': [], 'coverPath': None}}
    prod = {**R._product(asin, title, None, 'X', '1', minutes=mins, narrator=narrator), 'authors': [{'name': a} for a in audible], 'series': []}
    hc = {'id': 71, 'title': title, 'slug': title.lower().replace(' ', '-'), 'rating': 4.1, 'count': 900, 'authors': [n for n, r in credits if r in ('Author', None)] or [n for n, _ in credits][:1], 'series': [], 'genres': [], 'year': 2021,
          'contributions': [{'contribution': r, 'author': {'name': n}} for n, r in credits], 'url': 'https://hardcover.app/books/x', 'source': 'manual link'}
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, old, src, *a, **kw: got.append(dict(up or {})) or orig(i, k, t, up, old, src, *a, **kw)); monkeypatch.setattr(A, 'abs_session', R._FakeABS({iid: it}))
    for n, v in (('DRY_RUN', True), ('HARDCOVER_ENABLED', True), ('GOODREADS_ENABLED', False), ('NEW_RULES_LIBRARY', True), ('aud_prefetch', lambda i: None), ('hc_prefetch', lambda k: None), ('hc_hits1431', lambda t, f: []), ('get_hardcover_data', lambda *a, **kw: (json.loads(json.dumps(hc)), 'ok')),
                 ('MANUAL_FIELDS', {}), ('SOLO_AUTHORS', {A.name_key(n): 2 for n in solo}), ('ROLE_NAMES', set(roles))): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(requests.sessions.Session, 'request', R._offline); monkeypatch.setattr(A.time, 'sleep', lambda s: None)
    monkeypatch.setitem(A.AUD_PREFETCH, (R.HOST, asin), prod)
    A.process_queue([{'id': iid, '_lib': R.LIB, 'media': it['media']}], {} if new else {key: 1}, {}, {}); w = [[a['name'] for a in u['authors']] for u in got if 'authors' in u]; monkeypatch.setattr(A, 'abs_update', orig); return w[-1] if w else None


G, W_ = 'Dora Gray', 'Wim Dow'
BOTH = [(G, 'Author'), (W_, 'Author')]


def test_second_author_with_two_proofs(monkeypatch):
    assert _co(monkeypatch, 'The Dawn of Everybody', [G], [G, W_], BOTH, off=0.0075) == [G, W_]        # 24 h, 11 minutes off
    assert _co(monkeypatch, 'The Dawn of Everybody', [G], [G, W_], BOTH, off=0.0075, solo=[W_]) == [G, W_]  # also one with books of his own here


@pytest.mark.parametrize('change', [
    dict(off=0.02), dict(credits=[(G, 'Author')]), dict(credits=[(G, 'Author'), (W_, 'Foreword')]), dict(narrator='Cy Low'), dict(new=False), dict(tags=['lock_authors'])], ids=['2 percent', 'not credited', 'foreword', 'another reader', 'an old book', 'locked'])
def test_second_author_without_proof(monkeypatch, change):
    assert W_ not in (_co(monkeypatch, 'The Dawn of Everybody', [G], [G, W_], **{'credits': BOTH, 'off': 0.0075, **change}) or [])


WRITERS = ['Bo Ott', 'Cy Lamb', 'Di Moss', 'Ed Nash']


def test_writers_of_an_anthology(monkeypatch):  # 'Sabbat War': one Editor, all others Contributor, no Author
    c = [(WRITERS[0], 'Editor'), *((n, 'Contributor') for n in WRITERS[1:])]
    assert _co(monkeypatch, 'Saturday War', WRITERS[:1], WRITERS, c, off=0.0, roles=WRITERS) == WRITERS
    assert _co(monkeypatch, 'Saturday War', WRITERS[:1], WRITERS, c, off=0.0075, roles=WRITERS) == WRITERS


def test_contributor_beside_an_author(monkeypatch):  # 'King Noir': Stephen King
    c = [('Bo Ott', 'Author'), ('Cy Lamb', 'Author'), ('Sten Kong', 'Contributor')]
    for off in (0.0, 0.0075): assert 'Sten Kong' not in (_co(monkeypatch, 'Kong Noir', ['Bo Ott'], ['Bo Ott', 'Cy Lamb', 'Sten Kong'], c, off=off, roles=['Sten Kong']) or [])
    c = [('Bo Ott', 'Editor'), ('Cy Lamb', 'Contributor'), ('Di Moss', 'Contributor'), ('Ed Nash', None)]  # one without any role may be the author
    assert not set(WRITERS[1:3]) & set(_co(monkeypatch, 'Saturday War', WRITERS[:1], WRITERS, c, off=0.0075, roles=WRITERS) or [])


# ------------------------------------------------------------------------------------------------ F1442 / F1443
P = lambda au, folder: FR.people1430(au, [], folder, [], 'Infernal Stones', ['Elemental Dungeon'])[0]


def test_publisher_beside_the_author():
    assert P(['Jonathan Smith', 'Portal Books'], 'Jonathan Smith') == ['Jonathan Smith'] and P(['Portal Books', 'Jonathan Smith'], 'Jonathan Smith') == ['Jonathan Smith']
    assert P(['Jonathan Smith', 'Bill Press'], 'Jonathan Smith') is None and P(['Bill Press'], 'Bill Press') is None                # a person called so
    assert P(['Jonathan Smith', 'Mary Ann Books'], 'Jonathan Smith') == ['Jonathan Smith']                                          # three words: F1430's own question
    assert P(['Timothy Books', 'Ann Lee'], 'Someone Else') is None                                                                  # the folder's author is not among them


def test_one_person_twice():
    assert P(['Iain Banks', 'Iain M Banks'], 'Iain M. Banks') == ['Iain M. Banks'] and P(['Iain Banks', 'Iain M. Banks'], 'Iain Banks') == ['Iain Banks']
    assert P(['Iain Banks', 'Iain M Banks', 'Ken MacLeod'], 'Iain M. Banks') == ['Iain M. Banks', 'Ken MacLeod']


@pytest.mark.parametrize('au, folder', [
    (['Robert Galbraith', 'J.K. Rowling'], 'Robert Galbraith'), (['Tim Berra', 'Tim M Berra Jr'], 'Tim Berra'), (['Paul B. Davies', 'Paul C. Davies'], 'Paul B. Davies'), (['Brian Greene', 'Brian Keene'], 'Brian Greene'), (['Iain Banks', 'Iain M Banks'], 'Culture')])
def test_two_people_stay(au, folder): assert FR.once1443(au, folder) is None


# ------------------------------------------------------------------------------------------------ F1444
def _form(title, no, series, others, folder='', hc='', audio=False, want=('n',), hcs=None):
    rows = [(f'o{q}', t, [(series, str(q))], audio, 'english', '', (hcs or {}).get(q, '')) for q, t in others.items()] + [('n', title, [(series, str(no))], audio, 'english', folder, hc)]
    return FR.forms1444(rows, set(want)).get('n')


def _vols(form, nos): return {q: form.format(q) for q in nos}


SHOP, SAO = 'The Moonlit Bookstore: Gateway to a Parallel Universe', 'Blade Art Online'


def test_head_of_the_series_name():
    o = _vols(SHOP + ', Vol. {}', range(4, 9)); assert _form('The Moonlit Bookstore', 3, SHOP, o) == (SHOP + ', Vol. 3', '')
    assert _form('The Moonlit Bookstore', 1, SHOP, o) is None and _form('The Moonlit Bookstore', 4, SHOP, o) is None          # volume 1 is called so; #4 stands here
    assert _form('The Moonlit Bookstore', 3, SHOP, _vols(SHOP + ', Vol. {}', [4, 5, 6])) is None                              # three others
    assert _form('The Moonlit Bookstore', 3, SHOP, {**o, **{q: f'Tale {chr(56 + q)}' for q in range(9, 15)}}) is None         # not two thirds of the series
    assert _form('The Moonlit Bookstore', 3, SHOP, o, want=()) is None                                                        # not new


def test_folder_says_the_form():
    o = _vols(SAO + ' {}', [14, 15, 16, 17]); assert _form('Moon Cradle', 19, SAO, o, SAO + ' 19') == (SAO + ' 19', 'Moon Cradle')
    assert _form('Moon Cradle', 19, SAO, o, SAO + ' 18') is None and _form('Moon Cradle', 19, SAO, o, 'Moon Cradle') is None and _form('Moon Cradle', 19, SAO, _vols(SAO + ' {}', [14, 15]), SAO + ' 19') is None
    assert _form('Unital Ring VI, Vol. 27', 2, SAO, o, SAO + ' 2') is None                                                    # a number of its own


def test_hardcover_says_the_form():
    o = _vols('The Faithful Paladin: Volume {}', [3, 4]); hc = 'The Faithful Paladin: Volume 2'
    assert _form('The Archer of Beast Woods', 2, 'The Faithful Paladin', o, hc=hc) == (hc, 'The Archer of Beast Woods') and _form('The Archer of Beast Woods', 2, 'The Faithful Paladin', o, hc=hc + '0') is None
    assert _form('The Archer of Beast Woods', 2, 'The Faithful Paladin', o) is None


def test_series_name_is_no_subtitle():
    o = _vols('Black Summoner: Volume {}', [2, 4, 5, 6]); assert _form('Black Summoner', 3, 'Black Summoner', o, 'Black Summoner - Volume 3') == ('Black Summoner: Volume 3', '')
    w = _vols('Salt and Wolf, Vol. {}', [4, 5, 6, 8]); f = 'Salt and Wolf, Vol. 7'
    assert _form('Salt & Wolf VII - Side Colors', 7, 'Salt and Wolf', w, f) == (f, 'Side Colors') and _form('Salt & Wolf IX - Side Colors', 7, 'Salt and Wolf', w, f) is None


def test_form_with_the_name_stays():  # as F1520: what most volumes show wins, a part with volumes of its own keeps its title
    o = {q: f'{SAO} {q}: Name {chr(64 + q)} Rising' for q in range(2, 9)}; o.update(_vols(SAO + ' {}', [10, 11, 12]))
    assert _form('Moon Cradle', 19, SAO, o, SAO + ' 19') is None
    w = {**_vols('Salt and Wolf, Vol. {}', range(10, 18)), 21: 'Salt and Wolf, Vol. 21: Spring Log IV', 22: 'Salt and Wolf, Vol. 22: Spring Log V'}
    assert _form('Spring Log VI', 23, 'Salt and Wolf', w, 'Salt and Wolf, Vol. 23') is None
    assert _form('Spring Tales', 18, 'Salt and Wolf', w, 'Salt and Wolf, Vol. 18', hcs={10: 'Salt and Wolf, Vol. 10: Spring Tales'}) == ('Salt and Wolf, Vol. 18', '')  # the name is on another volume, too


def test_name_behind_the_form():  # review of behind1520: volumes count, not files, and 'The Five' has no part name in front of its number
    B = FR.behind1520; v = [('Salt 4: Fog', '4', ''), ('Salt 4: Fog', '4', ''), ('Salt 5', '5', ''), ('Salt 6', '6', '')]
    assert B('Rain', v) == 'Rain' and B('Rain', [*v, ('Salt 5: Ice', '5', ''), ('Salt 6: Snow', '6', '')]) is None
    o = [(f'The Great Salt, Vol. {q}', str(q), '') for q in range(2, 6)]
    assert B('The Five', o) == 'The Five' and B('Great Salt V', o) is None and B('Rain', [*o, ('x', '9', 'The Great Salt, Vol. 9: Rain')]) == '' == B('', o)


def test_spice_and_wolf_8(lib):  # through the pass: Hardcover's title (F890) goes through the form of the others, too
    S, D = 'Salt and Wolf', 'Isa Hase'
    for q in (4, 5, 6, 7, 9, 10): lib.add(EB, f'o{q}', f'{S}, Vol. {q}', [D], [(S, str(q))], folder=f'{D}/{S}/{q:02d} - {S}, Vol. {q}')
    k = lib.add(EB, 'n', 'Town of Strife I', [D], [(S, '8')], folder=f'{D}/{S}/08 - Town of Strife I'); A.HC_CACHE[k] = {'id': 8, 't': f'{S}, Vol. 8: The Town of Strife I', 'sp': [S, 8]}
    run = lambda raw: (lib.out.clear(), E.clean_titles_pass879(lib.list(EB), False, {}, raw), list(lib.out))[2]
    run({'n'}); assert (lib.md(k)['title'], lib.md(k)['subtitle'].removeprefix('The ')) == (f'{S}, Vol. 8', 'Town of Strife I')
    assert not run({'n'}) and not run(())


# ------------------------------------------------------------------------------------------------ F1445 / F1447
def test_title_in_the_bracket():
    s = [('Star Wars: The Descendancy Trilogy', '2')]; t = 'Thrawn Descendancy (Book II - Greater Good)'
    assert FR.unwrap1445(t, s) == 'Greater Good' == FR.title1320(t, s)[0] and FR.unwrap1445(t.replace('II', '2').replace(' -', ':'), s) == 'Greater Good'
    for x, ser in ((t, [(s[0][0], '3')]), (t, [('Another Line', '2')]), ('Red Dawning (Book 1 - Red Dawning Saga)', [('Red Dawning Saga', '1')]), ('Greater Good (Book II)', s), ('Greater Good', s)): assert FR.unwrap1445(x, ser) == x


def _isha(title, audio=False, form='Ishara, Vol. {}'):
    rows = [(str(q), form.format(q), [('Ishara', str(q))], '', audio) for q in range(3, 9)] + [('n', title, [('Ishara', '10')], '', audio)]; return FR.forms1382(rows)[0].get('n')


def test_subtitle_without_a_colon():
    assert _isha('Ishara, Vol. 10 The Martyr Walks Alone') == ('Ishara, Vol. 10', 'The Martyr Walks Alone') == _isha('Ishara, Vol. 10: The Martyr Walks Alone')
    assert _isha('Ishara, Vol. 10 The Martyr Walks Alone', audio=True) is None and _isha('Ishara, Vol. 10 of twelve') is None and _isha('Ishara 10 Years Later', form='Ishara {}') is None  # no label: the number may be a word of the title


# ------------------------------------------------------------------------------------------------ F1448
def test_author_in_brackets_behind_the_series(monkeypatch):
    monkeypatch.setattr(E, '_EB_AUTH858', {}); monkeypatch.setattr(E, '_EB_NAMES741', {}); monkeypatch.setattr(E, '_HELD1323', {})
    f = lambda name, idx=None: E.series_fix732('The Hundred Kingdoms', ['N. K. Jemison'], [(name, '1')], idx or {}, {})[0]
    assert f('Legacy Trilogy [Jemison]') == [('Legacy Trilogy', '1')] == f('Legacy Trilogy (N. K. Jemison)')
    assert f('Legacy Trilogy [Jemison]', {'paolino': {'Legacy Trilogy': 3}}) is None                                     # only another author's books have the bare name: the bracket tells the two apart
    assert f('Legacy Trilogy [Jemison]', {'paolino': {'Legacy Trilogy': 3}, 'jemison': {'Legacy Trilogy': 2}}) == [('Legacy Trilogy', '1')]
    monkeypatch.setattr(E, '_EB_AUTH858', {'Legacy Trilogy': {'paolino'}}); assert f('Legacy Trilogy [Jemison]') is None  # the same among the e-books


# ------------------------------------------------------------------------------------------------ F1449 / F1455
def _r(i, t, a, s, p, hc=None, **k): return {**FR.row(i, t, [a], 'English', s, '/x/ebooks/' + p, True, A, k.pop('raw', False), k.pop('new', False)), **({'hc': hc} if hc else {})}


def _plan(rows): return {k: v[0] for k, v in FR.series_plan(rows, Q.umbrella_series692, E.clean_series818).items()}


def test_old_name_at_volume_1():
    W, D, H = 'Mike Wood', 'Darkblood', 'Hero of Shadow'; v = lambda i, **k: _r(str(i), f'Tale {chr(64 + i)}', W, [(D, str(i))], f'{W}/{D}/{i:02d} - Tale {chr(64 + i)}', **k)
    x = lambda folder=D, **k: _r('n', 'Assassin', W, [(H, '1'), (D, '1')], f'{W}/{folder}/01 - Assassin', **{'new': True, **k}); o = [v(2), v(3), v(4)]
    assert _plan([*o, x()]) == {'n': [(D, '1')]}
    for rows in ([*o, x(new=False)], [*o, x('Elsewhere')], o[:2] + [x()], [v(3), v(4), v(5), x()], [v(2, raw=True), v(3), v(4), v(5), x()], [*o, x(), _r('h', 'Rogue', W, [(H, '2')], f'{W}/{H}/02 - Rogue')]): assert 'n' not in _plan(rows)


TP, DW, DD = 'Terry Pratt', 'Diskworld', 'Diskworld: Death'
def _mort(hc=(DW, 4), nos=(11, 16, 20, 26), hcs=None, extra=(), have=()):
    o = [_r(str(i), t, TP, [(DD, str(i)), (DW, str(n))], f'{TP}/{DW}/{n:02d} - {t}', hc=(hcs or {}).get(n)) for i, t, n in zip((2, 3, 4, 5), ('Reaper', 'Soul', 'Hogs', 'Time'), nos)]
    return _plan([*o, _r('8', 'Guards', TP, [(DW, '8')], f'{TP}/{DW}/08 - Guards'), *extra, _r('n', 'Mortimer', TP, [(DD, '1'), *have], f'{TP}/Mortimer', hc=hc)]).get('n')


def test_wider_series_with_hardcovers_number():
    assert _mort() == [(DD, '1'), (DW, '4')] == _mort(hcs={n: (DW, n) for n in (11, 16, 20, 26)})
    assert _mort(hc=None) is None and _mort(hc=(DD, 1)) is None and _mort(hc=('Another Count', 4)) is None and _mort(hc=(DW, None)) is None and _mort(hc=(DW, 0)) is None
    assert _mort(hc=(DW, 16)) is None and _mort(extra=[_r('s', 'Sourcery', TP, [(DW, '4')], f'{TP}/{DW}/04 - Sourcery')]) is None  # another book has the number
    assert _mort(hcs={11: (DW, 12), 16: (DW, 17), 20: (DW, 20), 26: (DW, 26)}) is None                                         # Hardcover counts the volumes here differently: the same question as F1481's


def test_one_distance_is_the_librarys_own_count():
    assert _mort(hc=(DW, 99), nos=(3, 4, 5, 6)) == [(DD, '1'), (DW, '2')]      # never Hardcover's 99


def test_wider_series_another_count():  # review: Hardcover's 'Diskworld' beside 'Diskworld (Chronological Order)' here
    C = f'{DW} (Chronological Order)'
    def go(hc, hcs=None, extra=()):
        o = [_r(str(i), t, TP, [(DD, str(i)), (C, str(n))], f'{TP}/{DW}/{n:02d} - {t}', hc=(hcs or {}).get(n)) for i, t, n in zip((2, 3, 4, 5), ('Reaper', 'Soul', 'Hogs', 'Time'), (11, 16, 20, 26))]
        return _plan([*o, *extra, _r('n', 'Mortimer', TP, [(DD, '1')], f'{TP}/Mortimer', hc=hc)]).get('n')
    assert go((DW, 4)) is None and go((C, 4)) == [(DD, '1'), (C, '4')] == go((DW, 4), {n: (DW, n) for n in (11, 16)}) and go((DW, 4), {n: (DW, n + 1) for n in (11, 16)}) is None


def test_wider_series_number_of_another_author(): assert _mort(extra=[_r('s', 'Sourcery', 'Ann Lee', [(DW, '4')], f'Ann Lee/{DW}/04 - Sourcery')]) is None  # review: a line of several authors


def test_one_edition_of_a_volume_with_another_series():  # review: only Hardcover's number in THIS series is compared
    e = _r('2b', 'Reaper', TP, [(DD, '2'), (DW, '11')], f'{TP}/{DW}/11 - Reaper', hc=('Another Count', 11)); assert _mort(hcs={11: (DW, 12)}, extra=[e]) is None


def test_wider_series_in_the_pass(lib):
    for i, t, n in ((2, 'Reaper', 11), (3, 'Soul', 16), (4, 'Hogs', 20), (5, 'Time', 26)): lib.add(EB, f'o{i}', t, [TP], [(DD, str(i)), (DW, str(n))], folder=f'{TP}/{DW}/{n:02d} - {t}')
    k = lib.add(EB, 'n', 'Mortimer', [TP], [(DD, '1')], folder=f'{TP}/Mortimer'); go = lambda: (lib.out.clear(), E.first_series_pass1323(lib.list(EB), False, {}), list(lib.out))[2]
    A.HC_CACHE[k] = {'id': 4, 'sp': [DW, 4], 'ro': 1}; assert not go()  # a match for the rating only
    A.HC_CACHE[k] = {'id': 4, 'sp': [DW, 4]}; assert go() == [(k, 'series', [(DD, '1'), (DW, '4')])] and not go()
