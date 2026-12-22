import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E


def test_series_titles(monkeypatch):
    monkeypatch.setattr(E, 'A', A); T = E.series_titles890; B, S, H, P = 'Ascendance of a Bookworm', 'Spice and Wolf', 'Hell Mode', 'Harry Potter'
    r = [(f'a{i}', 'E', f'{B}: Part 1, Volume {i}', [(B, str(i))], '') for i in (1, 2, 3)] + [('x', 'E', 'Part 2 - Apprentice Shrine Maiden Volume 1', [(B, '4')], f'{B} (Light Novel), Part 2 Volume 1')]
    assert T(r) == {'x': f'{B}: Part 2, Volume 1'} and not T(r[1:])  # two volumes are no form
    assert not T([*r[:3], ('x', 'E', 'Part 2 - Apprentice Shrine Maiden Volume 2', [(B, '5')], f'{B} (Light Novel), Part 2 Volume 1')])  # matched with another volume
    s = [(f's{i}', 'E', f'{S}, Vol. {i}', [(S, str(i))], f'{S} (Light Novel), Vol. {i}: Side {i}') for i in (1, 2, 3)]
    assert T([*s, ('x', 'E', 'Spring Log IV', [(S, '21')], f'{S} (Light Novel), Vol. 21: Spring Log IV')]) == {'x': f'{S}, Vol. 21: Spring Log IV'}
    assert T([*s, ('x', 'E', f'{S}, Vol. 23 (Light Novel)', [(S, '23')], f'{S} (Light Novel), Vol. 23: Spring Log VI')]) == {'x': f'{S}, Vol. 23: Spring Log VI'}
    assert not T([*s, ('x', 'E', f'{S}, Vol. 20: Spring Log III', [(S, '20')], f'{S}, Vol. 20: Spring Log III')]) and not T([*s, ('x', 'E', 'Spring Log IV', [(S, '20')], f'{S}, Vol. 21: Spring Log IV')])
    h = [(f'h{i}', 'E', f'{H}: Volume {i}', [(H, str(i))], f'{H}: Volume {i}') for i in (1, 2, 3)]; L = 'The Hardcore Gamer Dominates'
    assert T([*h, *((f'x{i}', 'E', f'{H}, Vol. {i}: {L}', [(H, str(i))], f'{H}, Vol. {i}: {L}') for i in (4, 6))]) == {'x4': f'{H}: Volume 4', 'x6': f'{H}: Volume 6'}
    p = [(f'p{i}', 'E', f'{P} and the {w}', [(P, str(i))], '') for i, w in enumerate(('Goblet of Fire', 'Half-Blood Prince', 'Chamber of Secrets'))]
    assert T([*p, ('x', 'E', 'The Cursed Child', [(P, '7.5')], 'Harry Potter and the Cursed Child')]) == {'x': 'Harry Potter and the Cursed Child'}
    assert not T([('x', 'E', 'The Last Jedi', [('Star Wars', '8')], 'Star Wars: The Last Jedi'), *((str(i), 'E', f'Star Wars: {i} A', [('Star Wars', str(i))], '') for i in range(3))])


def test_audiobook_goes_along(monkeypatch, tmp_path):
    monkeypatch.setattr(E, 'A', A); G, O = 'The Great Cleric', 'The Great Cleric: White-Collar Survival in Another World, Vol. '
    def go(undone=(), other=None):
        monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'LIBRARY_IDS', ['a']); monkeypatch.setattr(A, 'LIB_SERIES_NAMES', {'e': {G.lower()}, 'a': {G.lower()}}); monkeypatch.setattr(A, 'MANUAL_FIELDS', {})
        monkeypatch.setattr(A, 'SAME_TITLE867', {}); monkeypatch.setattr(A, 'CLEAN_TITLE879', {}); monkeypatch.setattr(A, '_JOURNAL_LAST', {'_': True}); monkeypatch.setattr(A, '_UNDONE_VAL', {('a_7', 'title'): set(undone)})
        monkeypatch.setattr(A, 'HC_CACHE', {f'e_{i}e': {'id': i, 't': O + str(i)} for i in range(1, 8)}); monkeypatch.setattr(E, 'hc_books871', lambda ids: ({i: [f'{G}, Vol. {i}', []] for i in ids}, True)); monkeypatch.setattr(E, 'file_opf871', lambda it: None)
        mk = lambda l, i, t: (l, {'id': i, 'path': f'/data/media/books/{"audiobooks" if l == "a" else "ebooks"}/X/{G}/{i.strip("e")} - {G}', 'media': {'tags': [], 'metadata': {'title': t, 'authorName': 'Broccoli Lion', 'seriesName': f'{G} #{i.strip("e")}', 'language': 'English'}}})
        bk = [mk('e', f'{i}e', f'{G}: Volume {i}') for i in (1, 2, 3)] + [mk('e', '7e', O + '7'), mk('a', '7', other or O + '7')]; by, log = {x['id']: x for _, x in bk}, []
        monkeypatch.setattr(E, '_AUDIO_BY750', {('__folder__', E.folder_key739(by['7']['path'])): ('a', by['7'])})
        monkeypatch.setattr(E, 'full', lambda i: log.append(i) or {'media': {'tags': [], 'metadata': dict(by[i]['media']['metadata'])}}); monkeypatch.setattr(A, 'abs_update', lambda iid, k, t, up, em, src: by[iid]['media']['metadata'].update(up) or True)
        E.clean_titles_pass879(bk, False, {}); return by['7e']['media']['metadata']['title'], by['7']['media']['metadata']['title'], log
    assert go()[:2] == (f'{G}: Volume 7',) * 2 and A.guard867('a_7', {'title': (O + '7').upper()}, {'title': f'{G}: Volume 7'}) == {}
    (tmp_path / 'clean_title879.json').unlink(missing_ok=True)
    assert go(undone=[f'{G}: volume 7'.lower()]) == (O + '7', O + '7', [])  # undone on the audiobook: both stay, no request
    assert go(other=f'{G} 7 - Special')[0] == O + '7'  # the audiobook in the folder is called otherwise: twin_step would write it back
