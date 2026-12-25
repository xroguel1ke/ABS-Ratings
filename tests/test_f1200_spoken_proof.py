"""F1200: a credit whose title is misheard counts when the closing announcement frames it; the spelling of a name Audible does not know comes from the catalogue record of this very book
(Library of Congress talking books, German National Library). Transcripts of 2026-12-23, shortened; the records are cut down to the fields that are read."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import abs_ratings as A
import net_guard
import spoken_narrators as SN
from test_f957_spoken_narrators import lib, AU, CARRIE  # noqa: F401 (the fixture)

LOC = 'in the studios of American Foundation for the Blind Incorporated for the Library of Congress January 2000.'
ONE = ('The Second Chronicles of Thomas Covenant, Book II, The One Tree, by Stephen Donaldson. What is gone before?', 'settle in her bones. That is the end of the one by Stephen Donaldson, and read by John Chancer.')
BACTA = ('Star Wars X-Wing Book 4, The Back to War, by Michael A. Stackpole. Copyright 1997, Lucasfilm Limited.', 'the path of peace. End of Star Wars, X-wing books four through six by Michael A. Stackpole and Aaron Alston. '
         'M-I-C-H-A-E-L-A-S-T-A-C-K-P-O-L-E. A-A-A-R-O-N-A-L-L-S-T-O-N. Read by Doug Ramsdale in the studios of benefit media incorporated for the Library of Congress August 2019. Published by Del Ray')
TALES1 = ('side one, the book of Lost Tales, part one, by J.R.R. Tolkien edited by Christopher Tolkien.', f'rack and ruin. End of the Book of Lost Tales, part 1 by J. R. R. Tolkien, edited by Christopher Tolkien, narrated by Patrick Hogan, {LOC}')
TALES2 = ('side one, RCE48494. The book of Lost Tales, the history of Middle Earth, part two, by J.R.R. Tolkien, edited by Christopher Tolkien. By John Horton, Patrick Horgon was unavailable.',
          'pages 116-253. End of the book of Lost Tales, the history of Middle Earth, part 2, by J.R.R. Tolkien, edited by Christopher Tolkien. Read by John Horton and the studios of American Foundation for the blind Incorporated for the Library of Congress, January 2000.')
LUKE = ('Side one, RC, 496-08. The Legend of Luke, by Brian Jakes. Red by Brian Khan.', f'End of the Legend of Luke, by Brian Jakes, illustrated by Fangorn, read by Brian Khan, {LOC}')
WAVE = ('Penguin Random House Audio presents the Coming Wave, Technology, Power, by Mustafa Sudaman with Michael Barska. This is the author, Mustafa Sudaman. Prologue.',
        'This is Mr. Faciliman. We hope you have enjoyed this unabridged production of the coming wave.')


def rec(title, author, narrators=(), leader='05297cim a2200745 a 4500', length='', number='RC 1', by='', more=''):
    f = lambda t, *sf: f'<datafield tag="{t}" ind1=" " ind2=" ">' + ''.join(f'<subfield code="{c}">{v}</subfield>' for c, v in sf) + '</datafield>'
    return ('<zs:record><zs:recordData><record xmlns="http://www.loc.gov/MARC21/slim"><leader>' + leader + '</leader><controlfield tag="001">77</controlfield>' + f('084', ('a', number)) + f('100', ('a', author + ','), ('d', '1957-'))
            + f('245', *title, ('c', by)) + (f('306', ('a', length)) if length else '') + ''.join(f('700', ('a', n + ','), ('e', role)) for n, role in narrators) + more + '</record></zs:recordData></zs:record>')


def sru(*recs): return ('<?xml version="1.0"?><zs:searchRetrieveResponse xmlns:zs="http://www.loc.gov/zing/srw/"><zs:version>1.1</zs:version><zs:numberOfRecords>' + str(len(recs)) + '</zs:numberOfRecords><zs:records>' + ''.join(recs) + '</zs:records></zs:searchRetrieveResponse>').encode()


T = lambda s: (('a', s + ' '), ('h', '[sound recording] /'))
R_LUKE = rec(T('The legend of Luke'), 'Jacques, Brian', [('Conn, Brian', 'narrator.')], length='120900', number='DB 49608 (May be available only for download)')
R_BRAILLE = rec((('a', 'The legend of Luke'), ('h', '[braille] /')), 'Jacques, Brian', [('Khan, Brian', 'narrator.')], leader='05297cam a2200745 a 4500')
R_MERLE = rec((('a', '\x98Das\x9c gläserne Wort'),), 'Meyer, Kai', [('Petri, Nina', 'Mitwirkender'), ('Thalbach, Katharina', 'Mitwirkender'), ('Schaack, Angelika', 'Mitwirkender')], leader='00000pim a2200000 c 4500', number='1',
              by='Kai Meyer. Gelesen von Nina Petri und Katharina Thalbach. Bearb. und Regie: Angelika Schaack')


class Answer:
    def __init__(self, a): self.status_code, self.raw = (a, b'') if isinstance(a, int) else (200, a)
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def iter_content(self, n): return (self.raw[i:i + n] for i in range(0, len(self.raw), n)) if isinstance(self.raw, bytes) else iter(self.raw)


@pytest.fixture
def cat(lib, monkeypatch):
    """The catalogues beside the fixture's Audible: lib.records = {'nls' / 'dnb': bytes | status | exception}, lib.queries = what they were asked."""
    audible, lib.records, lib.queries = A.requests.get, {}, []

    def get(url, params=None, **k):
        src = next((s for s, (u, _) in SN.CATALOGUES.items() if u == url), None)
        if not src: return audible(url, params=params, **k)
        lib.queries.append((src, params['query'])); a = lib.records.get(src, sru())
        if isinstance(a, Exception): raise a
        lib.options = k; return Answer(a)
    monkeypatch.setattr(A.requests, 'get', get); SN.CAT.clear(); SN.BAD.clear(); yield lib; SN.CAT.clear(); SN.BAD.clear()


