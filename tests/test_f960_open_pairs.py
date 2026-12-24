"""F960-F971: the audiobook and the e-book of one book with two years that the plans before leave open. The books are real, the numbers are Hardcover's edition counts of 2026-12-23."""
import copy, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
import year_source as YS
E.A = A
BY, HC = 'book_year', 'year_hc767'


def P(hy, ey, eds=(), h=(), e=(), wd=None, ol=None, aud='', hc=None, file=None, more=(), ha='Ann Author', hs=(), es=()):
    """the open pair 'h' (audiobook) and 'e' (e-book); h, e: what differs -> {key: year}"""
    eds = dict(eds); ey_ = [y for y, n in eds.items() for _ in range(n)]
    base = dict(ey=ey_, hc=[hc if hc is not None else min(eds, default=None)], wd=wd, ol=ol, aud='', last=('', ''), file=lambda: ey if file is None else file, hid='1', lang='English', tr=False, own=False, mine=False, no=(), wd_asked=True, ol_asked=True, veto=lambda y: None)
    ev = {'h': {**base, 'aud': aud, 'last': (BY, hy), **dict(h)}, 'e': {**base, **dict(e)}}
    rows = [('h', True, 'Some Book', ha, hy, list(hs)), ('e', False, 'Some Book', 'Ann Author', ey, list(es))]
    for k, audio, y, x in more: ev[k] = {**base, **x}; rows.append((k, audio, 'Ein Buch', 'Ann Author', y, []))
    return {k: v[0] for k, v in E.year_pair_plan960(rows, lambda k: ev[k]).items()}


def test_f960_the_twin_knew():  # Spinning Silver
    x = dict(eds={2018: 32, 2019: 1}, wd=2016, h={'last': ('year_wikidata', '2016'), 'veto': lambda y: {2016: 2018}.get(y)}); e = {'last': ('year_hc_ed840', '2018')}
    assert P('2016', '2018', e=e, **x) == {'h': '2018'}
    assert not P('2016', '2018', **x) and not P('2016', '2018', e=e, **{**x, 'h': {'last': ('year_wikidata', '2016')}})  # not the e-book step's year / nothing speaks against Wikidata


def test_f961_wikidata():
    assert P('2013', '2012', {2012: 40, 2013: 3}, wd=2013, ol=2013) == {'e': '2013'} and not P('2013', '2012', {2012: 40, 2013: 3}, wd=2013)  # And the Mountains Echoed; Blood Song, Queen's Hope
    assert P('2006', '2008', {2008: 2}, wd=2006) == {'e': '2006'} and not P('2006', '2008', {2008: 3}, wd=2006)  # Sovereign
    assert P('2009', '2010', {2010: 9, 2011: 1}, wd=2010, ol=2001, h={'last': ('audible_meta', '2009')}) == {'h': '2010'}  # Der Augensammler
    assert not P('2009', '2010', {2010: 9, 2009: 1}, wd=2010, h={'last': ('audible_meta', '2009')}) and not P('2009', '2010', {2010: 9}, wd=2010) and not P('2009', '2010', {2010: 9}, wd=2010, ol=2009, h={'last': ('', '')})


def test_f962_nobody_has_the_audiobooks():
    assert P('1986', '1987', {1987: 23, 1990: 1}, ol=1987, hc=1986) == {'h': '1987'} and not P('1986', '1987', {1987: 23, 1986: 1}, ol=1986) and not P('1986', '1987', {1987: 4}, hc=1986, ol=1987, file='1988')  # Chaos
    assert P('1989', '2017', {2017: 4, 2024: 2}, aud='2025') == {'h': '2017'} and not P('1989', '2017', {2017: 4}, aud='1989') and not P('1989', '2017', {2017: 4}, h={'wd_asked': False}, e={'wd_asked': False})  # Five Ways to Forgiveness
    r = {'last': ('', '')}; L = {1983: 5, 1984: 14, 1999: 1}
    assert P('2009', '1984', L, h=r) == {'h': '1984'} and not P('2009', '1984', L) and not P('2009', '1984', L, h=r, ol=1983)  # The Book of Lost Tales; Open Library has another year ('The High Lord')
    assert not P('2009', '1984', L, h={**r, 'ol_asked': False}, e={'ol_asked': False})


