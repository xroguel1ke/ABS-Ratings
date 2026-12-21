import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A


def test_marks():
    f = A.clean_marks793
    assert f('**This program is read by X.** Go') == 'This program is read by X. Go' and f('a f***ing delight') == 'a f***ing delight'
    assert f('*** OVER A MILLION ***') .strip() == 'OVER A MILLION' and f('AN *ELLE* BEST') == 'AN ELLE BEST' and f('5 * 3 = 15') == '5 * 3 = 15'
    assert f('Steinbeck\u00e2\u20ac\u2122s tough') == 'Steinbeck\u2019s tough' and f('caf\u00c3\u00a9 \u00e2\u20ac\u0153x') == 'caf\u00e9 \u201cx' and f('Âge d\u2019or, Ãngel') == 'Âge d\u2019or, Ãngel'
    assert f('sad **now*') and f('no stars') == 'no stars'


def _run(monkeypatch, em, eds, desc='', others=()):
    monkeypatch.setattr(E, '_EB_ISBN755', {}); monkeypatch.setattr(E, '_EB_INFO792', {}); monkeypatch.setattr(E, '_EB_TEXT792', {}); monkeypatch.setattr(E, '_AUDIO_BY750', {})
    for k, t, i, d in (('L_1', em['title'], em.get('isbn'), em.get('description')),) + tuple(others):
        E._EB_INFO792[k] = t
        if i: E._EB_ISBN755.setdefault(E.isbn13_755(i), set()).add(k)
        if x := E.text_key792(d): E._EB_TEXT792.setdefault(('L', x), set()).add(k)
    monkeypatch.setattr(E, 'full', lambda i: {'media': {'metadata': em, 'tags': []}}); monkeypatch.setattr(A, 'HC_CACHE', {'L_1': {'id': 7}}); monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'HC_STATE', {})
    monkeypatch.setattr(E, 'editions766', lambda h: {'editions': eds, 'books_by_pk': {'description': desc}}); monkeypatch.setattr(E, 'hc_ask760', lambda *a, **k: {'own': []}); monkeypatch.setattr(E, 'apple_description770', lambda *a, **k: '')
    got = {}; monkeypatch.setattr(A, 'abs_update', lambda iid, key, t, up, old, src, **k: got.update(up) or True)
    E.isbn_pub_step755('L', {'id': '1', 'path': '/x'}, False, {}); return got


def test_shared_isbn_and_junk(monkeypatch):
    em = {'title': 'The Fifth Elephant', 'isbn': '9781407035208', 'language': 'English', 'authors': [{'name': 'Terry Pratchett'}], 'description': '3', 'asin': 'fb8efd54-d175-4268-ad71-faf62a5404e9'}
    oth = (('L_2', 'The Books of Earthsea', '9781407035208', ''),)
    u = _run(monkeypatch, em, [], others=oth); assert u['isbn'] == '' and u['asin'] == '' and u['description'] == ''
    u = _run(monkeypatch, em, [{'isbn_13': '9781407035208', 'reading_format_id': 4, 'language': {'language': 'English'}}], others=oth); assert u.get('isbn', 'x') != ''
    u = _run(monkeypatch, em, [], others=(('L_2', 'The Fifth Elephant', '9781407035208', ''),)); assert u.get('isbn') is None


def test_text_of_another_volume(monkeypatch):
    blurb = 'No killing Goblins. So reads the sign outside of The Wandering Inn, a small building run by a young woman named Erin Solstice who came from another world and serves pasta to anyone who behaves. She fights off monsters with a frying pan and makes friends with the ones that talk, and slowly the inn becomes a home for all of them.'
    own = 'Ryoka Griffin runs north through the snow while an army of the undead gathers below the ruins, and the Horns of Hammerad have to decide who is worth saving before winter ends. Behind them the Goblin Lord marches on the city, and nobody in the walls believes that the danger is real until the first signal fires burn on the hills.'
    em = {'title': 'The Wandering Inn: Volume 5', 'isbn': '', 'language': 'English', 'authors': [{'name': 'pirateaba'}], 'description': '<p>' + blurb + '</p>'}
    assert own[:40] in _run(monkeypatch, em, [], desc=own, others=(('L_2', 'The Wandering Inn: Volume 4', '', blurb),))['description']
    assert 'description' not in _run(monkeypatch, em, [], desc=blurb, others=(('L_2', 'The Wandering Inn: Volume 4', '', blurb),)) and 'description' not in _run(monkeypatch, em, [], desc=own)


def test_f794_language(monkeypatch):
    read = []; monkeypatch.setattr(E, 'text_language751', lambda i: read.append(i) or {'en': 'English', 'de': 'German', 'x': ''}[i])
    en, de = 'The kingdom of Araluen prepares for war and the ranger is on his way to the bridge with his friend.', 'Der erste Teil der Prophezeiung ist eingetreten und die Mächte des Bösen sind nicht mehr auf der Seite von ihm.'
    f = E.language751
    assert f('German', 'en', 'The Burning Bridge', en) == 'English' and f('English', 'de', 'Eragon II', de) == 'German' and f('German', 'en', 'The Burning Bridge', '') == 'English'
    assert f('German', 'de', 'Goldstein', en) is None and f('German', 'x', 'Goldstein', en) is None      # German text with an English description: the field is right
    read.clear(); assert f('English', 'en', 'The Burning Bridge', en) is None and f('German', 'de', 'Der Augensammler', de) is None and f('de', 'de', 'X', '') == 'German' and not read   # no doubt: the file is not read
