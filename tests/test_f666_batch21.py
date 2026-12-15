"""F666 (batch 21, user decision 2026-12-13): (A) a NEW book with a VERIFIED Audible edition (runtime +-2 min + narrator) takes Audible's
subtitle / series / authors / genres over the file tags' and ABS's own match; (B) Hardcover only fills - a Hardcover-only series on a new
book needs backing (else review list), an earlier Hardcover year needs edition backing; (C) the Hardcover year step never overwrites a
year written by hand and checks the edition backing on every book (the f665 rerun turned 5 manual year fixes back)."""
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f666_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402

SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), encoding='utf-8').read()
LIB = 'lib1'


def test_verified():
    aud = {'runtime_sec': 600 * 60, 'narrators_raw': ['Simon Prebble']}
    assert A.audible_verified666(600 * 60 + 90, ['Simon Prebble'], aud)
    assert not A.audible_verified666(600 * 60 + 200, ['Simon Prebble'], aud)  # > 2 min
    assert not A.audible_verified666(600 * 60, ['Other Reader'], aud)
    assert not A.audible_verified666(600 * 60, [], aud)  # no narrator = not verified (user: runtime AND narrator)
    assert not A.audible_verified666(None, ['Simon Prebble'], aud)


def test_subtitle():
    s = A.audible_subtitle666
    # a tag subtitle Audible does not have goes; another one takes Audible's cleaned subtitle
    assert s('The Acclaimed Guide to Stress - Now Revised and Updated', "Why Zebras Don't Get Ulcers", None, None) == ''
    assert s('Old Tag Line', 'Title', 'New Sub', 'New Sub') == 'New Sub'
    assert s('Old Tag Line', 'Title', 'The Karla Trilogy, Book 1', '') == ''  # Audible's line is only a label (cleaned away)
    # kept: same text, part of Audible's title, a genre tagline when Audible has none (a label title keeps it at the call site, F617)
    assert s('A Novel of Suspense', 'X', None, None) is None
    assert s('A LitRPG Adventure', 'Title', None, None) is None
    assert s('The Sequel', 'Big: The Sequel', None, None) is None
    assert s('New Sub', 'Title', 'New Sub', 'New Sub') is None
    assert s('new sub', 'Title', 'New Sub!', 'New Sub') is None
    assert s('', 'Title', 'New Sub', 'New Sub') is None and s(None, 'Title', None, None) is None


def test_series(monkeypatch=None):
    A.SERIES_BOOKS.clear(); A.SERIES_AUTHORS.clear()
    A.SERIES_BOOKS[(LIB, 'the cosmere')] = [{'key': 'k2', 'num': '', 'title': 'Elantris'}]
    A.SERIES_AUTHORS[(LIB, 'the cosmere')] = {A.name_key('Brandon Sanderson')}
    f = lambda cur, aud, title='Mistborn', au=('Brandon Sanderson',): A.audible_series666(cur, aud, title, list(au), LIB, 'k1')
    # Audible's own series on the book: every unbacked other one goes (numbered too) - The First Time I Saw Him 'Hannah Hall' #2
    d, r = f([{'name': 'The Last Thing He Told Me', 'sequence': '2'}, {'name': 'Hannah Hall', 'sequence': '2'}], ['The Last Thing He Told Me'], 'The First Time I Saw Him', ('Laura Dave',))
    assert [x['name'] for x in d] == ['Hannah Hall'] and r == []
    # Conqueror #5 + import 'Genghis' (no number)
    d, r = f([{'name': 'Genghis', 'sequence': None}, {'name': 'Conqueror', 'sequence': '5'}], ['Conqueror'], 'Conqueror', ('Conn Iggulden',))
    assert [x['name'] for x in d] == ['Genghis']
    # library-backed umbrella stays; a series named by the title stays
    d, r = f([{'name': 'Mistborn', 'sequence': '1'}, {'name': 'The Cosmere', 'sequence': ''}], ['Mistborn'])
    assert d == [] and r == []
    d, r = f([{'name': 'Mistborn Saga', 'sequence': '1'}, {'name': 'Era One', 'sequence': '1'}], ['Era One'], 'Mistborn')
    assert d == []
    # Audible lists none: unnumbered goes, numbered -> review list
    d, r = f([{'name': 'Drama-Poirot 01', 'sequence': None}, {'name': 'Some Saga', 'sequence': '3'}], [], 'Hercule Poirot\'s Christmas', ('Agatha Christie',))
    assert [x['name'] for x in d] == ['Drama-Poirot 01'] and [x['name'] for x in r] == ['Some Saga']


