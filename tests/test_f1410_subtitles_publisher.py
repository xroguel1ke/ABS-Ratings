"""F1410 - F1420 (2026-12-24): subtitles of new e-books, a foreign publisher, '00' folders, a year later than every edition, the second volume of a series, the title form of the volumes, one author too many."""
import os, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import abs_ratings as A, ebook_meta as E, first_run as FR, main_fields as MF, year_source as YS
E.A = A


@pytest.fixture(autouse=True)
def _libs(monkeypatch):
    monkeypatch.setattr(A, '_LIB_NF756', {'F': False, 'N': True, '_loaded': True}); monkeypatch.setattr(A, 'journal_last', lambda k, f: None)
    for d in (E._ABROAD1413, E._AUTH1383, E._CO1419): d.clear()
    yield
    for d in (E._ABROAD1413, E._AUTH1383, E._CO1419): d.clear()


def test_genre_line_of_the_file_title():
    f = lambda t, *s: (FR.tagline1410(t, [{'name': n, 'sequence': q} for n, q in s]) or (0, ''))[1]
    assert f('Hell Difficulty Tutorial 7: A LitRPG Adventure', ('Hell Difficulty Tutorial', '7')) == 'A LitRPG Adventure'
    assert not f('The First Stop: A Xanxia Cultivation Series', ('A Thousand Li', '2'))
    assert not f('Dune: A Novel', ('Dune', '1')) and not f('The Way of Kings: Book One of the Stormlight Archive', ('The Stormlight Archive', '1'))


def test_hardcover_subtitle_fiction_only_what_the_book_is_about():
    f = FR.novel_line1411
    assert f('A Novel of the Vietnam War', []) and f('A Story of the French Revolution', []) and f('A Novel of High Fantasy and Low Stakes', [('Legends & Lattes', '1')])
    assert not f('A Discworld Big Comic', []) and not f('The Gathering Storm', []) and not f('A Novel of the Dreseden Files', [('The Dresden Files', '1')]) and not f('A Novel', []) and not f('A Tale of Magic, Book 2', [])


def test_hardcover_subtitle_reaches_the_ebook():
    """hc_subtitle_fill666 waited for a mark only the audiobook path sets: no e-book ever got one."""
    f = lambda sub, title, lid, series=(), ht=None: E.hc_sub1411({'title': ht or title, 'subtitle': sub}, title, [{'name': n, 'sequence': q} for n, q in series], 'English', ['X Y'], [], '', '', lid)
    assert f('Europe Between Hitler and Stalin', 'Bloodlands', 'N') == 'Europe Between Hitler and Stalin'
    assert not f('Three body', 'The Three-Body Problem', 'F') and not f('America in the King Years 1963-65', 'Pillar of Fire', 'N', [('America in the King Years', '2')]) and not f('Cd/abr', 'Physics of the Impossible', 'N')


def test_subtitle_of_the_file_in_another_language():
    f = FR.foreign_sub1412
    assert all(f(s, 'english') for s in ('Mécomptes de fées', 'Le faucheur', 'Trois soeurcières', 'una historia del mundodisco', 'Выпуск No1', 'Zwei Romane in einem Band', 'Le Dernier continent'))
    assert not any(f(s, 'english') for s in ('Omnes una Manet Nox', 'La Brea', 'A Novel of El Paso', 'Alea Iacta Est', 'The Life of Leonardo da Vinci', 'Death in Venice', '', 'Man in the Dark'))
    assert not f('Zwei Romane in einem Band', 'german')


def test_label_and_other_book_as_subtitle():
    s = [('Discworld: Tiffany Aching', '1'), ('Discworld', '30')]
    assert FR.label_sub1412('A Tiffany Aching Novel', s) and FR.label_sub1412('A Discworld Big Comic', s) and not FR.label_sub1412('A Vietnam Novel', s) and not FR.label_sub1412('A Tiffany Aching Novel', [('Tiffany Aching', '1')][:0])
    E._AUTH1383['christopher paolini'] = {E.core_title('Eragon'), E.core_title('Eldest')}
    f = lambda sub, lid='F': E.file_sub1412(sub, 'The Fork, the Witch, and the Worm', ['Christopher Paolini'], [], 'English', lid)
    assert f('Eragon') and not f('Tales from Alagaësia') and not f('Eragon', 'N') and not f('Eragon: The Start')


