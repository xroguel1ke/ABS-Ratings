"""F957: narrators named in the recording (spoken_narrators.py). The transcripts are the real ones of 2026-12-23, shortened; writes go through the real abs_update."""
import copy, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import abs_ratings as A
import abs_series as S
import ebook_meta as E
import spoken_narrators as SN

AU, GA = 'audlib', 'graphic'
KAFKA = 'Die Verwandlung von Franz Kafka, gelesen von Martin Schliederer, wie wie Theater auf CD-DE. Als Krieger sammsa eines morgens aus unruhigen Träumen erwachte'
SILENCE = ('Artable studios presents, shadows for silence in the forest of Hell, a cosmic or novella, written by Brandon Sanderson, performed by Kate Redding.',
           "know about. This has been an audible studio's production of Shadows for Silence in the Forest of Hell, a Cosmere Novela written by Brandon Sanderson, performed by Kate Redding, producer Mike Charsuk, copyright 2013")
MERLE = 'Das Glesene Wort, von Kai Meier, gelesen von Nina Petri und Katharina Talbach, eine Produktion der Hörkampony. Eis und Trennen. Die Pyramide erhobst sich'
WILLOWS = ('The willows and beyond, by William Hall would, double one, one, four, five, the willows and beyond. And now follows a brief description of the book. It began long ago. No unauthorized '
           "broadcasting, public performance, or copying, is permitted. This book contains 12 chapters. It's 6,058 minutes long, and it's read by David Fulton.")
CARRIE = ("Carry is available from pocketbooks. Coming soon from Simon and Shuster Audio, Stephen King's The Shining, read by Campbell Scott. He fled the heavy crashing echoing sounds")
LUKE = ('Side one, RC, 496-08. The Legend of Luke, by Brian Jakes. Illustrated by Fangorn. Text Copyright, 1999 by the Red Wall Abbey Company Limited. Red by Brian Khan. David Palmer was unavailable to continue reading of this series.',
        'End of the Legend of Luke, by Brian Jakes, illustrated by Fangorn, read by Brian Khan, In the studios of the American Printing House for the Blind')
WITCH = 'This is audible. McMillan audio presents, birth of the witch, by Nora Roberts, read for you by Stephanie Named Parker. For all the women and men who are hanged as witches'
WIELDER = 'It is the end of White Goldweilder by Stephen Donaldson, read by John Chancer.'
WAVE = ('Penguin Random House Audio presents the Coming Wave, Technology, Power, by Mustafa Sudomon with Michael Barska. This is the author, Mustafa Sudomon. Prologue. This is how an AIC is it.',
        'This is Mr. Fassulman. We hope you have enjoyed this unabridged production of the coming wave, technology, power. This program was directed by Arthur G. Insana')


