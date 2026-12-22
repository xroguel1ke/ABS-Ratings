"""F849: a book never carries the Hardcover match (rating line, year, ISBN ...) of another volume of its series."""
import json, os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E

URL = 'https://hardcover.app/books/'


def _it(i, title, series, lang='German', path=None, **md):
    ser = [{'name': n, 'sequence': q} for n, q in series]
    return {'id': i, 'path': path or f'/x/{i}', 'media': {'tags': [], 'metadata': dict({'title': title, 'authorName': 'A B', 'language': lang, 'genres': [], 'description': '',
            'seriesName': ', '.join(f'{n} #{q}' for n, q in series), 'series': ser}, **md)}}


def _e(i, title, series=None, pos=None): return {'id': i, 'slug': title.lower().replace(' ', '-'), 't': title, **({'sp': [series, pos]} if series else {})}


@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(E, 'lib_series_names732', lambda l: None)
    for n in ('HC_CACHE', 'HC_WRONG849', 'SIB849', 'SERIES_BOOKS', 'OVERRIDES', 'MANUAL_FIELDS', 'SOURCE_STATE', 'RESULTS', 'HC_PREFETCH'): monkeypatch.setattr(A, n, {})
    for n in ('HC_CACHE_FILE', 'HC_WRONG849_FILE', 'RECHECK_FILE', 'SOURCE_STATE_FILE', 'CHANGES_FILE'): monkeypatch.setattr(A, n, str(tmp_path / n))
    monkeypatch.setattr(A, 'RATING_LINKS', True); monkeypatch.setattr(A, '_undone_ids', lambda: set()); monkeypatch.setattr(A, 'user_year666', lambda *a: False); monkeypatch.setattr(E, '_HC_POP760', set())
    monkeypatch.setattr(A, 'hc_query', lambda *a, **k: pytest.fail('a Hardcover request'))
    class X:
        writes = []
        def run(self, audio, ebooks=(), hc=None, dry=False, journal=()):
            if hc is not None: A.HC_CACHE.clear(); A.HC_CACHE.update(hc)
            if journal: open(A.CHANGES_FILE, 'w', encoding='utf-8').write('\n'.join(json.dumps(dict({'run': 'r', 'item': j['key'][2:], 'dry_run': False}, **j)) for j in journal))
            its = {i['id']: i for i in [*audio, *ebooks]}; self.writes = []; self.state = {}
            monkeypatch.setattr(E, 'full', lambda i: its[i])
            monkeypatch.setattr(A, 'abs_update', lambda i, k, t, u, o, s, **kw: (self.writes.append((i, u)), None if dry else its[i]['media']['metadata'].update(u), True)[2])
            self.st = {}; self.again = E.sibling_pass849([('E', x) for x in ebooks], [('L', x) for x in audio], self.state, dry, self.st)
            return {k[2:] for k in (hc or {}) if k not in A.HC_CACHE}
    return X()


SAGA = 'Die Henkerstochter-Saga'
FOUND = [_it('f', 'Foundation', [('Foundation', '3')], 'English'), _it('s', 'Second Foundation', [('Foundation', '5')], 'English')]
FOUND_HC = {'L_f': _e(9, 'Second Foundation', 'foundation', 3.0), 'L_s': _e(9, 'Second Foundation', 'foundation', 3.0)}
HP = [_it(f'h{n}', t, [('HP Beck', str(n))]) for n, t in ((1, 'Harry Potter und der Stein der Weisen'), (3, 'Harry Potter und der Gefangene von Askaban'), (4, 'Harry Potter und der Feuerkelch'))]
STONE = "Harry Potter and the Philosopher's Stone"
HP_HC = {'L_h1': _e(1, STONE, 'harry potter', 1.0), 'L_h3': _e(1, STONE, 'harry potter', 1.0), 'L_h4': _e(4, 'Harry Potter and the Goblet of Fire', 'harry potter', 4.0)}


def test_wrong_ones_go(env):
    assert env.run(FOUND, hc=dict(FOUND_HC)) == {'f'}
    assert env.run(FOUND, hc={'L_f': {'id': 9, 'slug': 'second-foundation'}, 'L_s': {'id': 9, 'slug': 'second-foundation'}}) == {'f'}     # an old entry: only the slug
    assert env.run(HP, hc=dict(HP_HC)) == {'h3'}
    hk = [_it('b2', 'Die Henkerstochter und der schwarze Mönch', [(SAGA, '2')]), _it('b9', 'Die Henkerstochter und die Schwarze Madonna', [(SAGA, '9')])]
    assert env.run(hk, hc={'L_b2': {'id': 5, 'slug': 'die-henkerstochter-und-der-schwarze-monch'}, 'L_b9': {'id': 5, 'slug': 'die-henkerstochter-und-der-schwarze-monch'}}) == {'b9'}