def _eds(monkeypatch, rows):
    monkeypatch.setattr(E, 'kept_editions1011', lambda: [(1, {'isbn_13': i, 'publisher': {'name': p}}) for i, p in rows])


def _isbn(p):
    p = str(p).ljust(12, '0')[:12]; return p + str(-sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(p)) % 10)


def test_publisher_of_another_country(monkeypatch):
    es = [(_isbn(f'978849838{n:03d}'), 'Salamandra') for n in range(6)]
    _eds(monkeypatch, es + [('9783522168571', 'Salamandra')] + [(_isbn(f'978000{n:06d}'), 'Egmont') for n in range(3)] + [(_isbn(f'978874{n:06d}'), 'Egmont') for n in range(4)] + [(_isbn(f'97884{n:07d}'), 'Few') for n in range(3)])
    assert E.abroad1413('Salamandra', '9783522168571')  # 'Momo', Thienemann's number
    assert not E.abroad1413('Salamandra', es[0][0]) and not E.abroad1413('Egmont', '9783522168571') and not E.abroad1413('Few', '9783522168571') and not E.abroad1413('Thienemann', '9783522168571') and not E.abroad1413('', '9783522168571')


def test_publisher_twice_in_that_country_is_at_home(monkeypatch):
    _eds(monkeypatch, [(_isbn(f'97884983{n:04d}'), 'S') for n in range(12)] + [(_isbn(f'97835221{n:04d}'), 'S') for n in range(2)])
    assert not E.abroad1413('S', '9783522168571')


def _zero(monkeypatch, title, series, facts, desc='', path='00 - X', members=()):
    monkeypatch.setattr(A, 'hc_facts', lambda k: facts); monkeypatch.setattr(A, 'place849', lambda h: h.get('place') or {}); monkeypatch.setattr(A, '_members_file_cache', lambda: {'s': {'members': list(members)}})
    return E.zero1414({'path': '/e/A/S/' + path}, {'title': title, 'description': desc}, series, 'k')


def test_folder_00_is_no_number(monkeypatch):
    p = [('Hercule Poirot', '0')]
    assert _zero(monkeypatch, 'The Adventure of Johnnie Waverly: A Short Story', p, {'id': 1, 't': 'T', 'place': {'hc:p': 0.0}}) == [('Hercule Poirot', '')]
    assert _zero(monkeypatch, 'Stories of Hope', [('The Tattooist of Auschwitz', '0'), ('B', '2')], {'id': 1, 't': 'Stories of Hope'}) == [('The Tattooist of Auschwitz', ''), ('B', '2')]


def test_folder_00_real_prequels_stay(monkeypatch):
    s = [('S', '0')]; hc0 = {'id': 1, 't': 'T', 'place': {'hc:s': 0.0}}
    assert _zero(monkeypatch, 'The First Confessor', s, hc0) is None and _zero(monkeypatch, 'Burning Chrome', s, {}) is None and _zero(monkeypatch, 'Legends', s, {'id': 1, 't': 'Legends'}, members=[{'title': 'Legends', 'num': '0'}]) is None
    assert _zero(monkeypatch, 'Into the Storms: A Hell Divers Prequel', s, {'id': 1, 't': 'T'}) is None and _zero(monkeypatch, 'X', s, {'id': 1, 't': 'X'}, desc='<p>The prequel to S.</p>') is None
    assert _zero(monkeypatch, 'X: A Short Story', [('S', '1')], {}) is None and _zero(monkeypatch, 'X: A Short Story', s, {}, path='03 - X') is None


def test_hardcovers_zero_does_not_come_back():
    d = lambda t, n='0': E.number_doubt915('Hercule Poirot', n, t, '', '0', t, seen=5)
    assert d('The Adventure of Johnnie Waverly: A Short Story') and not d('New Spring')


