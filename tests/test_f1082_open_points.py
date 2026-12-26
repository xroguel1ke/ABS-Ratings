"""F1082-F1088: the rest of the list of open main fields - every rule through the real MF.run / abs_update, both editions, a second run writes nothing."""
import json
import time
import abs_ratings as A
import ebook_meta as E
import main_fields as MF
from test_f924_main_fields import AU, EB, lib  # noqa: F401 (the small library)


def nf(lib, key):
    it = lib.its[key.split('_')[1]]; it['path'] = it['path'].replace('/audiobooks/', '/non_fiction_audiobooks/').replace('/ebooks/', '/non_fiction_books/'); return key


def reload(lib):
    """What guard() knows after the next start: the state as the file gives it back."""
    d = json.loads(json.dumps(MF.STATE)); MF.STATE.clear(); MF.STATE.update(d); lib.out.clear()


def write(lib, key, up, src='audible_meta'): A.abs_update(key.split('_')[1], key, lib.md(key)['title'], up, lib.md(key), src); return list(lib.out)


def test_f1082_the_subtitle_in_the_title(lib):
    h = 'The Hidden Reality: Parallel Universes'
    a = nf(lib, lib.add(AU, 'a', h, ['Brian Greene'], asin='B0A', aud={'title_raw': 'The Hidden Reality', 'subtitle_raw': 'Parallel Universes'}, folder='Brian Greene/The Hidden Reality')); e = nf(lib, lib.add(EB, 'e', h, ['Brian Greene'], folder='Brian Greene/The Hidden Reality'))
    c = nf(lib, lib.add(EB, 'c', 'Collapse: How Societies Choose', ['Jared Diamond'])); k = nf(lib, lib.add(EB, 'k', 'King: A Life', ['Jonathan Eig'])); A.HC_CACHE.update({c: {'id': 1, 'slug': 'collapse'}, k: {'id': 2, 'slug': 'king-a-life'}})
    z = nf(lib, lib.add(AU, 'z', 'Cicero: The Life', ['Anthony Everitt'], asin='B0Z', aud={'title_raw': 'Cicero: The Life'})); y = nf(lib, lib.add(EB, 'y', 'Cicero: The Life', ['Anthony Everitt'])); A.HC_CACHE.update({z: {'id': 3, 'slug': 'cicero'}, y: {'id': 3, 'slug': 'cicero'}})  # Audible's own title: both keep it
    lib.add(EB, 'n', 'Nova Terra: Titan', ['Seth Ring']); A.HC_CACHE['eblib_n'] = {'id': 4, 'slug': 'nova-terra'}  # a novel
    assert sorted(lib.run()) == sorted([(x, f, v) for x in (a, e) for f, v in (('title', 'The Hidden Reality'), ('subtitle', 'Parallel Universes'))] + [(c, 'title', 'Collapse'), (c, 'subtitle', 'How Societies Choose'), (k, 'title', 'King'), (k, 'subtitle', 'A Life')]) and lib.run() == []  # F2434: 'King: A Life' is Hardcover's own form, colon and all
    reload(lib); assert write(lib, c, {'title': 'Collapse: How Societies Choose'}, 'ebook_hc725') == [] and write(lib, c, {'title': 'Upheaval'}, 'ebook_hc725')
    assert MF.split1082('A: B', 'has one', 'a') is None and MF.split1082('Humans: A History', '', 'humans-2014') == ('Humans', 'A History') and MF.split1082('Humans: A History', '', 'humans-a-history') is None


def test_f1082_the_ebook_follows_an_audiobook_that_has_it_apart(lib):
    nf(lib, lib.add(AU, 'a', 'Rubicon', ['Tom Holland'], subtitle='The Triumph', status='not_found')); e = nf(lib, lib.add(EB, 'e', 'Rubicon: The Triumph and Tragedy', ['Tom Holland'], folder='Tom Holland/Rubicon'))
    assert sorted(lib.run()) == [(e, 'subtitle', 'The Triumph'), (e, 'title', 'Rubicon')] and lib.run() == []


