import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A
md = lambda t, au='Jeff Wheeler', l='English': {'title': t, 'authorName': au, 'language': l}


def _aud(mp, *titles, l='English'):
    mp.setattr(A, 'HC_CACHE', {**{f'L_a{n}': {'id': 7} for n in range(len(titles))}, 'k': {'id': 7}}); mp.setattr(E, '_AUDIO_HC833', {}); mp.setattr(E, '_AUDIO_ITEM834', {})
    E.index_hc833([('L', {'id': f'a{n}', 'media': {'metadata': md(t, l=l)}}) for n, t in enumerate(titles)])


def test_same_hardcover_book(monkeypatch):
    f = lambda *a, **k: E.hc_twin834('k', md(*a, **k))
    _aud(monkeypatch, "The Maid's War"); assert f("The Maid's War: A Kingfountain prequel")[1]['id'] == 'a0'
    assert not f('Poisonwell') and not f("The Maid's War", au='Ann Other') and not f("The Maid's War", l='German') and not f("The Maid's War 2") and not f("The Maid's War Collection")
    assert E.hc_twin834('other', md("The Maid's War")) is None
    _aud(monkeypatch, 'Iron and Blood'); assert f('Iron & Blood')
    _aud(monkeypatch, 'The 7 ½ Deaths of Evelyn Hardcastle'); assert f('The 7 1/2 Deaths of Evelyn Hardcastle')
    _aud(monkeypatch, "The Maid's War", "The Maid's War"); assert not f("The Maid's War")  # two recordings: which one is not sure
    _aud(monkeypatch, 'Die Zwerge 1', l='German'); assert f('Die Zwerge 01', l='German')


def test_step_takes_the_series(monkeypatch):
    _aud(monkeypatch, "The Maid's War"); w = []
    full = {'e': {'media': {'metadata': {'title': "The Maid's War: A Kingfountain prequel", 'authors': [{'name': 'Jeff Wheeler'}], 'language': 'English', 'series': [{'name': 'Muirwood and Mirrowen', 'sequence': '3'}]}, 'tags': []}},
            'a0': {'media': {'metadata': {'title': "The Maid's War", 'authors': [{'name': 'Jeff Wheeler'}], 'language': 'English', 'series': [{'name': 'Kingfountain', 'sequence': '0.5'}]}}}}
    monkeypatch.setattr(E, 'full', lambda i: full[i]); monkeypatch.setattr(A, 'RESULTS', {'L_a0': {'status': 'ok'}}); monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: w.append(up) or True)
    it = {'id': 'e', 'path': '/x/y', 'media': {'metadata': md("The Maid's War: A Kingfountain prequel")}}; monkeypatch.setitem(A.HC_CACHE, 'L_e', {'id': 7})
    E.twin_step('L', it, {}, {}, {}, {}, False, {})
    assert w and w[0]['series'][0]['name'] == 'Kingfountain' and str(w[0]['series'][0]['sequence']) == '0.5'