def test_wikidata_later_than_every_edition():
    f = lambda wy, hy, ey, **k: YS.late1415(wy, hy, {'ey': ey, 'hy': hy, 'en': True, **k})
    assert f(1979, 1923, [1923, 1923, 1939, 1940]) == 1923  # 'The Adventure of Johnnie Waverly'
    assert f(1979, 1923, [1923, 1939]) is None and f(1979, 1923, [1923, 1923, 1985]) is None and f(1924, 1923, [1923, 1923]) is None and f(1979, 1939, [1923, 1939, 1939]) is None
    assert f(1979, 1923, [1923, 1923], ln=True) is None and f(1979, 1923, [1923, 1923], tr=True) is None and f(1979, None, []) is None and YS.late1415(1979, 1923, None) is None


def _vol(i, path, ser, title='T'): return ('L', {'id': i, 'path': '/data/media/books/ebooks/A Fumi/' + path, 'media': {'metadata': {'title': title, 'seriesName': ser}}})


def test_second_volume_brings_the_series(monkeypatch):
    w = []; monkeypatch.setattr(A, 'abs_update', lambda *a, **k: w.append(a[3]) or True); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(E, '_same_twin', lambda *a: (None, '')); monkeypatch.setattr(E, 'hc_twin834', lambda *a: None)
    k = E.series_key732('Rebuild the World'); em = {'title': 'Rebuild the World: Alaska', 'authors': [{'name': 'A Fumi'}], 'language': 'English'}

    def run(*others, me='Rebuild the World/01 - Alaska'):
        w.clear(); c = {'idx': {}, 'eb_counts': {k: 1}, 'names858': {(k, 'fumi'): {'Rebuild the World': {'english': 1}}}, 'dirs1416': E.dirs1416(others)}
        E.folder_series858('L', _vol('i', me, '')[1], em, c, False, {}); return list(w)
    assert run(_vol('b', 'Rebuild the World/03 - Buried', 'Rebuild the World #3')) == [{'series': [{'name': 'Rebuild the World', 'sequence': '1'}]}]
    assert not run() and not run(_vol('b', 'Rebuild the World/01 - Other', 'Rebuild the World #1')) and not run(_vol('b', 'Elsewhere/03 - Buried', 'Rebuild the World #3')) and not run(_vol('b', 'Rebuild the World/03 - Buried', 'Rebuild the World #4'))


def _form(series, new, others, hc=None, want=('n',)):
    rows = [(f'o{i}', t, [(series, str(q))], False, 'english', None) for i, (t, q) in enumerate(others)] + [('n', new[0], [(series, str(new[1]))], False, 'english', hc)]
    return FR.forms1418(rows, set(want)).get('n')


def test_title_form_of_the_other_volumes():
    berserk = [('Path of the Berserker', 1), *((f'Path of the Berserker {n}', n) for n in (3, 4, 5))]
    assert _form('Path of the Berserker', ('Path of the Berserker II', 2), berserk) == ('Path of the Berserker 2', '')
    sao = [(f'Sword Art Online {n}', n) for n in (14, 15, 17)]
    assert _form('Sword Art Online', ('Alicization Exploding', 16), sao, 'Sword Art Online 16: Alicization Exploding') == ('Sword Art Online 16', 'Alicization Exploding')
    book = [(f'Ascendance of a Bookworm: Part {p}, Volume {v}', q) for p, v, q in ((4, 9, 21), (5, 1, 22), (5, 2, 23))]
    assert _form('Ascendance of a Bookworm', ('Part 5 - Avatar of a Goddess Volume 3', 24), book) == ('Ascendance of a Bookworm: Part 5, Volume 3', '')
    tanya = [(f'The Saga of Tanya the Evil, Vol. {n}', n) for n in (2, 3, 4)]
    assert _form('The Saga of Tanya the Evil', ('The Saga of Tanya the Evil, Vol. 11: Alea Iacta Est', 11), tanya) == ('The Saga of Tanya the Evil, Vol. 11', 'Alea Iacta Est')


