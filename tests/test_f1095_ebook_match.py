"""F1095 (2026-12-23, 93 of 4,852 audiobooks without a Hardcover book, 68 of them with a matched e-book): the audiobook takes the Hardcover book of its e-book when its OWN
values prove it. The books are those of the library; the wrong ones ('Lichtbringer', 'Foundation', 'Black Rust', 'Sabbat War') stay out."""
import json, os, sys, tempfile
os.environ['CONFIG_DIR'] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import pytest
import abs_ratings as A
import ebook_meta as E
import ebook_match as M

AL, EL = 'LA1095', 'LE1095'


def hcb(hid, title, author, ser=None, pos=None, sub=None, year=2020, details=None, comp=False, count=50):
    cs = [{'contribution': r, 'author': {'name': n}} for n, r in (author if isinstance(author, list) else [(author, None)] if author else [])]
    return {'id': hid, 'title': title, 'subtitle': sub, 'slug': f'slug-{hid}', 'rating': 4.0, 'ratings_count': count, 'compilation': comp, 'contributions': cs, 'release_year': year,
            'editions': [{'release_date': f'{year}-01-01'}] * 3, 'cached_tags': {'Genre': [{'tag': 'Fantasy', 'count': 5}]}, 'description': 'About the book.',
            'cached_featured_series': {'position': pos, 'details': details or (str(pos) if pos is not None else None), 'series': {'name': ser}} if ser else {}}


class Hc:
    def __init__(self, *books): self.books, self.asked = {b['id']: b for b in books}, []
    def __call__(self, q, v=None):
        v = v or {}; kind = 'bulk' if '$ids' in q else 'id' if '$id:' in q else 'search' if 'search(' in q else 'editions'; self.asked.append(kind)
        if kind == 'bulk': return {'books': [json.loads(json.dumps(self.books[i])) for i in v['ids'] if i in self.books]}
        if kind == 'id': return {'books': [json.loads(json.dumps(self.books[v['id']]))] if v['id'] in self.books else []}
        return {'search': {'results': {'hits': []}}} if kind == 'search' else {'editions': []}


@pytest.fixture
def world(tmp_path, monkeypatch):
    """add(title, author, series, hc book, ...) -> key of an audiobook without a match beside its e-book with one."""
    old = E.A; E.A = A; M._IDX.clear(); snap = {}
    for n in ('HC_CACHE', 'SOURCE_STATE', 'HC_PREFETCH', 'OVERRIDES', 'HC_WRONG849', 'SIB849', 'SERIES_BOOKS', 'RESULTS'): monkeypatch.setattr(A, n, {})
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', [EL]); monkeypatch.setattr(A, 'LIBRARY_IDS', [AL])
    monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'throttle', lambda *a, **k: None); monkeypatch.setattr(A, 'BREAKER', None)
    monkeypatch.setitem(A.HC_STATE, 'disabled', None); monkeypatch.setattr(A.recorder, 'RECORD_DIR', None); monkeypatch.setattr(A.recorder, 'REPLAY_DIR', None)

    class W:
        def add(self, title, author, series, book, sub=None, e_title=None, e_series=None, lang='English', e_author=None, aud=None, st='paused', folder=None, **more):
            i = f"b{len(snap)}"; key, ek = f'{AL}_{i}', f'{EL}_e{i}'; fo = folder or f"{author}/{series.split(' #')[0] or '-'}/{title}"
            meta = {'title': title, 'subtitle': sub, 'authorName': author, 'seriesName': series, 'language': lang, 'genres': [], 'asin': 'B0' + i, 'publisher': '', 'narratorName': 'A Reader', **more}
            snap[ek] = {'p': f'/data/media/books/ebooks/{fo}', 'm': {'title': e_title or title, 'subtitle': sub, 'authorName': e_author or author, 'seriesName': e_series if e_series is not None else series, 'language': lang, 'genres': []}}
            (tmp_path / 'ebook_snapshot.json').write_text(json.dumps(snap)); M._IDX.clear()
            A.HC_CACHE[ek] = {'id': book['id'], 'slug': book['slug'], 't': book['title']}
            n_, q_ = (series.rsplit(' #', 1) + [''])[:2] if series else ('', '')
            facts = {'title_raw': title, 'authors_raw': author.split(', '), 'asin': 'B0' + i, 'meta_raw': {'language': lang.lower(), 'series': [{'name': n_, 'part': q_}] if n_ else []}} if aud is None else aud
            A.SOURCE_STATE[key] = {'aud': facts, 'audible': {'st': 'found', 'ts': '2099-01-01T00:00:00+00:00'}, 'goodreads': {'st': 'found', 'ts': '2099-01-01T00:00:00+00:00'}}
            if st: A.SOURCE_STATE[key]['hardcover'] = {'st': st, 'ts': '2099-01-01T00:00:00+00:00', 'misses': 5}
            self.meta, self.path = meta, f'/data/media/books/audiobooks/{fo} {{A Reader}}'; self.of = {**getattr(self, 'of', {}), key: (meta, self.path)}
            return key, ek

        def look(self, key, due=False, hc=None, use_cache=True):
            meta, path = self.of[key]; aud = A.SOURCE_STATE[key].get('aud'); tw = M.plan(key, meta, path, aud, due=due)
            if not due and not tw: return None, 'fresh'
            au = meta['authorName'].split(', '); ser = [(n, q) for n, q in A.split_series_name(meta['seriesName'])] if meta['seriesName'] else []
            d, s = A.get_hardcover_data(key, A.hc_target_titles(aud, meta['title'], meta['title'], meta['subtitle']), au, None, None, use_cache=use_cache, abs_series=ser, lang=meta['language'], abs_title=meta['title'], twin=tw)
            if d: A.HC_CACHE[key] = A.hc_cache_entry(key, d)
            return d, s

        def hc(self, *books): h = Hc(*books); monkeypatch.setattr(A, 'hc_query', h); return h
    yield W()
    E.A = old; M._IDX.clear()