@pytest.fixture
def lib(monkeypatch, tmp_path):
    class L:
        def __init__(self): self.its, self.out, self.asked, self.answer, self.file, self.listed = {}, [], [], {}, {}, 0

        def add(self, i, title, authors, narrators=(), series=(), lib=AU, tags=(), **m):
            self.its[i] = {'id': i, 'libraryId': lib, 'path': f'/data/{authors[0]}/{title}', 'media': {'tags': list(tags), 'metadata': {'title': title, 'authors': [{'name': a} for a in authors], 'authorName': ', '.join(authors), 'narrators': list(narrators),
                           'narratorName': ', '.join(narrators), 'seriesName': ', '.join(series), 'series': [], 'language': 'English', **m}}}
            return f'{lib}_{i}'

        def say(self, i, intro='', credits='', heard=(), **e):
            self.file[i] = {'abs_id': i, 'path': self.its[i]['path'], 'title': self.its[i]['media']['metadata']['title'], 'date': '2026-12-23', 'language': 'en', 'intro': intro, 'credits': credits, 'heard': list(heard), **e}

        def run(self, only=()):
            (tmp_path / SN.FILE).write_text(json.dumps(self.file), encoding='utf-8'); self.out.clear(); SN.run(A, only); return {k: n for k, _, n, _ in self.out}

        def items(self, l_): self.listed += 1; return [copy.deepcopy(x) for x in self.its.values() if x['libraryId'] == l_]
    x = L()

    def journal(iid, key, title, field, old, new, source, extra=None):
        md = x.its[iid]['media']['metadata']; md[field] = copy.deepcopy(new); md['narratorName'] = ', '.join(md['narrators']); x.out.append((key, field, new, source))

    def get(url, params=None, **k):
        x.asked.append((url.split('/')[2], params['narrator'])); a = x.answer.get(params['narrator'], [])
        if isinstance(a, Exception): raise a
        return type('R', (), {'status_code': a if isinstance(a, int) else 200, 'json': lambda s: {'products': [{'narrators': [{'name': n} for n in ns], 'authors': [{'name': b} for b in au]} for ns, au in a]}})()
    for n, v in dict(RESULTS={}, SOURCE_STATE={}, MANUAL_FIELDS={}, LIBRARY_IDS=[AU], DRY_RUN=False, SCRIPT_DIR=str(tmp_path), CHANGES_FILE=str(tmp_path / 'c'), journal_change=journal, _UNDONE_VAL={}, _JOURNAL_LAST={'_': True}, SOURCE_DOWN={}, FILLED_NARR=set(),
                     CO_AUTHORS889={}, SAME_TITLE867={}, SIDE_CREDIT868={}, YEAR_PAIR877={}, CLEAN_TITLE879={}, NUMBER880={}, throttle=lambda *a: None, brake922=lambda *a: False, USE_AUDIBLE_API=True).items(): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(A.requests, 'get', get)
    monkeypatch.setattr(A.abs_session, 'patch', lambda *a, **k: type('R', (), {'status_code': 200, 'text': '', 'json': lambda s: {}})())
    monkeypatch.setattr(A.abs_session, 'get', lambda *a, **k: (_ for _ in ()).throw(A.requests.RequestException('no network')))
    for n, v in dict(A=A, items=x.items, full=lambda i: copy.deepcopy(x.its[i]), lib_series_names732=lambda l_: set()).items(): monkeypatch.setattr(E, n, v)
    SN.SET.clear(); SN.ASKED.clear(); yield x; SN.SET.clear(); SN.ASKED.clear()


# ------------------------------------------------------------------------------------------------ the real books
def test_a_misheard_name_is_the_narrator_of_the_same_series(lib):
    lib.add('w', 'Words of Radiance', ['Brandon Sanderson'], ['Kate Reading', 'Michael Kramer']); k = lib.add('s', 'Shadows for Silence in the Forests of Hell', ['Brandon Sanderson'])
    lib.say('s', *SILENCE, ['Kate Redding'])
    assert lib.run() == {k: ['Kate Reading']} and lib.asked == [] and lib.out[0][3] == SN.SOURCE and k in A.FILLED_NARR
    assert lib.run() == {} and json.load(open(os.path.join(A.SCRIPT_DIR, SN.STATE_FILE)))['set'][k]['n'] == ['Kate Reading']


def test_two_readers_the_answer_for_one_names_the_other(lib):
    k = lib.add('m', 'Merle. Das Gläserne Wort', ['Kai Meyer'], series=['Merle-Zyklus #3']); lib.say('m', MERLE, '', ['Nina Petri', 'Katharina Talbach'], language='de')
    lib.answer = {'Nina Petri': [(['Nina Petri', 'Katharina Thalbach'], ['Kai Meyer']), (['Nina Petri'], ['Somebody'])]}
    assert lib.run() == {k: ['Nina Petri', 'Katharina Thalbach']} and lib.asked == [('api.audible.de', 'Nina Petri')]


def test_one_reader_of_two_unknown_nothing_is_written(lib):
    lib.add('m', 'Merle. Das Gläserne Wort', ['Kai Meyer']); lib.say('m', MERLE, '', ['Nina Petri', 'Katharina Talbach'], language='de'); lib.answer = {'Nina Petri': [(['Nina Petri'], [])]}
    assert lib.run() == {} and len(lib.asked) == 2 and lib.run() == {} and len(lib.asked) == 2