def test_f1082_another_book_of_that_name_gives_no_subtitle(lib):
    nf(lib, lib.add(AU, 'a', 'Sapiens', ['Yuval Noah Harari'], subtitle='A Brief History of Humankind')); e = nf(lib, lib.add(EB, 'e', 'Sapiens: A Graphic History', ['Yuval Noah Harari'])); A.HC_CACHE[e] = {'id': 1, 'slug': 'sapiens'}
    for i, t in (('r', 'Rome: The Republic'), ('s', 'Rome: The Empire')): A.HC_CACHE[nf(lib, lib.add(EB, i, t, ['Mary Beard']))] = {'id': 2, 'slug': 'rome'}  # two books, one address
    v = nf(lib, lib.add(EB, 'v', 'The Story of Civilization: Our Oriental Heritage', ['Will Durant'], [('The Story of Civilization', '1')])); A.HC_CACHE[v] = {'id': 3, 'slug': 'the-story-of-civilization'}
    assert lib.run() == [] and MF.split1082('The Civil War: Volume 2', '', 'the-civil-war') is None and MF.split1082('Rome: IV', '', 'rome') is None


def test_f1083_the_missing_article(lib):
    T, t = MF.plain1083, 'Soul of an Octopus'; h = 'The Soul of an Octopus: A Surprising Exploration'
    assert T(t, h, '<b>The Soul of an Octopus</b> is a book') == 'The Soul of an Octopus' and T(t, h, '') is None and T(t, h, 'the Soul of an Octopus') is None and T(t, h, 'The Soul of an Octopus. Soul of an Octopus') is None
    assert T(t, t, 'The Soul of an Octopus') is None and T('World Nexus', 'The World Nexus', 'The World Nexus') is None and T('The ' + t, h, 'The Soul of an Octopus') is None
    a = lib.add(AU, 'a', t, ['Sy Montgomery'], asin='B0A', aud={'title_raw': t}, description='In The Soul of an Octopus she dives.'); e = lib.add(EB, 'e', t, ['Sy Montgomery']); A.HC_CACHE.update({a: {'id': 1, 't': h}, e: {'id': 1, 't': h}})
    assert sorted(lib.run()) == [(a, 'title', 'The ' + t), (e, 'title', 'The ' + t)] and lib.run() == []  # one edition's text speaks for both
    reload(lib); assert write(lib, a, {'title': t}) == []


def test_f1084_a_world_or_another_book_is_no_subtitle(lib):
    w = 'Warhammer 40,000'; lib.add(AU, 'x', 'Dark Imperium', ['Guy Haley'], [(f'Dark Imperium: {w}', '1')]); lib.add(AU, 'y', 'Duty Calls', ['Sandy Mitchell'], [(f'Ciaphas Cain: {w}', '5')]); lib.add(AU, 'y2', 'Carcharodon', ['Robbie MacNiven'], [(f'Space Marine Conquests: {w}', '5')])
    a = lib.add(AU, 'a', 'Sabbat War', ['Dan Abnett'], subtitle=w); e = lib.add(EB, 'e', 'Sabbat War', ['Dan Abnett'], subtitle=w); s = [('The Inheritance Cycle', '1')]
    lib.add(EB, 'f', 'Eragon', ['Christopher Paolini'], s); g = lib.add(EB, 'g', 'The Fork', ['Christopher Paolini'], [('The Inheritance Cycle', '4.5')], subtitle='Eragon'); lib.add(EB, 'o', 'Other', ['Somebody Else'], s, subtitle='Eragon')
    assert sorted(lib.run()) == [(a, 'subtitle', ''), (e, 'subtitle', ''), (g, 'subtitle', '')] and lib.run() == []
    reload(lib); assert MF.STATE['worlds'] == {'s': ['warhammer 40 000']} and write(lib, a, {'subtitle': w}) == []
    assert MF.worlds1084(['A: X Z', 'A: Y Z', 'B: Y Z']) == set() == MF.worlds1084(['A: Legacy', 'B: Legacy', 'C: Legacy']) and MF.worlds1084(['A: Y Z', 'B: Y Z', 'C: Y Z']) == {'y z'} == MF.worlds1084(['A: Y Z', 'B: Y Z'], {'y z'})


def test_f1084_the_other_edition_of_the_same_volume_is_no_other_book(lib):
    s = 'Conqueror'; lib.add(AU, 'a', 'Genghis', ['Conn Iggulden'], [(s, '1')], subtitle='Birth of an Empire'); lib.add(EB, 'e', 'Birth of an Empire', ['Conn Iggulden'], [(s, '1')])
    assert lib.run() == []


