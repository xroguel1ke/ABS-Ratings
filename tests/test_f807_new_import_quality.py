"""F807-F812 (user 2026-12-22: 'this run takes too long', 'many titles are bad' - new imports read one by one)."""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, abs_series as S, chapter_audio as CA, embed_new as EN, year_source as Y, ebook_meta as E

SER = lambda *n: [{'name': a, 'sequence': b} for a, b in n]


def test_f807_parts_give_the_same_pauses(tmp_path, monkeypatch):
    f = tmp_path / 'b.m4b'; f.write_bytes(b'x' * 5_000_001)
    allp = [(100.0 * i, 100.0 * i + 1.5) for i in range(1, 120)] + [(1999.5, 2000.5)]; allp.sort()
    def run(cmd, **k):
        a, t = float(cmd[cmd.index('-ss') + 1]), float(cmd[cmd.index('-t') + 1])
        out = ''.join(f'silence_start: {x - a}\nsilence_end: {y - a}\n' for x, y in allp if x >= a and y <= a + t)
        return types.SimpleNamespace(returncode=0, stderr=out.encode())
    monkeypatch.setattr(CA, 'FFMPEG', 'ffmpeg'); monkeypatch.setattr(CA.subprocess, 'run', run)
    got = CA.split_silences807(str(f), 12000.0, 6)
    assert [(round(a, 3), round(b, 3)) for a, b in got] == [x for x in allp]
    assert CA.split_silences807(str(f), 1200.0, 6) is None and CA.split_silences807(str(tmp_path / 'b.mp3'), 12000.0, 6) is None
    monkeypatch.setattr(CA.subprocess, 'run', lambda *a, **k: types.SimpleNamespace(returncode=1, stderr=b''))
    assert CA.split_silences807(str(f), 12000.0, 6) is None  # a failed part = the whole file


def test_f808_a_finished_embed_is_seen_on_the_disk(tmp_path):
    f = tmp_path / 'a.m4b'; f.write_bytes(b'1'); t = [0.0]; st = {'n': 0}
    class R:
        status_code = 200; text = ''
        def __init__(s, j): s.j = j
        def json(s): return s.j
    class Ses:
        def get(s, u, **k): return R({'tasks': [], 'media': {'audioFiles': [{'metadata': {'path': str(f), 'size': f.stat().st_size, 'mtimeMs': st['n']}}]}})
        def post(s, u, **k):
            if 'embed' in u: f.write_bytes(b'22')
            else: st['n'] += 1
            return R({})
    assert EN.embed_book(Ses(), 'http://x', 'i', sleep=lambda x: t.__setitem__(0, t[0] + x), monotonic=lambda: t[0]) == (True, None)
    assert t[0] <= 4  # was 60 s for every book


def test_f809_wikidata_description():
    assert Y.desc_facts809('1965 spy novel by John le Carré') == (1965, False)
    assert Y.desc_facts809('Japanese light novel series') == (0, True) and Y.desc_facts809('second novel in the Foundation series')[1] is False
    assert Y.wd_year([{'q': 'Q1', 'l': True, 'y': [1969], 's': [], 'dy': 1965}])[0] == 1965
    assert Y.wd_year([{'q': 'Q1', 'l': True, 'y': [2016], 's': [], 'dy': 0, 'x': 1}])[0] is None
    assert Y.wd_year([{'q': 'Q1', 'l': True, 'y': [1969], 's': []}])[0] == 1969