def test_the_books_own_values_decide(world):
    """right: full match / rating only; wrong or not provable: refused."""
    good = [('Passage to Dawn', 'R.A. Salvatore', 'Legend of Drizzt #10', hcb(1, 'Passage to Dawn', 'R. A. Salvatore', 'Legacy of the Drow', 4, sub='Drizzt Efsanesi 10', year=1993), {'sub': 'Legend of Drizzt: Legacy of the Drow, Book 4'}, 'rating'),
            ('Dunes of Midnight', 'James T. Callum', 'Beastborne #7', hcb(2, 'Dunes of Midnight: Beastborne, Book 7', 'James T. Callum'), {}, 'full'),
            ('Welcome to Hell', 'C. R. Daems', 'Tasmanian Special Forces Group #1', hcb(3, 'Tasmanian SFG: Welcome to Hell', 'C.R. Daems', 'Tasmanian SFG', 1), {}, 'rating'),
            ('Hell Mode: Volume 2', 'Hamuo', 'Hell Mode #2', hcb(4, 'Hell Mode: Volume 2', 'ハム男', 'Hell Mode (Light Novel)', 2), {}, 'rating'),
            ('The Rise and Fall of the Dinosaurs', 'Steve Brusatte', '', hcb(5, 'The Rise and Fall of the Dinosaurs: A New History of a Lost World', 'Stephen Brusatte', 'The Rise and Fall ', 1), {'sub': 'A New History of a Lost World'}, 'rating'),
            ('Flight or Fright', 'Stephen King, Bev Vincent', '', hcb(6, 'Flight or Fright: 17 Turbulent Tales', [('Stephen King', 'Editor'), ('Bev Vincent', 'Editor'), ('Joe Hill', 'Author')], comp=True), {}, 'rating'),
            ('Five Ways to Forgiveness', 'Ursula K. Le Guin', 'The Hainish Cycle #9', hcb(7, 'Five Ways to Forgiveness', 'Ursula K. Le Guin', 'Hainish Cycle', 7), {}, 'full'),
            ('Dämonenblut / Nachtfeuer / Perlmond', 'Uschi Zietsch', 'Die Chroniken von Waldsee #1-3', hcb(8, 'Die Chroniken von Waldsee 1-3: Dämonenblut Nachtfeuer Perlmond: Trilogie Gesamtausgabe', 'Uschi Zietsch', 'Die Waldsee-Chroniken', 1, details='1-3', comp=True), {'lang': 'German'}, 'rating')]
    bad = [('Lichtbringer', 'Brent Weeks', 'Licht-Saga #7', hcb(21, 'The Burning White, Part 2', 'Brent Weeks', 'Lightbringer', 5.2), {'lang': 'German'}),
           ('Foundation', 'Isaac Asimov', 'Foundation #3', hcb(22, 'Foundation', 'Isaac Asimov', 'Foundation', 1), {}),
           ('Black Rust', 'Bobby Adair', 'Black Rust #2', hcb(23, 'Black Rust', 'Bobby Adair', 'Black Rust', 1), {}),
           ('Sabbat War', 'Dan Abnett', "Gaunt's Ghosts #16", hcb(24, 'Sabbat War: Whose Voice is Heard No More ', 'Dan Abnett', "Gaunt's Ghosts", None), {}),
           ('A Journey of Two Lifetimes', 'Rifujin na Magonote', 'Mushoku Tensei #28', hcb(25, 'Mushoku Tensei - A Journey of Two Lifetimes', 'Rifujin na Magonote', 'Mushoku Tensei', 26.1), {}),
           ('The Howlers Rise', 'JKSManga', 'My Werewolf System #4', hcb(26, 'The Howlers Rise: A LitRPG Progression Fantasy', 'Jack Sherwin'), {'sub': 'A LitRPG Progression Fantasy'}),
           ('Nordwärts', 'Some Author', '', hcb(27, 'Nordwärts', None), {'lang': 'German'}),
           ('The Primal Hunter 4', 'Zogarth', 'The Primal Hunter #4', hcb(28, 'The Primal Hunter (Light Novel), Vol. 4', 'Zogarth', 'The Primal Hunter (Light Novel)', 4), {})]
    h = world.hc(*[b for *_, b, _, _ in good], *[b for *_, b, _ in bad])
    for t, a, s, b, kw, how in good:
        k, ek = world.add(t, a, s, b, **kw); d, st = world.look(k); e = A.HC_CACHE.get(k) or {}
        assert st == 'found' and e['id'] == b['id'] and e['eb'] == ek, (t, st)
        assert (how == 'rating') == bool(e.get('ro')), (t, e)
        if how == 'rating':
            assert d['val'] == 4.0 and not A.hc_sure_match(d, t, [a]) and not (d['year'] or d['series'] or d['description'] or d['subtitle'] or d['contributions']) and not {'y', 'ey', 'sp', 'gva'} & set(e)
    for t, a, s, b, kw in bad:
        k, ek = world.add(t, a, s, b, **kw); d, st = world.look(k)
        assert d is None and st == 'fresh' and k not in A.HC_CACHE and A.SOURCE_STATE[k]['hc_eb'], t
    assert h.asked == ['id'] * (len(good) + len(bad))  # one request per book, no search