def test_title_form_leaves_titles_of_their_own():
    mt = [(f'Mushoku Tensei: Jobless Reincarnation, Vol. {n}', n) for n in (2, 3, 4, 5)]; s = 'Mushoku Tensei: Jobless Reincarnation'
    assert _form(s, ('A Journey of Two Lifetimes', 28), mt) is None and _form(s, ('A Journey of Two Lifetimes', 28), mt, 'Mushoku Tensei: A Journey of Two Lifetimes') is None
    assert _form(s, ('Mushoku Tensei', 1), mt) is None and _form(s, ('Mushoku Tensei: Jobless Reincarnation, Vol. 3', 6), mt) is None  # the title names another number
    assert _form(s, ('Mushoku Tensei: Jobless Reincarnation VI', 6), mt[:2]) is None  # two volumes are no form
    assert _form(s, ('Mushoku Tensei: Jobless Reincarnation VI', 6), mt, want=()) is None  # only new books
    assert _form(s, ('Mushoku Tensei: Jobless Reincarnation VI', 6), [*mt, ('Redundancy', 7), ('Jobless', 8), ('Old Dragon', 9)]) is None  # fewer than two thirds agree
    assert _form(s, ('Mushoku Tensei: Jobless Reincarnation VI', 6), [*mt, ('Redundancy', 7)]) == (s + ', Vol. 6', '')  # F1520: one exception does not stop the form (F1418 alone wanted all)


def test_one_author_too_many():
    k = E.person_key871; xw = [('rogue squadron', {k('Michael A. Stackpole')}), ('solo command', {k('Aaron Allston')})]; f = lambda n, hc, fo, t='solo command', m=xw, r=3: FR.one_too_many1419(n, hc, fo, t, m, k, r)
    assert f(['Aaron Allston', 'Michael A. Stackpole'], ['Aaron Allston'], 'Aaron Allston') == ['Aaron Allston']
    assert f(['Ahmet Nergiz', 'Wolfe Locke', 'Mike Caliban'], ['Wolfe Locke', 'Mike Caliban'], 'Mike Caliban', 'casual farming 3', []) == ['Wolfe Locke', 'Mike Caliban']
    both = [('dragons of winter night', {k('Margaret Weis'), k('Tracy Hickman')})]
    assert f(['Margaret Weis', 'Tracy Hickman'], ['Margaret Weis'], 'Margaret Weis', 'dragons of autumn twilight', both) is None and f(['Aaron Allston', 'Michael A. Stackpole'], ['Michael A. Stackpole'], 'Aaron Allston') is None
    assert f(['A B'], ['A B'], 'A B') is None and f(['A B', 'C D'], [], 'A B') is None and f(['A B', 'C D'], ['E F', 'G H'], 'A B') is None


def test_one_author_too_many_in_the_hardcover_step(monkeypatch):
    k = E.person_key871; key = E.series_key732('Star Wars Legends: X-Wing')

    def run(names, credited, journal=None, tags=()):
        w = []; em = {'title': 'Solo Command', 'authors': [{'name': n} for n in names], 'language': 'English', 'genres': ['Space Opera'], 'subtitle': 'S', 'series': [{'name': 'Star Wars Legends: X-Wing', 'sequence': '7'}], 'description': ''}
        E._CO1419[key] = [('rogue squadron', {k('Michael A. Stackpole')})]; monkeypatch.setattr(A, 'journal_last', lambda *a: journal); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'HC_CACHE', {}); monkeypatch.setattr(E, '_AUDIO_BY750', {})
        monkeypatch.setattr(E, 'full', lambda i: {'path': '/data/media/books/ebooks/Aaron Allston/X/07 - Solo Command', 'media': {'metadata': dict(em), 'tags': list(tags)}})
        monkeypatch.setattr(E, 'hc_match762', lambda *a: ({'id': 9, 'title': 'Solo Command', 'contributions': [{'author': {'name': n}, 'contribution': 'Author'} for n in credited]}, True, 'sure match')); monkeypatch.setattr(E, 'review758', lambda *a: None)
        monkeypatch.setattr(A, 'build_description', lambda *a, **kw: ''); monkeypatch.setattr(E, 'year_step766', lambda *a: True); monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: w.append(up) or True); E.hc_step('E', 'e', {})
        return [[a['name'] for a in u['authors']] for u in w if 'authors' in u]
    assert run(['Aaron Allston, Michael A. Stackpole'], ['Aaron Allston']) == [['Aaron Allston']] == run(['Aaron Allston', 'Michael A. Stackpole'], ['Aaron Allston'])
    assert not run(['Aaron Allston', 'Tom Clancy'], ['Aaron Allston']) and not run(['Aaron Allston', 'Michael A. Stackpole'], ['Aaron Allston'], {'source': 'x'}) and not run(['Aaron Allston', 'Michael A. Stackpole'], ['Aaron Allston'], None, ['lock_authors'])