def test_a_name_of_three_parts_and_one_unknown_to_the_library(lib):
    lib.add('w', 'Year One', ['Somebody Else'], ['Stephanie Németh-Parker']); k = lib.add('b', 'Birth of the Witch', ['Nora Roberts']); lib.say('b', WITCH, '', ['Stephanie Named Parker'])
    d = lib.add('d', 'The Willows and Beyond', ['William Horwood']); lib.say('d', WILLOWS, '', ['David Fulton']); lib.answer = {'David Fulton': [(['David Fulton'], ['X'])]}
    assert lib.run() == {k: ['Stephanie Németh-Parker'], d: ['David Fulton']}
    assert [n for _, n in lib.asked] == ['Stephanie Named Parker', 'David Fulton']  # another author: Audible says first that nobody has the heard name


def test_unknown_names_are_asked_once_and_never_written(lib):
    lib.add('k', 'Die Verwandlung', ['Franz Kafka']); lib.say('k', KAFKA, '', ['Martin Schliederer'], language='de')
    lib.add('l', 'The Legend of Luke', ['Brian Jacques'], series=['Redwall #12']); lib.say('l', *LUKE, ['Brian Khan'])
    lib.add('r', 'Redwall', ['Brian Jacques'], ['Brian Cohen', 'Brian Kane', 'Martin Schleicher']); lib.answer = {'Brian Khan': [(['Brian Kahn'], [])]}
    assert lib.run() == {} and len(lib.asked) == 2 and lib.run() == {}
    SN.load(A); assert lib.run() == {} and len(lib.asked) == 2  # the next process, too


def test_the_same_reader_of_two_books_is_one_question(lib):
    a = lib.add('a', 'White Gold Wielder', ['Stephen R. Donaldson']); lib.say('a', '', WIELDER, ['John Chancer'])
    b = lib.add('b', 'The One Tree', ['Stephen R. Donaldson']); lib.say('b', '', 'That is the end of the one tree by Stephen Donaldson, and read by John Chancer.', ['John Chancer'])
    lib.answer = {'John Chancer': [(['John Chancer'], [])]}
    assert lib.run() == {a: ['John Chancer'], b: ['John Chancer']} and len(lib.asked) == 1


def test_the_author_reads_it_himself(lib):
    k = lib.add('c', 'The Coming Wave', ['Mustafa Suleyman']); lib.say('c', *WAVE)
    b = lib.add('b', 'Night Book', ['Ann Writer']); lib.say('b', 'Night Book, by Ann Writer, read by the author. One.')
    n = lib.add('n', 'Nachtbuch', ['Anna Schreiber']); lib.say('n', 'Nachtbuch, von Anna Schreiber, gelesen von der Autorin. Eins.')
    lib.add('x', 'Two Heads', ['Ann Writer', 'Bob Writer']); lib.say('x', 'Two Heads, read by the author. One.')  # which of the two?
    lib.add('y', 'Fog', ['Ann Writer']); lib.say('y', 'Fog, by Ann Writer. This is the author, Ann Writer. I wrote this foreword', 'You have listened to Fog. The end.')  # only the foreword is certain
    assert lib.run() == {k: ['Mustafa Suleyman'], b: ['Ann Writer'], n: ['Anna Schreiber']} and lib.asked == []