def test_waiting_time_one_look_and_bulk(world):
    b = hcb(1, 'Himmelsturm', 'Bernhard Hennen', 'Die Phileasson-Saga', 2); w = hcb(2, 'Black Rust', 'Bobby Adair', 'Black Rust', 1); h = world.hc(b, w)
    k, _ = world.add('Himmelsturm', 'Bernhard Hennen', 'Phileasson #2', b, lang='German'); k2, _ = world.add('Black Rust', 'Bobby Adair', 'Black Rust #2', w); k3, ek3 = world.add('Himmelsturz', 'Bernhard Hennen', 'Phileasson #3', b, lang='German')
    A.HC_CACHE.pop(ek3)
    it = lambda k: {'media': {'metadata': world.of[k][0]}, 'path': world.of[k][1]}; a, c, d = it(k), it(k2), it(k3)
    assert A.hc_ebook1095(k, a) and A.hc_ebook1095(k2, c) and not A.hc_ebook1095(k3, d) and (a['_hc_eb'], c['_hc_eb']) == (1, 2) and not a['_hc_full']  # paused for 90 days: due all the same
    A.hc_prefetch([k, k2], [1, 2]); before = dict(A.SOURCE_STATE[k2]['hardcover'])
    assert world.look(k)[1] == 'found' and world.look(k2) == (None, 'fresh') and h.asked == ['bulk']
    assert not A.hc_ebook1095(k, it(k)) and not A.hc_ebook1095(k2, it(k2)) and A.SOURCE_STATE[k2]['hardcover'] == before  # looked at once; the miss count stands
    world.of[k2][0]['subtitle'] = 'Black Rust, Book 2'  # changed since: looked at again
    assert A.hc_ebook1095(k2, it(k2))


