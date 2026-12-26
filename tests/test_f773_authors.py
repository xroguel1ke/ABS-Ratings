"""F773: author photo + biography (authors_meta.py) - identity, text cleaning, picture checks, writes, retries, undo."""
import io, json, os, sys, time
from types import SimpleNamespace as NS

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('ABS_URL', 'http://abs'); os.environ.setdefault('API_TOKEN', 'x')
import abs_ratings as A  # noqa: E402
import ebook_meta as E  # noqa: E402
import authors_meta as M  # noqa: E402
import abs_undo as U  # noqa: E402

BIO = 'Jane Doe is a British novelist and the author of many books. She was born in London and lives in Leeds with her family.'
LIB, EB = 'lib-a', 'lib-e'


class Resp:
    def __init__(self, j=None, code=200, content=b''): self._j, self.status_code, self.content, self.text = j, code, content, json.dumps(j) if j else ''
    def json(self): return self._j


class Abs:
    """A small ABS: authors + items of two libraries; keeps every write."""
    def __init__(self, authors, items): self.authors, self.items_, self.writes = authors, items, []
    def find(self, aid): return next((a for l in self.authors.values() for a in l if a['id'] == aid), None)
    def get(self, url, **k):
        p = url.split('/api/')[1].split('/')
        if p[0] == 'libraries': return Resp({'authors': self.authors[p[1]]} if p[2] == 'authors' else {'results': self.items_[p[1]]})
        if p[0] == 'authors': return Resp(self.find(p[1]), 200 if self.find(p[1]) else 404)
        return Resp(code=404)
    def patch(self, url, json=None, **k):
        a = self.find(url.split('/')[-1]); a.update(json); self.writes.append(('patch', a['id'], json)); return Resp({'author': a, 'updated': True})
    def post(self, url, json=None, **k):
        a = self.find(url.split('/')[-2]); a['imagePath'] = f"/metadata/authors/{a['id']}.jpg"; self.writes.append(('post', a['id'], json)); return Resp({'author': a})
    def delete(self, url, **k):
        a = self.find(url.split('/')[-2]); a['imagePath'] = None; self.writes.append(('delete', a['id'], None)); return Resp({'author': a})


def author(i, name, lib=LIB, **k): return {'id': i, 'name': name, 'asin': None, 'description': None, 'imagePath': None, 'libraryId': lib, 'numBooks': 1, **k}
def item(i, title, au, lang='English', asin=None, series=''): return {'id': i, 'path': f'/x/{i}', 'media': {'metadata': {'title': title, 'authorName': au, 'language': lang, 'asin': asin, 'seriesName': series}}}
def hc(i, name, **k): return {'id': i, 'canon': None, 'name': name, 'alt': [], 'bio': '', 'image': '', 'asins': [], **k}


def photo(w=400, h=500, seed=1):
    from PIL import Image
    import random
    r = random.Random(seed); im = Image.new('RGB', (24, 30)); im.putdata([(r.randrange(256), r.randrange(256), r.randrange(256)) for _ in range(720)])
    b = io.BytesIO(); im.resize((w, h), Image.BICUBIC).save(b, 'JPEG'); return b.getvalue()


