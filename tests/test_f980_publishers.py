"""F980 / F981 / F982: one name per publisher, and what is no publisher at all."""
import abs_ratings as A
import abs_series as S
import ebook_meta as E
import pytest

E.A = A


@pytest.mark.parametrize('old,new', [
    ('AETHON', 'Aethon Books'), ('HarperCollins Publishers', 'HarperCollins'), ('Orbit; Hachette Book Group', 'Orbit'), ('Gollancz, Orion Publishing', 'Gollancz'), ('Tor; Tom Doherty Associates', 'Tor Books'),
    ('Tor; Pan Macmillan', 'Tor UK'), ('ROC Hardcover', 'Roc'), ('Penguin (ROC imprint)', 'Roc'), ('Sand Hill Publising', 'Sand Hill Publishing'), ('Brilliance Audio, all rights reserved.', 'Brilliance Audio'),
    ('Spectra ,elib.cc', 'Spectra'), ('Penguin Group US', 'Penguin Group (USA)')])
def test_one_name(old, new):
    assert S.house980(old) == new and S.house980(new) == new  # and never back


@pytest.mark.parametrize('p', ['Tor', 'Tor Books', 'Tor Publishing Group', 'Tom Doherty Associates', 'Aethon Audio', 'Podium Audio', 'Podium Publishing', 'Tantor Audio', 'Tantor Media', 'Blackstone Audio',
    'Blackstone Publishing', 'HarperCollins UK', 'Crown Publishing Group', 'Orion Publishing Group', 'Penguin', 'Penguin Books', 'Random House AudioBooks', 'Yen On', 'Little, Brown', 'Farrar, Straus and Giroux', 'Matthew Wolf', '', None])
def test_two_houses_stay(p):
    assert S.house980(p) == p


def test_recording_carries_the_audio_label():
    assert S.house980('Yen On', True) == 'Yen Audio' and S.house980('Podium Publishing', True) == 'Podium Audio' and S.house980('Tantor Media', True) == 'Tantor Media'


def test_table_is_closed():
    """No canonical name is itself another house's variant, and the learned map cannot turn one back."""
    assert all(S.HOUSES980[S.spell_key790(n)] == n for n in S._HOUSES980)
    from collections import Counter
    m = S.spellings790({'publisher': Counter({'AETHON BOOKS': 50, 'Aethon Books': 2}), 'narrators': Counter()}, None)
    assert S.apply_spellings790({'publisher': 'AETHON BOOKS'}, m)['publisher'] == 'Aethon Books'
    v = {'publisher': 'Aethon Books'}; assert S.apply_spellings790(v, m) is v


@pytest.mark.parametrize('p,md', [
    ('Hell Divers', dict(title='Hell Divers IX: Radioactive', series=['Hell Divers'])), ('The Ronin Saga', dict(title='Citadel of Fire', series=[{'name': 'The Ronin Saga'}])),
    ('Bound and The Broken', dict(title='Of Darkness and Light', series=['The Bound and the Broken'])), ('Shadows & Crowns', dict(title='The Song of the Marked', series=['Shadows and Crowns'])),
    ('Wilkie Collins Classics: The Woman in White', dict(title='The Woman in White', authors=['Wilkie Collins'])), ('George Orwel', dict(title='Animal Farm', authors=['George Orwell'], publishedYear='1945')),
    ('Jeff Hays, Annie Ellicott, Justin James, Gary Furlong, Will Watt', dict(title='Stain', narrators=['Jeff Hays', 'Annie Ellicott', 'Justin Thomas James', 'Will Watt', 'Gary Furlong'])),
    ('Paw Prints', {}), ('Smashwords', {}), ('Draft2Digital', {}), ('[Côte d’Azur]', {})])
def test_no_publisher(p, md):
    assert A.publisher_none981(p, md)


@pytest.mark.parametrize('p,md', [
    ('Martha Wells', dict(title='City of Bones', authors=['Martha Wells'], publishedYear='1995')), ('Matthew Wolf', dict(title='Citadel of Fire', series=['The Ronin Saga'], authors=['Matthew Wolf'], publishedYear='2014')),
    ('Black Library', dict(title='Black Library', series=['Black Library'])), ('Dragonsteel', dict(title='Dragonsteel', series=['Dragonsteel'])), ('Little, Brown', dict(narrators=['Little', 'Someone Else'])),
    ('Pottermore Publishing', dict(title='Harry Potter')), ('Lawrence Block', dict(title='Mona', authors=['Lawrence Block'], publishedYear='1961')), ('SF Masterworks', dict(title='Dune', series=['SF Masterworks'])),
    ('Anna Smith, Ben Miller', dict(title='X', authors=['Anna Smith', 'Ben Miller'], narrators=['Anna Smith', 'Ben Miller'])), ('Orbit', {}), ('Independently published', {}), ('', {})])
def test_is_a_publisher(p, md):
    assert not A.publisher_none981(p, md)


