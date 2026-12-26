"""F2550 reader words in front of a name, F2551 / F2552 the article in front of a title."""
import importlib, os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, abs_series as Q, audio_rules as AR, cover_text as CT, ebook_meta as E, first_run as FR, graphic_audio as G, main_fields as MF


@pytest.mark.parametrize('raw, name', [
    ('Narrated by Michael John Casey', 'Michael John Casey'), ('Featuring Yasmin Tuazon', 'Yasmin Tuazon'), ('Performed by: Rana Kay', 'Rana Kay'), ('Read by Stephen Fry', 'Stephen Fry'), ('With Nora Achrati', 'Nora Achrati'),
    ('Gelesen von Rufus Beck', 'Rufus Beck'), ('gesprochen von Simon Jäger', 'Simon Jäger'), ('Sprecher: David Nathan', 'David Nathan'), ('Sprecherin: Ulrike Ümit', 'Ulrike Ümit'), ('mit Anna Thalbach', 'Anna Thalbach'), ('With Narrated by Rob Inglis', 'Rob Inglis'),
    ('Additional performances by Scott McCormick', 'Scott McCormick'), ('Read by a full cast', 'Full Cast'), ('Narrated By K\'Lai Rivera', "K'Lai Rivera"), ('Narrator: 諸星すみれ', '諸星すみれ'), ('Read by Doug Tisdale Jr.', 'Doug Tisdale Jr.')])
def test_the_name_behind_the_words(raw, name):
    assert Q.reader_name2550(raw) == name and Q.narr_role650(raw) == name and Q.reader_name2550(name) == name


@pytest.mark.parametrize('name', ['Doug Tisdale Jr.', 'Read by the author', 'Mit Shah', 'Mit Shah Patel', 'Withers Jones', 'Daniel Von Bargen', 'Reader', 'Bill Performer', 'Full Cast', 'the Full Cast Family', 'Reade Scott', 'Told Jones', 'Feather Lane', '', None])
def test_names_that_stay(name):
    assert Q.reader_name2550(name) == name


def test_a_page_of_the_publisher_and_what_was_kept_of_it(tmp_path, monkeypatch):
    assert G.people('Michael John Casey as Eric Carter, Rana Kay as Gabriela, with Narrated by Michael John Casey, Nick DePinto, Featuring Yasmin Tuazon and Nazia Chaudhry') == ['Michael John Casey', 'Rana Kay', 'Nick DePinto', 'Yasmin Tuazon', 'Nazia Chaudhry']
    s = {'pages': {'p': {'title': 'Suicide Kings', 'cast': ['Michael John Casey', 'Rana Kay', 'Narrated by Michael John Casey', 'Nanette Savard . Of Swine']}, 'q': {}}, 'audible': {'a': {'p': [{'narrators': [{'name': 'Full Cast Full Cast'}, {'name': 'Narrated by Rana Kay'}, {}]}]}}}
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'rw_json', lambda *a, **k: s); r = G.load(A)
    assert r['pages']['p']['cast'] == ['Michael John Casey', 'Rana Kay', 'Nanette Savard'] and [n.get('name') for n in r['audible']['a']['p'][0]['narrators']] == ['Full Cast', 'Rana Kay', None]


def test_a_new_book_before_the_search():
    a, n, why = FR.people1430(['Kim Harrison'], ['Marguerite Gavin', 'Narrated by Marguerite Gavin'], 'Kim Harrison')
    assert n == ['Marguerite Gavin'] and 'F2550' in why[0] and a is None and FR.people1430(['Kim Harrison'], ['Marguerite Gavin'], 'Kim Harrison')[1] is None


def book(names):
    it = {'id': 'i', 'relPath': 'A/B', 'path': '/data/audiobooks/A/B', 'media': {'duration': 100, 'metadata': {'title': 'B', 'authorName': 'Ann Autor', 'authors': [{'name': 'Ann Autor'}], 'narrators': names, 'narratorName': ', '.join(names), 'series': []}}}
    return AR.Book(A, 'L', it, it['media']['metadata'])


def test_the_finished_audiobooks():
    assert AR.narrators(book(['Gelesen von Rufus Beck', 'Rufus Beck']))[0] == {'narrators': ['Rufus Beck']} and AR.narrators(book(['Rufus Beck'])) is None


