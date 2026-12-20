"""F729 (user 2026-12-20): e-book libraries - twin transfer from the processed audiobook, Hardcover sure matches only, verified year only."""
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', tempfile.mkdtemp())
import abs_ratings as A  # noqa: E402
import ebook_meta as E  # noqa: E402

E.A = A


def eb(t, s=None, seq=''):
    return {'title': t, 'authors': [{'name': 'X Y'}], 'series': [{'name': s, 'sequence': seq}] if s else []}


def test_search_title_cleanup():
    c = E.clean_search_title
    assert c('Death: Genesis 4: An Isekai LitRPG') == 'Death: Genesis 4'
    assert c('Reckoning (Songs of Chaos Book 4)') == 'Reckoning'
    assert c('The Goblin Horde: A LitRPG Adventure') == 'The Goblin Horde'
    assert c('Hyperion Cantos [02] - The Fall of Hyperion(elib.cc)') == 'The Fall of Hyperion'
    assert c('Magic Slays kd-5') == 'Magic Slays'
    for t in ('Dune', 'Catch-22', 'Mistborn: The Final Empire', '1984'): assert c(t) == t


def test_num_zero():  # New Spring #0 vs Hardcover 0.0 was rejected ('' != '0')
    assert E.num(0.0) == E.num('0') == '0' and E.num('2.0') == '2' and E.num(None) == ''


def test_hc_same_book(monkeypatch):
    monkeypatch.setattr(A, 'hc_sure_match', lambda *a, **k: True)
    monkeypatch.setattr(A, 'match_author', lambda *a: True)
    monkeypatch.setattr(A, 'hc_foreign697', lambda *a: False)
    hc = lambda t, s=(): {'title': t, 'authors': ['X Y'], 'series': list(s)}
    # 12 Miles Below VII landed on the web serial (roman volume number unseen)
    assert not E.hc_same_book(eb('12 Miles Below VII: Path', '12 Miles Below'), hc('12 Miles Below (Web Serial)'))[0]
    assert not E.hc_same_book(eb('12 Miles Below VII: Path', '12 Miles Below'), hc('12 Miles Below', [('12 Miles Below', 1)]))[0]
    # the number in the series NAME is no volume number
    assert E.hc_same_book(eb('12 Miles Below IV: The Mite Forge', '12 Miles Below'), hc('The Mite Forge', [('12 Miles Below', 4)]))[0]
    assert E.hc_same_book(eb('Beneath the Dragoneye Moons 7: Return to Remus'), hc('Return to Remus', [('Beneath the Dragoneye Moons', 7)]))[0]
    assert not E.hc_same_book(eb('Beneath the Dragoneye Moons 7: Return to Remus'), hc('Return to Remus', [('Beneath the Dragoneye Moons', 6)]))[0]
    assert E.hc_same_book(eb('New Spring', 'The Wheel of Time', '0'), hc('New Spring', [('The Wheel of Time', 0.0)]))[0]


def test_same_book_twin():
    a = lambda t, s=None, seq='', sub='': {'title': t, 'subtitle': sub, 'authors': [{'name': 'Y, X'}], 'series': [{'name': s, 'sequence': seq}] if s else []}
    assert E.same_book(a('Melody of Mana 5'), a('Melody of Mana', 'Melody of Mana', '1'))[0] is False
    assert E.same_book(a('Space Team: The Search for Splurt'), a('Space Team', 'Space Team', '1'))[0] is False
    assert E.same_book(a('The Way of Kings', 'Stormlight', '1'), a('The Way of Kings', 'Stormlight', '1.0'))[0] is True


def test_year_only_when_verified(monkeypatch):
    monkeypatch.setattr(A, 'RESULTS', {})
    j = {'k': [{'new': '2001', 'source': 'book_year'}]}
    assert not E.year_verified('k', 2001, j)                  # Hardcover's plain year of 2026-11 (Krieg der Zwerge) - not sure
    assert E.year_verified('k', 2004, {'k': [{'new': '2004', 'source': 'year_wikidata'}]})
    up, notes = E.ebook_updates({'title': 'T'}, {'title': 'T', 'publishedYear': '2001'}, 'k', j)
    assert 'publishedYear' not in up and any('year' in n for n in notes)