def named(pair, title, author, series=(), heard=('Grace Hall',), mates=()):
    return SN.credits(A, {'intro': pair[0], 'credits': pair[1], 'heard': [h for h in heard if h in ' '.join(pair)]}, title, [author], list(series), mates)


# ------------------------------------------------------------------------------------------------ B: the title was misheard
@pytest.mark.parametrize('pair, title, author, series, name', [
    (ONE, 'The One Tree', 'Stephen R. Donaldson', ['The Chronicles of Thomas Covenant'], 'John Chancer'), (BACTA, 'The Bacta War', 'Michael A. Stackpole', ['Star Wars Legends: X-Wing', 'Star Wars Legends'], 'Doug Ramsdale'),
    (TALES1, 'The Book of Lost Tales, Part I', 'J.R.R. Tolkien', ['The History of Middle-Earth'], 'Patrick Hogan'), (TALES2, 'The Book of Lost Tales, Part II', 'J.R.R. Tolkien', ['The History of Middle-Earth'], 'John Horton')])
def test_the_real_closing_announcements(pair, title, author, series, name): assert named(pair, title, author, series, [name]) == [[name]]


def test_a_shortened_title_without_an_opening_needs_the_narrator_of_the_series():
    end = ('', ONE[1]); assert not named(end, 'The One Tree', 'Stephen R. Donaldson', heard=['John Chancer'])
    assert named(end, 'The One Tree', 'Stephen R. Donaldson', heard=['John Chancer'], mates={'johnchancer'}) == [['John Chancer']]


@pytest.mark.parametrize('end', [
    'Coming soon from Simon and Schuster Audio, the end of the one by Stephen Donaldson, read by Grace Hall.',  # an advertisement
    'That is the end of The Illearth War by Stephen Donaldson, and read by Grace Hall.', 'That is the end of The One Ring by Stephen Donaldson, and read by Grace Hall.',  # another title
    'That is the end of the one by Ursula Vernon, and read by Grace Hall.', 'That is the end of the one, and read by Grace Hall.',  # another author, none
    'That is the end of the one by Stephen Donaldson. The Shining, read by Grace Hall.', 'That is the end of the one by Stephen Donaldson, with a foreword read by Grace Hall.', 'That is the end of the one by Stephen Donaldson and Misery, read by Grace Hall.',
    'That is the end of the one by Stephen Donaldson. Now follows a story by Ann Moon, read by Grace Hall.', 'That is the end of the one by Stephen Donaldson, and read by Grace Hall and a full cast.',
    'The one by Stephen Donaldson, and read by Grace Hall.',  # no frame
])
def test_the_frame_does_not_let_anybody_in(end):
    for mates in ((), {'gracehall'}): assert not named((ONE[0], end), 'The One Tree', 'Stephen R. Donaldson', mates=mates)


