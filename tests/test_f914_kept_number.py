"""F914: the e-book keeps its volume number while a fresh audiobook has none yet."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abs_ratings as A
import ebook_meta as E
import test_f842_order_only as f842
E.A = A


def test_f914():
    eb = {'title': 'Starfighters of Adumar', 'series': [{'name': 'Star Wars Legends', 'sequence': None}, {'name': 'Star Wars Legends: X-Wing', 'sequence': '9'}]}
    ab = {'title': 'Starfighters of Adumar', 'series': [{'name': 'Star Wars Legends: X-Wing', 'sequence': None}, {'name': 'Star Wars Legends', 'sequence': None}]}
    now = lambda d: {'addedAt': (time.time() - d * 86400) * 1000}
    go = lambda a, it: E.ebook_updates(eb, a, 'k', {}, None, it)[0].get('series')
    assert {s['name']: s['sequence'] for s in go(ab, now(0.1)) or eb['series']} == {'Star Wars Legends: X-Wing': '9', 'Star Wars Legends': None}
    assert {s['name']: s['sequence'] for s in go(ab, now(5))}['Star Wars Legends: X-Wing'] is None  # an older audiobook decides
    two = dict(ab, series=[{'name': 'Star Wars Legends: X-Wing', 'sequence': '2'}])
    assert go(two, now(0.1))[0]['sequence'] == '2'  # its own number wins
    um = E.kept_numbers914([{'name': 'Star Wars Legends', 'sequence': None}], [{'name': 'Star Wars Legends', 'sequence': '4'}], now(0))
    assert um[0]['sequence'] is None and E.kept_numbers914(ab['series'], eb['series'], None) == ab['series']


NOW = lambda d=0: {'addedAt': (time.time() - d * 86400) * 1000}
S = lambda *a: [{'name': n, 'sequence': q} for n, q in a]
N = lambda se: {s['name']: s['sequence'] for s in se}


def test_f914_the_same_series_only():
    """'Riyria Universe' and 'The Riyria Chronicles' share their key: the number stays with its own series."""
    keep = lambda se, eb: N(E.kept_numbers914(se, eb, NOW()))
    U, C = 'Riyria Universe', 'The Riyria Chronicles'
    assert keep(S((U, None)), S((C, '3'))) == {U: None}
    assert keep(S((U, None), (C, None)), S((C, '3'))) == {U: None, C: '3'}
    assert keep(S((U, None), (C, '3')), S((C, '3'))) == {U: None, C: '3'}
    assert keep(S(('Discworld', None), ('Discworld: Witches', None)), S(('Discworld', '23'), ('Discworld: Witches', '6'))) == {'Discworld': '23', 'Discworld: Witches': '6'}
    assert keep(S(('Threshold', None)), S(('Threshold Universe', '2'))) == {'Threshold': '2'}  # another spelling of the one series


class World:
    """One audiobook and the e-book in the same folder; the steps in the order of a run."""
    def __init__(self, mp, title, author, series, audio, ebook, folder, days=0.0):
        self.mp, self.days, self.log, self.journal = mp, days, [], {}
        mk = lambda i, root, ser: {'id': i, 'path': f'/b/{root}/{author}/{folder}', 'media': {'tags': [], 'metadata': {'title': title, 'authorName': author, 'authors': [{'name': author}], 'language': 'English', 'series': S((series, ser))}}}
        self.a, self.e = mk('a1', 'audiobooks', audio), mk('e1', 'ebooks', ebook)
        mp.setattr(E, 'A', A); mp.setattr(E, 'full', lambda i: json.loads(json.dumps(self.a if i == 'a1' else self.e)))
        for n in ('USER_DROPS', 'MANUAL_FIELDS', 'OVERRIDES', 'SERIES_ALIASES', 'USER_ALIAS870', 'HC_CACHE'): mp.setattr(A, n, {})
        mp.setattr(A, 'LIB_SERIES_NAMES', {'L': {series.lower()}, 'B': {series.lower()}}); mp.setattr(A, 'RESULTS', {'L_a1': {'status': 'ok'}})
        mp.setattr(E, 'hc_twin834', lambda k, m: None); mp.setattr(E, 'review758', lambda *a, **k: None); mp.setattr(A, 'abs_update', self.update)

    def update(self, i, key, t, up, old, src, *a, **k):
        m = (self.a if i == 'a1' else self.e)['media']['metadata']
        if 'series' in up:
            self.log.append((src, m['series'][0]['sequence'], up['series'][0]['sequence'])); m['series'] = up['series']
        return True

    def run(self, audio=None):
        for it in (self.a, self.e):
            m = it['media']['metadata']; m['seriesName'] = ', '.join(s['name'] + (f" #{s['sequence']}" if s['sequence'] else '') for s in m['series'])
        self.a.update(NOW(self.days)); self.log = []; au = ('L', self.a); by = {('__folder__', E.folder_key739(self.a['path'])): au}
        self.mp.setattr(E, '_AUDIO_BY750', by); idx = E.audio_series_index732([au])
        E.fields_step733('B', self.e, False, {}); E.twin_step('B', self.e, {}, by, {}, {}, False, {})
        E.series_step732('B', self.e, {'idx': idx, 'eb_counts': {}, 'by_title': by, 'only': ()}, False, {})
        if audio: self.a['media']['metadata']['series'][0]['sequence'] = audio  # number_pass859 at the end of the run
        self.a['media']['metadata']['seriesName'] = ', '.join(s['name'] + (f" #{s['sequence']}" if s['sequence'] else '') for s in self.a['media']['metadata']['series'])
        E.series_pass858([('B', self.e)], [au], {'idx': idx, 'eb_counts': {}, 'by_title': by, 'only': ()}, False, {})
        return self.log, self.e['media']['metadata']['series'][0]['sequence']


GEO = ('The Future of Geography', 'Tim Marshall', 'Politics of Place')


def test_f914_runs_the_number_comes_in_run_two(monkeypatch):
    w = World(monkeypatch, *GEO, None, '5', 'Politics of Place/05 - The Future of Geography')
    assert w.run() == ([], '5') and w.run(audio='5') == ([], '5') and w.run() == ([], '5')
    w.days = 3; assert w.run() == ([], '5')


def test_f914_runs_the_number_never_comes(monkeypatch):
    w = World(monkeypatch, *GEO, None, '5', 'Politics of Place/05 - The Future of Geography')
    assert w.run() == ([], '5') and w.run() == ([], '5')
    w.days = 2.1; assert w.run() == ([('ebook_twin725', '5', None)], None)  # one change
    assert w.run() == ([], None) and w.run() == ([], None)


def test_f914_a_wrong_number_gives_way_to_the_audiobooks(monkeypatch):
    w = World(monkeypatch, *GEO, None, '4', 'Politics of Place/05 - The Future of Geography')
    assert w.run()[1] == '5' and w.run(audio='5') == ([], '5')


def test_f914_deliberately_unnumbered_stays_when_imported_again(monkeypatch):
    """'01 - The Goblin Emperor', '01 - The Splintered Sun': the folder's number was written to the e-book for two days."""
    for t, a, s in (('The Goblin Emperor', 'Katherine Addison', 'The Chronicles of Osreth'), ('The Splintered Sun', 'Tad Williams', 'Osten Ard')):
        w = World(monkeypatch, t, a, s, None, None, f'{s}/01 - {t}')
        for w.days in (0, 1, 3, 4): assert w.run() == ([], None), (t, w.days)


def test_f914_folder_number_does_not_bring_back_what_the_twin_took_off(monkeypatch):
    sent = []; P = 'Politics of Place'; none, five = S((P, None)), S((P, '5'))
    def go(last, src='folder_number'):
        sent.clear(); monkeypatch.setattr(A, 'journal_last', lambda k, f: last if f == 'series' else None)
        return f842._run(monkeypatch, {'series': five}, {'series': none}, src, last)
    twin = {'source': 'ebook_twin725', 'old': five, 'new': none}
    assert go(twin) == (False, [])
    assert go(None)[1] and go({**twin, 'source': 'ratings'})[1] and go(twin, 'ebook_series732')[1]
    assert go({'source': 'ebook_twin725', 'old': S(('Other', '5')), 'new': none})[1]