def test_f963_one_early_entry():
    a = {2021: 1, 2023: 4}
    assert P('2021', '2023', a, aud='2023') == {'h': '2023'} and not P('2021', '2023', a, aud='2023', file='2021') and not P('2021', '2023', a, aud='2023', ol=2021)  # Awakening
    assert not P('2021', '2023', a, aud='2022') and not P('2021', '2023', {2021: 2, 2023: 4}, aud='2023') and P('2018', '2019', {2018: 2, 2019: 16}, aud='2020') == {'h': '2019'}  # The Sword of Kaigen
    i = {2010: 1, 2011: 4, 2020: 1}
    assert P('2010', '2011', i, ol=2011, aud='2020', file='2012') == {'h': '2011'} and not P('2010', '2011', {2010: 1, 2011: 3}, ol=2011, aud='2020', file='2012')  # Inferno
    assert P('2008', '2009', {2008: 1, 2009: 9}, ol=2008, aud='2009') == {'h': '2009'} and P('2012', '2023', {2012: 1, 2016: 13}, ol=2012, aud='2016', h={'last': ('year_hc_ol', '2012')}) == {'h': '2016', 'e': '2016'}  # Johannes Cabal; The Romanovs
    assert not P('2018', '2019', {2018: 1, 2019: 3}, ol=2018, aud='2019')  # World Unbound
    d = dict(eds={2003: 1}, aud='2021')
    assert P('2003', '2021', **d) == {'h': '2021'} and not P('2003', '2021', **d, ol=2003) and not P('2003', '2021', **d, h={'ol_asked': False}, e={'ol_asked': False}) and not P('2003', '2021', {2003: 1}, aud='2022')  # Activation


def test_f964_file_and_open_library():  # Theft of Swords
    c = {2008: 3, 2011: 7, 2012: 2}
    assert P('2008', '2011', c, ol=2011, aud='2012') == {'h': '2011'} and not P('2008', '2011', c, aud='2012') and not P('2008', '2011', c, ol=2011, aud='2012', file='2012') and not P('2008', '2011', {2008: 3, 2011: 1}, ol=2011, aud='2012')


def test_f965_not_younger_than_the_recording():  # Defiance of the Fall 8
    c = {2022: 1, 2023: 3}
    assert P('2022', '2023', c, aud='2022') == {'e': '2022'} and not P('2022', '2023', c, aud='2021')
    assert not P('2002', '2009', {1995: 51, 2002: 1, 2009: 2}, aud='2002') and not P('2022', '2023', c, aud='2022', ol=2020)  # Sabriel: both are wrong


def test_f966_only_the_recordings_year():
    r = {'last': ('audible_meta', '2021')}
    assert P('2021', '2017', hc=2017, h=r, aud='2021') == {'h': '2017'} and not P('2021', '2017', hc=2017, aud='2021') and not P('2021', '2017', hc=2017, h=r, file='2016')  # Dark Imperium
    assert P('2019', '2018', hc=0, ol=2018, h=r, aud='2019', file='') == {'h': '2018'} and not P('2019', '2018', {2018: 1, 2017: 1}, hc=0, ol=2018, h=r, aud='2019', file='')  # Free Will Explained
    assert not P('2021', '2014', hc=2014, h=r, aud='2021') and not P('2021', '2017', hc=2017, h=r, e={'tr': True}, aud='2021')  # too far apart: a translation's own year; a known translation


def test_f967_the_files_year_was_right():
    e = {'last': (HC, '2018')}
    assert P('2017', '2018', {2018: 1}, ol=2017, aud='2018', file='2017', e=e) == {'e': '2017'} and not P('2017', '2018', {2018: 1}, aud='2018', file='2017', e=e)  # The Devastation of Baal
    c = {2023: 1, 2026: 4}
    assert P('2026', '2025', c, aud='2026') == {'e': '2026'} and not P('2026', '2025', c, aud='2026', ol=2025) and not P('2026', '2024', c, aud='2026')  # A Deadly Episode


def test_f968_empty():
    assert P('2012', '', {2000: 1, 2012: 1}, hc=2012, aud='2014', h={'last': ('', '')}) == {'e': '2012'} and not P('2012', '', {2000: 1, 2012: 1}, hc=2000, aud='2014', h={'last': ('', '')})  # Hellifax
    assert P('1937', '', {1937: 1, 2021: 4}, wd=1937) == {'e': '1937'} and P('2011', '', {2011: 60}) == {'e': '2011'} == {**P('2011', '', {2011: 3})} and not P('2011', '', {2011: 60}, ol=2010)
    assert not P('2023', '') and not P('2023', '', hc=2023)  # Yami-hara: the only year is the audiobook's own