# ---- the article
def test_audibles_article_alone_does_not_win():
    f = A.article2551
    assert f('Iron Dragoons (Unabridged)', 'The Iron Dragoons', 'The Iron Dragoons', None) is None                  # Hardcover not asked yet: files drop the article ('Invention of Nature (Unabridged)')
    assert f('Iron Dragoons (Unabridged)', 'The Iron Dragoons', 'The Iron Dragoons', 'Iron Dragoons') is None and f('The Path of Daggers', 'Path of Daggers', 'Path of Daggers', None) == 'The Path of Daggers' and f('Iron Dragoons', 'The Iron Dragoons', 'The Iron Dragoons', 'Terran Armor') is None
    # second review: Hardcover alone never takes one off ('The Village of Noobtown', 'The Adventures of Tom Bombadil': Hardcover is wrong) ...
    assert f('Village of Noobtown 2', 'The Village of Noobtown', 'The Village of Noobtown', 'Village of Noobtown') is None and f('Village of Noobtown', 'The Village of Noobtown', 'The Village of Noobtown', 'Village of Noobtown') is None
    # ... what F2552 took off with its sources stays off, also when Hardcover's answer is gone; any other last write is none of its
    own = {'source': 'main_fields924', 'old': 'The Iron Dragoons', 'new': 'Iron Dragoons'}; g = lambda hc, last: f('Iron Dragoons', 'The Iron Dragoons', 'The Iron Dragoons', hc, 'English', last)
    assert g('Iron Dragoons', own) == g(None, own) == 'Iron Dragoons' and g('The Iron Dragoons', own) is None and g('Iron Dragoons', {**own, 'source': 'audible_meta'}) is None and g('Iron Dragoons', {**own, 'old': 'Iron dragoons'}) is None
    assert f('Iron Dragoons', 'The Iron Dragoons', 'The Iron Dragoons', 'The Iron Dragoons') is None                 # Hardcover says so, too
    assert f('The Path of Daggers', 'Path of Daggers', 'Path of Daggers', 'The Path of Daggers') == 'The Path of Daggers'
    assert f('The Lords of the North', 'Lords of the North', 'Lords of the North', 'Lords of the North') == 'The Lords of the North'  # the file has it, both sources drop it
    assert f('Eragon', 'The Iron Dragoons', 'The Iron Dragoons', None) is None and f('Way of Kings, Part 1', 'The Way of Kings', 'The Way of Kings', None) is None
    assert f('iron dragoons', 'The Iron Dragoons', 'Eisendragoner', None) is None                                       # not Audible's article: another rule wrote it
    assert f(None, None, None, None) is None


@pytest.mark.parametrize('file, aud, hc, want', [
    ('Iron Dragoons (Unabridged)', 'The Iron Dragoons', 'Iron Dragoons', 'The Iron Dragoons'), ('The Path of Daggers (Unabridged)', 'Path of Daggers', 'Path of Daggers', 'The Path of Daggers'), ('Invention of Nature (Unabridged)', 'The Invention of Nature', 'The Invention of Nature', 'The Invention of Nature'), ('Invention of Nature', 'The Invention of Nature', None, 'The Invention of Nature'),
    ('The Path of Daggers', 'Path of Daggers', 'The Path of Daggers', 'The Path of Daggers'), ('The Path of Daggers', 'Path of Daggers', None, 'The Path of Daggers')])
def test_the_whole_step_of_a_new_book(monkeypatch, tmp_path, file, aud, hc, want):
    from test_f917_coauthor_again import Book, T
    b = Book(monkeypatch, tmp_path, file, ['Richard Fox'], ['Richard Fox'], ['Richard Fox'] if hc else None, days=1); b.p['title'] = aud; up = A.abs_update; T_ = []
    if hc: b.hc['title'] = hc
    def note(iid, key, t, u, *a, **k):
        r = up(iid, key, t, u, *a, **k)
        if r and 'title' in u: b.title = u['title']; T_.append(u['title'])
        return r
    monkeypatch.setattr(A, 'abs_update', note); b.run(); assert b.title == want, T_
    del T_[:]; b.days = 40; b.run(); b.run(); assert b.title == want and set(T_) <= {'The Iron Dragoons', 'Iron Dragoons'}


T, N = 'the', ''


@pytest.mark.parametrize('title, hc, aud, file, covers, text, out', [
    ('The Iron Dragoons', 'Iron Dragoons', 'The Iron Dragoons', 'Iron Dragoons', [None, N], '', 'Iron Dragoons'),      # Hardcover, file, cover : Audible
    ('The Iron Dragoons', 'Iron Dragoons', 'The Iron Dragoons', 'Iron Dragoons', [None, None], '', None),
    ('The Duchess of Terra', 'Duchess of Terra', 'The Duchess of Terra', 'Duchess of Terra (Duchy of Terra Book 2)', [N, N], 'Annette Bond has become Duchess of Terra.', 'Duchess of Terra'),
    ('Dangerous Gift', 'The Dangerous Gift', 'Dangerous Gift', 'Dangerous Gift', [T, T], '', 'The Dangerous Gift'),
    ('Path to Peace', 'The Path to Peace', 'Path to Peace', 'The Path to Peace (Alpha World Book 6)', [N, T], '', 'The Path to Peace'),
    ('World Nexus', 'The World Nexus', 'World Nexus', None, [N, N], '', None),                                            # Hardcover alone
    ('Ashes of Prospero', 'The Ashes of Prospero', 'Ashes of Prospero', 'ASHES OF PROSPERO', [N, N], '', None),
    ('The Taggerung', 'Taggerung', 'The Taggerung', 'Taggerung', [None, N], 'the deadly Taggerung! They believe he is a Taggerung. Blood runs deep as the Taggerung reacts.', None),
    ('The Lords of the North', 'Lords of the North', 'The Lords of the North', None, [T, N], 'The Lords of the North is a tale', None),
    ('First King of Shannara', 'The First King of Shannara', 'First King of Shannara', 'The First King of Shannara', [N], '', None),
    ('The Kaiju Preservation Society', 'Kaiju Preservation Society', 'The Kaiju Preservation Society', None, [N, N], '', None),  # review: a small 'the' not read on one picture used twice is one voice
    ('The Infernal Battalion', 'Infernal Battalion', 'Infernal Battalion', 'The Infernal Battalion', [N, None], 'the Infernal Battalion', None),  # review: the file has it
    ('A Dream', 'The Dream', 'The Dream', 'The Dream', [T, T], '', None)])