@pytest.fixture
def env(monkeypatch, tmp_path):
    """run(authors, items, hc_books, aud, links) -> (stats, fake ABS, journal); every source answer comes from the prepared cache."""
    journal = []
    monkeypatch.setattr(M, 'A', A); monkeypatch.setattr(M, 'E', E); monkeypatch.setattr(E, 'A', A, raising=False)
    monkeypatch.setenv('AUTHOR_META_DIR', str(tmp_path))
    monkeypatch.setattr(A, 'journal_change', lambda *a: journal.append(a)); monkeypatch.setattr(A, 'scan_gate', lambda: None)
    monkeypatch.setattr(A, '_undone_ids', lambda: set()); monkeypatch.setattr(A, 'LIBRARY_IDS', [LIB]); monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'library_fiction756', lambda l: True)
    monkeypatch.setattr(M.S.YS, '_get', lambda url, *a, **k: {'results': {'bindings': []}} if 'query.wikidata' in url else {'docs': []} if 'openlibrary' in url else None)   # F2481, F2482: they know nobody
    monkeypatch.setattr(M, '_audnexus', lambda *a: {}); monkeypatch.setattr(M, 'own_covers', lambda b: ()); monkeypatch.setattr(M, 'night', lambda: False)  # the suite runs at 02:00, too
    monkeypatch.setattr(M, 'fetch_image', lambda u, c, cov=(): c['img'].setdefault(u, {'t': int(time.time()), 'why': '' if 'bad' not in u else 'picture too small (90x90)', 'sha': u.split('#')[0]}))

    def run(authors, items, books=None, aud=None, links=None, dry=False, state=None, block=None):
        t = int(time.time()); s = Abs(authors, items)
        monkeypatch.setattr(A, 'abs_session', s); monkeypatch.setattr(A, 'DRY_RUN', dry)
        monkeypatch.setattr(A, 'HC_CACHE', {f'{l}_{i}': {'id': b} for (l, i), (b, _) in (books or {}).items()})
        monkeypatch.setattr(A, 'AUTHOR_LINKS', links or {})
        c = {'aud': {f'{i}|us': {'t': t, 'asin': i, 'name': n, 'description': d, 'image': p} for i, (n, d, p) in (aud or {}).items()}, 'book': {},
             'hc': {str(b): {'t': t, 'a': r} for b, r in (books or {}).values()}, 'img': {}}
        json.dump(c, open(tmp_path / M.CACHE, 'w'))
        if state is not None: json.dump(state, open(tmp_path / M.STATE, 'w'))
        if block: json.dump(block, open(tmp_path / M.BLOCK, 'w'))
        return M.run_task(A, [l for l in authors], dry), s, journal
    run.dir = tmp_path
    return run


def test_same_name():
    for a, b in (('Ursula Le Guin', 'Ursula K. Le Guin'), ('T.H. White', 'Terence Hanbury White'), ('J.R.R. Tolkien', 'J. R. R. Tolkien'), ('Dr. Elen Feuerriegel', 'Elen Feuerriegel'),
                 ('Domagoj Kurmaić', 'Domagoj Kurmaic'), ('Herman Pontzer PhD', 'Herman Pontzer'), ('Kiri Komori', 'Komori, Kiri'), ('Baba Okina', 'Okina Baba')): assert M.same_name(a, b), (a, b)
    for a, b in (('Harriet Rix', 'Harriet Rubin'), ('Simon Clark', 'Stephen Clark'), ('Peter Dear', 'Peter Dean'), ('John B. Smith', 'John C. Smith'), ('Roy', 'Roy Smith'),
                 ('Rachel Harrison', 'Kim Harrison'), ('', 'x')): assert not M.same_name(a, b), (a, b)


def test_clean_bio():
    t = M.clean_bio('<p>Jane Doe is a <b>writer</b> &amp; poet.</p>\r\n\r\nVisit J. K. Doe at www.jane.com for news. She lives in Leeds.\n\n([source](https://x.y/bio))')
    assert t == 'Jane Doe is a writer & poet. She lives in Leeds.'
    assert M.clean_bio('Jane Doe is a writer. Follow her on Twitter @jane! Sign up for her newsletter.') == 'Jane Doe is a writer.'
    assert M.clean_bio('Jane Doe (born 1950) is a novelist best known for *The Fox* books.\r\n\r\n**Source**: [Jane](https://en.wikipedia.org/x) on Wikipedia.') == \
        'Jane Doe (born 1950) is a novelist best known for The Fox books.'
    assert M.clean_bio('"Jane Doe is an American author." - Wikipedia') == 'Jane Doe is an American author.'
    assert M.clean_bio('Jane Doe writes books. Her second novel was') == 'Jane Doe writes books.'
    assert M.clean_bio('Jane Doe wrote The Fox. You can visit her online at  Jane lives with her family in Leeds.') == 'Jane Doe wrote The Fox. Jane lives with her family in Leeds.'
    assert M.clean_bio('Official bio: Jane Doe is a writer.') == 'Jane Doe is a writer.'
    assert len(M.clean_bio('Jane Doe wrote a very long book. ' * 200)) <= M.MAX_BIO


