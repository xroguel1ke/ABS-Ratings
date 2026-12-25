"""F667 (batch 22, reviews review300_g25 / g26 / g28 + the live imports of 2026-12-13): bundle ranges, title junk, promo subtitles,
label series / own labels, credits, the series-genre language guard, a Hardcover subtitle equal to the title."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f667_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402

SER = lambda n, q: [{'name': n, 'sequence': q}]


def test_bundle_range_never_narrowed():
    # B0HSQSPP4Z Reese Link Mystery: Audible's raw sequence '1&2' was parsed to '1' and overwrote the import's '1&2'
    assert A.seq_narrows667('1&2', '1') and A.seq_narrows667('1-2', '1') and A.seq_narrows667('1, 2', '2')
    assert not A.seq_narrows667('3', '1') and not A.seq_narrows667('1', '1-2') and not A.seq_narrows667('', '1')
    assert "[-–&]\\s*(\\d+(?:\\.\\d+)?)\\s*$', str(part_txt or ''))" in open(A.__file__, encoding='utf-8').read()


def test_title_author_tail():
    j = A.title_junk667
    assert j('Framley Parsonage By Anthony Trollope', ['Anthony Trollope'], SER('Chronicles of Barsetshire', '4'), 'english') == 'Framley Parsonage'
    assert j('A STUDY IN SCARLET - SIR ARTHUR CONAN DOYLE', ['Sir Arthur Conan Doyle'], [], 'english') == 'A STUDY IN SCARLET'  # caps654 cases it
    assert j('The Philadelphia Negro (W. E. B. Du Bois)', ['W. E. B. Du Bois'], [], 'english') == 'The Philadelphia Negro'
    assert j('martin eden by jack london', ['jack london'], [], 'english') == 'Martin Eden'
    # only a CREDITED author is cut
    assert j('Stand by Me', ['Stephen King'], [], 'english') is None and j('Love by Design', ['Ann Design'], [], 'english') is None


def test_title_series_labels():
    j = A.title_junk667
    assert j('Dead Ringers (Deadlines Hollywood Mystery Trilogy Book 3)', ['C'], SER('Deadlines Mysteries', '3'), 'english') == 'Dead Ringers'
    assert j('The Perfect Memory (A Jessie Hunt Psychological Suspense Thriller—Book Forty-Seven)', ['B'],
             SER('A Jessie Hunt Psychological Suspense Thriller', '47'), 'english') == 'The Perfect Memory'
    assert j('Murder in an Edinburgh Park: DI McKenzie Book 4 (DI McKenzie Mystery Thriller Series)', ['A'], SER('DI McKenzie', '4'), 'english') \
        == 'Murder in an Edinburgh Park'
    assert j('Detective Laura Warburton Book Four - The Downward Spiral : The Dark Gritty Crime Thriller (Detective Laura Warburton Crime Series 4)',
             ['J'], SER('Detective Laura Warburton Crime Series', '4'), 'english') == 'The Downward Spiral'
    assert j('Uniform Scandal: (Storm DeVries Legal Thriller Series Book 2)', ['K'], SER('Storm DeVries Legal Thriller', '2'), 'english') == 'Uniform Scandal'
    assert j('Vampires, VCRs, and Violence: A Bewitcher’s Beach Book #5', ['X'], SER("Bewitcher's Beach", '5'), 'english') == 'Vampires, VCRs, and Violence'
    # kept: another number, a bare 'Book N' (siblings would share the head), the series name itself
    assert j('Shadow (Book 2)', ['A'], SER('Other', '3'), 'english') is None
    assert j('Dragon Heart: Book 12', ['A'], SER('Dragon Heart Saga', '12'), 'english') is None
    assert j('Lord of Darkness, Book 1', ['A'], SER('Lord of Darkness', '1'), 'english') is None
    assert j('Ronin: The Minecraft Samurai, Book 5', ['A'], SER('Ronin: The Minecraft Samurai', '5'), 'english') is None  # siblings would all be 'Ronin'


def test_title_edition_caps_german():
    j = A.title_junk667
    assert j('SENSE AND SENSIBILITY 200th Anniversary Edition (Illustrated romance book)', ['Jane Austen'], [], 'english') == 'SENSE AND SENSIBILITY'
    assert j('GRAY GHOST: An Air America - CIA Thriller', ['X'], [], 'english') == 'Gray Ghost: An Air America - CIA Thriller'
    assert j('MOTE II: SCIFI ADVENTURE SERIES (THE DAVORIN MOTE CHRONICLES Book 2)', ['S'], [], 'english') is None  # all caps: caps654's job
    assert j('Aquilon: Der Wassermagier (Buch 4): Eine historische Portal Progression-Fantasy Serie', ['A'], SER('Der Wassermagier', '4'), 'german') \
        == 'Aquilon: Der Wassermagier'
    assert j('Die Nullform (Buch 3): Eine RealRPG-Serie', ['D'], SER('Die Nullform', '3'), 'german') is None  # the tagline rules decide (F647)
    assert S.en_bracket642('Männer verstehen [Understand Men: 21 Ways to a Happy Relationship with Your Ideal Man]', 'german') == 'Männer verstehen'
    assert S.en_bracket642('Hörspiel [9-in-1]', 'german') is None


def test_promo_subtitles():
    p = A.promo_sub667
    for s in ('A BRAND NEW spicy MM romance with heart', "The CHILLING new serial killer thriller you won't be able to stop thinking about",
              'The BRAND NEW fake engagement hockey romance with a wedding in Vegas twist for fans of Off Campus and Heated Rivalry from Laura Carter',
              'Discover the Korean secret to joy in this stunning book – a perfect mindful gift!', 'Gesprochen von Ilja Richter', 'von MooEntertainment',
              'Für die Fans von »Honigtot« und »Marlene«', 'Nervenzerreißendes und abgründiges Kopfkino - deutscher Psychothrill vom Feinsten!'):
        assert p(s) == '', s
    assert p('A new chilling thriller from Saskia Sarginson', ['Saskia Sarginson']) == ''
    assert p('Und warum es nicht wehtut – Von der beliebten RTL-Moderatorin') == 'Und warum es nicht wehtut'
    for s in ('A New Life in the Country', 'The New Science of Sleep', 'A Brand New Day', 'Lessons from Jesus', 'Notes from the Author'):
        assert p(s, ['Jesus Smith']) is None, s
    assert A.new_book_subtitle('A BRAND NEW spicy MM romance with heart', [], [], 'english', 'Out of Practice') == ''


def test_label_series_and_own_labels():
    assert S.noseries_label644('This Artificial Life - 1') == ('', 'This Artificial Life', '1')
    assert S.noseries_label644('Books 1 & 2') is None and S.noseries_label644('Psychological Suspense Thriller - Book 2') is None
    assert S.noseries_label644('The Starborn Archives – Book 3') == ('', 'The Starborn Archives', '3')
    o = A.own_label667
    assert o('Book Five of the Epic Fantasy Sentinal Series', SER('Sentinal', '5')) and o('23', SER('Danger', '23'))
    assert o('Im Klassenzimmer S3', SER('Im Klassenzimmer', '')) and o('Bibi Blocksberg erzählt 8', SER('Bibi Blocksberg erzählt - Kurzhörspiel', '8'))
    assert o('ANDRESEN! Fälle 1 - 3', SER('ANDRESEN!', '1-3')) and o('Amerika fällt Sammelbände 1', SER('Amerika fällt', '1-6'))
    assert o('Kriminalroman I Mangfall ermittelt', SER('Mangfall ermittelt', '2'))
    # kept: sub-series / exact-name labels the older rules decide (F373 / F374), other numbers
    assert not o('Forgotten Realms: The Sellswords, Book 2', SER('Forgotten Realms', '2'))
    assert not o('Der Herr der Ringe 1', SER('Der Herr der Ringe', '1')) and not o('24', SER('Danger', '23')) and not o('Sissi 7-8', SER('Sissi', '4'))
    # new_book_subtitle: Audible's series counts only when the book has none of its own
    assert A.new_book_subtitle('Der Herr der Ringe 1', SER('Middle Earth', ''), [{'name': 'Der Herr der Ringe Variante', 'part': '1'}], 'german', 'Die Gefährten') \
        == 'Der Herr der Ringe 1'


def test_credits():
    assert A.author_names667(['Dr. Quantum .', 'Matt A']) == ['Dr. Quantum', 'Matt A']
    assert A.author_names667(['Kam Ng', 'GPT-5']) == ['Kam Ng'] and A.author_names667(['Kevin Kemp', 'copilot']) == ['Kevin Kemp']
    assert A.author_names667(['ChatGPT']) == ['ChatGPT']  # never no author at all
    assert A.author_names667(['DR. Mohamed-Ali Ibrahim']) == ['Dr. Mohamed-Ali Ibrahim']
    assert S.caps_name_fix('MATEO DI MARE') == 'Mateo Di Mare' and S.caps_name_fix('EL MOSTAFA OUCHEN') == 'El Mostafa Ouchen'
    assert S.caps_name_fix('JRR TOLKIEN') == 'JRR Tolkien'
    calls = []
    ctx = {'abs_update': lambda iid, key, title, upd, old, src: calls.append((title, upd)) or True, 'dry_run': True, 'new_book_days': 30}
    now_ms = time.time() * 1000
    recs = [{'id': '1', 'lib': 'L', 'title': 'Advent', 'authors': ['N.N.', 'Sophia Schrade - Illustrator'], 'tags': set(), 'added': now_ms},
            {'id': '2', 'lib': 'L', 'title': 'Old', 'authors': ['N.N.', 'Sophia Schrade - Illustrator'], 'tags': set(), 'added': now_ms - 90 * 86400000}]
    S.remove_role_credits(ctx, recs)
    assert calls[0] == ('Advent', {'authors': []}) and recs[0]['authors'] == []
    assert recs[1]['authors'] == ['N.N.']  # a library book (not recent): unchanged behaviour


def test_series_genre_language_guard():
    ctx = {'abs_update': lambda *a, **k: True, 'dry_run': True, 'genre_max': 6, 'genre_series_drops': {},
           'genre_ladders': {f'L_{i}': [['Education & Learning', 'Language Learning', g]] for i, g in (('1', 'Slavic Languages'), ('2', 'Southeast Asian Languages'), ('3', 'Southeast Asian Languages'))}}
    ser = [{'name': 'Ich höre zu', 'sequence': None}]
    recs = [{'lib': 'L', 'id': '1', 'title': 'Tschechisch', 'series': ser, 'genres': ['Slavic Languages'], 'tags': set(), 'year': '2020'},
            {'lib': 'L', 'id': '2', 'title': 'Thai', 'series': ser, 'genres': ['Southeast Asian Languages'], 'tags': set(), 'year': '2020'},
            {'lib': 'L', 'id': '3', 'title': 'Vietnamesisch', 'series': ser, 'genres': ['Southeast Asian Languages'], 'tags': set(), 'year': '2020'}]
    S.series_genre_fill(ctx, recs)
    assert recs[0]['genres'] == ['Slavic Languages']


def test_hardcover_subtitle_equal_to_title():
    assert A.sub_repeats667('The Lost Heir', 'The Lost Heir') and A.sub_repeats667('the lost heir!', 'The Lost Heir')
    assert not A.sub_repeats667('Wings of Fire, Book 2', 'The Lost Heir') and not A.sub_repeats667('', 'X')
    assert "and not sub_repeats667(hs_, meta.get('title') or title, meta.get('series')) \\" in open(A.__file__, encoding='utf-8').read()  # F669b added a guard line before abs_update