def test_new_book_searches_itself_first(world):
    b = hcb(1, 'King of Ash', 'A. Writer', 'Ash', 1); h = world.hc(b); k, ek = world.add('King of Ash', 'A. Writer', 'Ash #1', b, st=None)
    assert not A.hc_ebook1095(k, {'media': {'metadata': world.of[k][0]}, 'path': world.of[k][1]})
    d, st = world.look(k, due=True)
    assert st == 'found' and h.asked[-1] == 'id' and h.asked.count('id') == 1 and 'search' in h.asked and A.HC_CACHE[k]['eb'] == ek
    h.asked.clear(); d, st = world.look(k, due=True); assert st == 'found' and h.asked == ['id'] and A.HC_CACHE[k]['eb'] == ek  # later: by its id, still marked


def test_no_circle(world, monkeypatch):
    """What came from the e-book proves nothing for the e-book; a changed e-book match is looked at again."""
    b, c = hcb(1, 'King of Ash', 'A. Writer', 'Ash', 1), hcb(2, 'King of Ash', 'A. Writer', 'Ash', 1); world.hc(b, c); k, ek = world.add('King of Ash', 'A. Writer', 'Ash #1', b); world.look(k)
    it = {'id': k.split('_', 1)[1], 'media': {'metadata': {**world.of[k][0], 'publishedYear': '2020'}}, 'path': world.of[k][1]}; A.RESULTS[k] = {'status': 'ok'}
    monkeypatch.setattr(E, '_AUDIO_BY750', {('__folder__', E.folder_key739(it['path'])): (AL, it)}); monkeypatch.setattr(E, 'lib_series_names732', lambda l: None)
    em = {'title': 'King of Ash', 'language': 'English', 'authors': [{'name': 'A. Writer'}], 'series': [{'name': 'Ash', 'sequence': '1'}]}
    assert E.twin_hc759(em, it['path']) is None and E.sib_index762([(AL, it)]) == {}
    E.index_hc833([(AL, it)]); assert not E._AUDIO_HC833 and not E._AUDIO_ITEM834
    own = A.HC_CACHE[k].pop('eb'); assert E.twin_hc759(em, it['path'])['id'] == 1; A.HC_CACHE[k]['eb'] = own  # an own match still does
    q = {'media': {'metadata': world.of[k][0]}, 'path': world.of[k][1]}; assert not A.hc_ebook1095(k, q)
    A.HC_CACHE[ek]['id'] = 2; assert A.hc_ebook1095(k, q)
    d, st = world.look(k); assert A.HC_CACHE[k]['id'] == 2 and A.HC_CTX['gone1095']
    snap = json.load(open(os.path.join(A.SCRIPT_DIR, 'ebook_snapshot.json'))); own = snap.pop(ek); f = os.path.join(A.SCRIPT_DIR, 'ebook_snapshot.json')
    A.HC_CACHE.pop(ek); assert A.hc_ebook1095(k, q)  # its check found the match wrong: looked at again
    json.dump(snap, open(f, 'w')); M._IDX.clear(); assert not A.hc_ebook1095(k, q)  # an e-book that is gone from the library says nothing
    snap[f'{EL}_new'] = own; json.dump(snap, open(f, 'w')); M._IDX.clear(); A.HC_CACHE[f'{EL}_new'] = {'id': 1, 'slug': 's'}; assert A.hc_ebook1095(k, q)  # replaced by a file with another match
    A.HC_CACHE[f'{EL}_new']['id'] = 2; assert not A.hc_ebook1095(k, q)
    world.of[k][0]['title'] = 'Queen of Dust'; A.SOURCE_STATE[k]['aud']['title_raw'] = 'Queen of Dust'
    assert world.look(k, due=True)[0] is None and k not in A.HC_CACHE  # the entry has to fit the book of today