def test_the_title_of_another_book_here_is_no_shortened_title():
    pair = ('Defiance 15, by Ann Moon.', 'That is the end of Defiance by Ann Moon, and read by Grace Hall.'); f = lambda others: SN.credits(A, {'intro': pair[0], 'credits': pair[1], 'heard': ['Grace Hall']}, 'Defiance 15', ['Ann Moon'], [], (), others)
    assert f({'defiance15'}) == [['Grace Hall']] and not f({'defiance', 'defiance15'})


def test_adverts_stay_out(cat):
    cat.add('w', 'It', ['Stephen King'], ['Campbell Scott'], series=['X #1']); cat.add('c', 'Carrie', ['Stephen King'], series=['X #2']); cat.say('c', 'Carrie, by Stephen King. One.', CARRIE, ['Campbell Scott'])
    assert cat.run() == {} and not cat.queries and not cat.asked


def test_a_foreign_title_passes_only_with_the_opening_and_the_librarys_formula():
    end = f'End of the Winding Land by Stephen Donaldson, read by Grace Hall, {LOC}'
    assert named((ONE[0], end), 'The One Tree', 'Stephen R. Donaldson') == [['Grace Hall']] and not named(('', end), 'The One Tree', 'Stephen R. Donaldson', mates={'gracehall'})


def test_misheard_across_the_words_and_other_titles_that_only_look_alike():
    f = lambda t, x: bool(SN.find_title(A, SN.title_forms(A, t, []), x))
    assert f('The Bacta War', 'The Back to War') and not f('The Bacta War', 'The Best of War') and not f('Birth of the Witch', 'Rise of the Witch') and not f('The Book of Lost Tales, Part II', 'The Book of Lost Tales, Part One')
    assert f('The Book of Lost Tales, Part II', 'The Book of Lost Tales, Part 2') and SN.arabic('Part of this book I read, Volume IV, Book I.') == 'Part of this book I read, Volume 4, Book 1.'


def test_the_author_reads_it_under_two_misheard_names(cat):
    k = cat.add('c', 'The Coming Wave', ['Mustafa Suleyman']); cat.say('c', *WAVE); assert cat.run() == {k: ['Mustafa Suleyman']}
    cat.add('d', 'The Coming Wave', ['Mustafa Suleyman']); cat.say('d', WAVE[0], WAVE[1].replace('Mr. Faciliman', 'Grace Hall')); assert cat.run() == {}


# ------------------------------------------------------------------------------------------------ A: the spelling comes from the record of this book
def test_library_of_congress_spelling_before_another_man_at_audible(cat):
    k = cat.add('l', 'The Legend of Luke', ['Brian Jacques'], duration=1); cat.its['l']['media']['duration'] = 43841; cat.say('l', *LUKE, ['Brian Khan']); cat.answer = {'Brian Khan': [(['Brian Khan'], ['X'])]}
    cat.records['nls'] = sru(R_BRAILLE, R_LUKE, R_LUKE); assert cat.run() == {k: ['Brian Conn']} and cat.queries == [('nls', '"Legend of Luke" and "Jacques"')] and not cat.asked
    assert cat.run() == {} and len(cat.queries) == 1
    cat.its['l']['media']['metadata'].update(narrators=[], narratorName=''); SN.load(A); assert cat.run() == {k: ['Brian Conn']} and len(cat.queries) == 1  # the answer is kept


@pytest.mark.parametrize('records', [
    [rec(T('The legend of Luke'), 'Jacques, Brian', [('Palmer, David', 'narrator.')])],  # somebody else
    [rec(T('The legend of Luke'), 'Jacques, Brian', [('Conn, Brian', 'narrator.')], length='020000')],  # another length
    [rec(T('The legend of Luke'), 'Jacques, Brian', [('Conn, Brian', 'narrator.'), ('Palmer, David', 'narrator.')])],  # two readers
    [R_LUKE, rec(T('The legend of Luke'), 'Jacques, Brian', [('Cohn, Brian', 'narrator.')])],  # two spellings
])
def test_a_record_that_does_not_fit_forbids_the_name(cat, records):
    cat.add('l', 'The Legend of Luke', ['Brian Jacques']); cat.its['l']['media']['duration'] = 43841; cat.say('l', *LUKE, ['Brian Khan']); cat.answer = {'Brian Khan': [(['Brian Khan'], ['X'])]}
    cat.records['nls'] = sru(*records); assert cat.run() == {} and not cat.asked