# ------------------------------------------------------------------------------------------------ never written
@pytest.mark.parametrize('title, text, heard', [
    ('Carrie', CARRIE, ['Campbell Scott']),
    ('Carrie', "Carrie by Stephen King. Stephen King's The Shining, read by Campbell Scott.", ['Campbell Scott']),
    ('Carrie', 'The Shining, by Stephen King, read by Campbell Scott.', ['Campbell Scott']),
    ('Carrie', 'Carrie. This program was brought to you by Simon. The Shining, by Stephen King, read by Campbell Scott.', ['Campbell Scott']),
    ('Carrie', 'You have listened to Carrie. The Shining, read by Campbell Scott.', ['Campbell Scott']),
    ('Carrie', 'You have listened to Carrie. Misery, by Stephen King, read by Campbell Scott.', ['Campbell Scott']),
    ('Carrie', 'You have listened to Carrie. This book is over. The Shining, read by Campbell Scott.', ['Campbell Scott']),
    ('Carrie', 'Carrie, by Stephen King, with a foreword read by Campbell Scott.', ['Campbell Scott']),
    ('Carrie', 'Carrie, by Stephen King, read by Campbell Scott and Somebody Else.', ['Campbell Scott']),
    ('Carrie', 'Carrie, by Stephen King, read by Campbell Scott, Ann Miller and Somebody Else.', ['Campbell Scott']),
    ('The Saga, Vol. 13', 'The Saga, Vol. 14, by Stephen King, read by Campbell Scott.', ['Campbell Scott']),
    ('Birth of the Witch', 'Rise of the Witch, by Stephen King, read by Campbell Scott.', ['Campbell Scott']),
    ('Merle. Das Gläserne Wort', 'Merle. Das Steinerne Licht, von Stephen King, gelesen von Campbell Scott.', ['Campbell Scott']),
    ('Carrie', 'Carrie, by Stephen King, read by the author of The Shining.', []),
    ('Carrie', 'Carrie, by Stephen King, performed by Full Cast.', ['Full Cast']),
    ('Carrie', 'He was named Campbell Scott.', ['Campbell Scott']),
])
def test_not_this_books_reader(lib, title, text, heard):
    lib.add('w', 'It', ['Stephen King'], ['Campbell Scott', 'Full Cast']); lib.add('c', title, ['Stephen King'], series=['Merle-Zyklus #3'] if 'Merle' in title else ())
    lib.say('c', text, '', heard); assert lib.run() == {} and lib.asked == []
    lib.say('c', '', text, heard); assert lib.run() == {} and lib.asked == []


def test_own_credit_beside_an_advertisement(lib):
    lib.add('w', 'It', ['Stephen King'], ['Campbell Scott', 'Sissy Spacek']); k = lib.add('c', 'Carrie', ['Stephen King'])
    lib.say('c', 'Carrie, by Stephen King, read by Sissy Spacek. One.', CARRIE, ['Campbell Scott', 'Sissy Spacek']); assert lib.run() == {k: ['Sissy Spacek']}


@pytest.mark.parametrize('text', ['Carrie. By Stephen King. Read by Sissy Spacek.', 'Carrie, by Stephen King. This unabridged recording is narrated by Sissy Spacek.', 'Carrie, by Stephen King. This book is read by Sissy Spacek.',
                                  'Read by Sissy Spacek. Carrie, by Stephen King.', 'Carrie, geschrieben von Stephen King, gelesen von Sissy Spacek, Musik von Peter Maier.'])
def test_usual_openings(lib, text):
    lib.add('w', 'It', ['Stephen King'], ['Sissy Spacek']); k = lib.add('c', 'Carrie', ['Stephen King']); lib.say('c', text, '', ['Sissy Spacek']); assert lib.run() == {k: ['Sissy Spacek']}


def test_two_transcripts_that_contradict_each_other(lib):
    lib.add('w', 'It', ['Stephen King'], ['Campbell Scott', 'Sissy Spacek']); lib.add('c', 'Carrie', ['Stephen King'])
    lib.say('c', 'Carrie, by Stephen King, read by Sissy Spacek. One.', 'This was Carrie, by Stephen King, read by Campbell Scott.', ['Campbell Scott', 'Sissy Spacek']); assert lib.run() == {}


@pytest.mark.parametrize('heard, name, same', [
    ('Kate Redding', 'Kate Reading', True), ('Katharina Talbach', 'Katharina Thalbach', True), ('Stephanie Named Parker', 'Stephanie Németh-Parker', True), ('Stephan Fry', 'Stephen Fry', True),
    ('Brian Khan', 'Brian Kahn', False), ('Brian Khan', 'Brian Cohen', False), ('Christian Baker', 'Christina Baker', False), ('Daniel Baker', 'Danielle Baker', False), ('John Lee', 'Jon Lee', False),
    ('John Chancer', 'John Chance', False), ('Kate Redding', 'Kathy Reading', False), ('Kate Redding', 'Kate Mary Reading', False), ('Scott Brick', 'Scott Breck', True), ('Mark Bramhall', 'Mark Bramwell', False), ('Redding', 'Reading', False)])
def test_misheard(heard, name, same): assert SN.misheard(A, heard, name) is same


