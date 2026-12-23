"""F917: a name an earlier run took off a book ('Sharon Gelman' on 'Long Walk to Freedom') does not come back with the next check, and a real co-author of an older
book is still added. Real book step, run after run, with the journal as the runs write it."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import requests
import abs_ratings as A
import test_behaviour_r124 as T
import pytest

ROLE = lambda *n: [{'contribution': 'Author', 'author': {'name': x}} for x in n]


class Book:
    def __init__(self, mp, tmp, title, ours, audible, hc_names, days=40, journal=(), series=None, asins=()):
        self.mp, self.f, self.now, self.title, self.log = mp, str(tmp / 'changes.jsonl'), list(ours), title, []
        self.hc = dict(T._hc(title, ours[0], 1994, [1994]), contributions=ROLE(*hc_names), authors=list(hc_names)) if hc_names else None
        self.id = f"f917-{abs(hash((title, str(tmp))))}"; self.key = f'{T.LIB}_{self.id}'; self.days = days
        self.p = dict(T._product('B0F917' + str(abs(hash(self.id)))[:4], title, ours[0], '2011-07-13', minutes=900), authors=[{'name': n, **({'asin': 'B000A'} if n in asins else {})} for n in audible])
        mp.setattr(A, 'CHANGES_FILE', self.f); mp.setattr(A, 'NEW_PENDING', set())
        for i, e in enumerate(journal): self.write(*e, i=i)

    def write(self, old, new, src, i=99):
        L = lambda v: [{'name': n} for n in v]
        with open(self.f, 'a', encoding='utf-8') as f: f.write(json.dumps({'run': f'r{i}', 'ts': f'2026-12-{10 + i % 15}T00:00:0{i % 10}+00:00', 'item': self.id, 'key': self.key, 'title': self.title, 'field': 'authors', 'old': L(old), 'new': L(new), 'source': src, 'dry_run': False}) + '\n')

    def run(self, hc=True):
        """One check of the book -> its authors afterwards."""
        A._JOURNAL_LAST.clear(); A._AUTHORS_OFF917.clear(); out = []; orig = A.abs_update; P = self.p
        md = {'title': self.title, 'subtitle': None, 'authors': [{'name': n} for n in self.now], 'narrators': ['Ann Reader'], 'asin': P['asin'], 'genres': [], 'publisher': 'Some Audio', 'publishedYear': '1994',
              'description': '', 'isbn': None, 'language': 'English', 'explicit': False, 'abridged': False, 'series': []}
        item = {'id': self.id, 'libraryId': T.LIB, 'relPath': f'{self.now[0]}/{self.title}', 'path': '/books/x', 'mediaType': 'book', 'tags': [], 'addedAt': (time.time() - self.days * 86400) * 1000,
                'media': {'metadata': md, 'duration': 54000, 'tags': [], 'audioFiles': [], 'chapters': [], 'coverPath': None}}
        def rec(iid, key, t, up, old, src, *a, **k):
            r = orig(iid, key, t, up, old, src, *a, **k)
            if r and 'authors' in (up or {}): n = [x['name'] for x in up['authors']]; out.append((src, n)); self.write(self.now, n, src, 50 + len(self.log)); self.now = n; self.log.append(n)
            return r
        with self.mp.context() as m:
            for n, v in dict(abs_session=T._FakeABS({self.id: item}), DRY_RUN=True, GOODREADS_ENABLED=False, NEW_RULES_LIBRARY=True, HARDCOVER_ENABLED=True, aud_prefetch=lambda i: None, hc_prefetch=lambda k: None,
                             get_hardcover_data=lambda *a, **k: (dict(self.hc), 'found') if hc and self.hc else (None, 'fresh'), hc_query=lambda *a, **k: None, throttle=lambda *a, **k: None, BASE_SLEEP=0, abs_update=rec).items(): m.setattr(A, n, v)
            m.setattr(time, 'sleep', lambda *a: None); m.setattr(requests.sessions.Session, 'request', T._offline)
            A.AUD_PREFETCH[(T.HOST, P['asin'])] = P
            A.process_queue([{'id': self.id, '_lib': T.LIB, 'media': item['media']}], {} if self.days < 5 else {self.key: 1}, {}, {})
        return self.now


M, G = 'Nelson Mandela', 'Sharon Gelman'
LIVE = [([M], [M, G], 'audible_meta'), ([M], [M, G], 'audible_meta'), ([M, G], [M], 'audible_meta')]  # 13, 14, 15 December


def test_f917_stays_away(monkeypatch, tmp_path):
    b = Book(monkeypatch, tmp_path, 'Long Walk to Freedom', [M], [M, G], [M], journal=LIVE)
    assert [b.run() for _ in range(3)] == [[M]] * 3 and b.log == []
    assert b.run(hc=False) == [M]  # Hardcover not asked in this check: no proof that she belongs here


def test_f917_added_again_goes_once(monkeypatch, tmp_path):
    """The state of 23 December: she is back on the book, which is not new any more."""
    b = Book(monkeypatch, tmp_path, 'Long Walk to Freedom', [M, G], [M, G], [M], journal=[*LIVE, ([M], [M, G], 'audible_meta')])
    assert b.run(hc=False) == [M, G]
    assert [b.run(), b.run(), b.run(hc=False), b.run()] == [[M]] * 4 and b.log == [[M]]


def test_f917_real_co_author_of_an_older_book(monkeypatch, tmp_path):
    """Hardcover does not list them all: 'The World of Ice and Fire', 'Factfulness'. Added once, never removed."""
    b = Book(monkeypatch, tmp_path, 'Factfulness', ['Hans Rosling'], ['Hans Rosling', 'Ola Rosling'], ['Hans Rosling'])
    assert [b.run(), b.run(), b.run(hc=False)] == [['Hans Rosling', 'Ola Rosling']] * 3 and len(b.log) == 1


def test_f917_let_in_again(monkeypatch, tmp_path):
    """Taken off once, but Hardcover credits the name as author now, or it has its own page at Audible, or you put it back."""
    off = [([M, G], [M], 'audible_meta')]
    assert Book(monkeypatch, tmp_path, 'Book One', [M], [M, G], [M, G], journal=off).run() == [M, G]
    assert Book(monkeypatch, tmp_path, 'Book Two', [M], [M, G], [M], journal=off, asins=(G,)).run() == [M, G]
    b = Book(monkeypatch, tmp_path, 'Book Three', [M, G], [M, G], [M], journal=[*off, ([M], [M, G], 'manual:user')]); assert b.run() == [M, G] and b.log == []


def test_f917_new_book_keeps_the_whole_guard(monkeypatch, tmp_path):
    assert Book(monkeypatch, tmp_path, 'Long Walk to Freedom', [M], [M, G], [M], days=1).run() == [M]


def test_f917_journal(monkeypatch, tmp_path):
    b = Book(monkeypatch, tmp_path, 'X', [M], [M], [M], journal=[(['eden Hudson', 'A B'], ['Eden Hudson'], 'audible_meta'), (['C D', 'Eden Hudson'], ['Eden Hudson'], 'role_credit_removed')])
    A._JOURNAL_LAST.clear(); A._AUTHORS_OFF917.clear(); assert A.authors_off917(b.key) == {A.name_key('A B')}  # another spelling of a name is no removal