def test_folder_number():
    assert A.folder_number666({'relPath': "Louisa May Alcott/Little Women/05 - Jo's Boys {C. M. Hébert}"}) == '5'
    assert A.folder_number666({'relPath': 'Agatha Christie/Hercule Poirot/17 - Death on the Nile {Kenneth Branagh}'}) == '17'
    assert A.folder_number666({'relPath': 'Author/11-22-63 {Craig Wasson}'}) is None
    assert A.folder_number666({'relPath': 'Author/Title {X}'}) is None


def test_authors():
    assert A.audible_authors666(['Stephen King', 'Some Tagger'], ['Stephen King']) == ['Some Tagger']
    assert A.audible_authors666(['Stephen King', 'Owen King'], ['Stephen King', 'Owen King']) == []
    assert A.audible_authors666(['J. K. Rowling'], ['Robert Galbraith']) == []  # a sole author is never touched
    assert A.audible_authors666(['A One', 'B Two'], ['C Three']) == []  # nobody on Audible: the existing rules decide
    assert A.audible_authors666(['J.R.R. Tolkien', 'Christopher Tolkien'], ['J. R. R. Tolkien', 'Christopher Tolkien']) == []


def test_year_backing():
    # no dated editions (a cached Hardcover answer): F689 (user 2026-12-15, Hardcover is the trusted first-publication source) - the rule
    # does not apply any more, Hardcover's year is taken (was: not taken on any book)
    assert A.hc_year_backed666(2018, '2023', 2024, None, False) is None
    assert A.hc_year_backed666(2005, '2010', 2010, [], False) is None
    # backed by 2+ editions: rule does not apply (taken as before)
    assert A.hc_year_backed666(1897, '2012', 2012, [1897, 1897, 1901, 2012], False) is None
    # one stray edition against the recording-time ones: a NEW book takes their year, a library book only keeps its own
    eds = [2016, 2023, 2023, 2024, 2024]
    assert A.hc_year_backed666(2016, '', 2024, eds, True)[0] in (2023, 2024)
    assert A.hc_year_backed666(2016, '2024', 2024, eds, False)[0] is None
    # same year / not earlier than Audible-1: nothing to check
    assert A.hc_year_backed666(2018, '2018', 2024, None, False) is None
    assert A.hc_year_backed666(2023, '2024', 2024, None, False) is None


def test_user_year():
    d = tempfile.mkdtemp()
    old = A.CHANGES_FILE
    try:
        A.CHANGES_FILE = os.path.join(d, 'changes.jsonl'); A._YEAR_WRITES666.clear()
        it = '457e7b53-d59b-4167-b72c-398ea0806850'
        with open(A.CHANGES_FILE, 'w') as f:
            f.write(json.dumps({'ts': '2026-12-12T11:47:37+00:00', 'item': it, 'field': 'publishedYear', 'old': '2024', 'new': '2018', 'source': 'book_year'}) + '\n')
            f.write(json.dumps({'ts': '2026-12-13T08:20:00+00:00', 'item': it, 'field': 'publishedYear', 'old': '2023', 'new': '2018', 'source': 'book_year'}) + '\n')
        with open(os.path.join(d, 'changes_manual_live_fix_20261213.jsonl'), 'w') as f:
            f.write(json.dumps({'ts': '2026-12-13T07:19:33.226312Z', 'item': it, 'field': 'publishedYear', 'old': '2018', 'new': '2023', 'source': 'manual: review'}) + '\n')
            f.write(json.dumps({'ts': '2026-12-13T08:25:35.694742Z', 'item': it, 'field': 'publishedYear', 'old': '2018', 'new': '2023', 'source': 'manual: re-apply'}) + '\n')
            f.write(json.dumps({'ts': '2026-12-13T08:25:36Z', 'item': 'other', 'field': 'publishedYear', 'old': '2018', 'new': '2023', 'source': 'manual: x', 'dry_run': True}) + '\n')
        key = f'lib_{it}'
        assert A.user_year666(key, '2023')          # the manual value
        assert not A.user_year666(key, '2018')      # our own book_year write
        assert not A.user_year666('lib_other', '2023')  # DRY_RUN entry does not count
        assert not A.user_year666('lib_none', '2010')
        assert A.user_year666('lib_none', '2010', outside=True)  # changed outside the script this run
        assert not A.user_year666('lib_none', '', outside=True)
    finally:
        A.CHANGES_FILE = old; A._YEAR_WRITES666.clear(); shutil.rmtree(d, ignore_errors=True)


