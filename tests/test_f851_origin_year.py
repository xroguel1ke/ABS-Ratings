"""F851: publishedYear of a translated light novel = the original's first book publication, from recorded Wikipedia volume lists (no network).
fixtures/f851_wikipedia.json: excerpts of 2026-12-22 (infobox, lead, headings, the list templates with the fields used)."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import abs_ratings as A
import ebook_meta as E
import year_origin as O
WIKI = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'f851_wikipedia.json'), encoding='utf-8'))
AU = {'shield': ['Aneko Yusagi'], 'myno': ['Fehu Kazuno'], 'book': ['Miya Kazuki'], 'mt': ['Rifujin na Magonote'], 'kono': ['Natsume Akatsuki'], 'spice': ['Isuna Hasekura'], 'sao': ['Reki Kawahara'], 'hero': ['Dojyomaru'], 'pala': ['Kanata Yanagino']}


def pages(*titles): return [O.parse(t, WIKI[t]) for t in titles]
def vols(fmt, au, rows, **kw): return [dict({'key': f'{n}{x}', 'title': fmt.format(n), 'seq': str(n), 'year': str(y), 'isbn': None, 'authors': au, 'audio': True}, **kw) for x, (n, y) in enumerate(rows)]
def got(r): return {k[:-1] if k[-2:-1].isdigit() else k: v[0] for k, v in r[0].items()}
def by_n(r): return {n: y for y, n in r[0].values()}


def test_fields_dates_numbers():
    assert O.years('June 30, 2021 (digital)<br/>September 6, 2022 (print)') == [2021, 2022] and O.years('{{start date|2013|8|22}}') == [2013]
    assert O.years('2012 (web)<br>May 3, 2014') == [2014]                                       # a web release is no book
    assert O.years('--') == [] and O.years('{{ISBNT|978-4-04-2019-20}} TBA') == []
    assert O.number('04') == '4' and O.number('7.5') == '7.5' and O.number('1 (Part 2)') == '' and O.number('SoF') == ''
    assert O.isbn13('1-935548-72-5') == '9781935548720' == O.isbn13('978-1-935548-72-0')
    p = O.parse('X', '==Light novel==\n{{Graphic novel list\n| VolumeNumber = 1\n| OriginalRelDate = May 1, 2014<ref name="a">{{cite web|date=May 2, 2024|title=a|b}}</ref>\n| LicensedRelDate = [[2019 in x|June 1, 2019]]<!-- 2030 -->\n}}')
    assert p['lists'][0]['v'][0]['o'] == [2014] and p['lists'][0]['v'][0]['l'] == [2019]


def test_novels_not_manga_or_spin_off():
    ps = pages('The Rising of the Shield Hero', 'List of The Rising of the Shield Hero volumes')
    rows, why = O.novel_list('Rising of the Shield Hero', AU['shield'], ps)
    assert not why and len(rows) == 22 and rows['14']['o'] == [2016] and rows['1']['o'] == [2013]  # the manga's 14 is 2019, the Spear Hero's 1 is 2017
    r = O.decide('Rising of the Shield Hero', vols('The Rising of the Shield Hero, Volume {}', AU['shield'], [(1, 2013), (2, 2013), (3, 2013), (4, 2014), (5, 2014), (11, 2018), (12, 2024), (13, 2020), (14, 2025), (15, 2025)]), ps)
    assert by_n(r) == {'1': '2013', '2': '2013', '3': '2013', '4': '2014', '5': '2014', '11': '2015', '12': '2015', '13': '2015', '14': '2016', '15': '2016'}
    spear = O.novel_list('The Reprise of the Spear Hero', AU['shield'], ps)[0]
    assert spear['1']['o'] == [2017] and len(spear) == 5                                        # the spin-off as our series: its own list
    assert O.novel_list('86 - Alter', ['Asato Asato'], pages('86 (novel series)'))[0].get('1', {}).get('o') != [2017]


def test_mynoghra_and_title_check():
    ps = pages('Apocalypse Bringer Mynoghra'); name = 'Apocalypse Bringer Mynoghra: World Conquest Starts with the Civilization of Ruin'
    b = vols(name + ', Vol. {}', AU['myno'], [(1, 2021), (2, 2022), (3, 2022)])
    assert by_n(O.decide(name, b, ps)) == {'1': '2019', '2': '2020', '3': '2021'}
    assert O.decide(name, [dict(x, title=name + ', Vol. 5') for x in b], ps)[0] == {}           # another number in the title than in the series
    assert O.decide(name, [dict(x, authors=['Somebody Else']) for x in b], ps)[0] == {}         # another author's work
    assert O.decide('Apocalypse Bringer', b, ps)[0] == {}                                       # a similar name


def test_parts_and_split_volumes():
    ps = pages('Ascendance of a Bookworm'); n = 'Ascendance of a Bookworm'
    b = vols(n + ': Part 1, Volume {}', AU['book'], [(1, 2015), (2, 2015), (3, 2019)]); b = [dict(x, seq=f"1.{x['seq']}") for x in b]
    b += [dict(b[0], key='e33', title='Part 5 - Avatar of a Goddess Volume 12', seq='33', year='2024'), dict(b[0], key='e8', title='Ascendance of a Bookworm: Part 3 Volume 1', seq='8', year='2020')]
    r = O.decide(n, b, ps)[0]
    assert r['e33'] == ('2023', '33') and r['e8'] == ('2016', '8') and r['10'] == ('2015', '1')
    ps = pages('The Faraway Paladin'); f = 'The Faraway Paladin'
    b = vols(f + ': Volume {}', AU['pala'], [(1, 2016), (2, 2016), (4, 2021)]) + [{'key': 'p', 'title': f + ': Volume 3 Primus', 'seq': '3.1', 'year': '2016', 'authors': AU['pala']}]
    assert by_n(O.decide(f, b, ps)) == {'1': '2016', '2': '2016', '4': '2017', '3.1': '2016'}
    assert O.volume({'3': {'t': []}}, 'X: Volume 3 Primus', '3.1') == '' == O.volume({'4': {'t': []}}, 'X, Vol. 4.5', '4')
    assert O.volume({'7.5': {'t': []}, '7': {'t': []}}, 'X, Vol. 7.5', '7.5') == '7.5' and O.volume({'1': {'t': []}}, 'X, Vol. 1 (Manga)', '1') == ''


def test_side_volumes_and_missing_numbers():
    n = 'How a Realist Hero Rebuilt the Kingdom'; ps = pages(n, f'List of {n} volumes')
    b = vols(n + ': Volume {}', AU['hero'], [(1, 2023), (2, 2016), (19, 2025)]) + [{'key': 'ss', 'title': n + ': Short Story Chronicles', 'seq': '21', 'year': '2026', 'authors': AU['hero']}]
    assert by_n(O.decide(n, b, ps)) == {'1': '2016', '2': '2016', '19': '2024'}
    n = 'Mushoku Tensei: Jobless Reincarnation'; ps = pages('List of Mushoku Tensei volumes', 'Mushoku Tensei')
    b = vols(n + ', Vol. {}', AU['mt'], [(20, 2024), (22, 2024), (23, 2020)]) + [{'key': 'x', 'title': 'A Journey of Two Lifetimes', 'seq': '28', 'year': '2022', 'authors': AU['mt']}]
    assert by_n(O.decide(n, b, ps)) == {'20': '2019', '22': '2019', '23': '2020'}


def test_page_title_is_the_heading_and_subtitle_series():
    ps = pages('List of Sword Art Online light novels')
    assert O.novel_list('Sword Art Online', AU['sao'], ps)[0]['1']['o'] == [2009]
    assert O.novel_list('Sword Art Online: Progressive', AU['sao'], ps)[0]['1']['o'] == [2012]  # its own list, not the main series'
    ps = pages('List of Spice and Wolf chapters'); assert O.novel_list('Spice and Wolf', AU['spice'], ps)[0] == {}  # the manga's page


def test_isbn_proof():
    ps = pages('List of Spice and Wolf light novels', 'List of Spice and Wolf chapters'); t = 'Spice and Wolf, Vol. {}'
    b = vols(t, AU['spice'], [(1, 2006), (10, 2017), (12, 2009)]); b[1]['isbn'] = '9780316336604'  # the comic's 10
    assert by_n(O.decide('Spice and Wolf', b, ps)) == {'1': '2006', '10': '2009', '12': '2009'}  # a recording is never the comic
    assert '10' not in by_n(O.decide('Spice and Wolf', [dict(x, audio=False) for x in b], ps))   # a lone e-book may be it
    b[1]['isbn'] = '9781975340438'; assert '10' not in by_n(O.decide('Spice and Wolf', b, ps))   # Wolf and Parchment 6
    rows = O.novel_list('Spice and Wolf', AU['spice'], ps)[0]
    off = vols(t, AU['spice'], [(1, 2016), (2, 2017), (3, 2017)])
    for x, n in zip(off, '234'): x['isbn'] = rows[n]['i'][0]
    r = O.decide('Spice and Wolf', off, ps); assert r[0] == {} and 'does not fit' in r[1]        # counted differently: nothing at all


def test_no_proof_no_change():
    ps = pages('Apocalypse Bringer Mynoghra'); n = 'Apocalypse Bringer Mynoghra'
    assert O.decide(n, vols(n + ', Vol. {}', AU['myno'], [(1, 2012), (2, 2013), (3, 2030)]), ps)[0] == {}  # our years fit neither edition
    assert O.decide(n, vols(n + ', Vol. {}', AU['myno'], [(1, 2021)]), ps)[0] == {}                # one volume, only a year
    ps[0]['lists'][0]['v'][1]['o'] = [2002]                                                        # a typing error in the article
    r = O.decide(n, vols(n + ', Vol. {}', AU['myno'], [(1, 2021), (2, 2022), (5, 2023), (6, 2024)]), ps)
    assert '2' not in by_n(r) and by_n(r)['5'] == '2022'
    ps = pages('Apocalypse Bringer Mynoghra'); ps[0]['lists'].append({'h': ['Media', 'Light novel'], 'v': [dict(ps[0]['lists'][0]['v'][0], o=[2023])]})
    assert O.novel_list(n, AU['myno'], ps) == ({}, 'two lists with different dates for volume 1')


def test_never_an_english_original_or_a_web_novel():
    assert O.novel_list('The Beginning After the End', ['TurtleMe'], pages('The Beginning After the End'))[0] == {}
    assert O.novel_list('Solo Leveling', ['Chugong'], pages('Solo Leveling'))[0] == {}             # only 'Web novel' lists
    for n, a in (('Cinnamon Bun', 'RavensDagger'), ('Vigor Mortis', 'Natalie Maher'), ('Bioshifter', 'Natalie Maher')):
        assert O.decide(n, vols(n + ': Volume {}', [a], [(1, 2021), (2, 2021)]), [O.parse(t, WIKI[t]) for t in WIKI])[0] == {}
    it = lambda i, s, g, p, l='English': ('L', {'id': i, 'media': {'metadata': {'title': i, 'seriesName': s, 'genres': g, 'publisher': p, 'language': l, 'authorName': 'X'}}})
    E.A = A; old = E.lib_series_names732; E.lib_series_names732 = lambda l: set()
    try: r = E.origin_series851([it('a', 'Bioshifter #1', ['Fantasy'], 'Podium Audio'), it('b', 'Overlord #1', ['Light Novel'], 'Yen On'), it('c', 'Overlord #2', ['Light Novel'], 'x', 'German')])
    finally: E.lib_series_names732 = old
    assert list(r) == ['Overlord'] and [b['key'] for b in r['Overlord']] == ['L_b']                # no candidate at all; no German edition


# ---------------------------------------------------------------- the live request
class Ans:
    def __init__(self, d=None, code=200, head=None): self.d, self.status_code, self.headers = d, code, head or {}
    def json(self): return self.d


def answer(*titles): return Ans({'batchcomplete': True, 'query': {'pages': [{'title': t, 'index': i, 'revisions': [{'slots': {'main': {'content': WIKI[t]}}}]} for i, t in enumerate(titles, 1)]}})


@pytest.fixture
def store(monkeypatch, tmp_path):
    monkeypatch.setattr(O, 'ENABLED', True); O.load(str(tmp_path)); calls, ans = [], []
    monkeypatch.setattr(O.requests, 'get', lambda url, **kw: calls.append(kw) or ans.pop(0))
    yield calls, ans
    O.load(str(tmp_path / 'none'))


def test_ask_store_and_pace(store, tmp_path):
    calls, ans = store; ser = {'KonoSuba: God\'s Blessing on This Wonderful World!': vols('Konosuba, Vol. {}', AU['kono'], [(3, 2017), (14, 2021)])}; name = next(iter(ser))
    ans += [answer('KonoSuba'), answer('List of KonoSuba volumes')]
    assert O.refresh(ser) == 1 and O.refresh(ser) == 0                                             # never two requests within GAP
    assert calls[0]['headers'] == {'User-Agent': 'book-metadata-check/1.0'} and O.GAP >= 30 and O.SERIES_PER_RUN == 1
    assert O.due(name, ser[name]) == 1; O.DATA['next'] = 0; assert O.refresh(ser) == 1 and calls[1]['params']['titles'] == 'List of KonoSuba volumes'
    O.DATA['next'] = 0; assert O.refresh(ser) == 0 and len(calls) == 2                             # complete: not asked again
    O.save(); O.load(str(tmp_path)); O.DATA['next'] = 0; assert O.refresh(ser) == 0                # kept on disk
    e = O.DATA['series'][O.skey(name)]; assert by_n(O.decide(name, ser[name], e['pages'])) == {'3': '2014', '14': '2018'}
    more = ser[name] + vols('Konosuba, Vol. {}', AU['kono'], [(40, 2027)]); assert O.due(name, more) == 0  # a volume is missing: monthly
    e['ts'] -= 31 * 86400; assert O.due(name, more) == 2 and O.due(name, ser[name]) == 0
    ans.append(Ans({'batchcomplete': True, 'query': {'pages': [{'title': 'List of KonoSuba volumes', 'revisions': [{'slots': {'main': {'content': 'being rewritten'}}}]}]}}))
    O.refresh({name: more}); assert by_n(O.decide(name, ser[name], e['pages'])) == {'3': '2014', '14': '2018'}  # the known list stays


def test_no_answer_is_not_none(store):
    calls, ans = store; ser = {'Nowhere': vols('Nowhere, Vol. {}', ['N'], [(1, 2020)])}
    for a in (Ans(code=429, head={'Retry-After': '90000'}), Ans({'error': {'code': 'maxlag'}}), Ans({'query': {'pages': []}}), Ans(code=503)):
        ans.append(a); O.DATA['next'] = 0; t = time.time(); assert O.refresh(ser) == 1
        assert 'ts' not in O.DATA['series']['nowhere'] and O.DATA['next'] >= t + (90000 if a.status_code == 429 else 3600) - 1 and O.refresh(ser) == 0
    ans.append(Ans({'batchcomplete': True})); O.DATA['next'] = 0; O.refresh(ser)
    e = O.DATA['series']['nowhere']; assert e['pages'] == [] and e['ts'] and O.due('Nowhere', ser['Nowhere']) == 0  # answered: there is none
    e['ts'] -= 91 * 86400; assert O.due('Nowhere', ser['Nowhere']) == 2


# ---------------------------------------------------------------- the pass and the other year steps
@pytest.fixture
def stock(monkeypatch, store):
    n = 'The Rising of the Shield Hero'; its = {}; wr = []
    for lib, x in (('aud', 'a'), ('ebk', 'e')):
        for v, y in ((13, 2020 if x == 'a' else 2018), (14, 2025 if x == 'a' else 2016), (15, 2025)):
            its[f'{x}{v}'] = {'id': f'{x}{v}', 'path': f'/{x}{v}', '_l': lib, 'media': {'duration': 9 if x == 'a' else None, 'tags': [], 'metadata': {'title': f'{n}, Volume {v}', 'seriesName': f'Rising of the Shield Hero #{v}',
                             'publishedYear': str(y), 'genres': ['Light Novel'], 'authorName': 'Aneko Yusagi', 'authors': [{'name': 'Aneko Yusagi'}], 'language': 'English'}}}
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(E, 'full', lambda i: its[i]); monkeypatch.setattr(E, 'items', lambda l: [i for i in its.values() if i['_l'] == l]); monkeypatch.setattr(E, 'lib_series_names732', lambda l: set())
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'HC_CACHE', {}); monkeypatch.setattr(A, 'RESULTS', {}); monkeypatch.setattr(A, 'user_year666', lambda *a: False)
    monkeypatch.setattr(A, 'journal_last', lambda *a: None); monkeypatch.setattr(A, '_UNDONE_VAL', {}); monkeypatch.setattr(A, 'DRY_RUN', True)
    monkeypatch.setattr(A, 'journal_change', lambda iid, key, t, f, old, new, src, extra=None: (wr.append((iid, old, new, src)), its[iid]['media']['metadata'].update({f: new})))
    store[1].append(answer('The Rising of the Shield Hero', 'List of The Rising of the Shield Hero volumes'))
    return its, wr, lambda: (wr.clear(), E.origin_task851(['aud', 'ebk'], False), list(wr))[2]


def test_pass_audio_and_ebook_then_nothing(stock):
    its, wr, run = stock
    assert {(i, n) for i, _, n, s in run()} == {('a13', '2015'), ('e13', '2015'), ('a14', '2016'), ('a15', '2016'), ('e15', '2016')} and {w[3] for w in wr} == {'year_origin851'}
    assert run() == []                                                                             # second run: no change
    y = {i: x['media']['metadata']['publishedYear'] for i, x in its.items()}; assert all(y['a' + v] == y['e' + v] for v in ('13', '14', '15'))


def test_wins_over_the_later_year_steps(stock, monkeypatch):
    its, wr, run = stock; run(); wr.clear(); m = its['a14']['media']['metadata']
    for src in ('book_year', 'year_wikidata', 'year_hc_ol', 'year_hc767', 'ebook_twin725', 'audible_meta'):
        assert A.abs_update('a14', 'aud_a14', m['title'], {'publishedYear': '2019'}, dict(m), src) is False
    assert A.abs_update('a14', 'aud_a14', m['title'], {'publishedYear': '2019', 'publisher': 'P'}, dict(m), 'audible_meta') and [w[2] for w in wr] == ['P']
    monkeypatch.setattr(A.YS, 'ENABLED', True); monkeypatch.setattr(A.YS, 'lookup', lambda *a, **k: pytest.fail('asked')); wr.clear()
    assert A.year690('a14', 'aud_a14', m['title'], dict(m), set(), [m['title']], ['Aneko Yusagi'], None, 2019, True) and not wr
    assert A.year690('a14', 'aud_a14', m['title'], dict(m, publishedYear='2025'), set(), [m['title']], ['Aneko Yusagi'], None, 2019, True) and wr[0][2:] == ('2016', 'year_origin851')
    wr.clear(); em = its['e14']['media']['metadata']; monkeypatch.setattr(E, 'twin_year766', lambda *a: ('2019', 'ebook_twin725', 'twin'))
    assert E.year_step766('e14', 'ebk_e14', dict(em), set(), '/e14') and not wr
    assert A.origin_year851('aud_a14', 'Another Book') is None                                     # the entry holds another book now


def test_locks_manual_undo_win(stock, monkeypatch):
    its, wr, run = stock
    its['a13']['media']['tags'] = ['lock_year']; its['e13']['media']['tags'] = ['lock_all']
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {'aud_a14': {'publishedYear': '2025'}}); monkeypatch.setattr(A, '_UNDONE_VAL', {('aud_a15', 'publishedYear'): {'2016'}})
    assert [w[0] for w in run()] == ['e15']
    m = its['a14']['media']['metadata']; assert A.abs_update('a14', 'aud_a14', m['title'], {'publishedYear': '2025'}, dict(m), 'manual')
    monkeypatch.setattr(A, 'user_year666', lambda k, c, o=False: k == 'ebk_e15'); assert A.origin_year851('ebk_e15', its['e15']['media']['metadata']['title'], '2016') is None


def test_source_outage_changes_nothing(stock, store):
    its, wr, run = stock; store[1][:] = [Ans(code=429)]
    assert run() == [] and O.DATA['years'] == {} and run() == [] and len(store[0]) == 1            # not asked again right away


def test_optional_source_and_image():
    import net_guard as G
    assert 'en.wikipedia.org' in G.OPTIONAL and 'year_origin.py' in open(os.path.join(os.path.dirname(O.__file__), 'Dockerfile')).read()


# ---------------------------------------------------------------- review of package 21
def test_damaged_file_is_kept_and_wrong_kinds_ignored(tmp_path):
    p = tmp_path / O.FILE; p.write_text('{"series": {"a": {"ts": 1'); O.load(str(tmp_path))
    assert O.DATA == {'series': {}, 'years': {}, 'next': 0} and (tmp_path / (O.FILE + '.damaged')).exists()
    p.write_text('{"series": [1], "years": {"k": "2014"}, "next": "x"}'); O.load(str(tmp_path)); assert O.DATA == {'series': {}, 'years': {}, 'next': 0}
    O.load(str(tmp_path / 'none'))


def test_two_processes_keep_both_answers(tmp_path):
    p = tmp_path / O.FILE; p.write_text('{"series": {}, "years": {}, "next": 0}'); O.load(str(tmp_path))
    O.DATA['series']['mine'] = {'ts': 5, 'pages': []}; O._DIRTY[0] = True
    p.write_text('{"series": {"other": {"ts": 7, "pages": []}, "mine": {"ts": 3}}, "years": {}, "next": 99}'); O.save(); O.load(str(tmp_path))
    assert {k: v['ts'] for k, v in O.DATA['series'].items()} == {'mine': 5, 'other': 7} and O.DATA['next'] == 99 and [x.name for x in tmp_path.iterdir()] == [O.FILE]
    O.load(str(tmp_path / 'none'))


def test_unreadable_article_does_not_stop_the_step(store, monkeypatch):
    calls, ans = store; ans.append(answer('KonoSuba')); monkeypatch.setattr(O, 'parse', lambda *a: 1 / 0)
    assert O.refresh({'KonoSuba': vols('Konosuba, Vol. {}', AU['kono'], [(3, 2017)])}) == 1 and 'ts' not in O.DATA['series']['konosuba']


def test_your_year_from_the_book_page_or_in_abs_stays(stock, monkeypatch):
    its, wr, run = stock; run(); t = its['a14']['media']['metadata']['title']; j = {}
    monkeypatch.setattr(A, 'journal_last', lambda k, f: j)
    y = lambda cur, **e: (j.clear(), j.update(e), A.origin_year851('aud_a14', t, cur))[2]
    assert y('2025', source='applied:book-20261222-1', old='2016', new='2025') is None
    assert y('2024', source='year_origin851', old='2025', new='2016') is None                       # changed in ABS after our write
    assert y('2025', source='year_origin851', old='2025', new='2016') == '2016'                     # an ABS rescan put the old value back
    assert y('2025', source='book_year', old='2016', new='2025') == '2016' == y('', source='x')
