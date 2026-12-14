"""tools/corpus_mess.py (messy-start mutations) + tools/corpus_eval.py --auto scoring (2026-12-14). No private data, no network."""
import copy, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import corpus_mess as CM  # noqa: E402
import corpus_eval as CE  # noqa: E402

PROD = {'asin': 'B0TEST0001', 'title': 'The Dark Tower', 'subtitle': 'A Novel', 'release_date': '2011-10-18', 'publisher_name': 'Pub',
        'publication_datetime': '2011-10-18T07:00:00Z', 'authors': [{'name': 'J. N. Chaney'}, {'name': 'Jason Anspach'}],
        'narrators': [{'name': 'Renée Raudman'}], 'series': [{'title': 'Galaxy', 'sequence': '3'}],
        'category_ladders': [{'ladder': [{'name': 'Science Fiction & Fantasy'}, {'name': 'Science Fiction'}, {'name': 'Space Opera'}]}]}


def start():
    return {'title': PROD['title'], 'subtitle': None, 'authors': ['J. N. Chaney', 'Jason Anspach'], 'narrators': ['Renée Raudman'],
            'series': [{'name': 'Galaxy', 'sequence': '3'}], 'year': '2011', 'language': 'English', 'asin': PROD['asin'], 'genres': ['Audiobook']}


def test_deterministic_and_none_profile():
    a, b = start(), start()
    assert CM.mutate(a, PROD, 'English', PROD['asin'], 'hard', 7, ['X Y']) == CM.mutate(b, PROD, 'English', PROD['asin'], 'hard', 7, ['X Y'])
    assert a == b
    c = start()
    assert CM.mutate(c, PROD, 'English', PROD['asin'], 'none') == [] and c == start()


def test_rates_roughly_follow_profile():
    n, hits = 3000, {}
    for i in range(n):
        s = start(); asin = f'B0{i:08d}'
        for m in CM.mutate(s, PROD, 'English', asin, 'normal', 1, ['Other Person']): hits[m] = hits.get(m, 0) + 1
    assert 0.80 < hits['lang_missing'] / n < 0.90
    assert 0.03 < hits['asin_missing'] / n < 0.07
    assert 0.04 < hits['title_unabridged'] / n < 0.10


def test_only_keeps_other_draws():
    s = start()
    m = CM.mutate(s, PROD, 'English', 'B0ABC', 'hard', 1, (), only={'asin_missing', 'asin_isbn'})
    assert set(m) <= {'asin_missing', 'asin_isbn'} and s['title'] == PROD['title'] and s['language'] == 'English'


def test_mutations_change_start_only_realistically():
    seen = set()
    for i in range(400):
        s = start(); asin = f'B1{i:08d}'
        ms = CM.mutate(s, PROD, 'English', asin, 'hard', 3, ['Other Person'])
        seen |= set(ms)
        if 'asin_isbn' in ms: assert s['asin'].startswith('978') and len(s['asin']) == 13
        if 'year_date' in ms: assert s['year'].startswith('2011-10-18')
        if 'title_unabridged' in ms: assert s['title'].endswith(' (Unabridged)')
        if 'author_respell' in ms: assert s['authors'][0] == 'J.N. Chaney'
        if 'series_odd_name' in ms: assert s['series'][0]['name'].startswith('Galaxy') and s['series'][0]['name'] != 'Galaxy'
    assert {'title_series_label', 'genre_raw_top', 'author_role_credit', 'narr_respell'} <= seen


def test_title_and_people_normalisation():
    assert CM.title_ok('Darkness on the Edge of Town', 'Stranger Things: Darkness on the Edge of Town')
    assert CM.title_ok('Ihr Cyborg-Biest', 'Ihr Cyborg-Biest [Her Cyborg Beast]')
    assert CM.title_ok('Love, Hate & Other Filters', 'Love, Hate &amp; Other Filters')
    assert not CM.title_ok('The Dark Tower (Unabridged)', 'The Dark Tower')
    assert not CM.title_ok('The Dark Tower: Galaxy, Book 3', 'The Dark Tower')
    assert CM.pkey('Aomawa Shields PhD') == CM.pkey('Aomawa Shields') and CM.pkey('J.N. Chaney') == CM.pkey('J. N. Chaney')
    assert CM.needed_people(['Brandon Sanderson', 'Michael Siefener — Translator', 'div.', 'Harper Audio'], 'Harper') == ['Brandon Sanderson']
    assert CM.series_name_ok('The Twilight Saga', 'Twilight') and not CM.series_name_ok('Artemis Fowl (English)', 'Artemis Fowl')
    assert CM.year_check('2011', PROD) == '' and CM.year_check('2011-10-18', PROD) == 'format' and CM.year_check('2013', PROD)


def test_auto_score_flags_and_accepts():
    e = {'product': PROD, 'lang': 'English'}
    good = {'title': 'The Dark Tower', 'subtitle': None, 'authors': ['J.N. Chaney', 'Jason Anspach'], 'narrators': ['Renee Raudman'],
            'series': [['Galaxy', '3']], 'genres': ['Science Fiction', 'Space Opera'], 'publishedYear': '2011', 'language': 'English', 'asin': PROD['asin']}
    b = {'asin': PROD['asin'], 'after': good}
    classes = CM.genre_classes([{'categories': [{'name': 'Science Fiction & Fantasy', 'children': [{'name': 'Science Fiction', 'children': [{'name': 'Space Opera'}]}]},
                                                {'name': 'History', 'children': [{'name': 'Military'}]}]}])
    assert CE.auto_score(b, e, classes, set(), {}) == []
    bad = copy.deepcopy(good)
    bad.update(title='The Dark Tower (Unabridged)', authors=['Renée Raudman'], series=[['Galaxy (English)', '4']], language=None,
               publishedYear='2011-10-18', asin=None, genres=['Military'])
    kinds = {(f, k) for f, k, _ in CE.auto_score({'asin': PROD['asin'], 'after': bad}, e, classes, set(), {})}
    assert {('title', 'differs'), ('authors', 'extra'), ('authors', 'first missing'), ('series', 'number'), ('series', 'name'),
            ('language', 'differs'), ('year', 'format'), ('asin', 'missing'), ('genres', 'fiction/non-fiction flip')} <= kinds


def test_language_gated_cleanup_checks():
    assert CM.all_caps('LAWN BOWLS: TAKING YOUR GAME') and not CM.all_caps('Lawn Bowls') and not CM.all_caps('NLP for You')
    assert CM.TRANS_BRACKET.search('Ihr Cyborg-Biest [Her Cyborg Beast]') and not CM.TRANS_BRACKET.search('Ihr Cyborg-Biest')
    e = {'product': dict(PROD, title='MYSTERY AT WYCHAM MANOR', subtitle='Galaxy, Book 3'), 'lang': 'English'}  # Audible's own subtitle = a series label
    b = {'asin': PROD['asin'], 'after': {'title': 'MYSTERY AT WYCHAM MANOR', 'subtitle': 'Galaxy, Book 3', 'authors': ['J. N. Chaney', 'Jason Anspach'],
         'narrators': ['Renée Raudman'], 'series': [['Galaxy Series', '3']], 'genres': ['Science Fiction'], 'publishedYear': '2011',
         'language': 'English', 'asin': PROD['asin']}}
    kinds = {(f, k) for f, k, _ in CE.auto_score(b, e, {}, set(), {})}
    assert {('title', 'all caps kept'), ('subtitle', 'series label as subtitle'), ('series', 'name')} <= kinds
