"""F807-F812 (user 2026-12-22: 'this run takes too long', 'many titles are bad' - new imports read one by one)."""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, abs_series as S, chapter_audio as CA, embed_new as EN, year_source as Y, ebook_meta as E

SER = lambda *n: [{'name': a, 'sequence': b} for a, b in n]


def test_f807_parts_give_the_same_pauses(tmp_path, monkeypatch):
    f = tmp_path / 'b.m4b'; f.write_bytes(b'x' * 5_000_001)
    allp = [(100.0 * i, 100.0 * i + 1.5) for i in range(1, 100)] + [(1999.5, 2000.5)]; allp.sort()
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
    out = {}; monkeypatch.setattr(E, 'A', A, raising=False); monkeypatch.setattr(E, 'full', lambda i: {'a': ab, 'e': eb}[i]); monkeypatch.setitem(A.RESULTS, 'L_a', {'status': 'not_found'})
    monkeypatch.setattr(A, 'abs_update', lambda iid, key, t, up, *a, **k: out.update(up) or True)
    E.fill_audio812({ab['path']: ('L', ab)}, [('B', eb)]); assert out['genres'] == ['Horror'] and out['language'] == 'English' and out['publishedYear'] == '1974' and 'shy girl' in out['description']
    out.clear(); eb['media']['metadata']['authors'] = [{'name': 'Someone Else'}]; E.fill_audio812({ab['path']: ('L', ab)}, [('B', eb)]); assert not out
