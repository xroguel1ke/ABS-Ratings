"""F912: the audiobook had the recording's year, the e-book its file's year."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
E.A = A
NO = ([], ('', ''), '', ('', ''))


def plan(hy, ey, h=NO, e=NO):
    return {k: v[0] for k, v in E.year_pair_plan912([('h', True, 'Weaponsmith', 'D.M. Rhodes', hy, []), ('e', False, 'Weaponsmith', 'D.M. Rhodes', ey, [])], lambda k: h if k == 'h' else e).items()}


def test_f912_recording_year():
    rec = ([], ('', ''), '2022', ('', ''))
    assert plan('2022', '2021', rec) == {'h': '2021'} and not plan('2021', '2021', rec)
    assert not plan('2022', '2021') and not plan('2022', '2018', rec)  # not Audible's release year / four years apart
    assert not plan('2022', '2021', ([], ('2022', ''), '2022', ('', ''))) and not plan('2022', '2021', rec, ([2022], ('', ''), '', ('', '')))  # a source has the later one
    assert not plan('2022', '2021', ([], ('', ''), '2022', ('manual', '2022'))) and not plan('2022', '2021', rec, ([], ('', ''), '', ('year_series847', '2021')))


def test_f912_file_year():
    ol = ([], ('', '1996'), '', ('year_hc_ol', '1996'))
    assert plan('1996', '2011', ol, ([1999], ('', ''), '', ('', ''))) == {'e': '1996'}
    assert not plan('1996', '2011', ol, ([1999, 2011], ('', ''), '', ('', ''))) and not plan('1996', '2011', ol, ([1999], ('', ''), '', ('year_wikidata', '2011')))
    assert not plan('2004', '2021', ([], ('', ''), '2021', ('book_year', '2004')), ([2004], ('', ''), '', ('', '')))  # one lone edition
    assert plan('2004', '2021', ([], ('', ''), '2021', ('book_year', '2004')), ([2004, 2004], ('', ''), '', ('', ''))) == {'e': '2004'}
    assert not plan('2012', '2023', ([], ('', '2012'), '2016', ('year_hc_ol', '2012')), ([2012] + [2016] * 13, ('', ''), '', ('', '')))


def P(hy, ey, h=(), e=(), hs=(), es=(), ha='D.M. Rhodes', more=()):
    """h, e: what differs from an audiobook with Audible's 2022 and an e-book nobody dates"""
    ev = {'h': dict(ey=[], kn=('', ''), aud='2022', last=('', ''), x={}) | dict(h), 'e': dict(ey=[], kn=('', ''), aud='', last=('', ''), x={}) | dict(e)}
    rows = [('h', True, 'Weaponsmith', ha, hy, list(hs)), ('e', False, 'Weaponsmith', 'D.M. Rhodes', ey, list(es)), *more]
    ev.update({r[0]: ev['h' if r[1] else 'e'] for r in more})
    return {k: v[0] for k, v in E.year_pair_plan912(rows, lambda k: (ev[k]['ey'], ev[k]['kn'], ev[k]['aud'], ev[k]['last'], ev[k]['x'])).items()}


def test_f912_another_book():  # the same title and surname, but another volume or another person
    ok = {'h': '2021'}
    assert P('2022', '2021') == ok == P('2022', '2021', ha='D. M. Rhodes') and not P('2022', '2021', ha='Anna Rhodes')
    assert P('2022', '2021', hs=[('W', '1')], es=[('W', '1')]) == ok and not P('2022', '2021', hs=[('W', '1')], es=[('W', '4')])


def test_f912_wrong_file_date():  # older than the volume before it; that volume's own recording year does not count when its e-book is older
    s = [('W', '2')]; v1 = lambda k, audio, y: (k, audio, 'Weaponsmith One', 'D.M. Rhodes', y, [('W', '1')])
    assert not P('2022', '2020', hs=s, es=s, more=[v1('a', True, '2021')]) and P('2022', '2021', hs=s, es=s, more=[v1('a', True, '2022'), v1('b', False, '2021')]) == {'a': '2021', 'h': '2021'}


def test_f912_all_sources():
    assert not P('2022', '2021', e={'ey': [2021]}, h={'ey': [2022]})  # the audiobook's own Hardcover editions count too, not only the e-book's
    assert not P('2022', '2021', h={'x': {'hc': {2022}}}) and P('2022', '2021', h={'x': {'hc': {2021}}}) == {'h': '2021'}  # Hardcover's year without editions
    assert not P('2022', '2021', h={'x': {'wd': False}}, e={'x': {'wd': False}}) and P('2022', '2021', h={'x': {'wd': False}}, e={'x': {'wd': True}}) == {'h': '2021'}  # never asked is no 'nobody names it'
    assert not P('2022', '2021', e={'x': {'tr': True}})  # the original is older than both
    assert not P('2022', '2021', e={'last': ('year_hc767', '2020')}) and P('2022', '2021', e={'last': ('year_hc767', '2021')}) == {'h': '2021'}  # changed since by hand
    w = {'last': ('year_wikidata', '1996')}
    assert P('1996', '2011', h=w) == {'e': '1996'} and not P('1996', '2011', h=w, e={'x': {'hc': {2011}}})