def test_pairing(world):
    b = hcb(1, 'King of Ash', 'A. Writer', 'Ash', 1); world.hc(b); cand = lambda k: M.candidate(k, M._meta(AL, world.of[k][0]), world.of[k][1])
    M._bind(); ok, ek = world.add('King of Ash', 'A. Writer', 'Ash #1', b); assert cand(ok) == (1, ek)
    for kw in ({'e_title': 'Queen of Dust'}, {'e_author': 'B. Other'}, {'e_series': 'Ash #2'}, {'e_series': 'The Ash Series #2'}, {'e_title': 'King of Ash: The Complete Trilogy'}, {'publisher': 'GraphicAudio'}, {'narratorName': 'John Moffatt, Full Cast'}):
        k, _ = world.add('King of Ash', 'A. Writer', 'Ash #1', b, folder=f"A. Writer/Ash/{len(world.of)} - King of Ash", **kw); assert cand(k) is None, kw
    k, ek = world.add('Sea of Ash', 'A. Writer', 'Ash #3', b); A.HC_WRONG849[ek] = {'1': {}}; assert cand(k) is None
    A.OVERRIDES[ok] = {'hardcover': 'https://hardcover.app/books/x'}; assert M.plan(ok, *world.of[ok], due=True) is None  # your own link


def test_nothing_in_recordings_or_without_ebooks(world, monkeypatch):
    b = hcb(1, 'King of Ash', 'A. Writer', 'Ash', 1); k, _ = world.add('King of Ash', 'A. Writer', 'Ash #1', b); M._bind(); assert M.plan(k, *world.of[k], due=True)['c']
    monkeypatch.setattr(A.recorder, 'REPLAY_DIR', '/x'); assert M.plan(k, *world.of[k], due=True) is None
    monkeypatch.setattr(A.recorder, 'REPLAY_DIR', None); monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', []); assert M.plan(k, *world.of[k], due=True) is None
    assert 'ebook_match.py' in open(os.path.join(os.path.dirname(__file__), '..', 'Dockerfile')).read()


def test_queue(world, monkeypatch):
    """The real queue: only the one source, the full pass for a book without a kept Audible product; everything else up to date."""
    b, c = hcb(1, 'King of Ash', 'A. Writer', 'Ash', 1), hcb(2, 'Queen of Dust', 'A. Writer', 'Ash', 2); world.hc(b, c)
    k, _ = world.add('King of Ash', 'A. Writer', 'Ash #1', b); k2, _ = world.add('Queen of Dust', 'A. Writer', 'Ash #2', c, aud={}); now = A.datetime.now(A.timezone.utc).isoformat()
    its = [{'id': x.split('_', 1)[1], 'path': world.of[x][1], 'relPath': 'x', 'updatedAt': 0, 'addedAt': 0, 'media': {'metadata': world.of[x][0], 'tags': []}} for x in (k, k2)]

    class S:
        def get(self, *a, **kw):
            r = type('R', (), {})(); r.status_code = 200; r.text = json.dumps({'results': its}); r.content = r.text.encode(); r.json = lambda: json.loads(r.text); return r
    monkeypatch.setattr(A, 'abs_session', S()); monkeypatch.setattr(A, 'watch_changes', lambda *a: None); monkeypatch.setattr(A, 'block_lost', lambda *a: False); monkeypatch.setattr(A, 'DRY_RUN', True)
    q = {x['id']: x for x in A.build_queue(AL, {k: now, k2: now}, {})}
    assert q[k.split('_', 1)[1]]['_rating_only'] == ['hardcover'] and q[k2.split('_', 1)[1]]['_recheck'] and not q[k2.split('_', 1)[1]].get('_rating_only')