def test_similar_names_exact_first_two_that_fit_and_a_real_other_person(lib):
    C = __import__('collections').Counter; r = lambda n, c=5, a=(), s=(), p=(), aud=True: {'n': C({n: c}), 'aud': aud, 'a': set(a), 's': set(s), 'p': set(p)}
    b = {'s': {'s1'}, 'a': {'a1'}, 'p': {'p1'}}; P = lambda *x: {A.name_key(next(iter(y['n']))): y for y in x}; no = {'q': '', 'p': []}
    assert SN.pick(A, 'Kate Redding', b, P(r('Kate Redding', 1), r('Kate Reading', a=['a1']))) == 'Kate Redding'
    assert SN.pick(A, 'Kate Redding', b, P(r('Kate Redding', 1, aud=False), r('Kate Reading', 50, a=['a1']))) == 'Kate Reading'  # one file tag
    two = r('Kate Reading'), r('Kate Radding'); assert SN.pick(A, 'Kate Redding', b, P(*two)) is None and SN.pick(A, 'Kate Redding', b, P(*two), no) == ''
    assert SN.pick(A, 'Kate Redding', b, P(two[0], r('Kate Radding', s=['s1']))) == 'Kate Radding' and SN.pick(A, 'Kate Redding', b, P(two[0], r('Kate Radding', p=['p1'])), no) == 'Kate Radding'
    assert SN.pick(A, 'Kate Redding', b, P(r('Kate Reading')), {'q': '', 'p': [['Kate Redding', ['X']]]}) == 'Kate Redding'  # Audible knows somebody of exactly that name


def named(text, title='Carrie', authors=('Stephen King',), series=(), heard=None, f='intro'):
    e = {'intro': '', 'credits': '', 'heard': [n for n in ('Grace Hall', 'Peter Stone', 'Karl Braun') if n in text] if heard is None else heard, f: text}
    return SN.credits(A, e, title, list(authors), list(series))


@pytest.mark.parametrize('title, author, text', [
    # another book whose title holds this one, or that only names it
    ('Dune', 'Frank Herbert', 'Dune Messiah, by Frank Herbert, read by Grace Hall.'), ('Dune', 'Frank Herbert', 'Children of Dune, by Frank Herbert, read by Grace Hall.'),
    ('Dune', 'Frank Herbert', 'This was Dune. Children of Dune, by Frank Herbert, read by Grace Hall.'), ('Dune', 'Frank Herbert', 'Dune by Frank Herbert Children of Dune read by Grace Hall.'),
    ('Foundation', 'Isaac Asimov', 'Second Foundation, by Isaac Asimov, read by Grace Hall.'), ('Foundation', 'Isaac Asimov', 'Foundation and Empire, by Isaac Asimov, read by Grace Hall.'),
    ('Legend', 'David Gemmell', 'I Am Legend, by Richard Matheson, read by Grace Hall.'), ('Overlord', 'K Maru', 'Overlord, Volume 4, by K Maru, read by Grace Hall.'), ('Overlord', 'K Maru', 'Overlord two, by K Maru, read by Grace Hall.'),
    ('Book One: Dawn', 'Ann Moon', 'Book Two, Dawn, by Ann Moon, read by Grace Hall.'), ('Overlord, Vol. 3', 'K Maru', 'Overlord, Volume four, by K Maru, read by Grace Hall.'),
    ('Carrie', 'Stephen King', 'From the author of Carrie, The Shining, read by Peter Stone.'), ('Carrie', 'Stephen King', 'The Shining by Stephen King, author of Carrie, read by Peter Stone.'),
    ('Carrie', 'Stephen King', 'You listened to Carrie, by Stephen King, and The Shining, read by Peter Stone.'), ('Carrie', 'Stephen King', 'The Shining. Read by Peter Stone. Also Carrie by Stephen King.'),
    ('Carrie', 'Stephen King', 'Das war Carrie. Hier ein Ausschnitt aus Shining, gelesen von Karl Braun.'),
    # only a part of it, or no reader at all
    ('Carrie', 'Stephen King', 'Carrie by Stephen King. Introduction by Peter Stone, read by Grace Hall.'), ('Carrie', 'Stephen King', 'Carrie by Stephen King. Footnotes read by Grace Hall.'),
    ('Carrie', 'Stephen King', 'Carrie by Stephen King. Theme composed and performed by Grace Hall.'), ('Carrie', 'Stephen King', 'Carrie, not read by Peter Stone.'),
    ('It', 'Stephen King', 'The End. It was read by Grace Hall.'), ('Read by Peter Stone', 'Ann Moon', 'Read by Peter Stone, by Ann Moon.'),
    # somebody else reads, too, or the name goes on
    *(('Carrie', 'Stephen King', f'Carrie by Stephen King, read by Grace Hall{x}') for x in (
        ' and a full cast.', ' with a full cast.', ', with Peter Stone.', ' and others.', ', featuring Peter Stone as Billy.', ' as Carrie, Peter Stone as Billy.', ' Miller.', '-Miller.', ', Peter Miller.', '. Read by Peter Stone.')),
    ('Carrie', 'Stephen King', 'Carrie by Stephen King, read by the author with Grace Hall.'), ('Carrie', 'Stephen King', 'Carrie von Stephen King, gelesen von Karl Braun u. a.'),
    ('Carrie', 'Stephen King', 'Carrie von Stephen King, gelesen von Grace Hall, Karl Braun und anderen.'),
])
def test_doubtful_credits_name_nobody(title, author, text):
    assert not named(text, title, [author], ['Overlord']) and not named(text, title, [author], ['Overlord'], f='credits')