def test_the_sources_are_counted(title, hc, aud, file, covers, text, out):
    assert MF.article2552(title, hc, [aud], [file] if file else [], covers, text) == out


def test_what_a_cover_says():
    f = CT.article2552; r = lambda *a: [[x, 99, 0, 0, 0] for x in a]
    assert f(r('WINGS', 'THE DANGEROUS GIFT'), 'Dangerous Gift') == 'the' and f(r('IRON', 'DRAGOONS'), 'Iron Dragoons') == '' and f(r('A WIZARD OF EARTHSEA'), 'Wizard of Earthsea') == 'a' and f(r('URSULA', 'A WIZARD', 'OF EARTHSEA'), 'Wizard of Earthsea') is None and f(r('THE', 'VILLAGE', 'OFNOOBTOWN'), 'Village of Noobtown') == 'the'
    assert f(r('Taggerung', 'and afull', 'the'), 'Taggerung') is None and f(r('RICHARD FOX'), 'Iron Dragoons') is None and f(None, 'Iron Dragoons') is None and f('[["IRON DRAGOONS",99,1,1,1]]', 'Iron Dragoons') == ''


def test_both_editions_get_the_title(monkeypatch, tmp_path):
    au = {'id': 'a', 'path': '/data/audiobooks/Richard Fox/T/01 - Iron Dragoons {Luke Daniels}'}; eb = {'id': 'e', 'path': '/data/ebooks/Richard Fox/T/01 - Iron Dragoons'}
    m = {'title': 'The Iron Dragoons', 'authorName': 'Richard Fox', 'language': 'English', 'asin': 'B0A'}; ser = [('Terran Armor Corps', '1')]
    monkeypatch.setattr(A, 'SOURCE_STATE', {'L_a': {'aud': {'asin': 'B0A', 'title_raw': 'The Iron Dragoons'}}}); monkeypatch.setattr(A, 'RESULTS', {'L_a': {'status': 'ok'}}); monkeypatch.setattr(A, 'HC_CACHE', {'B_e': {'id': 1, 't': 'Iron Dragoons', 'slug': 'iron-dragoons'}})
    rows = {'x': {'h1': {'x': '[["IRON DRAGOONS",99,1,1,1]]'}}, 'i': {'a': ['', 'h1'], 'e': ['', 'h1']}}; monkeypatch.setattr(CT, '_S', {**CT._S, 'd': None})
    monkeypatch.setattr(A, 'rw_json', lambda p, *a, **k: {'e': {'t': 'Iron Dragoons'}} if E.OPF_FILE871 in str(p) else rows if CT.STORE in str(p) else {})
    fn = next(getattr(MF, n) for n in dir(MF) if n.startswith('stock1082')); out = fn(A, E, [('L_a', 'L', au, m, ser), ('B_e', 'B', eb, {**m, 'asin': None}, ser)], {'L_a'})
    assert out['L_a']['title'] == out['B_e']['title'] == 'Iron Dragoons' and CT._S['d'] is None


def test_the_words_go_before_the_spelling_is_chosen(monkeypatch):
    st = {'pages': {str(i): {'cast': ['Christopher Walker', 'Rana Kay']} for i in range(4)}, 'audible': {}}
    monkeypatch.setattr(G, 'one_person', lambda s: {'Chris Walker': 'Christopher Walker', 'Rana Key': 'Rana Kai'}); monkeypatch.setattr(G, 'persons2322', lambda s: {'Rana Kai': 'Rana Kay', 'Rana Kay': 'Rana Kay'})
    assert G.reader_forms(st) == {'Chris Walker': 'Christopher Walker', 'Rana Key': 'Rana Kay', 'Rana Kai': 'Rana Kay', 'Rana Kay': 'Rana Kay'}
    assert G.cast(G.spelled(st, ['Christopher Walker', 'Narrated by Chris Walker', 'Featuring Rana Kay'])) == ['Christopher Walker', 'Rana Kay']
    assert G.told({'narrators': [{'name': 'Full Cast Full Cast'}], 'publisher_summary': '<p>Narrated by: Ann Dale, Bob Fern and Cleo Gray.</p>'}) == ['Ann Dale', 'Bob Fern', 'Cleo Gray']