def test_f810_titles():
    ph = SER(('Phileasson', '1'))
    assert S.own_title810('Die Phileasson-Saga - Nordwärts', ph) == 'Nordwärts'
    assert S.own_title810('Invincible: The Lost Fleet', SER(('Lost Fleet', '8'))) == 'Invincible'
    assert S.own_title810('The Fourth Realm: The Ten Realms, Book 4', SER(('The Ten Realms', '4'))) == 'The Fourth Realm'
    assert S.own_title810('the Bacta War', [], 'English') == 'The Bacta War'
    for t, s in (('Erebos 3', SER(('Erebos', '3'))), ('Dune', SER(('Dune', '1'))), ('Star Wars - Book 3', SER(('Star Wars', '3'))), ('Phantasm: An Isekai LitRPG', SER(('Phantasm', '1')))):
        assert S.own_title810(t, s, 'English') is None, t
    p = '/data/media/books/audiobooks/A/'
    assert S.folder_name810('The First and Last Days of the War on Drugs', '', p + 'Chasing the Scream {Tim Gerard Reynolds}') == ('Chasing the Scream', None)
    assert S.folder_name810('Rubicon: The Triumph', '', p + 'Rubicon {Mark Meadows}') == ('Rubicon', 'The Triumph')
    assert S.folder_name810('X-Wing 09: Starfighters Of Adumar', '', p + '09 - Starfighters of Adumar {D}') == ('Starfighters of Adumar', None)
    assert S.folder_name810('The 7 ½ Deaths', '', p + 'The 7 1_2 Deaths {X}') is None and S.folder_name810('Carrie', '', p + 'Carrie') is None
    assert S.label_sub810('The Ten Realms, Book 4', SER(('The Ten Realms', '4'))) and not S.label_sub810('The Lost Fleet: Beyond the Frontier, Book 3', SER(('Lost Fleet', '9')))
    assert not S.label_sub810('A LitRPG Adventure', SER(('LitRPG', '1')))


def test_f811_other_key_word_and_school_editions():
    assert A.swapped811('Die Henkerstochter und die Schwarze Madonna', 'Die Henkerstochter und der schwarze Mönch')
    assert not A.swapped811('The Colour of Magic', 'The Color of Magic') and not A.swapped811('Carrie', 'Carrie: A Novel') and not A.swapped811('Dune 2', 'Dune 3') and not A.swapped811('Dominion: How the Revolution', 'Dominion: The Making of the Mind')
    assert A.RE_STUDY811.search('A Kaplan SAT Score-Raising Classic') and not A.RE_STUDY811.search('A cat sat here')


def test_f812_gaps_from_the_ebook(monkeypatch):
    txt = '<p>Carrie White is a shy girl with a power she cannot name, and the town of Chamberlain will learn what it means to be cruel to her and to the others.</p>'
    ab = {'id': 'a', 'path': '/data/media/books/audiobooks/Stephen King/Carrie', 'media': {'tags': [], 'metadata': {'title': 'Carrie', 'authorName': 'Stephen King', 'authors': [{'name': 'Stephen King'}], 'genres': ['Audiobook'], 'language': None, 'description': '', 'series': []}}}
    eb = {'id': 'e', 'path': '/data/media/books/ebooks/Stephen King/Carrie', 'media': {'metadata': {'title': 'Carrie', 'authorName': 'Stephen King', 'authors': [{'name': 'Stephen King'}], 'genres': ['Horror'], 'language': 'English', 'description': txt, 'publishedYear': '1974', 'series': []}}}
    monkeypatch.setattr(E, 'load_year_journal', lambda: {'B_e': [{'new': '1974', 'source': 'year_wikidata'}]}); monkeypatch.setattr(A, 'AUD_GENRES', {'Horror'})
    out = {}; monkeypatch.setattr(E, 'A', A, raising=False); monkeypatch.setattr(E, 'full', lambda i: {'a': ab, 'e': eb}[i]); monkeypatch.setitem(A.RESULTS, 'L_a', {'status': 'not_found'})
    monkeypatch.setattr(A, 'abs_update', lambda iid, key, t, up, *a, **k: out.update(up) or True)
    E.fill_audio812({ab['path']: ('L', ab)}, [('B', eb)]); assert out['genres'] == ['Horror'] and out['language'] == 'English' and out['publishedYear'] == '1974' and 'shy girl' in out['description']
    out.clear(); eb['media']['metadata']['authors'] = [{'name': 'Someone Else'}]; E.fill_audio812({ab['path']: ('L', ab)}, [('B', eb)]); assert not out


