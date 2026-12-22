import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E


def _it(i, t, au, ser, path):
    s = [{'name': n, 'sequence': q or None} for n, q in ser]
    return {'id': i, 'path': path, 'media': {'tags': [], 'metadata': {'title': t, 'authorName': au, 'authors': [{'name': au}], 'series': s, 'language': 'English', 'seriesName': ', '.join(n + (f' #{q}' if q else '') for n, q in ser)}}}


def test_twin_series(monkeypatch, tmp_path):
    au = [('L', _it('a1', 'Dragonsteel Prime', 'Brandon Sanderson', [('Sanderson Curiosities', ''), ('The Cosmere', '')], '/b/audiobooks/BS/Dragonsteel Prime')),
          ('L', _it('a2', "The Time Traveler's Guide", 'Ian Mortimer', [('Time Guides', '')], '/b/audiobooks/IM/Guide')), ('L', _it('a3', 'Alone', 'X Y', [], '/b/audiobooks/XY/Alone'))]
    eb = [('B', _it('e1', 'Dragonsteel Prime', 'Brandon Sanderson', [('Sanderson Curiosities, The Cosmere', ''), ('The Cosmere', '')], '/b/ebooks/BS/Dragonsteel Prime')),
          ('B', _it('e2', "The Time Traveler's Guide", 'Ian Mortimer', [], '/b/ebooks/IM/Guide')), ('B', _it('e3', 'Alone', 'X Y', [], '/b/ebooks/XY/Alone')),
          ('B', _it('e4', 'Red', 'Q R', [('Memory, Sorrow', '')], '/b/ebooks/QR/Red'))]
    al = {i['id']: i for _, i in [*au, *eb]}; w = {}
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(E, 'full', lambda i: json.loads(json.dumps(al[i])))
    monkeypatch.setattr(A, 'LIB_SERIES_NAMES', {'L': {'sanderson curiosities', 'the cosmere', 'time guides'}, 'B': {'sanderson curiosities, the cosmere', 'the cosmere', 'memory, sorrow'}})
    monkeypatch.setattr(A, 'USER_DROPS', {}); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'OVERRIDES', {}); monkeypatch.setattr(E, 'hc_twin834', lambda k, m: None)
    monkeypatch.setattr(A, 'RESULTS', {f'L_a{n}': {'status': 'ok'} for n in (1, 2, 3)}); monkeypatch.setattr(E, '_AUDIO_ITEM834', {})
    by = {}
    for l_, i in au: by[('__folder__', E.folder_key739(i['path']))] = (l_, i)
    monkeypatch.setattr(E, '_AUDIO_BY750', by); monkeypatch.setattr(E, '_CTX759', {'audio': {}, 'links': {}})
    def upd(i, k, t, u, *a, **kw):
        w[i] = [(s['name'], s['sequence']) for s in u['series']]; m = al[i]['media']['metadata']; m['series'] = u['series']; m['seriesName'] = ', '.join(s['name'] for s in u['series']); return True
    monkeypatch.setattr(A, 'abs_update', upd)
    assert E.twin_series887(eb, au, False, {}) == {'B_e1', 'B_e2'}
    assert w == {'e1': [('Sanderson Curiosities', None), ('The Cosmere', None)], 'e2': [('Time Guides', None)]}
    w.clear(); assert E.twin_series887(eb, au, False, {}) == set() and not w  # the second run writes nothing


def _setup(monkeypatch, au, eb, status='ok'):
    al = {i['id']: i for _, i in [*au, *eb]}; w, calls, by = [], [], {}
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(E, 'full', lambda i: calls.append(i) or json.loads(json.dumps(al[i])))
    monkeypatch.setattr(A, 'LIB_SERIES_NAMES', {l_: {s['name'].lower() for _, i in L for s in i['media']['metadata']['series']} for l_, L in (('L', au), ('B', eb))})
    for n in ('USER_DROPS', 'MANUAL_FIELDS', 'OVERRIDES', 'SERIES_ALIASES', 'USER_ALIAS870', 'HC_CACHE'): monkeypatch.setattr(A, n, {})
    monkeypatch.setattr(A, 'RESULTS', {f"{l_}_{i['id']}": {'status': status} for l_, i in au}); monkeypatch.setattr(E, '_AUDIO_ITEM834', {}); monkeypatch.setattr(E, '_CTX759', {'audio': {}, 'links': {}})
    for l_, i in au:
        by[('__folder__', E.folder_key739(i['path']))] = (l_, i); m = i['media']['metadata']; by.setdefault((E.core_title(m['title']), E.surname(m['authorName'])), []).append((l_, i))
    monkeypatch.setattr(E, '_AUDIO_BY750', by); monkeypatch.setattr(A, 'abs_update', lambda i, k, t, u, *a, **kw: w.append((i, u)) or True)
    return w, calls