def test_f1085_a_novel_is_no_series(lib):
    def book(i, t, hc_series='', aud_series=(), l=AU, y='1990'): k = lib.add(l, i, t, ['Guy Kay'], [(t, '1')], asin='B0' + i, year=y, aud={'title_raw': t, 'meta_raw': {'series': list(aud_series)}}); A.RESULTS.setdefault(k, {'compare': {}})['compare']['Reihe'] = ['', '', hc_series]; A.HC_CACHE[k] = {'id': 1, 't': t}; return k
    a = book('a', 'Tigana'); e = lib.add(EB, 'e', 'Tigana', ['Guy Kay'], [('Tigana', '1')])
    book('j', 'Jaws', 'Jaws #1'); book('d', 'The Devils', '', [{'name': 'The Devils', 'part': '1'}]); lib.add(EB, 'n', 'Made Things', ['Guy Kay'], [('Made Things', '1')]); book('w', 'Even If This Love', y=str(time.localtime().tm_year - 7)); book('u', 'No Year', y='')  # the first volume of a new series
    assert sorted(lib.run()) == [(a, 'series', []), (e, 'series', [])] and lib.run() == []
    reload(lib); assert write(lib, a, {'series': [{'name': 'Tigana', 'sequence': '1'}]}, 'folder_series') == []
    lib.md(a)['series'] = []; A.RESULTS[a]['compare']['Reihe'] = ['', '', 'Tigana #1']; lib.run(); assert 'so1' not in MF.STATE.get(a, {}) and 'so1' not in MF.STATE.get(e, {})  # a source names it now
    A.RESULTS[a]['compare']['Reihe'] = ['', '', '']; lib.md(a)['series'] = [{'name': 'Tigana', 'sequence': '1'}]; lib.md(a)['seriesName'] = 'Tigana #1'; lib.run(); assert MF.STATE[a]['so1']
    lib.add(AU, 'z', 'Tigana Returns', ['Guy Kay'], [('Tigana', '2')]); lib.run(); assert 'so1' not in MF.STATE.get(a, {})


def test_f1086_one_number_for_two_works(lib):
    s = 'The Maze Runner'; a = lib.add(AU, 'a', 'The Maze Cutter', ['James Dashner'], [(s, '6')], asin='B0A', aud={'title_raw': 'The Maze Cutter', 'meta_raw': {'series': [{'name': s, 'part': '6'}]}})
    f = lib.add(EB, 'f', 'The Maze Runner Files', ['James Dashner'], [(s, '6')]); assert lib.run() == []  # no source speaks about it
    A.RESULTS[f] = {'compare': {'Reihe': ['', '', s]}}; assert lib.run() == []  # an e-book has no comparison of its own
    E_ = E.answer_get855; E.answer_get855 = lambda k: {'b': ['The Maze Runner Files', s]} if k == E.key863(7) else None
    try:
        A.HC_CACHE[f] = {'id': 7}; assert lib.run() == [(f, 'series', [(s, None)])] and lib.run() == []
        reload(lib); assert write(lib, f, {'series': [{'name': s, 'sequence': '6'}]}, 'folder_number') == [] and write(lib, f, {'series': [{'name': s, 'sequence': '5.5'}]}, 'folder_number') == [(f, 'series', [(s, '5.5')])]
    finally: E.answer_get855 = E_


def test_f1087_who_wrote_the_radio_play(lib):
    def play(i, t, sub, au, hc): k = lib.add(AU, i, t, au, asin='B0' + i, aud={'title_raw': t, 'subtitle_raw': sub}); A.RESULTS[k]['compare']['Autor'] = ['', '', hc]; return k
    au = ['Sebastian Fitzek', 'Johanna Steiner']; a = play('a', 'Passagier 23', 'Das ungekürzte Hörspiel', au, 'Sebastian Fitzek'); e = lib.add(EB, 'e', 'Passagier 23', au)
    play('b', 'Der Heimweg', 'Ungekürzte Lesung', au[:1] + ['Karl Wer'], 'Sebastian Fitzek'); play('c', 'Good Omens', 'A BBC Radio 4 dramatisation', ['Terry Pratchett', 'Neil Gaiman'], 'Terry Pratchett'); lib.add(EB, 'g', 'Stardust', ['Neil Gaiman'])
    play('q', 'Executive Power', '[Dramatized Adaptation]', ['Brian Andrews', 'Jeffrey Wilson'], 'Brian Andrews')  # the novel with a cast: Audible names who wrote it
    assert sorted(lib.run()) == [(a, 'authors', au[:1]), (e, 'authors', au[:1])] and lib.run() == []
    reload(lib); assert write(lib, a, {'authors': [{'name': n} for n in au]}) == [] and write(lib, e, {'authors': [{'name': n} for n in au]}, 'ebook_twin725') == []


