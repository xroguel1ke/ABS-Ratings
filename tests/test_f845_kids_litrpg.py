"""F845: no children's shelf on a LitRPG book, audiobook and e-book."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_series as S
import abs_ratings as A
import ebook_meta as E


def test_kids_litrpg(monkeypatch):
    g = ['Fantasy', "Children's Audiobooks", 'Epic Fantasy', 'LitRPG']
    assert S.genre_dups693(g) == ['Fantasy', 'Epic Fantasy', 'LitRPG']
    c = ['Fantasy', "Children's Audiobooks", 'Horror']; assert S.genre_dups693(c) == c      # Coraline keeps it
    assert S.kids_litrpg845(['LitRPG', "Children's Books", 'Young Adult']) == ['LitRPG', 'Young Adult']
    assert S.kids_litrpg845(None) is None
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(E, '_AUDIO_GENRES752', {S.genre_key(x) for x in g + ['Horror']}); monkeypatch.setattr(E, '_AUDIO_GENRE_NAMES755', {})
    assert not [x for x in E.ebook_genres752(g) if 'hild' in x]
    assert [x for x in E.ebook_genres752(c) if 'hild' in x]


def test_refused_genre_is_no_write(monkeypatch):
    sent = []
    class R: status_code = 200; text = ''
    monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'journal_last', lambda k, f: None); monkeypatch.setattr(A, 'journal_change', lambda *a, **k: None)
    monkeypatch.setattr(A.abs_session, 'patch', lambda u, **k: sent.append(k['json']['metadata']) or R())
    old = {'genres': ['Fantasy', 'LitRPG']}
    assert A.abs_update('i', 'L_i', 'T', {'genres': ["Children's Audiobooks", 'Fantasy', 'LitRPG']}, old, 'audible_meta') and sent == []
    assert A.abs_update('i', 'L_i', 'T', {'genres': ["Children's Audiobooks", 'Epic Fantasy', 'Fantasy', 'LitRPG']}, old, 'audible_meta') and sent == [{'genres': ['Epic Fantasy', 'Fantasy', 'LitRPG']}]


def test_series_fill_leaves_it_out():
    rec = lambda i, g: {'id': i, 'lib': 'L', 'title': i, 'series': [{'name': 'S', 'sequence': i}], 'authors': ['A B'], 'genres': g, 'tags': set(), 'language': 'English'}
    def run(first):
        calls = []
        S.series_genre_fill({'abs_update': lambda *a, **k: calls.append((a[0], a[3])) or True, 'dry_run': False, 'genre_max': 6},
                            [rec('1', first)] + [rec(str(i), ['Fantasy', 'Epic Fantasy', "Children's Audiobooks"]) for i in (2, 3, 4)])
        return [u['genres'] for i, u in calls if i == '1']
    assert run(['Fantasy', 'Epic Fantasy', 'LitRPG']) == []
    assert "Children's Audiobooks" in run(['Fantasy', 'Epic Fantasy'])[0]      # without LitRPG as before