# --- review 2026-12-23 ---
def _ro(world, title='Passage to Dawn'):
    b = hcb(1, title, 'R. A. Salvatore', 'Legacy of the Drow', 4, sub='Drizzt Efsanesi 10', year=1993); h = world.hc(b); k, ek = world.add(title, 'R.A. Salvatore', 'Legend of Drizzt #10', b, sub='Legend of Drizzt: Legacy of the Drow, Book 4'); d, _ = world.look(k)
    assert d['rate1095'] and A.HC_CACHE[k]['ro']; return k, ek, b, d, h


def test_a_rating_only_entry_gives_no_fact(world):
    """'ro' keeps the id, and by the id everything can be found again: the bulk answer, the e-book's entry, the kept answers."""
    k, ek, b, d, _ = _ro(world); A.HC_PREFETCH[1] = b; A.HC_CACHE[ek].update(y=1993, ey=[1993] * 5, sp=['legacy of the drow', 4.0])
    assert A.hc_facts(k) == {} and A.hc_facts(ek)['id'] == 1 and A.hc_facts('nobody') == {}
    A.note849({1: b}); assert set(A.HC_CACHE[k]) == {'id', 'slug', 'eb', 'ro'} and A.HC_CACHE[ek]['t'] == 'Passage to Dawn'
    assert A.place849(A.HC_CACHE[k], {}) == {}
    A._EY840.clear(); a = A.eds840(k, 'Passage to Dawn', [], 'English'); A._EY840.clear(); assert not (a or {}).get('years') and not (a or {}).get('ey')
    assert A.compare_view('Passage to Dawn', ['R.A. Salvatore'], {'series': []}, None, None, d)['Titel'][2] == ''


def test_an_earlier_full_entry_does_not_shine_through(world):
    k, ek, b, d, _ = _ro(world); A.HC_CACHE[k] = {'id': 1, 'slug': 'slug-1', 't': 'Passage to Dawn', 'sp': ['legacy of the drow', 4.0], 'y': 1993, 'ey': [1993], 'gv': {'Fantasy': 5}, 'gva': [['Fantasy', 5]]}
    assert A.hc_cache_entry(k, d) == {'id': 1, 'slug': 'slug-1', 'eb': ek, 'ro': 1}


def test_a_book_proved_another_one_does_not_come_back_through_the_ebook(world):
    b = hcb(1, 'King of Ash', 'A. Writer', 'Ash', 1); h = world.hc(b); k, ek = world.add('King of Ash', 'A. Writer', 'Ash #1', b); M._bind(); tw = M.plan(k, *world.of[k], due=True)
    A.HC_CTX['kin'] = {1}; A.LOOKUP_HITS['hardcover'] = 0
    assert M.take(k, tw, ['King of Ash'], ['A. Writer'], []) is None and h.asked == [] and A.SOURCE_STATE[k]['hc_eb']


def test_an_outage_is_not_not_found(world, monkeypatch):
    b = hcb(1, 'King of Ash', 'A. Writer', 'Ash', 1); h = world.hc(b); k, ek = world.add('King of Ash', 'A. Writer', 'Ash #1', b, st=None)
    monkeypatch.setattr(A, 'hc_query', lambda q, v=None: None if 'search(' in q else h(q, v))
    assert world.look(k, due=True)[0] is None and k not in A.HC_CACHE and 'hc_eb' not in A.SOURCE_STATE[k]
    k2, _ = world.add('Queen of Ash', 'A. Writer', 'Ash #2', hcb(2, 'Queen of Ash', 'A. Writer', 'Ash', 2)); monkeypatch.setattr(A, 'hc_query', lambda q, v=None: None)
    assert world.look(k2) == (None, 'fresh') and 'hc_eb' not in A.SOURCE_STATE[k2]  # no answer to the id: asked again
    monkeypatch.setattr(A, 'hc_query', h); assert world.look(k, due=True)[1] == 'found'