def test_f912_guard(monkeypatch):  # the e-book's year stands until a source names the later one; Audible's release alone does not turn it back
    for weak in (True, False):
        monkeypatch.setattr(A, 'YEAR_PAIR877', {'a_h': {'y': '2021', 'bad': '2022', **({'weak': 1} if weak else {})}})
        g = lambda src: bool(A.guard867('a_h', {'publishedYear': '2022'}, {'publishedYear': '2021'}, 'Weaponsmith', src))
        assert [g(s) for s in ('year_wikidata', 'year_hc_ol', 'book_year')] == [weak] * 3 and not g('audible_meta') and not g('online691')


def _runs(monkeypatch, tmp_path, between=lambda n, m, J: None, hc=None, lang='English', tags=(), undone=None, manual=None, hsrc='', aud=None):
    """four runs of the pass on a fake ABS, between(run, metadata by id, journal) after each -> the writes of each run"""
    import copy
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False); J = {'a_h': {'source': hsrc, 'new': '2022'}} if hsrc else {}
    for n, v in dict(HC_CACHE=hc or {}, RESULTS={'a_h': {'compare': {'Jahr': ['2022', '2022', '']}}}, YEAR_PAIR877={}, MANUAL_FIELDS=manual or {}, LIB_SERIES_NAMES={'a': {'w'}, 'b': {'w'}}, SOURCE_STATE={'a_h': {'aud': aud or {}}}, _EY840={}, HC_PREFETCH={}, _UNDONE_VAL=undone or {}).items(): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(A, 'journal_last', lambda k, f: J.get(k)); monkeypatch.setattr(A, 'user_year666', lambda *a: False); monkeypatch.setattr(A.YS, 'cached', lambda k: {'wd': []})
    L = {i: (l, {'id': i, 'media': {'duration': d, 'tags': list(tags), 'metadata': {'title': 'Weaponsmith', 'authorName': 'D.M. Rhodes', 'publishedYear': y, 'seriesName': 'W #1', 'genres': [], 'language': lang}}}) for l, i, d, y in (('a', 'h', 1, '2022'), ('b', 'e', 0, '2021'))}
    out, md = [], {i: v[1]['media']['metadata'] for i, v in L.items()}
    def upd(i, k, t, u, em, src): md[i].update(u); J[k] = {'source': src, 'new': u['publishedYear']}; out[-1].append((i, u['publishedYear'])); return True
    monkeypatch.setattr(E, 'full', lambda i: copy.deepcopy(L[i][1])); monkeypatch.setattr(A, 'abs_update', upd)
    for n in range(4): out.append([]); E.year_pair_pass877(list(L.values()), False, {}); between(n, md, J)
    return out


def test_f912_pass(monkeypatch, tmp_path):
    d = lambda n: (tmp_path / n).mkdir() or tmp_path / n; one = [[('h', '2021')], [], [], []]; none = [[], [], [], []]
    assert _runs(monkeypatch, d('a')) == one and A.YEAR_PAIR877 == {'a_h': {'y': '2021', 'bad': '2022', 'weak': 1}} and _runs(monkeypatch, d('b'), hsrc='audible_meta') == one
    rescan = lambda n, m, J: m['h'].update(publishedYear='2022') if n == 1 else None  # ABS read the old year from the file again
    assert _runs(monkeypatch, d('c'), rescan) == [[('h', '2021')], [], [('h', '2021')], []]
    def wiki(n, m, J):
        if n == 1: m['h'].update(publishedYear='2022'); J['a_h'] = {'source': 'year_wikidata', 'new': '2022'}
    assert _runs(monkeypatch, d('d'), wiki) == one  # Wikidata found it later: not turned back (the e-book gets it in its own year step)
    assert _runs(monkeypatch, d('e'), lang='German') == none and _runs(monkeypatch, d('f'), aud={'authors_raw': ['D.M. Rhodes', 'Jane Roe - translator']}) == none
    assert _runs(monkeypatch, d('g'), tags=['lock_year']) == none and _runs(monkeypatch, d('h'), undone={('a_h', 'publishedYear'): {'2021'}}) == none
    assert _runs(monkeypatch, d('i'), manual={'a_h': {'publishedYear': '2022'}}) == [[('e', '2022')], [], [], []]  # yours: the audiobook stays, since F969 its e-book follows
    # the audiobook's Hardcover answer has no years, another entry with the same id has them
    assert _runs(monkeypatch, d('j'), hc={'a_h': {'id': 7}, 'b_e': {'id': 7}, 'c_x': {'id': 7, 'y': 2022, 'ey': [2022]}}) == none and _runs(monkeypatch, d('k'), hc={'a_h': {'id': 7}, 'c_x': {'id': 7, 'y': 2022}}) == none
    assert _runs(monkeypatch, d('l'), hc={'a_h': {'id': 7}, 'c_x': {'id': 7, 'y': 2021, 'ey': [2021]}}) == one