def test_a_name_of_several_authors_is_a_house(monkeypatch):
    """Review: the publisher 'Silver Hook' with a series of that name, but books of other authors too."""
    md = dict(title='One', series=['Silver Hook'], authors=['A B'])
    monkeypatch.setattr(A, 'spell_map790', lambda: {}); assert A.publisher_none981('Silver Hook', md)
    monkeypatch.setattr(A, 'spell_map790', lambda: {'houses': ['silverhook']}); assert not A.publisher_none981('Silver Hook', md)


def test_no_name_leads_to_two_houses():
    ks = {}
    for n, vs in S._HOUSES980.items():
        for v in (n, *vs): ks.setdefault(S.spell_key790(v), set()).add(n)
    assert not {k: v for k, v in ks.items() if len(v) > 1}
    for v in ('Pan Macmillan', 'Crown Publishing Group', 'Titan Comics', 'Orbital Press', 'Dell Magazines', 'Ace Atkins', 'Argon Books', 'Norton Young Readers', 'Orion Publishing Group', 'Little, Brown', 'Little, Brown Book Group'):
        assert S.house980(v) == v
    assert S.house980('Little, Brown and Company') == 'Little, Brown & Company'  # F1142 review: the US house under its one spelling


@pytest.mark.parametrize('src,stays', [('manual', True), ('applied:book-20261223-080000-1', True), ('applied:20261223-080000', False), ('audible_meta', False)])
def test_pass_keeps_your_own_value(monkeypatch, tmp_path, src, stays):
    out = []; it = {'id': '1', 'media': {'tags': [], 'metadata': {'title': 'X', 'publisher': 'AETHON', 'authorName': 'A B', 'narratorName': '', 'language': 'English'}}}
    monkeypatch.setattr(A, 'SPELL790_FILE', str(tmp_path / 's.json')); monkeypatch.setattr(A, 'DRY_RUN', True); monkeypatch.setattr(A, 'LIBRARY_IDS', ['au']); monkeypatch.setattr(A, 'MANUAL_FIELDS', {})
    monkeypatch.setattr(A, 'journal_last', lambda k, f: {'source': src, 'new': 'AETHON'} if f == 'publisher' else None); monkeypatch.setattr(E, 'full', lambda i: it)
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: out.append(up) or True)
    E.spelling_pass790([('eb', it)], {}); assert out == ([] if stays else [{'publisher': 'Aethon Books'}])


def test_new_books_house_name_is_spelling():
    import new_books as NB
    assert NB.level('publisher', 'HarperCollins Publishers', 'HarperCollins') == NB.level('publisher', 'Yen On', 'Yen Audio') == 'spelling'
    assert NB.level('publisher', 'Tor Books', 'Orbit') == 'content' and NB.level('publisher', 'AETHON', '') == 'content'


@pytest.fixture
def wr(monkeypatch):
    out = []
    monkeypatch.setattr(A, 'LIBRARY_IDS', ['au']); monkeypatch.setattr(A, 'DRY_RUN', True)
    monkeypatch.setattr(A, 'journal_change', lambda iid, key, title, field, old, new, source, extra=None: out.append((field, new)))
    monkeypatch.setattr(A, 'spell_map790', lambda: {})
    return out


def test_every_write_path(wr):
    """Audible, an e-book file or Hardcover naming the other form again: the known name is written, junk is not."""
    A.abs_update('1', 'au_1', 'X', {'publisher': 'Yen On'}, {'title': 'X', 'publisher': ''}, 'book'); assert wr == [('publisher', 'Yen Audio')]; wr.clear()
    A.abs_update('2', 'eb_2', 'X', {'publisher': 'Yen On'}, {'title': 'X', 'publisher': ''}, 'ebook_isbn_pub755'); assert wr == [('publisher', 'Yen On')]; wr.clear()
    A.abs_update('3', 'eb_3', 'X', {'publisher': 'AETHON'}, {'title': 'X', 'publisher': 'Aethon Books'}, 'ebook_opf731'); assert wr == []
    A.abs_update('4', 'au_4', 'Citadel of Fire', {'publisher': 'The Ronin Saga'}, {'title': 'Citadel of Fire', 'series': [{'name': 'The Ronin Saga'}], 'publisher': ''}, 'book'); assert wr == []
    A.abs_update('5', 'eb_5', 'X', {'publisher': 'AETHON'}, {'title': 'X', 'publisher': ''}, 'manual'); assert wr == [('publisher', 'AETHON')]  # your own value


def test_isbn_step_replaces_the_series_name():
    none = lambda p: p == 'Hell Divers'; i = '9781982685560'
    ed = {'isbn_13': i, 'publisher': {'name': 'Blackstone Publishing'}, 'language': {'code2': 'en'}}
    up, _ = E.isbn_pub755(i, 'Hell Divers', [ed], 'English', lambda x: False, none=none)
    assert up.get('publisher') == 'Blackstone Publishing'
    assert 'publisher' not in E.isbn_pub755(i, 'Hell Divers', [ed], 'English', lambda x: False)[0]  # a real house is left alone