def test_f1088_the_range_audible_names():
    t, n = 'Dämonenblut / Nachtfeuer / Perlmond', 'Die Chroniken von Waldsee'; O = E.omnibus1088
    r = O([('a', t, f'{t} / {n} Trilogie 1-3', [(n, None)]), ('e', t, '', [(n, '5')]), ('x', 'Other', '', [(n, '4')])])
    assert {k: v[:2] for k, v in r.items()} == {'a': (n, '1-3'), 'e': (n, '1-3')} and O([('a', t, f'{n} 1-3', [(n, '1-3')])]) == {}
    assert O([('a', 'A / B', f'{n} 1-3', [(n, None)])]) == {} == O([('a', t, f'{n}, Band 2', [(n, None)])]) == O([('a', 'Perlmond', f'{n} 1-3', [(n, None)])])


def test_f1089_who_tagged_the_file(lib, monkeypatch):
    N = MF.no_credit1089
    for s in ("[Tagged By 'Pamar']", 'Ripped by XYZ', '(scanned and proofed by A Friend)', 'Getaggt von Hans', '{Uploaded by: me}', '[gescannt und korrigiert von Team Buch]'): assert N(s) == '' and MF.clean_subtitle(s, '', []) == '', s
    for s in ('(Astrophysically Speaking)', '(And Why Anything That Can Happen, Does)', "A Tor.Com Original Prequel to 'Vicious'", 'Read by the Author', 'How Rome Was Converted by One Man', 'Tagged', 'Scanned by the Light of a Thousand Dying Suns'): assert N(s) == s and MF.clean_subtitle(s, '', []) == s, s
    assert N('A Life [Encoded by me]') == 'A Life' and N('Dune (ripped by me)', False) == 'Dune' and N('Ripped by Fate', False) == 'Ripped by Fate' and N('[Tagged by me]', False) == '[Tagged by me]'
    c = "[Tagged By 'Pamar']"; a = lib.add(AU, 'a', 'The Force Unleashed', ['Sean Williams'], subtitle=c); e = lib.add(EB, 'e', 'Dune [scanned by me]', ['Frank Herbert'], subtitle='A Novel of Arrakis (proofed by me)')
    assert sorted(lib.run()) == [(a, 'subtitle', ''), (e, 'subtitle', 'A Novel of Arrakis'), (e, 'title', 'Dune')] and lib.run() == []
    assert write(lib, a, {'subtitle': c}) == []
    monkeypatch.setattr(A, 'file_tag_subtitle', lambda it: c); lib.md(a)['subtitle'] = c  # a scan put it back from the file: gone again, though the last write already was ours
    assert lib.run() == [(a, 'subtitle', '')]


def test_f1089_the_import_whose_tags_name_only_the_publisher(caplog):
    """The real book step: Audible's edition is verified by the import's own ASIN and the length (F691), so a tag's subtitle Audible does not have is judged there, too ('decided after
    Hardcover' - there is no Hardcover here). Another reader in the tags (and another title: F671) is no verified edition."""
    from test_behaviour_r101 import _product, run_book
    def judged(narrator, author):
        A.SERIES_BOOKS.clear(); caplog.clear(); p = _product('B0D2S5RF7L', 'The Force Unleashed: Star Wars Legends', None, 'Star Wars: The Force Unleashed', '1', minutes=741, author='Sean Williams', narrator='Marc Thompson'); p['publisher_name'] = 'Random House Audio'
        with caplog.at_level('INFO'): run_book('Star Wars Legends - The Force Unleashed [I]', 'Some Line From The File', 'Star Wars Legends', None, p, author=author, narrator=narrator, new=True)
        return "'Some Line From The File': Audible's verified edition has none" in caplog.text
    assert judged('Random House Audio', 'Random House Audio') and not judged('Somebody Else', 'Sean Williams')