def test_place_from_the_other_edition(env):
    """No stored position: the English volumes with exactly Hardcover's title tell where the book stands - also that a split translation is shifted."""
    en = lambda ser, *v: [_it(f'e{n}', t, [(ser, str(n))], 'English') for n, t in v]
    slug = lambda hc: {k: {'id': e['id'], 'slug': e['slug'].replace("'", '')} for k, e in hc.items()}
    hc = slug(HP_HC); assert env.run(HP, hc=dict(hc)) == set()                                                    # nothing known: nothing done
    hc.update({'L_e1': dict(hc['L_h1']), 'L_e4': dict(hc['L_h4'])}); assert env.run(HP + en('HP Fry', (1, STONE), (4, 'Harry Potter and the Goblet of Fire')), hc=hc) == {'h3'}
    li = [_it('l3', 'Sphären der Macht', [('Licht-Saga', '3')]), _it('l4', 'Schattenblender', [('Licht-Saga', '4')]), _it('l5', 'Düsterer Ruhm', [('Licht-Saga', '5')])]
    hc = {'L_l3': {'id': 3, 'slug': 'the-broken-eye'}, 'L_l4': {'id': 3, 'slug': 'the-broken-eye'}, 'L_l5': {'id': 4, 'slug': 'the-blood-mirror'}, 'L_e3': {'id': 3, 'slug': 'the-broken-eye'}, 'L_e4': {'id': 4, 'slug': 'the-blood-mirror'}}
    assert env.run(li + en('Lightbringer', (3, 'The Broken Eye'), (4, 'The Blood Mirror')), hc=hc) == set()


def test_right_ones_stay(env):
    li = [_it('l3', 'Sphären der Macht', [('Licht-Saga', '3')]), _it('l4', 'Schattenblender', [('Licht-Saga', '4')]), _it('l5', 'Düsterer Ruhm', [('Licht-Saga', '5')])]
    eye = _e(3, 'The Broken Eye', 'lightbringer', 3.0)
    assert env.run(li, hc={'L_l3': eye, 'L_l4': dict(eye), 'L_l5': _e(4, 'The Blood Mirror', 'lightbringer', 4.0)}) == set()     # split in two: all later ones are shifted
    assert env.run(li[:2], hc={'L_l3': eye, 'L_l4': dict(eye)}) == set()                                             # no later volume: no proof
    kk = [_it('k1', 'Die Furcht des Weisen 1', [('KK', '2.1')]), _it('k2', 'Die Furcht des Weisen 2', [('KK', '2.2')]), _it('k3', 'Doors of Stone', [('KK', '3')])]
    fear = _e(2, "The Wise Man's Fear", 'kk', 2.0)
    assert env.run(kk, hc={'L_k1': fear, 'L_k2': dict(fear), 'L_k3': _e(7, 'Doors', 'kk', 3.0)}) == set()
    sw = [_it('s1', 'A Storm of Swords', [('Ice', '3')], 'English'), _it('s2', 'A Storm of Swords, Part 2', [('Ice', '4')], 'English'), _it('s3', 'A Feast for Crows', [('Ice', '5')], 'English')]
    st = _e(6, 'A Storm of Swords', 'ice', 3.0); assert env.run(sw, hc={'L_s1': st, 'L_s2': dict(st), 'L_s3': _e(8, 'A Feast for Crows', 'ice', 4.0)}) == set()
    mm = [_it('m0', 'Mountain Man Prequel', [('Mountain Man', '0')], 'English'), _it('m4', 'Mountain Man Prequel', [('Mountain Man', '0.4')], 'English')]
    pre = _e(4, 'Mountain Man Prequel', 'mountain man', 0.4); assert env.run(mm, hc={'L_m0': pre, 'L_m4': dict(pre)}) == set()           # one book twice
    ed = [_it('x1', 'Harry Potter und der Stein der Weisen', [('HP Beck', '1')]), _it('x2', STONE, [('HP Fry', '1')], 'English'), _it('x3', 'Something', [('Other', '7')], 'English')]
    stone = _e(1, STONE, 'harry potter', 1.0); assert env.run(ed, hc={k: dict(stone) for k in ('L_x1', 'L_x2', 'L_x3')}) == set()        # other series / languages
    # a merged entry that Hardcover itself places at our number, and the volume of that title does not hold it: no proof (The Remaining)
    re_ = [_it('r1', 'The Remaining', [('The Remaining', '1')], 'English'), _it('r5', 'Allegiance', [('The Remaining', '5')], 'English')]
    assert env.run(re_, hc={'L_r1': _e(7, 'The Remaining Allegiance', 'the remaining', 1.0)}) == set()
    assert env.run(re_, hc={'L_r1': _e(7, 'The Remaining Allegiance', 'the remaining', 5.0)}) == {'r1'}               # Hardcover's number says so too


