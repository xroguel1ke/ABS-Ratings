"""F696 (live import B0CF3QR7TC 2026-12-15 + rerun43A Lost Stars): a franchise book titled only 'Star Wars: The High Republic' takes the
verified product's franchise-cleaned title ('Tales of Light and Life'); Hardcover is searched and scored with the franchise-cleaned title
first and never with a company credit ('Listening Library') as search author. Fixtures = the recorded rows / log lines."""
import os
import sys
import tempfile
os.environ.setdefault('CONFIG_DIR', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402
from test_shadow_p1 import run_book, _product, last  # noqa: E402

HR = [{'name': 'Star Wars: The High Republic', 'sequence': None}]


# ------------------------------------------------------------------------------------------------------------------- 1 bare titles
def test_bare_franchise_title():
    for t_ in ('Star Wars: The High Republic', 'Star Wars', 'Star Wars Legends', 'The High Republic', 'Star Wars: Legends',
               'Star Wars: The High Republic (Unabridged)'):
        assert S.franchise_bare_title696(t_, [], HR), t_
    # own words / a sub-series name without the franchise name: real titles
    for t_ in ('Tales of Light and Life', 'Light of the Jedi', 'Thrawn', 'Aftermath', 'Star Wars: Light of the Jedi', 'From a Certain Point of View',
               'The Force Awakens'):
        assert not S.franchise_bare_title696(t_, [], HR), t_


def test_book_step_takes_cleaned_audible_title():
    # B0CF3QR7TC: ABS 'Star Wars: The High Republic', Audible 'Star Wars: The High Republic: Tales of Light and Life'
    p = _product('B0CF3QR7TC', 'Star Wars: The High Republic: Tales of Light and Life', ['Zoraida Córdova', 'Daniel José Older'], ['Marc Thompson'], 700,
                 series=[('Star Wars: The High Republic', '', 'B08HRSW'), ('Star Wars: The High Republic (Young Adult)', '1', 'B08HRYA')])
    md0 = {'title': 'Star Wars: The High Republic', 'authors': [{'name': 'Zoraida Córdova'}, {'name': 'Daniel José Older'}], 'narrators': ['Marc Thompson'],
           'asin': p['asin'], 'publishedYear': '2023', 'genres': ['Science Fiction'],
           'series': [{'id': 'a', 'name': 'Star Wars: The High Republic (Young Adult)', 'sequence': '1'}]}
    c = run_book('Zoraida Córdova/Star Wars - The High Republic (Young Adult)/01 - Star Wars - The High Republic {Marc Thompson}', md0, p)
    assert last(c, 'title') == 'Tales of Light and Life', c
    # a library book (not new) too: a bare franchise name is never a title
    c = run_book('Zoraida Córdova/Star Wars - The High Republic {Marc Thompson}', md0, p, new=False)
    assert last(c, 'title') == 'Tales of Light and Life', c


# ------------------------------------------------------------------------------------------------------------------- 2 Hardcover search
def test_hc_targets_cleaned_first():
    aud = {'title_raw': 'Star Wars: The High Republic: Tales of Light and Life', 'meta_raw': {'series': [{'title': 'Star Wars: The High Republic'}]}}
    tg = A.hc_target_titles(aud, 'Star Wars: The High Republic', 'Star Wars: The High Republic', None, HR)
    assert tg[0] == 'Tales of Light and Life', tg
    aud = {'title_raw': 'Journey to Star Wars: The Force Awakens: Lost Stars', 'meta_raw': {'series': [{'title': 'Star Wars', 'part': '12'}]}}
    tg = A.hc_target_titles(aud, 'Lost Stars', 'Lost Stars', None, [{'name': 'Star Wars', 'sequence': None}])
    assert tg[0] == 'Lost Stars' and 'Journey to Star Wars: The Force Awakens: Lost Stars' in tg, tg
    # no franchise: unchanged
    aud = {'title_raw': 'Mistborn: The Final Empire', 'meta_raw': {'series': [{'title': 'Mistborn'}]}}
    assert A.hc_target_titles(aud, 'The Final Empire', 'The Final Empire')[0] == 'Mistborn: The Final Empire'


def _lookup(targets, authors, hits):
    asked = []

    def hq(query, variables=None):
        asked.append((variables or {}).get('q'))
        if 'search(' in query: return {'search': {'results': {'hits': [{'document': dict(h)} for h in hits]}}}
        return {'books': [{'release_year': hits[0].get('release_year'), 'editions': [], 'cached_tags': {}}]} if 'books(' in query else None
    saved = A.hc_query
    A.hc_query = hq
    try: res = A._hardcover_lookup('L_f696', targets, authors, None, None, None, False, [])
    finally: A.hc_query = saved
    return res, asked


def test_hc_search_lost_stars():
    aud = {'title_raw': 'Journey to Star Wars: The Force Awakens: Lost Stars', 'meta_raw': {'series': [{'title': 'Star Wars', 'part': '12'}]}}
    tg = A.hc_target_titles(aud, 'Journey to Star Wars: The Force Awakens: Lost Stars', 'Journey to Star Wars: The Force Awakens: Lost Stars', None,
                            [{'name': 'Star Wars', 'sequence': None}])
    res, asked = _lookup(tg, ['Listening Library', 'Claudia Gray'],
                         [{'id': '77', 'title': 'Lost Stars', 'author_names': ['Claudia Gray'], 'rating': 4.2, 'ratings_count': 900, 'release_year': 2015}])
    assert asked[0] == 'Lost Stars Claudia Gray', asked
    assert res and res.get('title') == 'Lost Stars', res
    # B0CF3QR7TC: Hardcover's 'Tales of Light and Life' (was rejected with 0.79 against the uncleaned title)
    aud = {'title_raw': 'Star Wars: The High Republic: Tales of Light and Life', 'meta_raw': {'series': [{'title': 'Star Wars: The High Republic'}]}}
    tg = A.hc_target_titles(aud, 'Star Wars: The High Republic', 'Star Wars: The High Republic', None, HR)
    res, asked = _lookup(tg, ['Zoraida Córdova'], [{'id': '78', 'title': 'Tales of Light and Life', 'author_names': ['Zoraida Córdova'], 'ratings_count': 20,
                                                    'rating': 4.0, 'release_year': 2023}])
    assert asked[0] == 'Tales of Light and Life Zoraida Córdova' and res and res.get('title') == 'Tales of Light and Life', (asked, res)


def test_company_never_search_author():
    _, asked = _lookup(['Some Book'], ['Listening Library'], [{'id': '9', 'title': 'Other', 'author_names': ['X']}])
    assert asked[0] == 'Some Book', asked


def test_cleaned_search_empty_raw_search_still_runs():
    # hc_golden_check batch 51 (Revan): the cleaned 'Revan' finds nothing, the raw 'Star Wars: The Old Republic: Revan' must still be asked
    asked = []
    hit = {'id': '55', 'title': 'The Old Republic: Revan', 'author_names': ['Drew Karpyshyn'], 'rating': 4.0, 'ratings_count': 3000, 'release_year': 2011}

    def hq(query, variables=None):
        q = (variables or {}).get('q')
        asked.append(q)
        if 'search(' in query:
            return {'search': {'results': {'hits': [{'document': dict(hit)}] if q and q.startswith('Star Wars') else []}}}
        return {'books': [{'release_year': 2011, 'editions': [], 'cached_tags': {}}]} if 'books(' in query else None
    aud = {'title_raw': 'Star Wars: The Old Republic: Revan', 'meta_raw': {'series': [{'title': 'Star Wars - The Old Republic - Legends', 'part': '1'}]}}
    tg = A.hc_target_titles(aud, 'Revan', 'Revan', None, [{'name': 'Star Wars Legends: The Old Republic', 'sequence': '1'}])
    assert tg[0] == 'Revan', tg
    saved = A.hc_query
    A.hc_query = hq
    try: res = A._hardcover_lookup('L_f696r', tg, ['Drew Karpyshyn'], None, None, None, False, [('Star Wars Legends: The Old Republic', '1')])
    finally: A.hc_query = saved
    qs = [q for q in asked if q]
    assert qs[:2] == ['Revan Drew Karpyshyn', 'Revan'] and 'Star Wars: The Old Republic: Revan Drew Karpyshyn' in qs, qs
    assert res and res.get('title') == 'The Old Republic: Revan', (res, qs)