@pytest.mark.parametrize('records', [[], [R_BRAILLE], [rec(T('The legend of Lucas'), 'Jacques, Brian', [('Conn, Brian', 'narrator.')])], [rec(T('The legend of Luke'), 'Moon, Ann', [('Conn, Brian', 'narrator.')])]])
def test_no_record_of_this_book_is_no_proof(cat, records):
    cat.add('l', 'The Legend of Luke', ['Brian Jacques']); cat.say('l', *LUKE, ['Brian Khan']); cat.records['nls'] = sru(*records)
    assert cat.run() == {} and [n for _, n in cat.asked] == ['Brian Khan'] and cat.run() == {} and len(cat.queries) == len(cat.asked) == 1  # then as before


def test_a_compilation_and_the_volume_number(cat):
    b = cat.add('b', 'The Bacta War', ['Michael A. Stackpole'], series=['Star Wars Legends: X-Wing #4']); cat.its['b']['media']['duration'] = 47235; cat.say('b', *BACTA, ['Doug Ramsdale'])
    more = '<datafield tag="505"><subfield code="g">Compilation of:</subfield><subfield code="t">The bacta war --</subfield><subfield code="t">Iron fist.</subfield></datafield>'
    cat.records['nls'] = sru(rec((('a', 'Star Wars.'), ('p', 'X-Wing,'), ('n', 'Books 4-6')), 'Stackpole, Michael A.', [('Ramsdell, Doug', 'narrator.')], length='394300', more=more)); assert cat.run() == {b: ['Doug Ramsdell']}
    k = cat.add('t', 'The Book of Lost Tales, Part I', ['J.R.R. Tolkien'], series=['The History of Middle-Earth #1']); cat.say('t', *TALES1, ['Patrick Hogan'])
    two = lambda n, who: rec((('a', 'The book of lost tales.'), ('n', f'Part {n}'), ('h', '[sound recording] /')), 'Tolkien, J. R. R.', [(who, 'narrator.')])
    cat.records['nls'] = sru(two(2, 'Hogan, Patrick'), two(1, 'Horgan, Patrick')); assert cat.run() == {k: ['Patrick Horgan']} and cat.queries[-1] == ('nls', '"Book of Lost Tales" and "Tolkien"')


def test_german_national_library_after_library_and_audible(cat):
    k = cat.add('m', 'Merle. Das Gläserne Wort', ['Kai Meyer'], series=['Merle-Zyklus #3']); cat.say('m', 'Das gläserne Wort, von Kai Meier, gelesen von Nina Petri und Katharina Talbach, eine Produktion.', '', ['Nina Petri', 'Katharina Talbach'], language='de')
    cat.answer = {'Nina Petri': [(['Nina Petri'], ['X'])]}; cat.records['dnb'] = sru(R_MERLE)  # Audible knows her, but not as the partner of the other
    assert cat.run() == {k: ['Nina Petri', 'Katharina Thalbach']} and len(cat.asked) == 2 and cat.queries == [('dnb', 'tit="Das Gläserne Wort" and per="Meyer" and per="Nina" and per="Katharina"')]


def test_german_name_nobody_has(cat):
    cat.add('k', 'Die Verwandlung', ['Franz Kafka']); cat.say('k', 'Die Verwandlung von Franz Kafka, gelesen von Martin Schliederer, wie wir.', '', ['Martin Schliederer'], language='de')
    cat.records['dnb'] = sru(*(rec((('a', 'Die Verwandlung'),), 'Kafka, Franz', [(n, 'Erzähler')], number='') for n in ('Seifert, Martin', 'May, Martin', 'Schlieder, Marta')))
    assert cat.run() == {} and cat.run() == {} and len(cat.queries) == 1


def test_no_answer_is_no_no_and_few_questions_per_run(cat, monkeypatch, tmp_path):
    for i in range(5): cat.add(str(i), 'The Legend of Luke' if i else 'Redwall', [f'Brian Jacques{"abcde"[i]}']); cat.say(str(i), *(x.replace('Jakes', f'Jacques{"abcde"[i]}').replace('The Legend of Luke' if not i else '~', 'Redwall') for x in LUKE), ['Brian Khan'])
    for bad in (A.requests.RequestException('x'), 503, b'<html>', b'<html></html>', b'<searchRetrieveResponse><diagnostics/></searchRetrieveResponse>'):
        cat.records['nls'] = bad; cat.queries.clear(); assert cat.run() == {} and len(cat.queries) == 1 and not SN.CAT and not cat.asked
    assert len(SN.BAD) == 5; (tmp_path / SN.STATE_FILE).unlink(); SN.load(A)  # each question had its turn, none of them blocks the others
    cat.records['nls'] = sru(); cat.queries.clear(); cat.run(); assert len(cat.queries) == SN.MAX_CAT; cat.run(); cat.run(); assert len(cat.queries) == 5
    now = SN.time.time(); monkeypatch.setattr(SN.time, 'time', lambda: now + SN.CAT_AGAIN + 1); cat.run(); assert len(cat.queries) == 5 + SN.MAX_CAT  # half a year later