@pytest.mark.parametrize('title, author, text', [
    ('Read by Candlelight', 'Ann Moon', 'Read by Candlelight, by Ann Moon, read by Grace Hall.'), ('Read by Peter Stone', 'Ann Moon', 'Read by Peter Stone, by Ann Moon, narrated by Grace Hall.'),
    ('Overlord, Vol. 3', 'K Maru', 'Overlord, Volume three, by K Maru, read by Grace Hall.'), ('The Final Empire', 'Brandon Sanderson', 'The Final Empire, Book One of Mistborn, by Brandon Sanderson, read by Grace Hall.'),
    ('The Storm', 'J.R.R. Tolkien', 'The Storm, a tale of old, by J. R. R. Tolkien. Read by Grace Hall.'), ('Carrie', 'Stephen King', 'Carrie, translated by Karl Braun, read by Grace Hall. Produced by Peter Stone.'),
    ('Carrie', 'Stephen King', "Stephen King's Carrie, narrated by Grace Hall and produced by Peter Stone."), ('Carrie', 'Stephen King', 'Carrie von Stephen King. Ungekürzte Lesung, gelesen von Grace Hall, Regie Karl Braun.'),
])
def test_realistic_credits_name_the_reader(title, author, text): assert named(text, title, [author], ['Mistborn', 'Overlord']) == [['Grace Hall']]


def test_loose_answers_and_a_near_name_without_a_common_book_prove_nothing(lib):
    lib.add('d', 'The Willows and Beyond', ['William Horwood']); lib.say('d', WILLOWS, '', ['David Fulton'])
    lib.answer = {'David Fulton': [(['Ronnie Barker'], ['X']), (['Brian Wilde', 'Fulton Mackay'], ['X'])]}  # Audible matches the words loosely
    lib.add('m', 'Fremd', ['Somebody Else'], ['David Müller', 'Stephanie Németh-Parker']); lib.add('c', 'Carrie', ['Stephen King']); lib.say('c', 'Carrie, by Stephen King, read by David Miller.', '', ['David Miller'])
    assert lib.run() == {} and len(lib.asked) == 2 and lib.run() == {} and len(lib.asked) == 2
    for x in ('Stephanie Ann Parker', 'Stephanie Newman Parker', 'Stephanie Nemo Parker', 'Stephanie Parker', 'Stefanie Named Parker', 'Stephanie Named Barker'): assert not SN.misheard(A, x, 'Stephanie Németh-Parker'), x