def test_same_person_in_another_spelling():
    f = FR.same_person1420
    assert f('Elio M. García Jr', 'Elio M. García') and f('Elio M. García Jr', 'Elio M. Garcia') and f('Michael T Anderle', 'Michael Anderle') and f('Robert R. McCammon', 'Robert McCammon') and f('J.R. Ward', 'JR Ward') is False
    assert not any(f(*x) for x in (('Brian Greene', 'Brian Keene'), ('Paul B. Davies', 'Paul C. Davies'), ('Martin King Jr', 'Martin King Sr'), ('Mary Shelley', 'Mary Wollstonecraft Shelley'), ('V. E. Schwab', 'Victoria Schwab'), ('Plato', 'Plato'), ('Christopher Tolkien', 'J.R.R. Tolkien')))


def test_audible_co_author_credited_in_another_spelling():
    c = lambda *x: {'_cc_ok': True, 'contributions': [{'contribution': r, 'author': {'name': n}} for n, r in x]}; no = "not credited on this book's Hardcover entry"; f = A.narrator_coauthor665
    rise = [('George R.R. Martin', 'Author'), ('Elio M. García', 'Author'), ('Linda Antonsson', 'Author')]
    assert f('Elio M. García Jr', ['X Y'], [], c(*rise)) is None and f('Michael T Anderle', ['Scott Aiello'], [], c(('Joshua Anderle', 'Author'), ('Michael Anderle', 'Author'))) is None
    assert f('Elio M. García Jr', ['X Y'], [], c(*rise, ('Elio M. García Sr', 'Author'))) is None  # the father is another person by his 'Sr'
    assert f('Elio García', ['X Y'], [], c(*rise, ('Elio García Jr', 'Author'))) == no  # which of the two?
    assert f('Michael T Anderle', [], [], c(('A Bee', 'Author'), ('Michael Anderle', 'Translator'))) == no and f('Michael T Anderle', [], [], c(('A Bee', 'Author'), ('Michael Anderle', 'Foreword'))) == no
    assert f('Brian Keene', [], [], c(('Brian Greene', 'Author'))) == no
    assert f('Elio García', [], [], c(*rise), ['Elio García', 'Elio M. García Jr']) == no  # Audible names two such people


def test_written_like_in_the_library():
    f = FR.library_form1420
    assert f('Michael t Anderle', {'Michael T Anderle': 24, 'Joshua Anderle': 9}) == 'Michael T Anderle' and f('James Hunter', {'James A. Hunter': 8}) == 'James A. Hunter'
    assert f('Richard Morgan', {'Richard Morgan': 6, 'Richard K. Morgan': 9}) == 'Richard Morgan' and f('John Smith', {'John Smith Jr': 2, 'John Smith Sr': 3}) == 'John Smith' and f('New Name', {}) == 'New Name'


# ---------------------------------------------------------------- review 2026-12-24
def test_position_0_without_the_librarians_0_is_no_number():
    """'Rescue Run' (details '') and 'The Adventure of Johnnie Waverly' ('ss-15') stand at position 0 because they have no number; 'The First Confessor' ('0') is the prequel."""
    fs = lambda d, p=0.0: {'position': p, 'details': d, 'featured': True, 'series': {'name': 'Pern (Chronological Order)'}}
    assert [A.hc_position1414(fs(d)) for d in ('', None, 'ss-15', 'Short Story')] == [None] * 4 and [A.hc_position1414(fs(d)) for d in ('0', '0.0', '0-4', '0: Prequel')] == [0.0] * 4
    assert A.hc_position1414(fs('', 3)) == 3 and A.hc_position1414({'position': 0}) == 0 and A.hc_position1414({}) is None
    assert A.hc_series849({'featured_series': fs('')}) is None and A.hc_series849({'featured_series': fs('0')}) == ['pern', 0.0]
    assert E.featured863({'cached_featured_series': fs('')}) == 'Pern (Chronological Order)' and E.featured863({'cached_featured_series': fs('0')}) == 'Pern (Chronological Order) #0'
    assert A.hc_result({'id': 1, 'title': 'T', 'featured_series': fs('')}, 'x')['series'] == [('Pern', None)] and A.hc_result({'id': 1, 'title': 'T', 'featured_series': fs('0')}, 'x')['series'] == [('Pern', 0.0)]