@pytest.mark.parametrize('heard, name, same', [('Brian Khan', 'Brian Conn', True), ('Patrick Hogan', 'Patrick Horgan', True), ('Doug Ramsdale', 'Doug Ramsdell', True), ('John Smith', 'John A. Smith', True), ('David Fulton', 'David Ford', False),
                                                  ('Martin Schliederer', 'Martin Seifert', False), ('Brian Khan', 'Bryan Conn', False), ('John Lee', 'John Low', False), ('Khan', 'Conn', False), ('Ann Moon', 'Ann Mary Moon', False)])
def test_same_reader(heard, name, same): assert SN.same_reader(A, heard, name) is same


def test_hosts_are_optional_and_broken_state_is_dropped(cat, tmp_path):
    assert all(re.sub(r'^https?://([^/:]+).*', r'\1', u) in net_guard.OPTIONAL for u, _ in SN.CATALOGUES.values())
    for raw in ('{"cat": []}', '{"cat": {"a": 7, "b": {"t": "x", "r": []}, "c": {"t": 1, "r": [7]}, "d": {"t": 1, "r": [{"n": [1], "m": 0, "w": ""}]}}}'): (tmp_path / SN.STATE_FILE).write_text(raw); SN.load(A); assert not SN.CAT


# ------------------------------------------------------------------------------------------------ review before the first live run
def test_an_altered_answer_changes_nothing_but_a_name_that_was_heard():
    f = lambda raw: SN.catalogue_records(A, raw, 'The Legend of Luke', [], ['Brian Jacques']); ok = sru(R_LUKE); assert f(ok)[0]['n'] == ['Brian Conn'] and f(sru()) == []
    bomb = b'<!DOCTYPE x [<!ENTITY a "aaaaaaaaaa">' + b''.join(b'<!ENTITY %c "%s">' % (c + 1, b'&%c;' % c * 10) for c in range(97, 110)) + b']>'
    for raw in (ok.replace(b'?>', b'?>' + bomb), ok.decode().replace('<?xml version="1.0"?>', '<!DOCTYPE x>').encode('utf-16'), ok[:-30], b'', b'\x00', b'<a>' * 100000, b'<?xml version="1.0" encoding="nonsense"?><a/>',
                ok.replace(b'<zs:records>', b'<zs:diagnostics/><zs:records>'), sru().replace(b'>0<', b'>3<'), sru().replace(b'>0<', b'>x<')): assert f(raw) is None, raw[:80]
    for bad in ('Co/nn, Brian', 'Conn&lt;b&gt;, Brian', 'Conn, Br\u200bian', 'C\u043enn, Brian', 'CONN, BRIAN', 'Conn, Brian 1950-', 'Conn, ' + 'Brian ' * 20, 'Conn', ''):
        got = f(sru(rec(T('The legend of Luke'), 'Jacques, Brian', [(bad, 'narrator.')]))); assert got[0]['n'] == [''] and SN.recorded(A, got, ['Brian Conn'], 0) == ({}, ''), bad
    assert f(sru(rec(T('The legend of Luke'), 'Jacques, Brian', [('Mu\u0308ller, Jo\u0308rg', 'narrator.')])))[0]['n'] == ['J\xf6rg M\xfcller']  # composed letters


def test_the_request_is_short_bounded_and_says_nothing_about_the_user(cat, monkeypatch):
    f = lambda a: (cat.records.update(nls=a), SN.fetch(A, SN.CATALOGUES['nls'][0], {'query': 'x'}))[1]
    assert f(b'<a/>') == b'<a/>' and cat.options['headers'] == {'User-Agent': 'audiobook-metadata/1.0'} and cat.options['allow_redirects'] is False and cat.options['stream'] and cat.options['timeout'] == (6, 20)
    assert f(302) is None and f(OSError('x')) is None and f(ValueError('x')) is None and f(iter([b'x' * 3_000_000] * 1000)) is None
    monkeypatch.setattr(SN, 'CAT_SECONDS', 0.2); t = SN.time.monotonic(); assert f((SN.time.sleep(0.05) or b'x' for _ in range(100))) is None and SN.time.monotonic() - t < 2