# ---------------------------------------------------------------- review of the package (2026-12-22): one test per bug found
def test_f807_a_part_without_any_pause_is_a_failed_seek(tmp_path, monkeypatch):
    f = tmp_path / 'b.m4b'; f.write_bytes(b'x' * 5_000_001)
    def run(cmd, **k):  # the part from 5970 s on reads nothing, but ffmpeg ends with 0
        a = float(cmd[cmd.index('-ss') + 1])
        out = '' if a == 5970.0 else ''.join(f'silence_start: {x - a}\nsilence_end: {x - a + 1}\n' for x in range(100, 12000, 100) if x >= a)
        return types.SimpleNamespace(returncode=0, stderr=out.encode())
    monkeypatch.setattr(CA, 'FFMPEG', 'ffmpeg'); monkeypatch.setattr(CA.subprocess, 'run', run)
    assert CA.split_silences807(str(f), 12000.0, 6) is None


def test_f808_a_left_temp_file_is_no_finished_embed(tmp_path):
    f = tmp_path / 'a.m4b'; f.write_bytes(b'1'); t = [0.0]; scans = []
    class R:
        status_code = 200; text = ''
        def __init__(s, j): s.j = j
        def json(s): return s.j
    class Ses:
        def get(s, u, **k): return R({'tasks': [], 'media': {'audioFiles': [{'metadata': {'path': str(f), 'size': 1, 'mtimeMs': 1}}]}})
        def post(s, u, **k):
            if 'embed' in u: f.write_bytes(b'22'); (tmp_path / 'a.tmp.m4b').write_bytes(b'222')  # the copy broke off
            else: scans.append(u)
            return R({})
    ok, why = EN.embed_book(Ses(), 'http://x', 'i', sleep=lambda x: t.__setitem__(0, t[0] + x), monotonic=lambda: t[0])
    assert not ok and 'temp file' in why and not scans


def test_f809_descriptions_that_say_nothing_about_this_book():
    for d in ('1895 play by Oscar Wilde', '1893 short story by Arthur Conan Doyle', '1994 film based on the novel by Winston Groom', '1999 translation of the novel'):
        assert Y.desc_facts809(d)[0] == 0, d
    assert Y.desc_facts809("fourth book in Robin Hobb's Farseer fantasy series") == (0, False)


def test_f809_an_api_error_is_no_answer(monkeypatch):
    monkeypatch.setattr(Y, '_get', lambda *a, **k: {'error': {'code': 'maxlag'}}); w = [{'q': 'Q1', 'l': True, 'y': [1969], 's': []}]
    assert Y._facts809(w, ['Q1']) is False and 'dy' not in w[0]
    monkeypatch.setattr(Y, '_get', lambda *a, **k: {'entities': {'Q1': {'descriptions': {'en': {'value': '1965 spy novel'}}}}})
    assert Y._facts809(w, ['Q1']) and w[0]['dy'] == 1965


def test_f810_the_rest_must_be_a_title():
    for t, s in (('Die drei ??? - und der Super-Papagei', SER(('Die drei ???', '1'))), ('Phantasm - An Isekai LitRPG', SER(('Phantasm', '1'))), ('Erebos - Thriller', SER(('Erebos', '1'))),
                 ('Book One: The Ten Realms', SER(('The Ten Realms', '1'))), ('Band 3: Die Elfen', SER(('Die Elfen', '3'))), ('The Complete Collection: The Lost Fleet', SER(('Lost Fleet', ''))),
                 ('Star Wars: Thrawn', SER(('Thrawn', '2'))), ('Nova Terra: Titan', SER(('The Titan', '1'))), ('Perry Rhodan - Silber Edition 12', SER(('Perry Rhodan', '12')))):
        assert S.own_title810(t, s, 'English') is None, t
    assert S.own_title810('Eragon - Das Erbe der Macht', SER(('Eragon', '4')), 'German', 'Eragon') is None  # Audible: the front part is the title
    assert S.own_title810('Eragon - Das Erbe der Macht', SER(('Eragon', '4')), 'German', 'Eragon - Das Erbe der Macht') is None  # F852: your decision of 2026-12-07