def test_f969_yours():  # Trust, Livewired
    assert P('2015', '2014', {2014: 1}, h={'own': True, 'mine': True}) == {'e': '2015'} and P('2015', None, h={'own': True, 'mine': True}) == {'e': '2015'}
    assert not P('2015', '2014', {2014: 1}, h={'own': True, 'mine': True}, e={'own': True}) and not P('2015', '2014', {2014: 1}, h={'own': True, 'mine': True}, e={'no': ('2015',)})


def test_f970_the_original_is_here():  # The Naming / Die Ernennung
    de = lambda y, **x: [('dh', True, y, {'lang': 'German', **x}), ('de', False, y, {'lang': 'German', **x})]; c = {2017: 1, 2019: 3, 2020: 2}
    assert P('2020', '2019', c, more=de('2017')) == {'h': '2017', 'e': '2017'}
    assert P('2020', '2020', c, more=de('2017')) == {'h': '2017', 'e': '2017'} and not P('2020', '2020', c, more=de('2019'))  # not Hardcover's first year
    assert not P('2020', '2020', c, more=de('2017', hid='2')) and not P('2020', '2020', c, more=de('2017')[:1]) and P('2020', '2019', c, more=de('2017'), h={'own': True}) == {'e': '2017'}
    assert not P('2020', '2020', c, more=de('2017'), e={'wd': 2019})


def test_f960_stays():
    """right today or not proven: the audiobook's year must not move"""
    assert not P('2011', '1967', {1967: 15, 2011: 9, 2015: 4}, aud='2017')  # Sapiens
    for wd in (None, 2010): assert not P('2010', '2009', {2009: 6, 2010: 5}, wd=wd, aud='2010') and not P('2010', '2010', {2009: 6, 2010: 5}, wd=wd, aud='2010')  # Fall of Giants
    assert not P('2013', '2012', {2012: 8, 2013: 5}, wd=2013, aud='2013')  # The Third Kingdom
    assert not P('2006', '2007', {2006: 1, 2007: 17}, wd=2006, aud='2014') and not P('2006', '2007', {2006: 1, 2007: 17}, aud='2014', h={'wd_asked': False}, e={'wd_asked': False})  # The Lords of the North
    assert not P('2020', '2019', {2019: 6, 2020: 6}, aud='2020')  # The Tyrant Baru Cormorant
    assert not P('2006', '1960', {1960: 9}, h={'own': True}, e={'own': True})  # Day: locked by its owner
    assert not P('2007', '2008', {2007: 7}, aud='2009')  # Der nasse Fisch: Wikidata's year is only its description's
    c = {2021: 1, 2023: 4}
    assert not P('2021', '2023', c, aud='2023', ha='Bob Author') and not P('2021', '2023', c, aud='2023', hs=[('W', '1')], es=[('W', '2')]) and not P('2021', '2023', c, aud='2023', h={'no': ('2023',)})  # another person, another volume, undone
    assert not P('2021', '2023', c, aud='2023', h={'tr': True}) and not P('2023', '2023', c, aud='2023')


def test_f971_open_library_settles():  # The Secret Garden
    d = lambda hy, ol: YS.decide([{'q': 'Q1', 'l': True, 'y': [1912], 's': []}], hy, {'y': ol}, eds={'ey': [1910] * 60, 'tr': False, 'en': True})
    assert d(1911, 1911)[:2] == (1911, 'year_hc_ol') and d(1911, 1905)[:2] == (1910, 'year_hc_ed840') == d(1910, 1911)[:2]


def test_f960_guard(monkeypatch):  # the book's own steps do not bring one of the refused years back
    monkeypatch.setattr(A, 'YEAR_PAIR877', {'a_h': {'y': '2016', 'bad': '2023', 'adv': 1, 'also': ['2012']}})
    g = lambda y, s: bool(A.guard867('a_h', {'publishedYear': y}, {'publishedYear': '2016'}, 'Some Book', s))
    assert not g('2012', 'year_hc_ol') and not g('2023', BY) and g('2015', BY) and g('2012', 'year_wikidata')