# ------------------------------------------------------------------------------------------------ what stays
def test_values_locks_undone_paths_and_other_libraries_stay(lib, monkeypatch):
    lib.add('w', 'It', ['Stephen King'], ['Sissy Spacek']); t = 'Carrie, by Stephen King, read by Sissy Spacek.'
    def one(**k):
        lib.file.clear(); lib.add('c', 'Carrie', ['Stephen King'], **k); lib.say('c', t, '', ['Sissy Spacek']); return lib.run()
    assert one() and not one(narrators=['Another Reader']) and not one(tags=['lock_narrators']) and not one(tags=['lock_all']) and not one(lib=GA)
    A.MANUAL_FIELDS[f'{AU}_c'] = {'narrators': ''}; assert not one(); A.MANUAL_FIELDS.clear()
    A._UNDONE_VAL[(f'{AU}_c', 'narrators')] = {'sissy spacek'}; assert not one(); A._UNDONE_VAL.clear()
    monkeypatch.setattr(A, 'brake922', lambda *a: True); SN.SET.clear(); assert not one() and not SN.SET; monkeypatch.setattr(A, 'brake922', lambda *a: False)
    lib.add('c', 'Carrie', ['Stephen King']); lib.say('c', t, '', ['Sissy Spacek'], path='/data/Stephen King/Carrie (old)'); assert not lib.run()
    lib.say('c', t, '', ['Sissy Spacek'], abs_id='other'); assert not lib.run()
    monkeypatch.setattr(A, 'DRY_RUN', True); SN.SET.clear(); monkeypatch.setattr(A, 'journal_change', lambda *a, **k: lib.out.append((a[1], a[3], a[5], a[6]))); assert one() and not SN.SET


@pytest.mark.parametrize('raw', [None, '', '{"a": {"path"', '[]', '7', '{"c": 7, "d": {"path": "/x", "intro": 7, "credits": "", "heard": []}, "e": {"path": "/x", "intro": "", "credits": "", "heard": null}}',
                                 '{"c": {"path": "/data/Stephen King/Carrie", "intro": "Carrie, read by X", "credits": "", "heard": [7, null, {}, ""]}}', b'\xff\xfe\x00', '[' * 200000])
def test_a_missing_or_broken_file_is_no_error(lib, tmp_path, caplog, raw):
    lib.add('c', 'Carrie', ['Stephen King'])
    if raw is not None: (tmp_path / SN.FILE).write_bytes(raw if isinstance(raw, bytes) else raw.encode())
    assert SN.run(A) == 0 and lib.asked == [] and not [r for r in caplog.records if r.levelname in ('WARNING', 'ERROR')] and not list(tmp_path.glob('*.corrupt*'))


def test_a_broken_state_file_is_no_error(lib, tmp_path):
    for raw in ('[]', '7', '{"set": 7, "asked": []}', '{"set": {"a": 7, "b": {"t": 1}}, "asked": {"x": {"p": [7]}, "y": {"p": [["A", 7]]}}}'):
        (tmp_path / SN.STATE_FILE).write_text(raw); SN.load(A); assert not SN.SET and not SN.ASKED


def test_requests_few_per_run_none_when_nothing_is_new_and_a_failure_is_no_no(lib, monkeypatch):
    names = ['Aaron Bolder', 'Bella Corman', 'Carla Dorner', 'Doris Elmar', 'Edgar Fuller']
    for i, n in enumerate(names): lib.add(str(i), 'Carrie', ['Stephen King']); lib.say(str(i), f'Carrie, by Stephen King, read by {n}.', '', [n])
    for bad in (A.requests.RequestException('x'), 503, 429):
        lib.answer = {n: bad for n in names}; lib.asked.clear(); assert lib.run() == {} and len(lib.asked) == 1 and not SN.ASKED  # no answer: not five in a row
    lib.answer = {n: [([n], [])] for n in names}; lib.asked.clear()
    assert len(lib.run()) == 3 and len(lib.asked) == 3 and len(lib.run()) == 2 and len(lib.asked) == 5
    lib.run(); assert len(lib.asked) == 5
    for x in lib.its.values(): x['media']['metadata'].update(narrators=[], narratorName='')
    SN.ASKED.clear(); monkeypatch.setattr(A, 'SOURCE_DOWN', {'audible': 'x'}); lib.asked.clear(); assert lib.run() == {} and lib.asked == []


def test_quick_run_only_its_books_and_no_listing_without_an_entry(lib):
    lib.add('w', 'It', ['Stephen King'], ['Sissy Spacek'])
    for i in 'ab': lib.add(i, 'Carrie', ['Stephen King']); lib.say(i, 'Carrie, by Stephen King, read by Sissy Spacek.', '', ['Sissy Spacek'])
    assert lib.run([f'{AU}_w']) == {} and lib.listed == 0 and list(lib.run([f'{AU}_a'])) == [f'{AU}_a'] and list(lib.run()) == [f'{AU}_b']