def test_locks_and_manual_links_win(env):
    a = [_it('f', 'Foundation', [('Foundation', '3')], 'English'), FOUND[1]]
    A.OVERRIDES['L_f'] = {'hardcover': URL + 'second-foundation'}; assert env.run(a, hc=dict(FOUND_HC)) == set(); A.OVERRIDES.clear()
    a[0]['media']['tags'] = ['lock_all']; assert env.run(a, hc=dict(FOUND_HC)) == set() and not env.writes


BLOCK = lambda slug: f'─── Ratings & Infos ───<br>Goodreads (5):<br>🏆 ⭐⭐⭐⭐ 4.0 / 5 - Rating<br>Hardcover (1358):<br><a href="{URL}{slug}" target="_blank">🏆</a> ⭐⭐⭐⭐ 4.2 / 5 - Rating<br>───────────────<br>My text.'


def _wrong(slug='second-foundation'):
    j = lambda ts, f, src, old, new, key='L_f': {'key': key, 'ts': ts, 'field': f, 'source': src, 'old': old, 'new': new}
    a = _it('f', 'Foundation', [('Foundation', '3')], 'English', '/data/audiobooks/A/Foundation/03 - Foundation {N}', description=BLOCK(slug), publishedYear='1952', isbn='9780553803730', genres=['Science Fiction', 'Space'])
    return a, [j('2026-12-01T01', 'publishedYear', 'audible_meta', None, '2010'), j('2026-12-01T02', 'genres', 'audible_meta', [], ['Science Fiction']), j('2026-12-01T03', 'publishedYear', 'book_year', '2010', '1952'),
               j('2026-12-01T04', 'genres', 'hardcover_meta', ['Science Fiction'], ['Science Fiction', 'Space']), j('2026-12-01T05', 'isbn', 'isbn_fill_print', None, '9780553803730'),
               j('2026-12-01T06', 'description', 'ratings', 'My text.', BLOCK(slug))], j


def test_consequences_and_second_run(env):
    a, jr, j = _wrong(); s = FOUND[1]
    eb = _it('e', 'Foundation', [('Foundation', '3')], 'English', '/data/ebooks/A/Foundation/03 - Foundation', publishedYear='1952', isbn='9780553803730')
    jr += [j('2026-12-02T01', 'isbn', 'ebook_twin725', None, '9780553803730', 'E_e')]
    A.SOURCE_STATE['L_f'] = {'hardcover': {'st': 'found', 'ts': '2026-12-15T00:00:00+00:00'}}
    hc = dict(FOUND_HC, E_e=_e(2, 'Foundation', 'foundation', 1.0)); json.dump(hc, open(A.HC_CACHE_FILE, 'w'))
    assert env.run([a, s], [eb], hc=hc, journal=jr) == {'f'}
    w = dict(env.writes); m = a['media']['metadata']
    assert (m['publishedYear'], m['isbn'], m['genres']) == ('2010', None, ['Science Fiction'])
    assert 'Hardcover' not in m['description'] and 'Goodreads (5)' in m['description'] and m['description'].endswith('My text.')
    assert w['e'] == {'isbn': None} and A.HC_CACHE['E_e']['id'] == 2 and env.again == []            # the e-book has its own right match, only the copied ISBN goes
    assert A.SST.is_due(A.SOURCE_STATE['L_f']['hardcover'], 90) and 'L_f' in json.load(open(A.RECHECK_FILE))
    assert 'L_f' not in json.load(open(A.HC_CACHE_FILE)) and 'L_s' in json.load(open(A.HC_CACHE_FILE))
    assert set(json.load(open(A.HC_WRONG849_FILE))) == {'L_f', 'E_e'} and set(A.wrong849('L_f', ['Foundation'])) == {'9'} and not A.wrong849('L_f', ['Another title'])
    os.remove(A.RECHECK_FILE); assert env.run([a, s], [eb]) == set() and env.writes == [] and env.st == {} and not os.path.exists(A.RECHECK_FILE)      # second run
    A.HC_CACHE['L_f'] = _e(2, 'Foundation', 'foundation', 1.0); assert env.run([a, s], [eb]) == set() and env.writes == [] and A.HC_CACHE['L_f']['id'] == 2


