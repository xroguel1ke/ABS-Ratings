"""F2010 - F2011 (2026-12-25, live imports of two World of Warcraft audiobooks): the brand in front of the title, the publisher's line as subtitle."""
import abs_ratings as A, abs_series as Q, ebook_meta as E

WOW = [{'name': 'World of Warcraft', 'sequence': '6'}]
t = lambda title, ser, *p: Q.own_title810(title, ser if isinstance(ser, list) else [{'name': ser, 'sequence': '2'}], 'English', title, p)


def test_f2010_the_brand_in_front_goes_when_hardcover_says_so():
    assert t('World of Warcraft: Arthas - Rise of the Lich King', WOW, 'Arthas: Rise of the Lich King') == 'Arthas: Rise of the Lich King'
    assert t('Warcraft: The Last Guardian', WOW, 'The Last Guardian') == 'The Last Guardian'
    assert t('Warcraft: The Last Guardian', WOW, None, 'The Last Guardian') == 'The Last Guardian'  # the title that stands here already: Audible's does not come back
    assert t('World of Warcraft: Arthas - Rise of the Lich King', WOW, None) is None and t('Warcraft: The Last Guardian', WOW) is None  # nobody says so


def test_f2010_titles_that_stay():
    m = 'Mission: Impossible to Resist'; assert t(m, 'Impossible Mission', m, 'Impossible to Resist') is None and t('Warcraft: The Last Guardian', WOW, 'Warcraft: The Last Guardian', 'The Last Guardian') is None  # Hardcover has the long one
    for title, ser, hc in (('Khan: Empire of Silver', 'Conqueror', 'Empire of Silver'), ("The Royal Ranger: The Red Fox Clan", "Ranger's Apprentice", 'The Red Fox Clan'), ('Dune: House Atreides', 'Prelude to Dune', 'House Atreides'),
                           ('Dune: House Atreides', 'Dune', 'House Atreides'), ('Star Wars: Outbound Flight', 'Star Wars', 'Outbound Flight'), ('Battlefront II: Inferno Squad', 'Star Wars', 'Inferno Squad'),
                           ('Percy Jackson: The Demigod Files', 'Percy Jackson and the Olympians', 'The Demigod Files'), ('Warcraft: Volume Two', 'World of Warcraft', 'Volume Two'), ('Warcraft: Durotan', 'World of Warcraft', 'Durotan'),
                           ('Warcraft: The Last Guardian', 'World of Warcraft', 'Warcraft: The Last Guardian'), ('Love: Dir verfallen', 'New York Love', 'Dir verfallen'),
                           ('Die Queen: Elizabeth II. - Als junge Frau wurde sie zur Königin', 'Die Queen', 'Elizabeth II.')):
        assert t(title, ser, hc) is None, title
    assert t('The Royal Ranger: The Red Fox Clan', "Ranger's Apprentice: The Royal Ranger", 'The Red Fox Clan') is None  # a sub-series of its own
    q = 'Elizabeth II. - Als Königin regierte sie ein Land, als Ehefrau und Mutter kämpfte sie um Erfüllung'; assert t('Die Queen: ' + q, 'Die Queen', q) is None  # a sentence, no title
    assert t('Lucent Academy: Trinity Awakens: Reverse Harem Romantasy', 'Lucent Academy', 'Trinity Awakens: Reverse Harem Romantasy') is None


def test_f2011_the_publisher_s_line():
    f = lambda s, p='Blizzard Entertainment', n='World of Warcraft': Q.imprint_sub2011(s, [{'name': n, 'sequence': '6'}], p)
    assert f('World of Warcraft: Blizzard Legends') and f('World of Warcraft - Blizzard Legends')
    for s in ('Blizzard Legends', 'World of Warcraft: Rise of the Horde', 'World of Warcraft: Blizzard', 'World of Warcraft: Legends', 'World of Warcraft: Legends of the Blizzard', None): assert not f(s), s
    assert not f('World of Warcraft: Blizzard Legends', 'Simon & Schuster') and not f('World of Warcraft: Blizzard Legends', n='Diablo') and not f('The Horus Heresy: Siege of Terra', 'Black Library', 'The Horus Heresy')
    assert not f('The Fall of the House: The House Collection', 'Random House', 'The Fall of the House')


def test_wiring():
    src = open(A.__file__, encoding='utf-8').read(); eb = open(A.__file__.replace('abs_ratings.py', 'ebook_meta.py'), encoding='utf-8').read()
    assert src.count("(HC_CACHE.get(key) or {}).get('t'), title)") == 1 and src.count("(HC_CACHE.get(key) or {}).get('t'),)") == 1 and src.count('imprint_sub2011(') == 2 and eb.count('imprint_sub2011(') == 2


def test_the_pass_over_the_stock(monkeypatch):
    rows = {'1': ('AU', 'World of Warcraft: Arthas - Rise of the Lich King', '6', 'World of Warcraft: Blizzard Legends'), '2': ('AU', 'Warcraft: The Last Guardian', '5', 'World of Warcraft: Blizzard Legends'), '3': ('EB', 'Warcraft: The Last Guardian', '5', ''),
            '4': ('AU', 'Warcraft: Lord of the Clans', '2', 'A Tale of Thrall')}
    its = {i: {'id': i, 'media': {'metadata': {'title': t_, 'seriesName': f'World of Warcraft #{q}', 'subtitle': s, 'publisher': 'Blizzard Entertainment'}, 'tags': []}} for i, (_, t_, q, s) in rows.items()}; wr = []
    for o, n, v in ((E, 'A', A), (E, 'full', lambda i: its[i]), (E, 'lib_series_names732', lambda l: None), (A, 'LIBRARY_IDS', ['AU']), (A, 'MANUAL_FIELDS', {}), (A, 'DRY_RUN', False),
                    (A, 'HC_CACHE', {'AU_1': {'t': 'Arthas: Rise of the Lich King'}, 'AU_2': {'t': 'The Last Guardian'}, 'EB_3': {'t': 'The Last Guardian'}}), (A, 'abs_update', lambda i, k, t_, u, o_, s, **kw: wr.append((i, u)) or o_.update(u) or True)): monkeypatch.setattr(o, n, v)
    go = lambda: E.own_titles852([(rows[i][0], x) for i, x in its.items()], {}, False)
    go(); assert dict(wr) == {'1': {'title': 'Arthas: Rise of the Lich King', 'subtitle': ''}, '2': {'title': 'The Last Guardian', 'subtitle': ''}, '3': {'title': 'The Last Guardian'}}
    wr.clear(); go(); assert not wr