# ------------------------------------------------------------------------------------------------ afterwards
def test_other_passes_keep_it_only_audibles_own_list_replaces_it(lib):
    k = f'{AU}_c'; lib.add('c', 'Carrie', ['Stephen King'], ['Kate Reading']); SN.SET[k] = {'t': 'Carrie', 'n': ['Kate Reading']}
    def write(new, src, **up):
        md = lib.its['c']['media']['metadata']; md.update(narrators=['Kate Reading'], title='Carrie'); lib.out.clear()
        A.abs_update('c', k, 'Carrie', {'narrators': new, **up}, copy.deepcopy(md), src); return [x[2] for x in lib.out if x[1] == 'narrators']
    for src in ('audible_meta', 'main_fields924', 'spelling790', 'joined_narrators', 'file_narrator873'): assert write(['Other Reader'], src) == [] and write([], src) == []
    assert write(['Other Reader'], 'manual') and write(['Other Reader'], 'applied:x') and write(['Other Reader'], 'audible_meta', title='It Comes at Night')
    A.SOURCE_STATE[k] = {'aud': {'narrators_raw': ['Other Reader', 'Second Reader - introduction', 7]}}
    assert write(['Other Reader', 'Second Reader'], 'audible_meta') and not write(['Other Reader'], 'joined_narrators') and not write(['Third Reader'], 'audible_meta')
    A._SPELL790.update(mt=None, m={}); lib.out.clear(); A.abs_update('c', k, 'Carrie', {'narrators': ['Other Reader']}, {'title': 'Carrie', 'narrators': ['You Yourself']}, 'joined_narrators'); assert lib.out  # not ours any more


def test_the_module_is_in_the_image_and_runs_before_the_embed():
    r = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); assert all(' spoken_narrators.py ' in open(os.path.join(r, f)).read() for f in ('Dockerfile', '.github/workflows/docker.yml'))
    s = open(A.__file__, encoding='utf-8').read(); assert s.index('MF.new_audio(') < s.index('SN.run(') < s.index('try: embed_new_books()') and s.index('    SN.load(') > s.index('    FILLED_NARR.update(rw_json(')
    import brake; assert SN.SOURCE in brake.EVERY_RUN


def test_a_heard_narrator_is_no_proof_of_audibles_recording(lib):
    k = f'{AU}_c'; aud = {'runtime_sec': 36000, 'narrators_raw': ['Kate Reading'], 'authors_raw': ['Stephen King']}; SN.SET[k] = {'t': 'Carrie', 'n': ['Kate Reading'], 'm': 600}
    md = lambda: {'title': 'Carrie', 'narrators': ['Kate Reading']}; m = md(); SN.mark(A, k, m)
    assert m == md() and json.dumps(m) == json.dumps(md()) and A.same_recording(36000, ['Kate Reading'], aud)
    assert not A.same_recording(36000, m['narrators'], aud) and not A.same_recording_loose(36000, m['narrators'], aud)
    assert A.verified_recording(36000, m['narrators'], ['Stephen King'], aud) and not A.verified_recording(36000, m['narrators'], ['Ann Moon'], aud)  # as without a narrator: runtime + author
    assert not A.verified_recording(36000, m['narrators'], ['Stephen King'], dict(aud, narrators_raw=['Other Reader']))
    m = dict(md(), narrators=['You Yourself']); SN.mark(A, k, m); assert type(m['narrators']) is list


def test_a_cleaned_title_keeps_the_guard_another_file_ends_it(lib):
    k = f'{AU}_c'; SN.SET[k] = {'t': 'Merle. Das Gläserne Wort', 'n': ['Kate Reading'], 'm': 600}; old = {'title': 'Das gläserne Wort', 'narrators': ['Kate Reading']}
    g = lambda: SN.guard(A, k, {'narrators': ['Other Reader']}, old, old['title'], 'joined_narrators')
    assert g() == {}; A.SOURCE_STATE[k] = {'file_min': 601}; assert g() == {}; A.SOURCE_STATE[k] = {'file_min': 700}; assert g() == {'narrators': ['Other Reader']}