def test_only_proven_values_go(env):
    a, jr, j = _wrong(); m = a['media']['metadata']
    jr[-1]['new'] = BLOCK('foundation'); m['description'] = BLOCK('foundation')                       # these values came with another Hardcover book
    env.run([a, FOUND[1]], hc=dict(FOUND_HC), journal=jr); assert env.writes == []
    a, jr, j = _wrong(); jr.append(j('2026-12-03T01', 'publishedYear', 'year_wikidata', '2010', '1952')); a['media']['tags'] = ['lock_isbn', 'lock_description']; A.MANUAL_FIELDS['L_f'] = {'genres': {}}
    env.run([a, FOUND[1]], hc=dict(FOUND_HC), journal=jr); assert env.writes == [] and 'L_f' not in A.HC_CACHE      # Wikidata's year, locks, your genres


def test_both_halves_and_dry_run(env):
    a, jr, _ = _wrong(); e = _it('e', 'Foundation', [('Foundation', '3')], 'English', '/data/ebooks/A/Foundation/03 - Foundation', description=BLOCK('second-foundation'))
    hc = dict(FOUND_HC, E_e=dict(FOUND_HC['L_f']))
    before = json.dumps([a, e, hc]); A.DRY_RUN = True; assert env.run([a, FOUND[1]], [e], hc=hc, dry=True, journal=jr) == set(); A.DRY_RUN = False
    assert {i for i, _ in env.writes} == {'f', 'e'} and json.dumps([a, e, A.HC_CACHE]) == before and not A.HC_WRONG849 and not A.SOURCE_STATE and not os.path.exists(A.HC_WRONG849_FILE)
    assert env.run([a, FOUND[1]], [e], hc=hc) == {'f', 'e'} and [i['id'] for _, i in env.again] == ['e'] and env.state['e']['hv'] == 0


def _book(i, title, pos, author='A B', **kw):
    return dict({'id': i, 'title': title, 'slug': title.lower().replace(' ', '-'), 'rating': 4.0, 'ratings_count': 500, 'contributions': [{'author': {'name': author}}], 'editions': [{'release_date': '1951-01-01'}],
                 'cached_featured_series': {'series': {'name': 'Foundation'}, 'position': pos}}, **kw)


def test_not_taken_at_the_match(env, monkeypatch):
    """No path of the lookup takes the other volume: identifier, search, edition title, cache - and not the remembered id."""
    E.index849([('L', x) for x in HP]); A.HC_CACHE.update({k: v for k, v in HP_HC.items() if k != 'L_h3'})
    stone = _book(1, STONE, 1.0, cached_featured_series={'series': {'name': 'Harry Potter'}, 'position': 1.0}); t = 'Harry Potter und der Gefangene von Askaban'
    calls = []
    def q(query, v=None):
        calls.append(query)
        if '{ books(' in query: return {'books': [stone]}
        if 'search(' in query: return {'search': {'results': {'hits': [{'document': dict(stone, alternative_titles=[t])}]}}}
        if 'editions(' in query: return {'editions': [{'title': t, 'asin': 'B000000001', 'book': stone}]}
        return {}
    monkeypatch.setattr(A, 'hc_query', q); monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'HC_STATE', {'disabled': None, 'cooldowns': 0})
    monkeypatch.setattr(A, 'hc_veto762', lambda *a, **k: '')                                       # this rule alone
    look = lambda **k: A.get_hardcover_data('L_h3', [t], ['A B'], 'B000000001', None, abs_series=[('HP Beck', '3')], lang='German', abs_title=t, **k)
    assert look()[0] is None and look(ebook=True)[0] is None
    A.HC_CACHE['L_h3'] = dict(HP_HC['L_h3']); assert look()[0] is None and 'L_h3' not in A.HC_CACHE and A.HC_WRONG849['L_h3']['1']['open'] == 1
    A.SIB849.clear(); assert look()[0] is None                                                     # the witnesses are gone: remembered
    assert look(manual_url=URL + 'x')[0]['id'] == 1                                                # your link wins
    A.HC_WRONG849.clear(); assert look()[0]['id'] == 1                                             # (without the rule it is taken)