def test_a_refusal_holds_for_the_listing_and_the_full_item(world):
    """The queue sees joined names, the pass lists: another text would make the book due every day."""
    b = hcb(1, 'King of Ash', 'A. Writer', 'Ash', 1); world.hc(b); world.add('King of Ash', 'A. Writer', 'Ash #1', b); M._bind()
    for au, ser in ((['A. Writer', 'B. Other'], [('Star Wars', None), ('Star Wars: X', '3')]), (['Martin Luther King, Jr.'], [('Ash', '1.5')]), ([], []), (['A. Writer'], [('Ash', '')])):
        full = {'title': 'T', 'subtitle': None, 'authors': [{'id': '1', 'name': a} for a in au], 'series': [{'id': '2', 'name': n, 'sequence': q} for n, q in ser]}
        listing = {'title': 'T', 'subtitle': '', 'authorName': ', '.join(au), 'seriesName': ', '.join(f'{n} #{q}' if q else n for n, q in ser)}
        assert M._sig((1, 'e'), M._meta(AL, full)) == M._sig((1, 'e'), M._meta(AL, listing)), (au, ser)


def test_no_search_when_only_the_ebook_was_due_and_it_is_no_candidate(world, monkeypatch):
    b = hcb(1, 'King of Ash', 'A. Writer', 'Ash', 1); h = world.hc(b); k, ek = world.add('King of Ash', 'A. Writer', 'Ash #1', b); meta, path = world.of[k]
    it = {'id': k.split('_', 1)[1], '_lib': AL, 'path': path, 'media': {'metadata': meta, 'tags': []}}; assert A.hc_ebook1095(k, it) and it['_hc_tw']; it['_rating_only'] = ['hardcover']
    full = {**it, 'libraryId': AL, 'media': {'tags': [], 'metadata': {**meta, 'authors': [{'name': 'A. Writer'}], 'series': [{'name': 'Ash', 'sequence': '2'}], 'narrators': []}}}  # changed since the listing

    class S:
        def get(self, *a, **kw): r = type('R', (), {})(); r.status_code = 200; r.json = lambda: json.loads(json.dumps(full)); return r
    monkeypatch.setattr(A, 'abs_session', S()); before = dict(A.SOURCE_STATE[k]['hardcover'])
    A.rating_only_pass(it, k, 0, 1); assert h.asked == [] and A.SOURCE_STATE[k]['hardcover'] == before and k not in A.HC_CACHE


def test_an_error_in_the_pairing_leaves_the_own_lookup_alone(world, monkeypatch):
    b = hcb(1, 'King of Ash', 'A. Writer', 'Ash', 1); k, _ = world.add('King of Ash', 'A. Writer', 'Ash #1', b); monkeypatch.setattr(M, 'candidate', lambda *a: 1 / 0)
    assert M.plan(k, *world.of[k], due=True) is None


def test_the_title_of_a_translation_is_checked(world):
    """A cached id waives Audible's title for a book that is not English; an id from the e-book was never checked: only when Hardcover's title is exactly ours."""
    b = hcb(1, 'Himmelsturm', 'Bernhard Hennen', 'Die Phileasson-Saga', 2); world.hc(b); a = lambda t: {'title_raw': t, 'authors_raw': ['Bernhard Hennen'], 'asin': 'B0b0', 'meta_raw': {'language': 'german', 'series': []}}
    k, _ = world.add('Himmelsturm', 'Bernhard Hennen', 'Phileasson #2', b, lang='German', aud=a('Das Lied von Tod und Eis: Die Phileasson-Saga 2')); assert world.look(k)[1] == 'found'
    seen = []; real = A.hc_audible_crosscheck
    A.hc_audible_crosscheck = lambda h, u: (seen.append(h['source']), real(h, u))[1]
    try: M.fits(k, M._meta(AL, {**world.of[k][0], 'title': 'Himmelsturm Zwei'}), a('Himmelsturm Zwei'), b, ['Himmelsturm'], ['Bernhard Hennen'], [])
    finally: A.hc_audible_crosscheck = real
    assert seen[0] == 'search'