def test_bio_fault():
    M.A, M.E = A, E
    n = ['Jane Doe']
    assert M.bio_fault(BIO, n) == ''
    assert 'short' in M.bio_fault('A writer.', n)
    assert 'a book' in M.bio_fault('Forge of Destiny is a story of clashing characters, and advancing power. A girl finds her way and she must fight.', n)
    assert 'French' in M.bio_fault("Jane Doe est une romancière et l'auteur de nombreux livres pour la jeunesse, elle vit dans une maison avec ses enfants et les chats.", n)
    assert M.bio_fault('A thrilling story of murder and betrayal in the dark streets of the old town, and the hunt for the killer.', n)
    assert M.bio_fault('Jane Doe ist eine deutsche Autorin und lebt mit ihrer Familie in der Nähe von Berlin, wo sie an dem nächsten Roman arbeitet.', n) == ''


def test_writes_german():
    M.A, M.E = A, E
    de, en = [{'lang': 'German'}], [{'lang': 'English'}]
    assert M.writes_german(de, ['Volker Kutscher is a German novelist.'])
    assert not M.writes_german(de, ['Mark Twain was an American writer and humorist.'])
    assert not M.writes_german(en, ['Volker Kutscher is a German novelist.'])


def test_image_fault():
    pytest.importorskip('PIL')
    from PIL import Image, ImageDraw
    M.A, M.E = A, E
    assert M.image_fault(photo()) == ''
    assert 'small' in M.image_fault(photo(150, 180)) and 'banner' in M.image_fault(photo(1200, 300))
    im = Image.new('RGB', (400, 400), (230, 230, 230)); d = ImageDraw.Draw(im); d.ellipse((130, 60, 270, 200), fill=(150, 150, 150)); d.rectangle((90, 230, 310, 400), fill=(150, 150, 150))
    b = io.BytesIO(); im.save(b, 'PNG'); assert 'placeholder' in M.image_fault(b.getvalue())
    assert M.image_fault(photo(), [E.dhash763(photo())]) == 'one of our book covers'
    assert M.image_fault(b'GIF89a') and M.image_fault(b'')