def test_f810_folder_names_that_are_no_title():
    p = '/data/media/books/audiobooks/A/'
    for t, f, s in (('The Final Empire', '01 - Mistborn {K}', SER(('Mistborn', '1'))), ('Antvance into the Unknown', '06 - Chrysalis 6 {H}', SER(('Chrysalis', '6'))), ('The Waste Lands', '03 - The Dark Tower III {F}', SER(('The Dark Tower', '3'))),
                    ('The House Witch', '01 - A Humorous Romantic Fantasy {M}', []), ('Overlord, Vol. 1', '01 - Overlord {C}', []), ('The Great Cleric: White-Collar Survival, Vol. 6', '06 - The Great Cleric {D}', []),
                    ('Les Misérables', 'Les Miserables {G}', []), ('The Armor of Light', 'The Armour of Light {J}', []), ('Carrie White', 'Carrie.m4b', []), ('A B C', 'Carrie (1974) [MP3]', []),
                    ('Harry Potter und der Stein der Weisen', 'Harry Potter {R}', []), ('Sherlock Holmes: The Definitive Collection', 'The Definitive Collection {S}', [])):
        assert S.folder_name810(t, '', p + f, s) is None, t
    import unicodedata as u
    assert S.folder_name810('Der Ölprinz', '', p + u.normalize('NFD', 'Der Ölprinz')) is None
    assert S.folder_name810('Rubicon: The Triumph', 'An own subtitle', p + 'Rubicon') is None  # the tail would be lost


def test_f810_no_ping_pong_with_audibles_title():
    # the real book step: Audible's 'Die Phileasson-Saga - Himmelsturm' (F466: the other volumes carry the prefix too) was written over 'Himmelsturm' and
    # cut again by own_title810 in every run of a new book
    from test_behaviour_r108 import run_book, _product, LIB
    p = _product('B0PHILEA02', 'Die Phileasson-Saga - Himmelsturm', None, 'Die Phileasson-Saga', '2', minutes=900)
    A.SERIES_BOOKS.clear(); A.SERIES_BOOKS[(LIB, 'die phileasson-saga')] = [{'key': 'x1', 'title': 'Die Phileasson-Saga - Nordwärts'}, {'key': 'x3', 'title': 'Die Phileasson-Saga - Die Wölfin'}]
    try:
        for cur, want in (('Himmelsturm', []), ('Die Phileasson-Saga - Himmelsturm', ['Himmelsturm'])):
            c = run_book(cur, None, 'Die Phileasson-Saga', '2', p, recent=True); assert [u['title'] for _, u in c if 'title' in u] == want, (cur, c)
    finally: A.SERIES_BOOKS.clear()


def test_f811_the_same_book_is_not_rejected():
    hp = {'title': "Harry Potter and the Philosopher's Stone", 'featured_series': {'position': 1, 'series': {'name': 'Harry Potter'}}}
    assert A.hc_veto762(["Harry Potter and the Sorcerer's Stone"], hp, [('Harry Potter', '1')]) == ''
    assert A.hc_veto762(["Harry Potter and the Sorcerer's Stone"], {'title': hp['title']}, [], ["Harry Potter and the Sorcerer's Stone"]) == ''  # our edition's title
    for a, b in (('Harry Potter und der Feuerkelch', 'Harry Potter and the Goblet of Fire'), ('Der Triumph der Zwerge', 'The Triumph of the Dwarves'), ('Die Abenteuer des Tom Sawyer', 'The Adventures of Tom Sawyer'),
                 ('Der Kampf um Hjalgar', 'The Battle for Hjalgar'), ('Rumo & die Wunder im Dunkeln', 'Rumo & His Miraculous Adventures')):
        assert not A.swapped811(a, b), a
    m = {'title': 'Die Henkerstochter und der schwarze Mönch', 'featured_series': {'position': 2, 'series': {'name': 'Die Henkerstochter-Saga'}}}
    assert A.hc_veto762(['Die Henkerstochter und die Schwarze Madonna'], m, [('Die Henkerstochter-Saga', '9')])


def _pair812(at='Carrie', et='Carrie', ap='/data/media/books/audiobooks/K/Carrie', ep='/data/media/books/ebooks/K/Carrie', aser=(), eser=(), tags=(), **e):
    base = lambda t, s: {'title': t, 'authorName': 'Stephen King', 'authors': [{'name': 'Stephen King'}], 'series': list(s), 'genres': [], 'language': None, 'description': ''}
    return ({'id': 'a', 'path': ap, 'media': {'tags': list(tags), 'metadata': base(at, aser)}}, {'id': 'e', 'path': ep, 'media': {'metadata': {**base(et, eser), 'genres': ['Horror'], 'language': 'English', 'publishedYear': '1974', **e}}})


