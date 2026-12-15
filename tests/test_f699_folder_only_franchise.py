"""F699 (live 2026-12-15): after the Star Wars folder rename 'Matthew Stover/Star Wars Legends - Clone Wars/01 - Shatterpoint {...}' the
folder-only series step removed 'Star Wars Legends: Clone Wars' every run (Audible lists 'Star Wars - A Clone Wars Novel - Legends'),
franchise_books692 added it back - ping-pong; the book kept only the umbrella."""
import time
from test_series_numbers import rec, ctx
import abs_series as S


def test_franchise_sub_series_never_dropped_as_folder_only():
    c, _ = ctx(); c['audible_series_names'] = {'Star Wars - A Clone Wars Novel - Legends', 'Star Wars: Legends'}; c['new_book_days'] = 30
    folder = 'Star Wars Legends - Clone Wars'
    r = rec(1, 'Shatterpoint', '2003', [('Star Wars Legends: Clone Wars', '1'), ('Star Wars Legends', None)], f'Matthew Stover/{folder}/01 - Shatterpoint {{Sullivan Jones}}', author='Matthew Stover')
    r['added'] = time.time() * 1000
    assert S.drop_folder_only_series(c, [r]) == 0
    assert [x['name'] for x in r['series']] == ['Star Wars Legends: Clone Wars', 'Star Wars Legends']


def test_plain_folder_only_series_still_dropped():
    c, _ = ctx(); c['audible_series_names'] = {'Tales of Witness (Malazan Universe)'}; c['new_book_days'] = 30
    folder = 'Malazan (In-World Chronological Order)'
    new = rec(2, 'No Life Forsaken', '2025', [(folder, '2'), ('Tales of Witness (Malazan Universe)', '2')], f'Steven Erikson/{folder}/2 - No Life Forsaken', author='E')
    new['added'] = time.time() * 1000
    assert S.drop_folder_only_series(c, [new]) == 1