def test_ebook_twin_and_shelves(env, monkeypatch):
    E.index849([('E', x) for x in FOUND]); A.HC_CACHE['E_s'] = dict(FOUND_HC['L_s'])
    em = FOUND[0]['media']['metadata'] | {'authors': [{'name': 'A B'}]}; b = A.hc_result(_book(9, 'Second Foundation', 3.0), 'twin')
    assert 'volume 5' in E.bad849('E_f', em, b) and not E.bad849('E_s', FOUND[1]['media']['metadata'], b)
    monkeypatch.setattr(E, 'twin_hc759', lambda e, p: {'id': 9, 'series': em['series'], 'title': 'Foundation', 'key': 'L_f'}); monkeypatch.setattr(E, 'hc_book759', lambda i: b)
    monkeypatch.setattr(E, 'hc_same_book', lambda e, h: (True, 'sure match')); monkeypatch.setattr(E, 'fit762', lambda *a, **k: (True, 'the same title and author'))
    monkeypatch.setattr(E, 'shelf762', lambda k, v: [dict(b, source='author shelf')]); monkeypatch.setattr(A, 'get_hardcover_data', lambda *a, **k: (None, 'not_found')); monkeypatch.setattr(E, '_HCF760', {'failed': False, 'row': 0})
    assert E.hc_match762('E_f', em, '/data/ebooks/A/Foundation/03 - Foundation', ['Foundation'], 'Foundation')[1] is False
    assert E.hc_match762('E_s', FOUND[1]['media']['metadata'] | {'authors': [{'name': 'A B'}]}, '/data/ebooks/A/Foundation/05 - Second Foundation', ['Second Foundation'], 'Second Foundation')[1] is True


def test_title_and_place_are_kept(env):
    A.HC_CACHE.update({'a': {'id': 9, 'slug': 'x'}, 'b': {'id': 8, 'slug': 'y'}}); A.note849({9: _book(9, 'Second Foundation', 3.0)})
    assert A.HC_CACHE == {'a': {'id': 9, 'slug': 'x', 't': 'Second Foundation', 'sp': ['foundation', 3.0]}, 'b': {'id': 8, 'slug': 'y'}}
    e = A.hc_cache_entry('a', {'id': 9, 'slug': 'x'}); assert e['t'] == 'Second Foundation' and e['sp'] == ['foundation', 3.0]
    e = A.hc_cache_entry('a', A.hc_result(_book(7, 'Foundation', 1.0), 'search')); assert (e['t'], e['sp']) == ('Foundation', ['foundation', 1.0])
    assert A.hc_title849({'slug': 'the-remaining-allegiance-2013', 'y': 2013}) == 'the remaining allegiance' and A.hc_title849({'slug': 'summer-2012', 'y': 2015}) == 'summer 2012'


# ---- independent review 2026-12-22
def test_part_titles_are_own_titles():
    for t in ('The Way of Kings, Part 2 of 5', 'The Way of Kings [Dramatized Adaptation] (2 of 5)', 'The Way of Kings, Part Four (Unabridged)', 'The Way of Kings, zweiter Teil'):
        assert 'wayofkings' in A.own849([t], ['Stormlight']), t
    assert 'mountainman' not in A.own849(['Mountain Man 2 of 5'], ['Mountain Man'])


def test_translation_against_a_wrong_sibling(env):
    """The German book has the right match at Hardcover's very number; an item with the English title under a German tag and a wrong number is no witness."""
    t = 'Harry Potter and the Prisoner of Azkaban'; a = _e(3, t, 'harry potter', 3.0)
    its = [HP[1], _it('x7', t, [('HP Beck', '7')])]
    assert 'h3' not in env.run(its, hc={'L_h3': a, 'L_x7': dict(a)})
    assert env.run(its, hc={'L_h3': dict(a, sp=['harry potter', 7.0]), 'L_x7': dict(a, sp=['harry potter', 7.0])}) == {'h3'}