def test_readers_the_record_does_not_list_as_persons():
    f = lambda by: SN.catalogue_records(A, sru(rec((('a', 'Das gl\xe4serne Wort'),), 'Meyer, Kai', [('Petri, Nina', 'Mitwirkender')], leader='00000pim', by=by)), 'Merle. Das Gl\xe4serne Wort', [], ['Kai Meyer'])
    assert f('Kai Meyer. Gelesen von Nina Petri. Regie: Angelika Schaack')[0]['n'] == ['Nina Petri']
    for by in ('Gelesen von Nina Petri und Katharina Thalbach. Regie: X', 'Gelesen von Nina Petri u. a.', 'Gelesen von Nina Petri und anderen'): assert SN.recorded(A, f(by), ['Nina Petri'], 0) == ({}, ''), by
    assert f('Kai Meyer. \xdcbersetzt von Nina Petri') == []


def test_a_series_name_alone_is_not_the_title():
    r = sru(rec((('a', 'Star Wars.'), ('p', 'X-Wing,'), ('n', 'Books 4-6')), 'Stackpole, Michael A.', [('Ramsdell, Doug', 'narrator.')]))
    assert SN.catalogue_records(A, r, 'Star Wars', [], ['Michael A. Stackpole']) == []
    for c in 'np': assert SN.catalogue_records(A, sru(rec((('a', 'Star Wars.'), (c, 'Two')), 'Stackpole, Michael A.', [('Ramsdell, Doug', 'narrator.')])), 'Star Wars', [], ['Michael A. Stackpole']) == [], c
    assert SN.catalogue_records(A, sru(rec(T('The canticle'), 'Miller, Walter M.', [('Conn, Brian', 'narrator.')])), 'The Canticle', [], ['Walter M. Miller Jr.'])


def test_a_recording_for_the_blind_needs_more_than_somebody_of_that_name(cat):
    cat.add('w', 'It', ['Stephen King'], ['Brian Khan']); k = cat.add('l', 'The Legend of Luke', ['Brian Jacques']); cat.say('l', *LUKE, ['Brian Khan']); cat.answer = {'Brian Khan': [(['Brian Khan'], ['Stephen King'])]}
    assert cat.run() == {} and len(cat.queries) == len(cat.asked) == 1 and cat.run() == {} and len(cat.asked) == 1
    cat.add('r', 'Redwall', ['Brian Jacques'], ['Brian Khan']); assert cat.run() == {k: ['Brian Khan']}
    d = cat.add('d', 'Fog', ['Ann Moon']); text = 'Fog, by Ann Moon. Recorded by the Royal National Institute for the Blind. This book is read by David Ford.'; cat.say('d', text, '', ['David Ford']); cat.answer = {'David Ford': [(['David Ford'], ['X'])]}
    assert cat.run() == {}; SN.ASKED.clear(); (__import__('pathlib').Path(A.SCRIPT_DIR) / SN.STATE_FILE).unlink(); cat.answer = {'David Ford': [(['David Ford'], ['X', 'Ann Moon'])]}; assert cat.run() == {d: ['David Ford']}


def test_another_book_of_the_author_named_to_the_letter():
    f = lambda own, text, others, field='credits': SN.credits(A, {'intro': f'{own}, by Mark Lawrence. One.', 'credits': '', 'heard': ['Grace Hall'], field: text}, own, ['Mark Lawrence'], [], (), others)
    for own, other in (('Red Sister', 'Grey Sister'), ('Eragon', 'Eragon, Der Auftrag des \xc4ltesten'), ('The Fourth Wall', 'The Fourth Fall')):
        o = {''.join(SN.words(A, x)) for x in (own, other)}
        for field, text in (('credits', f'That is the end of {other}, by Mark Lawrence, and read by Grace Hall.'), ('intro', f'{other}, by Mark Lawrence, read by Grace Hall.')): assert not f(own, text, o, field), (own, field)
        assert f(own, f'That is the end of {own}, by Mark Lawrence, and read by Grace Hall.', o) == [['Grace Hall']]


@pytest.mark.parametrize('end', [
    'That is the end of The One Tree by Stephen Donaldson. The foreword was read by Grace Hall.', 'That is the end of The One Tree by Stephen Donaldson. Introduction by Ann Moon, read by Grace Hall.',
    'That is the end of The One Tree by Stephen Donaldson. White Gold Wielder, by Stephen Donaldson, read by Grace Hall.', 'That is the end of The One Tree by Stephen Donaldson. And now the first chapter of White Gold Wielder, read by Grace Hall.',
    'That is the end of the one by Stephen Donaldson, translated by Ann Moon, directed by Grace Hall.', 'End of the first chapter of White Gold Wielder by Stephen Donaldson, and read by Grace Hall.',
    'End of this excerpt of the one by Stephen Donaldson, and read by Grace Hall.', 'That is the end of the one by Stephen Donaldson, and read by Grace Hall and Peter Stone.'])