def test_twin_series_under_the_e_books_name(monkeypatch):
    """'Harry Potter (Narrated by Stephen Fry)' is the name of the recording."""
    au = [('L', _it('a1', 'Harry Potter and the Goblet of Fire', 'J.K. Rowling', [('Harry Potter (Narrated by Stephen Fry)', '4')], '/b/audiobooks/JKR/HP/04 - Goblet {Stephen Fry}'))]
    eb = [('B', _it('e1', 'Harry Potter and the Goblet of Fire', 'J.K. Rowling', [], '/b/ebooks/JKR/HP/04 - Goblet'))]
    w, _ = _setup(monkeypatch, au, eb); assert E.twin_series887(eb, au, False, {}) == {'B_e1'}
    assert w == [('e1', {'series': [{'name': 'Harry Potter', 'sequence': '4'}]})]


def test_twin_series_not_from_another_book(monkeypatch):
    A_ = lambda t, path, s='S': [('L', _it('a1', t, 'X Y', [(s, '1')], path))]; B_ = lambda t, path: [('B', _it('e1', t, 'X Y', [], path))]
    for au, eb, status in ((A_('Melody of Mana', '/b/audiobooks/XY/S/01 - M', 'Melody of Mana'), B_('Melody of Mana 5', '/b/ebooks/XY/S/01 - M'), 'ok'),  # another volume
                           (A_('Red', '/b/audiobooks/XY/S/01 - R'), B_('Red', '/b/ebooks/XY/Red'), 'not_found'),  # by title only, the audiobook itself not sure
                           (A_('The Reckoners', '/b/audiobooks/XY/S/01 - R'), B_('The Reckoners: The Complete Trilogy', '/b/ebooks/XY/S/01 - R'), 'ok')):  # a collection
        w, _ = _setup(monkeypatch, au, eb, status); assert E.twin_series887(eb, au, False, {}) == set() and not w, eb


def test_twin_series_no_request_for_what_is_never_written(monkeypatch):
    au = [('L', _it('a1', 'Red', 'X Y', [('S', '1')], '/b/audiobooks/XY/S/01 - Red'))]; eb = [('B', _it('e1', 'Red', 'X Y', [], '/b/ebooks/XY/S/01 - Red'))]
    w, calls = _setup(monkeypatch, au, eb); A.USER_DROPS['B_e1'] = {'series': ['s']}; assert not E.twin_series887(eb, au, False, {}) and not w and not calls
    A.USER_DROPS.clear(); eb[0][1]['media']['tags'] = ['lock_series']; assert not E.twin_series887(eb, au, False, {}) and not w and not calls
    eb[0][1]['media']['tags'] = []; assert E.twin_series887(eb, au, False, {}) == {'B_e1'} and w


def _f886(monkeypatch, t, eb_au, au_au, ser_e, ser_a, path):
    au = [('L', _it('a1', t, au_au, ser_a, '/b/audiobooks/' + path))]; eb = [('B', _it('e1', t, eb_au, ser_e, '/b/ebooks/' + path))]
    w, _ = _setup(monkeypatch, au, eb); E.fields_step733('B', eb[0][1], False, {}); return [u for _, u in w]


def test_f886_what_the_twin_step_takes_back_is_not_written(monkeypatch):
    O = 'The Chronicles of Osreth'
    assert _f886(monkeypatch, 'The Goblin Emperor', 'Katherine Addison', 'Katherine Addison', [(O, '')], [(O, '')], f'Katherine Addison/{O}/01 - The Goblin Emperor') == []
    G = 'Berserk of Gluttony'
    assert _f886(monkeypatch, f'{G}, Vol. 8', 'Isshiki Ichika', 'Isshiki Ichika', [(G, '8')], [(G, '8')], f'Ichika Isshiki/{G}/08 - {G}, Vol. 8') == []
    # the audiobook's series carries the recording's label: the twin step writes the name without it, the number is taken back all the same
    assert _f886(monkeypatch, 'The Goblin Emperor', 'Katherine Addison', 'Katherine Addison', [(O, '')], [(O + ' (Narrated by Kyle McCarley)', '')], f'Katherine Addison/{O}/01 - The Goblin Emperor') == []


def test_f886_a_wrong_author_on_both_is_still_repaired(monkeypatch):
    """Damage test: the twin step does not take it back - with the right author on the e-book the two are no longer the same book for it."""
    for bad in ('Unknown', 'calibre', 'Red Rising'):
        assert _f886(monkeypatch, 'Red Rising', bad, bad, [], [], 'Pierce Brown/Red Rising/01 - Red Rising') == [{'authors': [{'name': 'Pierce Brown'}]}], bad
