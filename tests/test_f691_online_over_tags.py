"""F691 (USER RULE 2026-12-15 'online values always win over file tags someone wrote'): on a NEW import a value that still comes from the
file tags / ABS's own scan and that the verified Audible edition does not confirm is replaced (online_over_tags691); the verification
also holds for the import's own ASIN + runtime when the tags name only the publisher (audible_verified691). Live triggers: 'Dual Class 3'
(B0GST8G2VX) kept the tag year 2000, 'Star Wars [Masters & Apprentice]' (B07FTDBKGZ) kept 'Random House Audiobooks' as author."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f691_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import pytest  # noqa: E402
import abs_ratings as A  # noqa: E402

SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), encoding='utf-8').read()

STAR_WARS = {'asin': 'B07FTDBKGZ', 'runtime_sec': 702 * 60, 'title_raw': 'Master & Apprentice (Star Wars)', 'authors_raw': ['Claudia Gray'],
             'narrators_raw': ['Jonathan Davis'], 'meta_raw': {'publisher': {'name': 'Random House Audio'}, 'releaseDate': '2019-04-16', 'language': 'english'}}
DUAL3 = {'asin': 'B0GST8G2VX', 'runtime_sec': 1646 * 60, 'title_raw': 'Dual Class 3', 'authors_raw': ['Arthur Inverse'],
         'narrators_raw': ['Christopher Boucher', 'Jessica Threet'],
         'meta_raw': {'publisher': {'name': 'Royal Guard Publishing LLC'}, 'releaseDate': '2026-03-10', 'language': 'english'}}


@pytest.fixture
def run(monkeypatch):
    calls = []

    def upd(iid, key, title, updates, old_meta, source, tags=None, old_tags=None, extra=None, written=None):
        calls.append((dict(updates), source))
        if written is not None: written.update(updates)
        return True
    monkeypatch.setattr(A, 'abs_update', upd)
    monkeypatch.setattr(A, 'journal_last', lambda key, field: None)
    monkeypatch.setattr(A.YS, 'cached', lambda key: {})
    monkeypatch.setattr(A, 'HC_CACHE', {})
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {})

    def go(meta, aud, tags=(), written=None, **kw):
        calls.clear()
        out = A.online_over_tags691('i1', 'L_i1', meta.get('title'), meta, set(tags), aud, True, written or {}, **kw)
        return out, calls
    return go


def test_company_credit():
    assert A.company_name691('Random House Audiobooks', ['Random House Audio'])
    assert A.company_name691('Portal Books', ['Portal Books'])
    assert not A.company_name691('Claudia Gray', ['Random House Audio'])
    assert not A.company_name691('Penguin Audio', ['Random House Audio'])  # another company's name: no evidence it is this publisher
    assert A.names_no_person691(['Random House Audiobooks'], ['Random House Audiobooks'], ['Random House Audio'])
    assert not A.names_no_person691(['Random House Audiobooks'], ['Jonathan Davis'], ['Random House Audio'])
    assert not A.names_no_person691([], [], ['Random House Audio'])  # no credits at all: the import names nothing to verify against


def test_verified_own_asin_publisher_credits():
    junk = ['Random House Audiobooks']
    assert A.audible_verified691(703 * 60, junk, junk, STAR_WARS, 'Star Wars [Masters & Apprentice]', 'B07FTDBKGZ')
    assert not A.audible_verified691(703 * 60, junk, junk, STAR_WARS, 'x', 'B000000000')  # not the import's own ASIN
    assert not A.audible_verified691(712 * 60, junk, junk, STAR_WARS, 'x', 'B07FTDBKGZ')  # runtime 10 min off
    assert not A.audible_verified691(703 * 60, ['Timothy Zahn'], junk, STAR_WARS, 'x', 'B07FTDBKGZ')  # a person who is not Audible's
    assert A.audible_verified691(1646 * 60, ['Christopher Boucher'], ['Arthur Inverse'], DUAL3)  # F666: runtime + shared narrator


def test_dual_class_tag_year_replaced(run):
    meta = {'title': 'Dual Class 3', 'publishedYear': '2000', 'publisher': 'Royal Guard Publishing LLC', 'language': 'English',
            'authors': [{'name': 'Arthur Inverse'}], 'narrators': ['Christopher Boucher', 'Jessica Threet']}
    out, calls = run(meta, DUAL3, hc_data={'year': 2026})
    assert out == {'publishedYear': '2026'} and calls[0][1] == 'online691' and meta['publishedYear'] == '2026'


def test_year_confirmed_or_waiting(run, monkeypatch):
    base = {'title': 'T', 'publisher': 'Royal Guard Publishing LLC', 'language': 'English', 'authors': [{'name': 'Arthur Inverse'}],
            'narrators': ['Christopher Boucher']}
    # an older tag year that Hardcover's dated editions back: the first publication, kept
    assert run(dict(base, publishedYear='2019'), DUAL3, hc_data={'year': 2021, 'edition_years': [2019, 2021]})[0] == {}
    # an older tag year that no cross-checked Hardcover book dates (realimp Lonesome Dove 1985, Audible 2022, Hardcover hit rejected) or that
    # Hardcover dates earlier than the recording (an older book): kept - Audible's release is no first publication
    assert run(dict(base, publishedYear='2000'), DUAL3)[0] == {}
    assert run(dict(base, publishedYear='2000'), DUAL3, hc_data={'year': 2010})[0] == {}
    assert run(dict(base, publishedYear='2000'), DUAL3, hc_data={'title': 'x'})[0] == {}
    # the whole chain answered without a year (Wikidata asked, nothing; Hardcover without a year / not found): Audible's release
    assert run(dict(base, publishedYear='2000'), DUAL3, hc_data={'title': 'x'}, hc_answered=True)[0] == {}  # Wikidata not asked
    monkeypatch.setattr(A.YS, 'cached', lambda key: {'wd': []})
    assert run(dict(base, publishedYear='2000'), DUAL3, hc_data={'title': 'x'}, hc_answered=True)[0] == {'publishedYear': '2026'}
    assert run(dict(base, publishedYear='2000'), DUAL3, hc_answered=True)[0] == {'publishedYear': '2026'}
    assert run(dict(base, publishedYear='2000'), DUAL3, hc_answered=False)[0] == {}  # Hardcover not asked this run: waits
    assert run(dict(base, publishedYear='2000'), DUAL3, hc_data={'year': 2010}, hc_answered=True)[0] == {}  # Hardcover dates it earlier
    monkeypatch.setattr(A.YS, 'cached', lambda key: {})
    # Hardcover dates it a year before the recording: Hardcover's year
    assert run(dict(base, publishedYear='2000'), DUAL3, hc_data={'year': 2025})[0] == {'publishedYear': '2025'}
    # the first-publication step decided / a year you set / lock_year / written this run: never touched
    assert run(dict(base, publishedYear='2000'), DUAL3, year_decided=True)[0] == {}
    assert run(dict(base, publishedYear='2000'), DUAL3, user_year=True)[0] == {}
    assert run(dict(base, publishedYear='2000'), DUAL3, tags={'lock_year'})[0] == {}
    assert run(dict(base, publishedYear='2000'), DUAL3, written={'publishedYear': '2000'})[0] == {}
    # a later tag year than this recording: Audible's release even without Hardcover
    assert run(dict(base, publishedYear='2027'), DUAL3)[0] == {'publishedYear': '2026'}


def test_year_wikidata_confirms(run, monkeypatch):
    monkeypatch.setattr(A.YS, 'cached', lambda key: {'wd': [{'q': 'Q1', 'l': True, 'y': [2018]}]})
    base = {'title': 'T', 'publisher': 'Royal Guard Publishing LLC', 'language': 'English', 'authors': [{'name': 'Arthur Inverse'}],
            'narrators': ['Christopher Boucher']}
    assert run(dict(base, publishedYear='2018'), DUAL3)[0] == {}
    assert run(dict(base, publishedYear='2017'), DUAL3, hc_data={'year': 2026})[0] == {'publishedYear': '2026'}


def test_year_tool_written_is_stable(run, monkeypatch):
    # our own earlier write (journal) is no tag value - the next run never judges it again (no ping-pong)
    monkeypatch.setattr(A, 'journal_last', lambda key, field: {'new': '2000', 'source': 'book_year'} if field == 'publishedYear' else None)
    meta = {'title': 'T', 'publishedYear': '2000', 'publisher': 'Royal Guard Publishing LLC', 'language': 'English',
            'authors': [{'name': 'Arthur Inverse'}], 'narrators': ['Christopher Boucher']}
    assert run(meta, DUAL3)[0] == {}


def test_star_wars_author(run):
    meta = {'title': 'Master & Apprentice', 'publishedYear': '2019', 'publisher': 'Random House Audio', 'language': 'English',
            'authors': [{'name': 'Random House Audiobooks'}], 'narrators': ['Jonathan Davis']}
    out, _ = run(meta, STAR_WARS, written={'narrators': ['Jonathan Davis']})
    assert out == {'authors': [{'name': 'Claudia Gray'}]}
    # one tag author IS Audible's: partial lists are F666 A3's, not touched here
    meta2 = dict(meta, authors=[{'name': 'Claudia Gray'}, {'name': 'Someone Else'}])
    assert run(meta2, STAR_WARS, written={'narrators': ['x']})[0] == {}
    # an anthology's editor: Audible credits him with a role - confirmed, its contributors are no replacement (realimp 'Unfettered')
    unf = dict(STAR_WARS, authors_raw=['Shawn Speakman - editor', 'Terry Brooks', 'Patrick Rothfuss'])
    assert run(dict(meta, authors=[{'name': 'Shawn Speakman'}]), unf, written={'narrators': ['x']})[0] == {}


def test_narrators_publisher_language(run):
    meta = {'title': 'T', 'publishedYear': '2026', 'publisher': 'Podium Publishing', 'language': 'German', 'authors': [{'name': 'Arthur Inverse'}],
            'narrators': ['Christopher Boucher', 'Arthur Inverse', 'Full Cast']}
    out, _ = run(meta, DUAL3)
    assert out == {'publisher': 'Royal Guard Publishing', 'language': 'English', 'narrators': ['Christopher Boucher', 'Full Cast']}  # F2315: as the 52 other books here have it
    # the same publisher in another spelling / a respelled narrator: confirmed
    meta = dict(meta, publisher='Royal Guard Publishing, LLC', language='eng', narrators=['Christopher Boucher', 'Jessica Threet'])
    assert run(meta, DUAL3)[0] == {}
    # an audio publisher in the tags against a print house in Audible's listing ('Simon & Schuster Audio' vs 'Viper'): kept
    assert run(dict(meta, publisher='Podium Audio'), DUAL3)[0] == {}
    out, _ = run(dict(meta, narrators=['Somebody Else']), DUAL3)
    assert out == {'narrators': ['Christopher Boucher', 'Jessica Threet']}


def test_not_verified_or_locked(run):
    meta = {'title': 'T', 'publishedYear': '2000', 'publisher': 'X Audio', 'language': 'German', 'authors': [{'name': 'Y'}], 'narrators': ['Z']}
    assert A.online_over_tags691('i', 'k', 'T', dict(meta), set(), DUAL3, False, {}) == {}
    assert run(meta, DUAL3, tags={'lock_year', 'lock_publisher', 'lock_language', 'lock_authors', 'lock_narrators'})[0] == {}


def test_wiring():
    # the final pass runs for NEW imports with a verified edition, after the Hardcover and year steps, before Goodreads
    i = SRC.index('online_over_tags691(iid, key, title, meta, tags, aud_data, ver691_')
    assert SRC.index('y690_dec_ = year690(') < i < SRC.index("gr_title = (aud_data or {}).get('title_raw') or search_title")
    assert 'if recent_ and ver691_ and not lang_conflict:' in SRC[i - 600:i]
    # the same verification opens the new-book title rule and lifts F659's 'unconfirmed product'
    assert 'or ver691_):  # F691' in SRC and 'and not ver691_  # F691' in SRC
    # every journaled write of the book's run counts as the tool's value (abs_update fills the per-book dict)
    assert "_TL.w691 = {'_key': key}" in SRC and "w691_.update(updates or {})" in SRC
    # the journal remembers our last year / publisher / language writes (tag_origin691)
    assert "'subtitle', 'publishedYear', 'publisher', 'language', 'isbn'): continue" in SRC  # F727: + isbn
