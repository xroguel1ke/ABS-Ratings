"""F1081: canon or Legends is decided once per work - the e-book follows its audiobook, in every kind of run."""
import abs_series as S


def rec(i, title, series, path, year='2005', authors=('Matthew Stover',), asin=None, lib='l'):
    return {'id': i, 'lib': lib, 'title': title, 'subtitle': None, 'series': [{'name': n, 'sequence': q} for n, q in series], 'authors': list(authors), 'tags': set(), 'asin': asin, 'year': year, 'genres': [], 'path': path}


def go(books, **k):
    out = []
    S.franchise_books692({'abs_update': lambda i, key, t, up, *a: out.append((i, [s['name'] for s in up['series']] if 'series' in up else up)) or True, 'dry_run': False, **k}, books); return out


T = 'Episode III: Revenge of the Sith'; FA, FE = 'Matthew Stover/Star Wars Episode III - Revenge of the Sith {Jonathan Davis}', 'Matthew Stover/Star Wars Episode III - Revenge of the Sith'


def test_the_ebook_takes_the_kind_of_its_audiobook_and_a_second_run_is_silent():
    kinds, done = {}, []
    a = rec('a', T, [('Star Wars', None)], FA, asin='B1'); e = rec('e', T, [('Star Wars Legends', None)], FE)
    ctx = {'franchise_members': {'B1': [{'name': 'Star Wars', 'sequence': '19'}]}, 'kinds_out': kinds, 'kinds_done': done}
    assert go([a], **ctx) == [] and done and go([e], twin_kinds=kinds) == [('e', ['Star Wars'])]
    assert go([a], **ctx) == [] == go([e], twin_kinds=kinds)
    assert go([rec('x', T, [('Star Wars', None)], 'Other/Book')], twin_kinds={}) == [('x', ['Star Wars Legends'])]  # no audiobook: the year


def test_the_folder_goes_before_the_title_and_sub_series_follow_too():
    kinds = {}
    go([rec('a', 'Revenge', [('Star Wars', None)], FA), rec('b', T, [('Star Wars Legends', None)], 'Patricia Wrede/Novel {X}', authors=['Patricia Wrede'])], kinds_out=kinds, kinds_done=[], twin_kinds=None)
    assert go([rec('e', T, [('Star Wars', None)], FE)], twin_kinds=kinds) == []
    k = {('title', 'rogue squadron', S.author_key('Michael A. Stackpole')): {('Star Wars', 'legends')}}
    r = rec('e', 'Rogue Squadron', [('Star Wars: X-Wing', '1'), ('Star Wars', None)], 'x/y', year='2016', authors=['Michael A. Stackpole'])
    assert go([r], twin_kinds=k) == [('e', ['Star Wars Legends: X-Wing', 'Star Wars Legends'])] and go([r], twin_kinds=k) == []


def test_audiobooks_that_could_not_be_read_change_nothing():
    for n in ('Star Wars', 'Star Wars Legends'): assert go([rec('e', T, [(n, None)], FE)], twin_kinds=None) == []


def test_the_single_mode_says_nothing_by_its_umbrella(monkeypatch):
    monkeypatch.setenv('FRANCHISE_UMBRELLA_MODE', 'single')
    assert S.decided_kinds1081([{'name': 'Star Wars'}]) == set() and S.decided_kinds1081([{'name': 'Star Wars Legends: X-Wing'}, {'name': 'Star Wars'}]) == {('Star Wars', 'legends')}
    monkeypatch.delenv('FRANCHISE_UMBRELLA_MODE'); assert S.decided_kinds1081([{'name': 'Star Wars Legends'}]) == {('Star Wars', 'legends')} == S.decided_kinds1081([{'name': 'Star Wars: Legends'}]) and S.decided_kinds1081([{'name': 'Discworld'}]) == set()