def test_one_wrong_neighbour_is_no_proof(env):
    """Split translation: #5 carries a wrong match that happens to stand at 5, #6 is shifted as it should be."""
    li = [_it(f'l{n}', t, [('Licht-Saga', str(n))]) for n, t in ((3, 'Sphären der Macht'), (4, 'Schattenblender'), (5, 'Düsterer Ruhm'), (6, 'Letztes Licht'))]; eye = _e(3, 'The Broken Eye', 'lightbringer', 3.0)
    assert env.run(li, hc={'L_l3': eye, 'L_l4': dict(eye), 'L_l5': _e(5, 'The Burning White', 'lightbringer', 5.0), 'L_l6': _e(5, 'The Burning White', 'lightbringer', 5.0)}) == set()


def test_remembered_id_is_judged_anew(env):
    A.remember849('L_f', 'Foundation', 9, 'second-foundation', 'w', series=[('Foundation', '3')], hc_title='Second Foundation')
    w = A.wrong849('L_f', ['Foundation'], [('foundation', '3.0')]); assert A.same_wrong849(w, {'id': 9, 'title': 'Second Foundation'}) and A.same_wrong849(w, {'id': 9})
    assert not A.same_wrong849(w, {'id': 9, 'title': 'Foundation'}) and not A.same_wrong849(w, {'id': 8})          # Hardcover repaired its entry
    assert not A.wrong849('L_f', ['Foundation'], [('Foundation', '5')]) and A.wrong849('L_f', ['Foundation'], [('Other', '5')])      # our number was corrected
    A.OVERRIDES['L_f'] = {'hardcover': URL + 'x'}; assert not A.wrong849('L_f', ['Foundation'])


def test_known_id_back_in_the_cache_is_cleaned_again(env):
    """The id was remembered and closed before (a manual link taken back, a run stopped before the cache was saved): its values go this time too."""
    a, jr, _ = _wrong(); A.HC_WRONG849['L_f'] = {'9': {'t': 'foundation', 'why': 'w', 'ts': '2026-01-01T00', 'slug': 'second-foundation'}}
    assert env.run([a, FOUND[1]], hc=dict(FOUND_HC), journal=jr) == {'f'} and a['media']['metadata']['isbn'] is None and 'L_f' in json.load(open(A.RECHECK_FILE))


def test_dropped_by_the_lookup_the_ebook_is_cleaned_too(env):
    a, jr, j = _wrong(); e = _it('e', 'Foundation', [('Foundation', '3')], 'English', '/data/ebooks/A/Foundation/03 - Foundation', isbn='9780553803730')
    jr += [j('2026-12-02T01', 'isbn', 'ebook_twin725', None, '9780553803730', 'E_e')]
    A.remember849('L_f', 'Foundation', 9, 'second-foundation', 'w', series=[('Foundation', '3')], hc_title='Second Foundation')
    env.run([a, FOUND[1]], [e], hc={'L_s': FOUND_HC['L_s'], 'E_e': dict(FOUND_HC['L_f'])}, journal=jr)
    assert 'E_e' not in A.HC_CACHE and e['media']['metadata']['isbn'] is None and not any(r.get('open') for v in A.HC_WRONG849.values() for r in v.values())


def test_ebook_write_fails_once(env, monkeypatch):
    """The audiobook is clean, the e-book's write failed: the next run still knows which copied values go."""
    a, jr, j = _wrong(); e = _it('e', 'Foundation', [('Foundation', '3')], 'English', '/data/ebooks/A/Foundation/03 - Foundation', isbn='9780553803730')
    jr += [j('2026-12-02T01', 'isbn', 'ebook_twin725', None, '9780553803730', 'E_e')]; real = E.reset849
    monkeypatch.setattr(E, 'reset849', lambda l, it, *x: None if it['id'] == 'e' else real(l, it, *x))
    env.run([a, FOUND[1]], [e], hc=dict(FOUND_HC, E_e=_e(2, 'Foundation', 'foundation', 1.0)), journal=jr); assert e['media']['metadata']['isbn'] and A.HC_WRONG849['E_e']['9']['open']
    monkeypatch.setattr(E, 'reset849', real); A.HC_WRONG849.clear(); A.HC_WRONG849.update(json.load(open(A.HC_WRONG849_FILE)))         # a new process
    env.run([a, FOUND[1]], [e]); assert e['media']['metadata']['isbn'] is None and [i for i, _ in env.writes] == ['e']
    env.run([a, FOUND[1]], [e]); assert not env.writes and not env.st