def test_folder_00_the_kept_answer_beats_an_old_position_0(monkeypatch):
    p = [('Pern', '0')]; old = {'id': 7, 't': 'Rescue Run', 'place': {'hc:pern': 0.0}}
    kept = lambda b: monkeypatch.setattr(E, 'answer_get855', lambda k: b and {'b': b})
    kept(['Rescue Run', 'Pern (Chronological Order)']); assert _zero(monkeypatch, 'Rescue Run', p, old) == [('Pern', '')] == _zero(monkeypatch, 'Rescue Run', p, {'id': 7})
    assert _zero(monkeypatch, 'Rescue Run', p, {**old, 'place': {'hc:pern': 4.0}}) is None  # a real place
    kept(['New Spring', 'The Wheel of Time #0']); assert _zero(monkeypatch, 'New Spring', p, old) is None and _zero(monkeypatch, 'New Spring', p, {'id': 7}) is None
    kept(None); assert _zero(monkeypatch, 'Rescue Run', p, old) is None and _zero(monkeypatch, 'Rescue Run', p, {'id': 7}) is None  # nobody has said it


def test_folder_00_does_not_bring_the_0_back():
    """'Stories of Hope': the series step took the #0 off, the folder rule (F736) wrote it again, in every run."""
    it = {'path': '/data/media/books/ebooks/Anne McCaffrey/Pern/00 - Rescue Run'}; ref = ('Anne McCaffrey', 'Rescue Run')
    assert 'series' not in E.polish736('Rescue Run', '1991', [('Pern', '')], it, ref)[0] and 'series' not in E.polish736('Rescue Run', '1991', [('Pern', '3')], it, ref)[0]
    assert E.polish736('Dragonquest', '1971', [('Pern', '')], {'path': it['path'].replace('00 - Rescue Run', '02 - Dragonquest')}, ('Anne McCaffrey', 'Dragonquest'))[0]['series'] == [('Pern', '2')]


def test_folder_00_is_judged_again_when_hardcovers_book_is_known(monkeypatch):
    """A new book's series step runs before its Hardcover step: the pass over the listing asks once more."""
    seen = []; monkeypatch.setattr(E, 'series_step732', lambda l, it, *a: seen.append(it['id'])); monkeypatch.setattr(E, 'zero1414', lambda it, m, s, k: [('S', '')] if s == [('S', '0')] else None)
    E.series_pass858([_vol('a', 'S/00 - X', 'S #0'), _vol('b', 'S/02 - Y', 'S #2')], [], {}, False, {}); assert seen == ['a']
    seen.clear(); monkeypatch.setattr(A, 'ONLY1105', {'L_b'}); E.series_pass858([_vol('a', 'S/00 - X', 'S #0')], [], {}, False, {}); assert not seen