def test_more_ways_to_a_wrong_name(end): assert not named((ONE[0], end), 'The One Tree', 'Stephen R. Donaldson', mates={'gracehall'})


def test_another_file_under_the_same_entry(cat, monkeypatch):
    cat.add('w', 'It', ['Brian Jacques'], ['Sissy Spacek', 'Campbell Scott']); k = cat.add('c', 'Carrie', ['Brian Jacques']); it = cat.its['c']['media']; it['duration'] = 36000
    cat.say('c', 'Carrie, by Brian Jacques, read by Sissy Spacek.', '', ['Sissy Spacek'], duration=36000.4); assert cat.run() == {k: ['Sissy Spacek']} and cat.run() == {}
    it['duration'] = 36100; assert cat.run() == {}  # the same recording
    it['duration'] = 30000; monkeypatch.setattr(A, 'DRY_RUN', True); SN.run(A); assert k in SN.SET; monkeypatch.setattr(A, 'DRY_RUN', False); it['metadata'].update(narrators=['Sissy Spacek'], narratorName='Sissy Spacek')
    it['metadata']['narrators'] = ['Sissy Spacek']; cat.its['c']['media']['tags'] = ['lock_narrators']; assert cat.run() == {}; cat.its['c']['media']['tags'] = []
    assert cat.run() == {k: []} and k not in SN.SET; SN.load(A); assert k not in SN.SET and cat.run() == {} and cat.run() == {}  # the old transcript proves nothing for the new file
    cat.say('c', 'Carrie, by Brian Jacques, read by Campbell Scott.', '', ['Campbell Scott'], duration=30000); assert cat.run() == {k: ['Campbell Scott']}
    it['duration'] = 20000; it['metadata'].update(narrators=['Your Own'], narratorName='Your Own'); assert cat.run() == {}  # somebody else's value stays


def test_beck_is_not_page():
    assert not SN.same_reader(A, 'Michael Beck', 'Michael Page') and SN.same_reader(A, 'Brian Khan', 'Brian Conn') and SN.same_reader(A, 'Katharina Talbach', 'Katharina Thalbach') and SN.same_reader(A, 'Ann Bekker', 'Ann Becker')


# ------------------------------------------------------------------------------------------------ the better speech model (2026-12-23, evening)
DONGUS = 'Gerhard Dongus liest Der Richter und sein Henker von Friedrich D\xfcrrenmatt. Alphons Clenin, der Polizist von Twann, fand am Morgen'
R_DONGUS = rec((('a', '\x98Der\x9c Richter und sein Henker'),), 'D\xfcrrenmatt, Friedrich', [('Dongus, Gerhard', 'Mitwirkender'), ('Schepmann, Ernst-August', 'Mitwirkender')], leader='00000nim a2200000 c 4500', number='x', by='gesprochen von Gerhard Dongus')


def test_name_reads_title_by_author_only_with_a_catalogue_record(cat):
    k = cat.add('r', 'Der Richter und sein Henker', ['Friedrich D\xfcrrenmatt']); cat.say('r', DONGUS.replace('Dongus', 'Donguss'), '', language='de'); cat.answer = {'Gerhard Donguss': [(['Gerhard Donguss'], ['Friedrich D\xfcrrenmatt'])]}
    cat.add('w', 'Der Verdacht', ['Friedrich D\xfcrrenmatt'], ['Gerhard Donguss'])
    assert cat.run() == {} and not cat.asked and len(cat.queries) == 1; SN.CAT.clear(); (__import__('pathlib').Path(A.SCRIPT_DIR) / SN.STATE_FILE).unlink()  # no record: neither Audible nor the library is enough
    cat.records['dnb'] = sru(R_DONGUS); assert cat.run() == {k: ['Gerhard Dongus']} and cat.queries[-1] == ('dnb', 'tit="Der Richter und sein Henker" and per="D\xfcrrenmatt" and per="Gerhard"') and not cat.asked
    n = cat.add('l', 'The Legend of Luke', ['Brian Jacques']); cat.say('l', f'Brian Khan reads The Legend of Luke by Brian Jacques. Recorded for the Library of Congress.'); cat.records['nls'] = sru(R_LUKE); assert cat.run() == {n: ['Brian Conn']}