def test_own_link_or_right_by_now_closes_the_record(env):
    a, jr, _ = _wrong(); A.remember849('L_f', 'Foundation', 9, 'second-foundation', 'w'); A.OVERRIDES['L_f'] = {'hardcover': URL + 'second-foundation'}
    env.run([a, FOUND[1]], hc=dict(FOUND_HC), journal=jr); assert not env.writes and 'L_f' in A.HC_CACHE


def test_value_of_an_earlier_right_match_stays(env):
    """The genres came with an earlier, right match whose rating line stood already; the wrong book's line was written in a later run."""
    a, jr, j = _wrong(); a['media']['metadata'].update(publishedYear='2010', isbn=None)
    jr = [dict(j('2026-12-01T01', 'description', 'ratings', 'My text.', BLOCK('foundation')), run='r1'), dict(j('2026-12-02T01', 'genres', 'hardcover_meta', ['Science Fiction'], ['Science Fiction', 'Space']), run='r2'),
          dict(j('2026-12-09T01', 'description', 'ratings', BLOCK('foundation'), BLOCK('second-foundation')), run='r3')]
    env.run([a, FOUND[1]], hc=dict(FOUND_HC), journal=jr)
    assert a['media']['metadata']['genres'] == ['Science Fiction', 'Space'] and 'Hardcover' not in a['media']['metadata']['description']


def test_text_goes_only_when_we_wrote_it(env):
    text = 'The Mule is defeated and the search for the Second Foundation begins across the whole galaxy once again.'
    for src, gone in (('ratings', True), ('ebook_text829', False), (None, False)):
        A.HC_WRONG849.clear(); a, jr, j = _wrong(); d = BLOCK('second-foundation').replace('My text.', text); a['media']['metadata']['description'] = d
        jr = [j('2026-12-01T01', 'description', src, 'My own text.', d)] if src else []
        A.HC_PREFETCH[9] = {'id': 9, 'title': 'Second Foundation', 'description': text}
        env.run([a, FOUND[1]], hc=dict(FOUND_HC), journal=jr or [j('2026-12-01T01', 'title', 'x', '', 'y')]); n = a['media']['metadata']['description']
        assert 'Hardcover' not in n and (n.endswith('My own text.') if gone else n.endswith(text)), src


def test_removed_rating_stays_removed(env):
    a, jr, _ = _wrong(); s = {'st': 'paused', 'ts': '2026-12-20T00:00:00+00:00', 'why': 'rating removed by you'}; A.SOURCE_STATE['L_f'] = {'hardcover': dict(s)}
    env.run([a, FOUND[1]], hc=dict(FOUND_HC), journal=jr); assert A.SOURCE_STATE['L_f']['hardcover'] == s


def test_records_of_another_process_stay(env):
    """The e-book task started on its own (the main program did not load the file): the records in it are kept."""
    json.dump({'L_z': {'5': {'t': 'z', 'why': 'w', 'ts': '1', 'slug': 'z'}}}, open(A.HC_WRONG849_FILE, 'w'))
    env.run(FOUND, hc=dict(FOUND_HC)); assert set(json.load(open(A.HC_WRONG849_FILE))) == {'L_z', 'L_f'}


def test_record_of_the_lookup_is_closed(env):
    """Dropped by the main run's lookup and saved with its caches: the pass closes the record (the merge with the file replaces the record objects)."""
    a, jr, _ = _wrong(); A.HC_WRONG849['L_0'] = {}; A.rw_json(A.HC_WRONG849_FILE, A.HC_WRONG849)
    A.remember849('L_f', 'Foundation', 9, 'second-foundation', 'w'); A.rw_json(A.HC_WRONG849_FILE, A.HC_WRONG849)
    env.run([a, FOUND[1]], hc={'L_s': FOUND_HC['L_s']}, journal=jr); assert env.writes and 'open' not in A.HC_WRONG849['L_f']['9'] and 'open' not in json.load(open(A.HC_WRONG849_FILE))['L_f']['9']
    os.remove(A.RECHECK_FILE); env.run([a, FOUND[1]]); assert not env.writes and not os.path.exists(A.RECHECK_FILE)