def test_second_volume_in_an_import_run(monkeypatch):
    """The import run writes to its new books alone; the older volume 1 must get the series with the new volume 3."""
    w = []; monkeypatch.setattr(A, 'abs_update', lambda i, k, *a, **q: not A.kept_out1105(k, 'ebook_series732') and not w.append(k)); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(E, '_same_twin', lambda *a: (None, '')); monkeypatch.setattr(E, 'hc_twin834', lambda *a: None)
    k = E.series_key732('Rebuild the World'); em = {'title': 'Rebuild the World: Alaska', 'authors': [{'name': 'A Fumi'}], 'language': 'English'}
    c = {'idx': {}, 'eb_counts': {k: 1}, 'names858': {(k, 'fumi'): {'Rebuild the World': {'english': 1}}}, 'dirs1416': E.dirs1416([_vol('b', 'Rebuild the World/03 - Buried', 'Rebuild the World #3')])}
    run = lambda only: (w.clear(), monkeypatch.setattr(A, 'ONLY1105', only), E.folder_series858('L', _vol('i', 'Rebuild the World/01 - Alaska', '')[1], em, c, False, {}))[2]
    assert run({'L_b'}) and w == ['L_i'] and A.ONLY1105 == {'L_b'}
    assert not run({'L_z'}) and not w  # an import that has nothing to do with it
    assert run(None) and w == ['L_i']


def test_advertising_is_no_subtitle():
    f = lambda sub, lid='N', lang='English': E.hc_sub1411({'title': 'The Quiet Sea', 'subtitle': sub}, 'The Quiet Sea', [], lang, ['Jane Doe'], [], '', '', lid)
    assert not any(f(s) for s in ('A GMA Book Club Pick', 'The #1 New York Times Bestseller', 'Now a major film', 'Winner of the Pulitzer Prize', 'With a New Afterword', 'Revised and Updated', 'by Jane Doe', 'As seen on TV', 'The book behind the hit film',
                                  'A BBC Radio 4 Book of the Week', "A Story of Hope (Oprah's Book Club)", 'Large Print', 'Summary and Analysis', 'Three Books in One', 'The Complete Trilogy'))
    assert not f('A Novel of the Year', 'F') and f('A Novel of the Vietnam War', 'F') and f('The Making of a Hollywood Classic') and f('The Year That Changed the World')
    assert not f('The Story of a Life', lang='German') and f('Eine Geschichte der Welt', lang='German')


def test_discworld_labels():
    """'Mort' has only the part of the series in its file."""
    assert FR.label_sub1412('A Discworld Big Comic', [('Discworld: Death', '1')]) and not FR.label_sub1412('A Big Comic', [('Discworld: Death', '1')])
    for t, s, q in (('Pyramids', 'A Discworld Novel', '7'), ('The Colour of Magic', 'Discworld Novel 1', '1')): assert E.title_rules755(t, [('Discworld', q)], ['Terry Pratchett'], 'English', s)[0] == {'subtitle': ''}


def test_series_task_does_not_fill_the_00_of_an_ebook():
    import abs_series as Q
    def run(root, **more):
        w = []; rec = lambda i, t, q, f: {'id': i, 'lib': 'L', 'title': t, 'tags': set(), 'path': f'{root}Anne McCaffrey/Pern/{f} - {t}', 'series': [{'name': 'Pern', 'sequence': q}]}
        Q.fill_folder_numbers({'abs_update': lambda i, k, t, up, *a, **q: w.append((i, up['series'][0]['sequence'])) or True, 'dry_run': False, **more}, [rec('r', 'Rescue Run', None, '00'), *(rec(f'o{n}', f'V{n}', str(n), f'0{n}') for n in range(1, 9)), rec('n', 'New One', None, '09')]); return w
    assert run('/data/media/books/ebooks/') == [('n', '9')] and run('/data/media/books/audiobooks/') == [('r', '0'), ('n', '9')]
    # F1550: the live records carry ABS's relPath: 'Rescue Run', 'Stories of Hope' and 'A Ghost Return' got #0 here and lost it in the e-book part, in each of 31 runs on 2026-12-25
    assert run('', ebooks=True) == [('n', '9')] and run('') == [('r', '0'), ('n', '9')]


def test_the_ebook_task_says_that_it_is_one(monkeypatch):
    import abs_series as Q
    got = {}
    monkeypatch.setattr(Q, 'run', lambda ctx: got.update(ctx) or {}); monkeypatch.setattr(A, 'wait_for_abs_scan', lambda *a, **k: None); monkeypatch.setattr(A, 'author_seed769', lambda *a, **k: {})
    try: A.ebook_series_task754(lambda *a, **k: True, None)
    except Exception: pass  # only what it is called with counts here
    assert got.get('ebooks') is True