def _fill812(monkeypatch, ab, eb, state=None, more=(), verified=True, **k):
    out, req = {}, []
    monkeypatch.setattr(E, 'A', A, raising=False); monkeypatch.setitem(A.RESULTS, 'L_a', {'status': 'not_found'}); monkeypatch.setattr(A, 'AUD_GENRES', {'Horror'})
    monkeypatch.setattr(E, 'full', lambda i: req.append(i) or {'a': ab, 'e': eb}[i]); monkeypatch.setattr(E, 'load_year_journal', lambda: {}); monkeypatch.setattr(E, 'year_verified', lambda *a: verified)
    monkeypatch.setattr(A, 'abs_update', lambda iid, key, t, up, *a, **k_: out.update(up) or True)
    E.fill_audio812({x['path']: ('L', x) for x in (ab, *more)}, [('B', eb)], state=state, **k); return out, req


def test_f812_locks_years_and_raw_genres(monkeypatch):
    ab, eb = _pair812(tags=['lock_year', 'lock_genres']); out, _ = _fill812(monkeypatch, ab, eb); assert out == {'language': 'English'}  # the tag is lock_year, not lock_publishedYear
    ab, eb = _pair812(genres=['Horror', 'Hornblower; Horatio (Fictitious Character)', 'Novela', 'Great Britain']); out, _ = _fill812(monkeypatch, ab, eb, verified=False)
    assert out['genres'] == ['Horror'] and 'publishedYear' not in out  # an e-book edition's year is no first publication


def test_f812_only_processed_ebooks_and_no_needless_requests(monkeypatch):
    ab, eb = _pair812(); out, req = _fill812(monkeypatch, ab, eb, state={}); assert not out and not req
    out, req = _fill812(monkeypatch, ab, eb, state={'e': {'t': 1}}); assert out and req == ['a', 'e']
    ab['media']['metadata'].update(genres=['Horror'], language='English', publishedYear='1974')  # only the text is missing and the e-book has none
    out, req = _fill812(monkeypatch, ab, eb); assert not out and not req


def test_f812_another_volume_or_reading(monkeypatch):
    k = dict(ap='/data/media/books/audiobooks/K/X', ep='/data/media/books/ebooks/K/Y')
    assert not _fill812(monkeypatch, *_pair812('Mistborn: The Well of Ascension', 'Mistborn', **k))[0]
    assert not _fill812(monkeypatch, *_pair812('The Great Cleric', 'The Great Cleric', eser=SER(('The Great Cleric', '6')), **k))[0]
    ab, eb = _pair812(ap='/data/media/books/audiobooks/K/Carrie {Vera Teltz}'); two = {**ab, 'id': 'b', 'path': '/data/media/books/audiobooks/K/Carrie {Sissy Spacek}'}
    out, _ = _fill812(monkeypatch, ab, eb, more=[two]); assert 'language' not in out and out['genres'] == ['Horror']


def test_f812_one_unreadable_item_does_not_stop_the_rest(monkeypatch):
    ab, eb = _pair812(); bad = {**ab, 'id': 'x', 'path': '/data/media/books/audiobooks/K/x/Carrie'}; monkeypatch.setitem(A.RESULTS, 'L_x', {'status': 'ok'})
    out, _ = _fill812(monkeypatch, ab, eb); n = dict(out); assert n
    monkeypatch.setitem(A.RESULTS, 'L_a', {'status': 'ok'}); got = {}
    monkeypatch.setattr(E, 'full', lambda i: {'a': ab, 'e': eb}[i]); monkeypatch.setattr(A, 'abs_update', lambda iid, *a, **k: got.update({iid: 1}) or True)
    E.fill_audio812({bad['path']: ('L', bad), ab['path']: ('L', ab)}, [('B', eb)]); assert got == {'a': 1}