@pytest.mark.parametrize('text', [
    'Gerhard Dongus liest aus Der Richter und sein Henker von Friedrich D\xfcrrenmatt.', 'Gerhard Dongus liest Der Verdacht von Friedrich D\xfcrrenmatt.', 'Gerhard Dongus liest Der Richter und sein Henker von Max Frisch.', 'Gerhard Dongus liest Der Richter und sein Henker.',
    'Ebenfalls erh\xe4ltlich: Gerhard Dongus liest Der Richter und sein Henker von Friedrich D\xfcrrenmatt.', 'Eva Meier und Gerhard Dongus liest Der Richter und sein Henker von Friedrich D\xfcrrenmatt.', 'Er liest Der Richter und sein Henker von Friedrich D\xfcrrenmatt.',
    'Gerhard Dongus liest Der Richter und sein Henker und Der Verdacht von Friedrich D\xfcrrenmatt.', 'Gerhard Dongus liest Der Richter und sein Henker von Friedrich D\xfcrrenmatt mit Eva Meier.'])
def test_reads_something_else(text): assert SN.reads(A, {'intro': text}, 'Der Richter und sein Henker', ['Friedrich D\xfcrrenmatt'], [], {'derverdacht'}) is None


def test_reads_against_another_credit_names_nobody(cat):
    cat.add('w', 'It', ['X'], ['Sissy Spacek']); cat.add('r', 'Der Richter und sein Henker', ['Friedrich D\xfcrrenmatt']); cat.records['dnb'] = sru(R_DONGUS)
    cat.say('r', DONGUS, 'Das war Der Richter und sein Henker von Friedrich D\xfcrrenmatt, gelesen von Sissy Spacek.', ['Sissy Spacek'], language='de'); assert cat.run() == {} and not cat.queries


def test_a_new_transcript_never_flips_a_written_name_and_asks_anew_for_an_open_one(cat):
    k = cat.add('l', 'The Legend of Luke', ['Brian Jacques'], duration=43841); cat.its['l']['media']['duration'] = 43841; cat.records['nls'] = sru(rec(T('The legend of Luke'), 'Jacques, Brian', [('Palmer, David', 'narrator.')]))
    cat.say('l', *LUKE, ['Brian Khan'], duration=43841.1); assert cat.run() == {} and cat.run() == {} and len(cat.queries) == 1
    new = [x.replace('Khan', 'Cohn') for x in LUKE]; cat.records['nls'] = sru(R_LUKE); cat.say('l', *new, ['Brian Cohn'], duration=43841.1, model='small'); assert cat.run() == {k: ['Brian Conn']} and len(cat.queries) == 2
    for who in ('David Palmer', 'Brian Khan'): cat.say('l', *(x.replace('Khan', who.split()[1]).replace('Brian ' + who.split()[1], who) for x in LUKE), [who], duration=43841.1, model='small'); assert cat.run() == {} and SN.SET[k]['n'] == ['Brian Conn']
    cat.say('l', 'Nothing to hear.', '', [], duration=43841.1, model='small'); assert cat.run() == {} and SN.SET[k]['n'] == ['Brian Conn'] and len(cat.queries) == 3  # F1723: the one of 'David Palmer' is asked about once, he is not the reader of the record


def test_a_recording_for_the_blind_heard_by_the_better_model(cat):
    text = 'The Willows and Beyond, by William Horwood. By the Royal National Institute for the Blind\'s Talking Book Service, England. This book contains 12 chapters. It\'s 6 hours, 58 minutes long, and it\'s read by David Thorpe.'
    k = cat.add('d', 'The Willows and Beyond', ['William Horwood']); cat.say('d', text, '', ['David Thorpe'], model='small'); assert cat.run() == {}  # nobody knows him
    cat.answer = {'David Thorpe': [(['David Thorpe'], ['X'])]}; SN.ASKED.clear(); (__import__('pathlib').Path(A.SCRIPT_DIR) / SN.STATE_FILE).unlink(); assert cat.run() == {}  # somebody of that name exists: no proof
    A.SOURCE_STATE['x_1'] = {'aud': {'narrators_raw': ['David Thorpe'], 'authors_raw': ['Adrian Tchaikovsky']}}; cat.say('d', text, '', ['David Thorpe']); assert cat.run() == {}  # the old model
    cat.say('d', text, '', ['David Thorpe'], model='small'); assert cat.run() == {k: ['David Thorpe']}