def test_run_task_due_selection(monkeypatch, tmp_path):
    now = int(time.time() * 1000)
    lib = [{'id': 'new', 'updatedAt': now}, {'id': 'same', 'updatedAt': now - 10000}, {'id': 'changed', 'updatedAt': now},
           {'id': 'old', 'updatedAt': 1}, {'id': 'yp', 'updatedAt': 1}]
    for it in lib: it.update(media={'metadata': {'title': it['id']}}, path='/p/' + it['id'])
    sf = str(tmp_path / 's.json')
    A.rw_json(sf, {'same': {'t': now}, 'changed': {'t': now - 5000}, 'old': {'t': now - 100 * 86400000}, 'yp': {'t': now, 'yp': True}})
    seen = []
    monkeypatch.setattr(E, 'items', lambda lid: lib if lid == 'EB' else [])
    monkeypatch.setattr(E, 'twin_step', lambda lid, it, *a: seen.append(('twin', it['id'])))
    monkeypatch.setattr(E, 'hc_step', lambda lid, iid, st: seen.append(('hc', iid)) or ('pending' if iid == 'new' else None))
    monkeypatch.setattr(E, 'load_year_journal', lambda: {})
    monkeypatch.setattr(A, 'LIBRARY_IDS', ['AB'])
    monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True)
    monkeypatch.setattr(A, 'HC_STATE', {})
    st = E.run_task(A, ['EB'], sf, max_books=10, refresh_days=90)
    ids = {i for _, i in seen}
    assert ids == {'new', 'changed', 'old', 'yp'} and st['done'] == 4
    assert ('twin', 'yp') not in seen                       # year pending only: no twin step again
    s = A.rw_json(sf)
    assert s['new'].get('yp') and not s['yp'].get('yp')     # the year waits / was done


def test_folder_mismatch():
    it = lambda path, t, rel='': {'path': path, 'relPath': rel, 'media': {'metadata': {'title': t}}}
    assert E.folder_mismatch(it('/data/media/books/ebooks/Tolkien, J.R.R/Middle Earth/1 - The Hobbit', 'Season of Storms'))
    assert E.folder_mismatch(it('/data/media/books/ebooks/pirateaba/The Wandering Inn (Web)/4 - The Wandering Inn Volume 4', 'Storm Front'))
    assert not E.folder_mismatch(it('/data/media/books/ebooks/Tolkien, J.R.R/Middle Earth/1 - The Hobbit', 'The Hobbit, or There and Back Again'))
    assert not E.folder_mismatch(it('/data/media/books/ebooks/Reki Kawahara/Sword Art Online/10 - Sword Art Online 10', 'Sword Art Online 10: Alicization Running'))
    assert not E.folder_mismatch(it('/data/media/books/ebooks/Robert Blaise/1% Lifesteal/05 - 1% Lifesteal (Volume 5) A LitRPG Adventure', '1% Lifesteal: A LitRPG Adventure'))


def test_file_faults_same_file_twice():
    it = lambda i, path, size, added: {'id': i, 'path': path, 'size': size, 'addedAt': added, 'media': {'metadata': {'title': i, 'authorName': 'Robert Blaise'}}}
    base = '/data/media/books/ebooks/Robert Blaise/1% Lifesteal/'
    day = 86400000
    ff = E.file_faults([('L', it('b1', base + '01 - 1% Lifesteal', 2661139, 1 * day)), ('L', it('b5', base + '05 - 1% Lifesteal (Volume 5)', 2661139, 30 * day)),
                        ('L', it('b2', base + '02 - 1% Lifesteal, Volume 2', 999999, 30 * day))])
    assert list(ff) == ['L_b5'] and ff['L_b5']['kind'] == 'ebook_wrong_file' and '01 - 1% Lifesteal' in ff['L_b5']['reason']
    fp = '/data/media/books/ebooks/Kanata Yanagino/The Faraway Paladin/'   # copied together: both wrong
    ff = E.file_faults([('L', it('p1', fp + '03.1 - Primus', 33786368, 30 * day)), ('L', it('p2', fp + '03.2 - Secundus', 33786368, 30 * day + 1000))])
    assert set(ff) == {'L_p1', 'L_p2'}
    # same size, other author: no fault
    assert not E.file_faults([('L', it('x', '/data/media/books/ebooks/A/S/1 - X', 422380, 1)), ('L', it('y', '/data/media/books/ebooks/B/T/4 - Y', 422380, 2))])

    # standalone books (no series folder) of two authors with the same size: no fault; one author's standalone twice: fault
    assert not E.file_faults([('L', it('s1', '/data/media/books/ebooks/A/Alone', 500000, 1)), ('L', it('s2', '/data/media/books/ebooks/B/Other', 500000, 2))])
    assert E.file_faults([('L', it('k1', '/data/media/books/ebooks/Stephen King/Everything\'s Eventual', 500000, 1)), ('L', it('k2', '/data/media/books/ebooks/Stephen King/Blood and Smoke', 500000, 30 * 86400000))])