def _runs(monkeypatch, tmp_path, hy, ey, eds, aud, wd={'wd': [], 'ol': None}, tags=(), back=False, hsrc=BY, lang='English', genres=()):
    """three runs of the real pass; between them the books' own steps ask for every other year anyone names -> the writes of each run"""
    tmp_path.mkdir(); J = {'l_h': {'source': hsrc, 'new': hy}} if hsrc else {}; ed = [y for y, n in eds.items() for _ in range(n)]
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False)
    for n, v in dict(HC_CACHE={f'l_{i}': {'id': 7, 'y': min(eds), 'ey': ed} for i in 'he'}, RESULTS={'l_h': {'compare': {'Jahr': ['', aud, '']}}}, YEAR_PAIR877={}, MANUAL_FIELDS={}, LIB_SERIES_NAMES={}, SOURCE_STATE={}, _EY840={}, HC_PREFETCH={}, _UNDONE_VAL={}, HC_STATE={}).items(): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(A, 'journal_last', lambda k, f: J.get(k)); monkeypatch.setattr(A, 'user_year666', lambda *a: False); monkeypatch.setattr(A, 'origin_year851', lambda *a: None); monkeypatch.setattr(YS, 'cached', lambda k: wd)
    monkeypatch.setattr(YS, 'lookup', lambda *a, **k: None); monkeypatch.setattr(YS, 'author_lang723', lambda *a, **k: 'English'); monkeypatch.setattr(A, 'hc_prefetch', lambda ks: None); monkeypatch.setattr(E, 'year_writes847', lambda k: [])
    L = [('l', {'id': i, 'path': f'/m/{i}/X/01 - Y', 'media': {'duration': i == 'h', 'tags': list(tags), 'metadata': {'title': 'Some Book', 'authorName': 'Ann Author', 'publishedYear': y, 'seriesName': '', 'genres': list(genres), 'language': lang}}}) for i, y in (('h', hy), ('e', ey))]
    md, out = {v['id']: v['media']['metadata'] for _, v in L}, []
    def upd(i, k, t, u, em, src):
        u = u if src == 'year_pair877' else A.guard867(k, u, em, t, src)
        if u and str(md[i]['publishedYear'] or '') != u['publishedYear']: J[k] = {'source': src, 'old': md[i]['publishedYear'], 'new': u['publishedYear']}; md[i].update(u); out[-1].append((i, u['publishedYear']))
        return True
    monkeypatch.setattr(E, 'full', lambda i: copy.deepcopy(next(v for _, v in L if v['id'] == i))); monkeypatch.setattr(A, 'abs_update', upd)
    for n in range(3):
        out.append([]); E.year_pair_pass877(L, False, {})
        if back and n == 0: md['h']['publishedYear'] = hy; continue  # ABS read the file again
        if out[0]:
            for i in {i for i, _ in out[0]}:  # the other one's steps leave its year alone today
                for s in (BY, 'year_hc_ol', 'year_hc_ed840', HC, 'ebook_twin725'):
                    for v in {hy, ey, str(min(eds))}: upd(i, f'l_{i}', 'Some Book', {'publishedYear': v}, dict(md[i]), s)
    return [sorted(r) for r in out]


def test_f960_pass(monkeypatch, tmp_path):
    c = iter(range(99)); go = lambda *a, **k: _runs(monkeypatch, tmp_path / str(next(c)), *a, **k); a = ('2021', '2023', {2021: 1, 2023: 4}, '2023')
    assert go(*a) == [[('h', '2023')], [], []] and A.YEAR_PAIR877['l_h']['also'] == ['2021']
    assert go(*a, back=True) == [[('h', '2023')]] * 2 + [[]]
    assert go('2012', '2023', {2012: 1, 2016: 13}, '2016', wd={'wd': [], 'ol': {'y': 2012}}, hsrc='year_hc_ol') == [[('e', '2016'), ('h', '2016')], [], []]  # The Romanovs
    assert go('2022', '2023', {2022: 1, 2023: 3}, '2022', hsrc='') == [[('e', '2022')], [], []]  # a new import, its e-book is here already
    for k in (dict(tags=['lock_year']), dict(wd={})): assert go(*a, **k) == [[], [], []]  # locked; Wikidata not asked yet
    assert go(*a, hsrc='manual: read in the book') == [[('e', '2021')], [], []]  # F969: yours stays, the e-book follows