def test_wiring():
    # C: the user-year guard sits in front of every Hardcover year branch; the edition backing is no longer new-book only
    assert "uy666_ = 'lock_year' not in tags and user_year666(key, meta.get('publishedYear'), bool(item.get('_user_year666')))" in SRC
    assert SRC.count('elif not uy666_ and lib_ok_ and hy_ and hy_ok') == 2
    assert 'if not skip665_ and not main666_ and hy_ and hy_ok' in SRC and "else: main666_ = True" in SRC
    assert 'hc_year_backed666(hy_, meta.get(\'publishedYear\'), ay_, hc_data.get(\'edition_years\'), new_book)' in SRC
    assert "item['_user_year666'] = True" in SRC
    # A: new book + verified edition + no lock / manual trigger
    for frag in ('audible_subtitle666(meta[\'subtitle\']', 'audible_series666(new_list, aud_names', 'audible_authors666(base666_',
                 "Genres {gone666_} of the import are not taken over"):
        assert frag in SRC
    assert SRC.count('audible_verified666(abs_dur, meta.get(\'narrators\') or folder_narrators(item_data), aud_data, title, asin671_)') == 5  # F671: + title / import ASIN
    # B: a Hardcover-only series on a new book needs backing, else the review list
    assert 'and (hcok666_ := True) and not (new_book and not hc_series_verified665(' in SRC
    assert "if hcok666_ and 'series' not in upd_ and new_book:" in SRC


def test_authors_unmatched_credit():
    # corpus fresh24 The Sorcerer's Veil B0HN58H5RN: Audible 'Steve Berry' + 'G B' (= Grant Blackwood) - nothing goes
    assert A.audible_authors666(['Steve Berry', 'Grant Blackwood'], ['Steve Berry', 'G B']) == []
    assert A.audible_authors666(['Steve Berry', 'Grant Blackwood', 'Tag Junk'], ['Steve Berry', 'Grant Blackwood']) == ['Tag Junk']


def test_series_edition_bracket():
    A.SERIES_BOOKS.clear(); A.SERIES_AUTHORS.clear()
    # corpus fresh24: the import's 'Animus (German Edition)' #8 is Audible.de's 'Animus [German Edition]'
    d, r = A.audible_series666([{'name': 'Animus (German Edition)', 'sequence': '8'}], ['Animus [German Edition]'], 'Animus 8', ['Antje Wagner'], LIB, 'k1')
    assert d == [] and r == []
    d, r = A.audible_series666([{'name': 'Animus (German Edition)', 'sequence': '8'}, {'name': 'Junk', 'sequence': ''}], ['Animus'], 'Animus 8', ['X'], LIB, 'k1')
    assert [x['name'] for x in d] == ['Junk'] and r == []


def test_subtitle_hardcover_backing():
    # follow-up 2026-12-13: Tesla B00OZ8JMLG - Audible has no subtitle; the cross-checked Hardcover entry 'Tesla: Man Out of Time' keeps it
    hc = {'_cc_ok': True, 'title': 'Tesla: Man Out of Time', 'subtitle': ''}
    assert A.hc_has_subtitle666('Man Out of Time', hc)
    assert A.hc_has_subtitle666('man out of time!', dict(hc, title='Tesla', subtitle='Man Out of Time'))
    assert not A.hc_has_subtitle666('Man Out of Time', dict(hc, _cc_ok=False))  # not cross-checked: no backing
    assert not A.hc_has_subtitle666('Out of Ti', hc) and not A.hc_has_subtitle666('Man Out of Time', None)
    # Hardcover only fills: its subtitle field (same checks as a title tail)
    assert A.hc_subtitle_fill666({'_cc_ok': True, 'title': 'Tesla', 'subtitle': 'Man Out of Time'}, 'Tesla') == 'Man Out of Time'
    assert A.hc_subtitle_fill666({'_cc_ok': True, 'title': 'Mort', 'subtitle': 'Discworld, Book 4'}, 'Mort', [{'name': 'Discworld', 'sequence': '4'}]) is None
    assert A.hc_subtitle_fill666({'_cc_ok': False, 'title': 'Tesla', 'subtitle': 'Man Out of Time'}, 'Tesla') is None
    assert A.hc_subtitle_fill666({'_cc_ok': True, 'title': 'Other Book', 'subtitle': 'Man Out of Time'}, 'Tesla') is None
    # wiring: Audible lacks a subtitle -> decided after Hardcover; Audible's own (cleaned) one is written at once
    assert "sub666_pending_ = meta['subtitle']" in SRC and 'if hc_has_subtitle666(sub666_pending_, hc_data) or' in SRC  # F669: or the fill's value
    assert "or hc_subtitle_fill666(hc_data, meta.get('title') or title" in SRC
    assert SRC.index("sub666_pending_ and str(meta.get('subtitle')") > SRC.index("sst_record(key, 'hardcover'")
