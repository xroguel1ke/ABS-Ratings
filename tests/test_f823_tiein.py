import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, abs_series as S, ebook_meta as E


def test_rule():
    assert S.tiein_litrpg823('Tie-In', ['Fantasy', 'LitRPG']) and S.tiein_litrpg823('Tie-In', None, ['GameLit'])
    assert not S.tiein_litrpg823('Tie-In', ['Fantasy'], None) and not S.tiein_litrpg823('Dragons', ['LitRPG'])


def test_ebook(monkeypatch):
    monkeypatch.setattr(E, 'A', A, raising=False)
    assert E.ebook_tags752([], ['Tie-In', 'Dragons'], '', None, ['LitRPG']) == ['Dragons']
    assert E.ebook_tags752([], ['Tie-In'], '', None, ['Science Fiction']) == ['Tie-In']


def _rec(genres, themes=()):
    return {'id': 'b', 'lib': 'L', 'title': 'T', 'tags': set(), 'media_tags': ['Tie-In', 'mine'], 'genres': genres, 'series': [], 'narrators': [], 'description': '', '_themes': set(themes)}


def test_audiobook_and_second_run():
    out = []
    ctx = {'abs_update': lambda *a, **k: out.append(k['tags']) or True, 'dry_run': False}
    r = _rec(['Fantasy', 'LitRPG'], ['Tie-In']); assert S.manage_tags(ctx, [r]) == 1 and out == [['mine']]
    assert S.manage_tags(ctx, [r]) == 0 and S.manage_tags(ctx, [_rec(['Science Fiction'])]) == 0


def test_ebook_is_looked_at_again():
    it = lambda tags, g: {'media': {'tags': tags, 'metadata': {'genres': g}}}
    assert E.tiein823(it(['Tie-In'], ['LitRPG']), S.tiein_litrpg823)
    for x in (it(['Tie-In', 'lock_tags'], ['LitRPG']), it(['Tie-In'], ['Fantasy']), it(['Dragons'], ['LitRPG']), {}): assert not E.tiein823(x, S.tiein_litrpg823)