def test_f960_review_rules():
    assert not P('2003', '2002', {2002: 26, 2007: 1, 2009: 1}, aud='2009')  # The High Lord: an advance entry, 2003 is right
    assert not P('1994', '1960', {1960: 3, 1998: 1}, ol=1972, aud='2012')  # Open Library names a third year
    r = {'last': ('audible_meta', '2013')}; c = {2012: 7, 2013: 2, 2016: 1}
    assert P('2013', '2012', c, h=r, aud='2013') == {'h': '2012'} and not P('2013', '2012', c, ol=2013, h=r, aud='2013')  # And the Mountains Echoed, The Blood Mirror
    assert not P('2010', '2009', {2009: 16, 2010: 8}, h={'last': ('', ''), 'ol_asked': False}, e={'ol_asked': False}, aud='2010')  # Horns: Open Library first
    assert not P('2016', '2012', {2012: 1}, h={'last': ('audible_meta', '2016')}, aud='2016')  # The Hidden Kingdom: 2013
    assert P('2021', '2017', hc=2017, ol=2018, h={'last': ('audible_meta', '2021')}, aud='2021') == {'h': '2017'} and not P('2021', '2020', {2020: 2}, ol=2021, h=r, aud='2021', file='2021')  # Dark Imperium; F1374: 'Teresa' (its file is of 2020) has its year now, without the file it stays open
    assert not P('2006', '2010', {2006: 1}, aud='2006') and P('2006', '2010', {2006: 2}, aud='2006') == {'e': '2006'} and not P('2006', '2010', hc=0, aud='2006')  # The Road Virus Heads North: 1999
    assert not P('2010', '2009', {2010: 14}, aud='2010', file='2010', h=r, e={'last': (HC, '2009')})  # Matterhorn: no edition has the e-book's year
    v = {'veto': lambda y: 1998}
    assert not P('1991', '', {1990: 8}, wd=1991, ol=1990) and not P('1999', '', {1998: 22}, wd=1999, h=v) and P('1999', '', {1998: 22}, wd=1999) == {'e': '1999'}  # Magic's Price, Stalingrad


def test_f970_review_one_lone_edition():
    c = {2016: 1, 2019: 3}; de = lambda **x: [('dh', True, '2016', {'lang': 'German', 'last': (BY, '2016'), **x}), ('de', False, '2016', {'lang': 'German', 'last': (HC, '2016')})]
    assert not P('2019', '2019', c, more=de()) and P('2019', '2019', {2016: 2, 2019: 3}, more=de()) == P('2019', '2019', c, more=de(ol=2016)) == P('2019', '2019', c, more=de(last=('year_hc_ol', '2016'))) == {'h': '2016', 'e': '2016'}


def test_f971_review_no_year_of_hardcover_this_time():
    d = lambda ol: YS.decide([{'q': 'Q1', 'l': True, 'y': [1912], 's': []}], None, {'y': ol}, eds={'ey': [1910] * 60, 'tr': False, 'en': True})[:2]
    assert d(1911) == (None, 'unclear840') and d(1905) == d(None) == (1910, 'year_hc_ed840')


def test_f960_review_the_other_edition_is_guarded(monkeypatch, tmp_path):  # Johannes Cabal: the e-book's own step wrote Hardcover's and Open Library's 2008 into it
    assert _runs(monkeypatch, tmp_path / 'a', '2008', '2009', {2008: 1, 2009: 9}, '2009', wd={'wd': [], 'ol': {'y': 2008}}) == [[('h', '2009')], [], []]
    assert A.YEAR_PAIR877['l_e'] == {'y': '2009', 'bad': '', 'adv': 1, 'also': ['2008']}
    g = lambda y, s: bool(A.guard867('l_e', {'publishedYear': y}, {'publishedYear': '2009'}, 'Some Book', s))
    assert not g('2008', 'year_hc_ol') and not g('2008', HC) and g('2010', HC) and g('2008', 'year_wikidata')
    # your year at the audiobook against Wikidata's: the e-book does not go back to it
    w = {'wd': [{'q': 'Q1', 'l': True, 'y': [2014], 's': []}], 'ol': None}
    assert _runs(monkeypatch, tmp_path / 'b', '2015', '2013', {2013: 1}, '2015', wd=w, hsrc='manual: read in the book')[0] == [('e', '2015')] and '2014' in A.YEAR_PAIR877['l_e']['also'] and 'adv' not in A.YEAR_PAIR877['l_e']