def test_product_and_hardcover_fill_every_library(env):
    st, s, j = env({LIB: [author('a1', 'Jane Doe')], EB: [author('e1', 'Jane  Doe', EB)]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe')], EB: [item('i2', 'The Red Fox', 'Jane  Doe')]},
                   {(LIB, 'i1'): (7, [hc(1, 'Jane Doe', asins=['B000000001'])])}, {'B000000001': ('Jane Doe', BIO, 'http://p/1.jpg')}, {'Jane Doe': {'B000000001'}})
    assert (st['bio'], st['photo'], st['asin'], st['complete']) == (2, 2, 2, 2)
    assert {x[0] for x in j} == {'author:a1', 'author:e1'} and s.find('e1')['description'] == BIO
    assert env.dir.joinpath(M.STATE).exists() and M.run_task(A, [LIB, EB]) == {'due': 0} and len(s.writes) == 6  # idempotent


def test_dry_run_writes_nothing(env):
    st, s, j = env({LIB: [author('a1', 'Jane Doe')]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe')]}, None, {'B000000001': ('Jane Doe', BIO, 'http://p/1.jpg')}, {'Jane Doe': {'B000000001'}}, dry=True)
    assert st['bio'] == 1 and s.writes == [] and len(j) == 3 and not env.dir.joinpath(M.STATE).exists()


def test_filled_fields_stay(env):
    st, s, j = env({LIB: [author('a1', 'Jane Doe', description='My own text', asin='B000000001')]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe')]}, None,
                   {'B000000001': ('Jane Doe', BIO, 'http://p/1.jpg')}, {'Jane Doe': {'B000000001'}})
    assert [w[0] for w in s.writes] == ['post'] and s.find('a1')['description'] == 'My own text'


def test_abs_name_match_is_no_proof(env):
    """An author ID only ABS knows (its own name match) needs a text that names one of our books."""
    st, s, _ = env({LIB: [author('a1', 'Jane Doe', asin='B000000002')]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe')]}, None, {'B000000002': ('Jane Doe', BIO, 'http://p/1.jpg')})
    assert s.writes == [] and 'not confirmed by a book' in json.load(open(env.dir / M.OPEN))['a1']['why']
    st, s, _ = env({LIB: [author('a1', 'Jane Doe', asin='B000000002')]}, {LIB: [item('i1', 'The Crimson Fox', 'Jane Doe')]}, None,
                   {'B000000002': ('Jane Doe', BIO + ' Her best known novel is The Crimson Fox.', '')}, state={})
    assert s.writes and s.writes[0][2]['description'].endswith('Crimson Fox.')


def test_other_persons_data_is_replaced(env):
    """'Harriet Rix' carried Harriet Rubin's ID, text and photo: replaced by the proven record; the old photo's address goes into the journal."""
    st, s, j = env({LIB: [author('a1', 'Harriet Rix', asin='B00000RUB1', description='Harriet Rubin is somebody else.', imagePath='/x.jpg')]}, {LIB: [item('i1', 'The Genius of Trees', 'Harriet Rix')]},
                   None, {'B00000RUB1': ('Harriet Rubin', 'x', 'http://p/rubin.jpg'), 'B00000RIX1': ('Harriet Rix', BIO.replace('Jane Doe', 'Harriet Rix'), 'http://p/rix.jpg')}, {'Harriet Rix': {'B00000RIX1'}})
    a = s.find('a1'); assert a['asin'] == 'B00000RIX1' and a['description'].startswith('Harriet Rix is')
    assert {x[3]: x[4] for x in j}['author_image'] == 'http://p/rubin.jpg'


def test_other_persons_data_is_cleared_without_a_replacement(env):
    st, s, j = env({LIB: [author('a1', 'Marc Berman', asin='B00000WOR1', description='Marc Wortman is a historian.', imagePath='/x.jpg')]}, {LIB: [item('i1', 'The Economy of Brains', 'Marc Berman')]},
                   None, {'B00000WOR1': ('Marc Wortman', 'Marc Wortman is a historian.', 'http://p/w.jpg')})
    a = s.find('a1'); assert (a['asin'], a['description'], a['imagePath']) == (None, None, None) and st['cleared'] == 2 and len(j) == 3
    st, s, j = env({LIB: [author('a1', 'Rick Yancey', asin='B00000YAN1', description='Rick Yancey is the author of books.', imagePath='/x.jpg')]}, {LIB: [item('i1', 'The Taker', 'Rick Yancey')]},
                   None, {'B00000YAN1': ('Richard Yancey', 'Rick Yancey is the author of books.', 'http://p/y.jpg')}, state={})
    assert s.writes == []


def test_pen_name_is_not_somebody_else(env):
    st, s, _ = env({LIB: [author('a1', 'Robert Galbraith', asin='B00000JKR1', description='Text', imagePath='/x.jpg')]}, {LIB: [item('i1', 'The Silkworm', 'Robert Galbraith')]},
                   {(LIB, 'i1'): (7, [hc(1, 'Robert Galbraith', alt=['J.K. Rowling'])])}, {'B00000JKR1': ('J.K. Rowling', BIO, 'http://p/1.jpg')})
    assert s.writes == []


def test_namesakes(env):
    """David Mitchell the novelist and the comedian: every library object gets its own person; one object with both gets nothing."""
    nov, com = hc(1, 'David Mitchell', bio='David Mitchell is an English novelist. He wrote Cloud Atlas.', image='http://p/n.jpg'), hc(2, 'David Mitchell', bio='David Mitchell is a British comedian and actor, he lives in London.', image='http://p/c.jpg')
    au = lambda: {LIB: [author('a1', 'David Mitchell')], EB: [author('e1', 'David Mitchell', EB)]}
    st, s, _ = env(au(), {LIB: [item('i1', 'Cloud Atlas', 'David Mitchell')], EB: [item('i2', 'Unruly', 'David Mitchell')]}, {(LIB, 'i1'): (7, [nov]), (EB, 'i2'): (8, [com])})
    assert 'novelist' in s.find('a1')['description'] and 'comedian' in s.find('e1')['description']
    st, s, _ = env({LIB: [author('a1', 'David Mitchell')]}, {LIB: [item('i1', 'Cloud Atlas', 'David Mitchell'), item('i2', 'Unruly', 'David Mitchell')]}, {(LIB, 'i1'): (7, [nov]), (LIB, 'i2'): (8, [com])}, state={})
    assert s.writes == [] and 'two different people' in json.load(open(env.dir / M.OPEN))['a1']['why']


def test_same_picture_for_two_authors_is_a_placeholder(env):
    b = {(LIB, 'i1'): (7, [hc(1, 'Jane Doe', image='http://p/x.jpg#1')]), (LIB, 'i2'): (8, [hc(2, 'John Roe', image='http://p/x.jpg#2')])}
    st, s, _ = env({LIB: [author('a1', 'Jane Doe'), author('a2', 'John Roe')]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe'), item('i2', 'The Blue Fox', 'John Roe')]}, b)
    assert s.writes == []


def test_block_list_and_bad_picture_take_the_next_source(env):
    b = {(LIB, 'i1'): (7, [hc(1, 'Jane Doe', image='http://p/hc.jpg', asins=['B000000001'])])}
    args = ({LIB: [author('a1', 'Jane Doe')]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe')]}, b, {'B000000001': ('Jane Doe', BIO, 'http://p/logo.jpg')})
    st, s, _ = env(*args, block={'Jane Doe': {'image': ['http://p/logo.jpg']}})
    assert ('post', 'a1', {'url': 'http://p/hc.jpg'}) in s.writes


def test_namesake_refused_by_hand_is_replaced(env):
    st, s, _ = env({LIB: [author('a1', 'Jane Doe', asin='B00000NAM1', description='Jane Doe runs a company.', imagePath='/x.jpg')]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe')]}, None,
                   {'B00000NAM1': ('Jane Doe', 'Jane Doe runs a company.', 'http://p/n.jpg'), 'B000000001': ('Jane Doe', BIO, 'http://p/1.jpg')}, {'Jane Doe': {'B000000001'}}, block={'Jane Doe': {'asin': ['B00000NAM1']}})
    assert s.find('a1')['asin'] == 'B000000001' and ('post', 'a1', {'url': 'http://p/1.jpg'}) in s.writes


def test_placeholders_skipped():
    for n in ('Various', 'Full Cast', 'Various Authors', 'The Great Courses', 'Scourged (Retail)', 'Penguin Press', 'Dads'): assert M.RE_NOT_PERSON.search(n), n
    for n in ('Brom', 'Press Gordon' if False else 'Terry Pratchett', 'Fuse', 'Otherin Smith', 'Edith Studiosa'): assert not M.RE_NOT_PERSON.search(n), n


def test_due():
    day, now = 86400, 10 ** 9; a = author('a', 'X Y')
    assert M.due(a, None, now) and not M.due(dict(a, description='t', imagePath='p'), None, now)
    s = {'t': now - 29 * day, 'name': 'X Y', 'n': 1, 'books': 1}
    assert not M.due(a, s, now) and M.due(a, dict(s, t=now - 31 * day), now)
    assert not M.due(a, dict(s, n=2, t=now - 80 * day), now) and M.due(a, dict(s, n=2, t=now - 91 * day), now)
    assert not M.due(a, dict(s, n=3, t=now - 400 * day), now) and M.due(dict(a, numBooks=2), dict(s, n=3, t=now - 400 * day), now)
    assert M.due(a, dict(s, again=1, t=now - 2 * day), now) and M.due(dict(a, name='New'), s, now)


def test_product_of_a_namesake(env):
    vet = 'Frank Roe graduated as a veterinarian at the University of Gent. He is a Diplomate of the dental college and treats dogs.'
    st, s, _ = env({LIB: [author('a1', 'Frank Roe')]}, {LIB: [item('i1', 'Why Nobody Understands Quantum Physics', 'Frank Roe')]}, None, {'B000000001': ('Frank Roe', vet, 'http://p/1.jpg')}, {'Frank Roe': {'B000000001'}})
    assert s.writes == [] and 'namesake' in json.load(open(env.dir / M.OPEN))['a1']['why']


def test_sources_describe_different_people(env):
    a = 'Chris Roe is a proud Canadian and resident of Guelph, Ontario. He has a degree, a fondness for tabletop games, superb chilli and creating monsters and characters for his novels.'
    b = 'Chris Roe was born in South Birmingham in 1971. He proudly declares himself a true Brummie, driving taxis before turning to post-apocalyptic thrillers and Roman historical novels.'
    st, s, _ = env({LIB: [author('a1', 'Chris Roe')]}, {LIB: [item('i1', 'Sand and Steel', 'Chris Roe')]}, {(LIB, 'i1'): (7, [hc(1, 'Chris Roe', bio=b, image='http://p/h.jpg', asins=['B000000001'])])}, {'B000000001': ('Chris Roe', a, 'http://p/1.jpg')})
    assert s.find('a1')['description'].startswith('Chris Roe was born in South Birmingham') and s.find('a1')['imagePath'] is None


def test_named_start():
    assert M.named_start('Rowling is the author of books.', 'J.K. Rowling') == 'J.K. Rowling is the author of books.'
    assert M.named_start('She lives in Leeds.', 'Jane Doe') == 'Jane Doe lives in Leeds.'
    assert M.clean_bio('{"type":"/type/text","value":"Jane Doe is a writer."}') == 'Jane Doe is a writer.'


def test_undone_value_is_not_written_again(env, monkeypatch):
    monkeypatch.setattr(A, '_undone_ids', lambda: {'r|author:a1|author_description|t'})
    st, s, _ = env({LIB: [author('a1', 'Jane Doe', asin='B000000001')]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe')]}, None, {'B000000001': ('Jane Doe', BIO, 'http://p/1.jpg')}, {'Jane Doe': {'B000000001'}})
    assert [w[0] for w in s.writes] == ['post']


def test_undo():
    s = Abs({LIB: [author('a1', 'Jane Doe', description='New &amp; text', imagePath='/x.jpg', asin='B1')]}, {})
    e = lambda f, o, n: {'item': 'author:a1', 'field': f, 'old': o, 'new': n}
    assert U.undo_author(s, 'http://abs', e('author_description', None, 'New & text'))[0] == 'ok' and s.find('a1')['description'] is None
    assert U.undo_author(s, 'http://abs', e('author_asin', None, 'B2'))[0] == 'skip' and s.find('a1')['asin'] == 'B1'
    assert U.undo_author(s, 'http://abs', e('author_image', None, 'http://p'))[0] == 'ok' and s.find('a1')['imagePath'] is None
    assert U.undo_author(s, 'http://abs', e('author_image', 'http://old', 'http://p'))[0] == 'ok' and s.writes[-1] == ('post', 'a1', {'url': 'http://old'})
    assert U.undo_author(s, 'http://abs', dict(e('author_asin', None, 'x'), item='author:zz'))[0] == 'gone'


def test_a_quick_run_looks_up_the_authors_of_its_new_books_only(env, monkeypatch):
    """F1105 review: the first quick run of the day would have taken every author that is due again (up to 40 minutes, Hardcover's daily limit)."""
    au = {LIB: [author('a1', 'Jane Doe'), author('a2', 'John Roe')], EB: [author('e1', 'Jane Doe', EB)]}; its = {LIB: [item('i1', 'One', 'Jane Doe'), item('i2', 'Two', 'John Roe')], EB: [item('i3', 'One', 'Jane Doe')]}
    s = Abs(au, its); monkeypatch.setattr(A, 'abs_session', s); monkeypatch.setattr(M, 'hc_load', lambda *a: True); st = lambda: json.loads(env.dir.joinpath(M.STATE).read_text())
    assert M.run_task(A, [LIB, EB], only=[f'{EB}_nix'])['due'] == 0
    assert M.run_task(A, [LIB, EB], only=[f'{EB}_i3'])['due'] == 2 and set(st()) == {'a1', 'e1'}
    assert M.run_task(A, [LIB, EB])['due'] == 1 and set(st()) == {'a1', 'e1', 'a2'}
