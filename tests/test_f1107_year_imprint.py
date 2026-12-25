"""F1107: the year from the imprint (year_imprint.py; read in ebook_content.py, decided and written in ebook_meta.imprint_pass1107). The imprints are written after real ones."""
import json, os, sys, time
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abs_ratings as A, ebook_meta as E, ebook_content as C, year_imprint as Y
from test_f1000_ebook_content import w, epub  # noqa: F401 (fixture)

ALL = 'All rights reserved.'


def Yr(text, au='Ada Quill', before=(), after=()):
    pages, out = [*before, text, *after], []
    for i, p in enumerate(pages): Y.collect(out, i, len(pages), [x.strip() for x in p.split(' / ')])
    return Y.years(out, [au])


# ---------------------------------------------------------------- reading
@pytest.mark.parametrize('text, want', [
    ('Copyright © 2011 by Ada Quill. / PUBLISHING HISTORY / Ace hardcover edition / July 2013 / ISBN', {'c': [2011], 'e': [2013]}),                                       # Blood Song
    ('1. Auflage 2008 / © 2008, 2007 by Verlag Kiepen & Sohn, Köln / eBook © 2009 by Verlag Kiepen & Sohn / Alle Rechte vorbehalten', {'p': [2007, 2008], 'r': [2008], 'b': [2009]}),   # Der nasse Fisch
    ('Text copyright © 2013 by Ada Quill / Map and Border design © 2012 by Mike Shy / All rights reserved. Published by Scholar Press, Publishers since 1920. / First printing, June 2013', {'c': [2013], 'r': [2013], 's': [2012]}),
    ('Die Originalausgabe erschien 2016 unter dem Titel / »The Mirror« / 1. Auflage / Deutsche Erstveröffentlichung April 2017 / Copyright © der Originalausgabe 2016 by Ada Quill / Copyright der deutschsprachigen Ausgabe © 2017', {'o': [2016], 'f': [2016], 't': [2017]}),
    ('Originalausgabe im Ullberg Taschenbuch / 1. Auflage April 2012 / © Ullberg Buchverlage GmbH, Berlin 2012', {'p': [2012], 'f': [2012]}),
    ('KOKU / ©Ada Quill 2021 / First published in Japan in 2021 by KADO, Tokyo. / English translation © 2023 by Yon Press, LLC / First Yon On Edition: July 2023', {'c': [2021], 'f': [2021], 'e': [2023], 't': [2023]}),
    ('Copyright © 2008 by Ada Quill. English Translation Copyright © 2022 by Emily B. All rights reserved. / “Originally published as Yojo in Japan in 2004 by Ohta”', {'c': [2008], 'f': [2004], 't': [2022]}),
    ('First published in Great Britain in 2014 by Gollan / Original text copyright © Ada Quill 2009 / English translation copyright © Andrew B 2013 / This eBook first published in 2014 by Gollan.', {'o': [2009], 'r': [2014], 'b': [2014], 't': [2013]}),
    ('Copyright © 1953, renewed 1981 by Ada Quill / ' + ALL, {'c': [1953], 'n': [1981]}),
    ('Copyright © 1990, 1991 by Ada Quill / Revised edition copyright © 2005 by Ada Quill', {'c': [1990, 1991], 'n': [2005]}),
    ('Published in 2002 by Black Books / © Games Shop Limited 2002, 2011. All rights reserved.', {'p': [2002, 2011], 'e': [2002]}),
    ('Copyright © / 2010 by Ada Quill / ' + ALL, {'c': [2010]}), ('Copyright © 2010 / by Ada Quill / ' + ALL, {'c': [2010]}), ('© Ada Quill. Krefeld, 2023 / ISBN', {'c': [2023]}),
    ('Introduction copyright © 1991 by Ada Quill. First published in Phoenix Rising. / Copyright © 1977 by Ada Quill', {'c': [1977], 's': [1991]}),
    ('Illustrations / © 2016 by Joy A. / Text and illustrations copyright © 2015 by Ada Quill', {'c': [2015], 's': [2016]}),
    ('in accordance with the Copyright, Designs and Patents Act 1988 / the U.S. Copyright Act of 1976 / © der eBook-Ausgabe 2012 by fab / ISBN 978-2-2022-0016-7', {'b': [2012]}),
    ('Names: Quill, Ada, 1978- author. / LCCN 2018038385 / PS3619.U327 2009 / ' + ALL, {}),
    ('The map by Russ was originally published in Wards by Ada Quill, published in the United States by Rey in 2012. / Copyright © 2014 by Ada Quill', {'c': [2014]}),
    ('“The Polish Boy” copyright © 2002 by Ada Quill / “Teacher” copyright © 2003 by Ada Quill / Copyright © 2003 by Ada Quill', {'c': [2003], 's': [2002, 2003], 'x': 1}),
    ('© 2001 by Bo Alm / © 2002 by Cy Bell / © 2003 by Di Cole / ' + ALL, {'p': [2001, 2002, 2003], 'x': 1}),
    ('First published in 1898 / Duke / © 2012 Duke and its licensors. All rights reserved.', {'p': [2012], 'f': [1898]}),
])
def test_what_the_page_says(text, want): assert Yr(text) == want


def test_the_right_page():
    imp, ex = f'THE BOOK / Copyright © 1985 by Ada Quill / {ALL} / ISBN', 'THE LOST GATE / Copyright © 2010 by Ada Quill'; story = 'She was born in 1932 and the paper was published in 1950.'
    assert Yr(imp, after=[story] * 60 + [ex]) == {'c': [1985]} == Yr(imp, before=[story] * 60)                                 # at the beginning or the end; an excerpt's line is not it
    assert Yr(imp, after=[f'An excerpt from / {ex} / {ALL} / ISBN / First published 2010']) == {'c': [1985]}
    assert Yr(story, before=[story] * 20) == {} and Yr(imp, before=[story] * 60, after=[story] * 60) == {}                      # the middle is not looked at
    L = [f'line {i} of 1932' for i in range(900)]; out = []; Y.collect(out, 0, 1, L[:5] + imp.split(' / ') + L[5:]); assert Y.years(out, ['Ada Quill']) == {'c': [1985]}  # the whole book in one page


def test_fast_on_junk():
    t = time.time()
    for x in ('© ' * 350, 'a' * 700, 'copyright 2011 ' * 40, 'first published ' * 40, '2011, ' * 110): out = []; Y.collect(out, 0, 1, [x] * 400); Y.years(out, ['Ada Quill'])
    assert time.time() - t < 20


# ---------------------------------------------------------------- the decision
def D(text, cur, **k): return (Y.settle(Yr(text) if isinstance(text, str) else text, cur, **k) or (None,))[0]


def test_the_three_cases():
    assert D('Copyright © 2011 by Ada Quill / Ace edition / July 2013 / ISBN', [2011, 2012], wd=[2012], hc=[2011], ey=[2011] * 28 + [2012, 2014, 2014], aud=2013) == 2011
    assert D('1. Auflage 2008 / © 2008, 2007 by Verlag Kiepen / ISBN', [2007, 2008], wd=[2008], ol=[2008], hc=[2007], ey=[2007] * 15 + [2011, 2017], aud=2022) == 2007
    assert D('Text copyright © 2013 by Ada Quill / First printing, June 2013', [2012, 2013], wd=[2013], hc=[2012], ey=[2012], aud=2016) == 2013
    assert D('Copyright © 2005 by Ada Quill / First Trade Paperback Edition: November 2008', [2004, 2005], wd=[2005], hc=[2004], ey=[2004] * 8 + [2008], aud=2010) == 2005            # Agent to the Stars


def test_never_alone():
    c = {'c': [2016]}; assert D(c, [2015, 2015]) is None is D(c, [2015, 2017], ey=[2015, 2017]) and D(c, [2015, 2015], wd=[2015], ol=[2015], ey=[2015] * 9) is None   # no source names it
    assert D({'f': [2021], 'c': [2021], 't': [2023]}, [0, 2023], hc=[2023], ey=[2023]) == 2021 and D({'f': [2021], 'c': [2021]}, [0, 2022], hc=[2022], ey=[2022]) is None    # F1270: Tezcatlipoca, a translation's page; F1840: two years apart the page would decide alone
    assert D({}, [2011, 2012]) is None is D(None, [2011, 2012])


def test_registered_the_year_before():
    c = {'c': [2014], 's': [2012]}; assert D(c, [2015, 2015], wd=[2015], ol=[2014], hc=[2014], ey=[2014] + [2015] * 5, aud=2015) is None                            # The Darkling Child
    assert D({'p': [1953]}, [1954, 1954], wd=[1954], ol=[1953], hc=[1953], ey=[1953] * 59) is None                                                                # The Caves of Steel
    assert D({'c': [1953]}, [1953, 1954], wd=[1954], hc=[1953], ey=[1953] * 59) is None and D({'c': [2014], 'e': [2015]}, [2014, 2015], hc=[2014], ey=[2014] * 5, wd=[2015]) is None  # nor when the editions differ
    assert Y.answer({'c': [2012], 'f': [2013]}) == (2013, 'first') and D({'c': [2012], 'f': [2013]}, [2012, 2013], hc=[2012], ey=[2012], wd=[2013]) == 2013
    assert D({'c': [2025]}, [2025, 2026], ol=[2025], hc=[2025, 2026], ey=[2025, 2026, 2026, 2026], aud=2026) is None                                               # Roots of Darkness: three of the four dated editions are from 2026
    assert D({'c': [2024]}, [2025, 2024], hc=[2025], ey=[2024] + [2025] * 4, aud=2025) is None                                                                    # Moonfall: nobody else


def test_the_copyright_line_alone_does_not_pull_a_year_down():
    assert D({'c': [2023]}, [2023, 2024], hc=[2024], ey=[2024], aud=2024) is None                                                                                 # Way to the North: nobody else
    assert D({'c': [2014]}, [2014, 2015], ol=[2014], hc=[2014], ey=[2014] + [2015] * 5, aud=2015) is None                                                         # The Darkling Child without Wikidata: an advance entry and Open Library
    assert D({'c': [2018]}, [2018, 2019]) is None and D({'c': [2018]}, [2018, 2019], ol=[2018]) == 2018 == D({'c': [2018]}, [2018, 2019], ey=[2018, 2018, 2019])
    assert D({'c': [2023]}, [2023, 2024], hc=[2023], ey=[2023] * 4 + [2024] * 2, aud=2024) == 2023                                                                # Mimic & Me 2: most editions
    assert D({'c': [2000], 'r': [2000]}, [2001], hc=[1999], ey=[1999] * 2 + [2000] * 7 + [2001] * 2) == 2000                                                      # Brunelleschi's Dome: 'first published in 2000' is more


def test_the_translations_copyright_is_no_first_year():   # Countdown (Atamanov): (c) of the author and of the translation in the same year, nothing about the original
    assert D({'c': [2018], 't': [2018], 'e': [2018]}, [0, 2018], aud=2018) is None and D({'c': [2018], 't': [2018]}, [2018, 2019], ol=[2018]) is None
    assert D({'c': [2021], 't': [2022], 'e': [2021]}, [2022, 2021], hc=[2021], ey=[2021] * 2) == 2021 and D({'c': [2018], 'f': [2018], 't': [2018]}, [0, 2018]) == 2018


def test_published_by_the_author_first():
    assert D({'c': [2009]}, [2006, 2006], ol=[2009], hc=[2006], ey=[2006] * 17 + [2009, 2009], aud=2009) is None                                                   # Daemon
    assert D({'c': [2014]}, [2012, 2014], hc=[2012], ey=[2012] + [2014] * 9) is None and D({'c': [2013]}, [2012, 2012], ol=[2014], ey=[2012] * 4 + [2014]) is None     # one lone edition two years before is no advance entry
    assert D({'c': [2022]}, [0, 2021], hc=[2021], ey=[2021, 2021] + [2022] * 8, aud=2022) == 2022 and D({'c': [2022]}, [0, 2021], ol=[2021], hc=[2021], ey=[2021] + [2022] * 8) is None
    assert Y.answer({'c': [2021], 'f': [2023]}) is None                                                                                                          # Spark of the Everflame


def test_several_years_and_works():
    assert D({'c': [1977, 1985, 1991]}, [1985, 1985], wd=[1977], hc=[1985], ey=[1985] * 60) is None                                                               # Ender's Game
    assert D({'p': [2002, 2011], 'e': [2002]}, [2002, 2002], wd=[2007], ol=[2015], hc=[2002], ey=[2002] * 5 + [2007] * 2) == 2002                                  # Hereticus
    assert D({'c': [2003], 'x': 1}, [1999, 2003]) is None is D({'c': [2003]}, [1999, 2003], omnibus=True)
    assert D({'c': [1953], 'n': [1981]}, [1953, 1981], hc=[1981]) == 1953 and D({'n': [2005]}, [1990, 2005]) is None


def test_translations_and_classics():
    assert D({'c': [2008], 'f': [2004, 2008], 'e': [2022], 't': [2022]}, [2022, 2004], ol=[2022], hc=[2004], ey=[2004] * 6 + [2015, 2022], aud=2022) == 2004       # The Tatami Galaxy
    assert D({'p': [2017], 't': [2017]}, [2016, 2017], hc=[2016]) is None                                                                                        # only the translation's
    assert D({'o': [2019], 'f': [2019], 't': [2020]}, [2020, 2019], wd=[2019], hc=[2020], ey=[2020, 2020]) == 2019
    assert D({'p': [2005], 'e': [1861, 2005]}, [1860, 1860], wd=[1860], hc=[1859], ey=[1859] * 59 + [1860, 2005]) is None and D({'p': [2012]}, [1897, 2012], hc=[1898], ey=[2012]) is None
    assert D({'f': [1898], 'p': [2012]}, [1897, 1897], wd=[1897], hc=[1898], ey=[1897] * 46 + [1898] * 14) is None                                                 # Wikidata states another one


def test_empty_years():
    assert D({'c': [2020]}, [0]) == 2020 == D({'c': [2020]}, [0, 2020]) and D({'p': [2020]}, [0]) is None is D({'c': [2020], 't': [2022], 'x': 1}, [0])
    assert D({'c': [2020]}, [0], ey=[2019] * 5, hc=[2019]) is None and D({'c': [2020]}, [0], hc=[2020], ey=[2020] * 3) == 2020 and D({'c': [2020]}, [0], wd=[2021], hc=[2020]) is None
    assert D({'p': [1923]}, [0]) is None and D({'c': [2024]}, [0, 2022], aud=2022) is None                                                                         # not younger than its recording


# ---------------------------------------------------------------- the nightly reading
IMP = ['The Iron Tide', 'by Ada Quill', 'Copyright © 2011 by Ada Quill', ALL]


def test_read_in_the_same_pass_and_the_old_ones_in_the_budget(w):
    w.abs.files.update({i: epub('The Iron Tide' if i == 'old' else 'The Glass Harbour', 'Ada Quill', front=IMP if i == 'old' else IMP[2:]).read() for i in ('old', 'new')})
    w.go(); s = w.json(C.FILE)['books']; assert s['L_new']['yr'] == {'c': [2011]} and s['L_new']['yv'] == Y.VERSION and w.read().count('new') == 1
    b = w.json(C.FILE); b['books']['L_old'] = {'s': C.Check.sig(w.its['old']), 'p': [len(w.abs.files['old']), w.its['old']['mtimeMs']], 'ver': C.VERSION, 'v': 'right', 'm': 'x'}; b['books']['L_new'].pop('yv'); b['books']['L_new'].pop('yr'); A.rw_json(str(w.tmp / C.FILE), b)
    w.go(); assert not w.read()                                                                                                   # not by day, also not the ones of the last 48 h
    w.mp.setattr(C, 'night', lambda now=None: True); w.mp.setattr(C, 'SEVERAL_NIGHT', 1); w.go(); assert len(w.read()) == 1; w.go(); assert not w.read()
    w.mp.setattr(C, 'SEVERAL_NIGHT', 8000); w.go(); assert len(w.read()) == 1 and all(w.json(C.FILE)['books'][k]['yr'] == {'c': [2011]} for k in ('L_old', 'L_new')); w.go(); assert not w.read()


def test_not_delivered_keeps_the_verdict(w):
    w.go(); b = w.json(C.FILE); b['books'] = {'L_old': {'s': C.Check.sig(w.its['old']), 'p': [1, 1], 'ver': C.VERSION, 'v': 'right', 'm': 'x'}, **{k: v for k, v in b['books'].items() if k != 'L_old'}}; A.rw_json(str(w.tmp / C.FILE), b)
    w.mp.setattr(C, 'night', lambda now=None: True); w.abs.status = 500; w.go(); e = w.json(C.FILE)['books']['L_old']; assert e['v'] == 'right' and e['yf'] == 1 and w.read(); w.go(); assert 'old' not in w.read()


def _years_only(w):   # L_old: judged 'right' before F1107, only its imprint is open
    b = w.json(C.FILE); b['books']['L_old'] = {'s': C.Check.sig(w.its['old']), 'p': [1, 1], 'ver': C.VERSION, 'v': 'right', 'm': 'x'}; A.rw_json(str(w.tmp / C.FILE), b)
    w.mp.setattr(C, 'night', lambda now=None: True); w.go(); return w.json(C.FILE)['books']['L_old']


@pytest.mark.parametrize('how', ['cut off', 'reader fails', 'verdict fails'])
def test_one_of_the_two_fails_the_other_stands(w, how):
    w.go(); ok = epub('The Iron Tide', 'Ada Quill', front=IMP).read(); w.abs.files['old'] = ok[:len(ok) // 2] if how == 'cut off' else ok
    if how == 'reader fails': w.mp.setattr(Y, 'collect', lambda *a: 1 / 0)
    if how == 'verdict fails': w.mp.setattr(C, 'judge', lambda *a: 1 / 0)
    e = _years_only(w); assert e['v'] == 'right' and (e['m'] == 'x') == (how != 'reader fails') and 'bad' not in e and 'f' not in e
    assert e.get('yf') == 1 and 'yv' not in e if how == 'cut off' else e['yv'] == Y.VERSION and e.get('yr') == ({'c': [2011]} if how == 'verdict fails' else None) and e.get('mf') == (1 if how == 'verdict fails' else None)


def test_given_up_after_three_tries(w):
    w.go(); w.abs.files['old'] = b'no zip'; assert _years_only(w)['yf'] == 1
    for n in (2, 3, 3):
        b = w.json(C.FILE); b['books']['L_old']['yw'] = 1; A.rw_json(str(w.tmp / C.FILE), b); w.go(); assert w.json(C.FILE)['books']['L_old']['yf'] == n
    assert 'old' not in w.read()


def test_a_fault_of_the_year_reader_leaves_the_text(monkeypatch):
    want = C.read(epub('The Iron Tide', 'Ada Quill', front=IMP)); assert want['imp']; monkeypatch.setattr(Y, 'collect', lambda *a: 1 / 0); d = C.read(epub('The Iron Tide', 'Ada Quill', front=IMP))
    assert d['imp'] == [] and all(d[x] == want[x] for x in ('n', 'words', 'heads', 'start', 'key', 'cut'))
    monkeypatch.setattr(Y, 'collect', lambda *a: time.sleep(.05)); monkeypatch.setattr(C, 'MAX_SEC', .04); assert not C.read(epub('The Iron Tide', 'Ada Quill', front=IMP))['cut']   # its time does not cut the text


# ---------------------------------------------------------------- writing: both editions, no pendulum
@pytest.fixture
def lib(monkeypatch, tmp_path):
    class W: pass
    W = W(); W.its, W.J, W.out, W.undone = {}, {}, [], {}; W.yr = {}; W.tmp = tmp_path
    def add(k, year, audio, src='', t='Blood Song', tags=(), old=''):
        l, i = k.split('_'); W.its[k] = (l, {'id': i, 'path': f"/data/media/books/{'audiobooks' if audio else 'ebooks'}/Ada Quill/Shadow/01 - {t}", 'media': {**({'duration': 5} if audio else {}), 'tags': list(tags),
            'metadata': {'title': t, 'authorName': 'Ada Quill', 'publishedYear': year, 'language': 'English', 'genres': [], 'seriesName': 'Shadow #1', 'authors': [{'name': 'Ada Quill'}]}}}); W.J[(k, 'publishedYear')] = {'source': src, 'new': year, 'old': old}
    W.add = add
    for n, v in dict(HC_CACHE={}, RESULTS={}, YEAR_PAIR877={}, YEAR_IMPRINT1107={}, MANUAL_FIELDS={}, LIB_SERIES_NAMES={'a': {'Shadow'}, 'e': {'Shadow'}}, SOURCE_STATE={}, _EY840={}, HC_PREFETCH={}, _UNDONE_VAL=W.undone, LIBRARY_IDS=['a'], EBOOK_LIBRARY_IDS=['e'],
                    SCRIPT_DIR=str(tmp_path), DRY_RUN=False, HARDCOVER_ENABLED=False).items(): monkeypatch.setattr(A, n, v)
    W.ys = {}; monkeypatch.setattr(A.YS, 'cached', lambda k: W.ys.get(k, {})); monkeypatch.setattr(A.YS, 'lookup', lambda k, *a, **q: (W.ys.get(k, {}), False)); monkeypatch.setattr(A.YS, 'budget_left', lambda: 0); monkeypatch.setattr(A.YS, 'ENABLED', True)
    monkeypatch.setattr(A, 'journal_last', lambda k, f: W.J.get((k, f))); monkeypatch.setattr(A, 'user_year666', lambda k, y, o=False: str((W.J.get((k, 'publishedYear')) or {}).get('source')).startswith('manual')); monkeypatch.setattr(E, 'A', A)
    monkeypatch.setattr(E, 'full', lambda i: json.loads(json.dumps(next(x for _, x in W.its.values() if x['id'] == i)))); monkeypatch.setattr(E, '_AUDIO_BY750', {})
    monkeypatch.setattr(A, 'brake922', lambda *a: False)
    def upd(i, k, t, up, em, src, **kw):   # the gate of abs_update, then the write
        i_ = src != Y.SOURCE and A.imprint_year1107(k, em.get('title') or t, em.get('publishedYear')); up = A.guard867(k, up, em, t, src) if src not in ('year_pair877', Y.SOURCE) else up
        if i_ and up.get('publishedYear') != i_: return False
        if 'publishedYear' not in up: return True
        W.out.append((k, up['publishedYear'], src)); W.J[(k, 'publishedYear')] = {'source': src, 'new': up['publishedYear'], 'old': str(em.get('publishedYear') or '')}; W.its[k][1]['media']['metadata']['publishedYear'] = up['publishedYear']; return True
    monkeypatch.setattr(A, 'abs_update', upd)
    def go(n=1, dry=False):
        W.out.clear(); (tmp_path / 'ebook_content.json').write_text(json.dumps({'books': W.yr})); st = {}
        for _ in range(n):
            E.year_pair_pass877(list(W.its.values()), dry, st)
            for k, (l, x) in list(W.its.items()):   # the steps of the books themselves
                em = json.loads(json.dumps(x['media']['metadata']))
                if l == 'a': A.year690(x['id'], k, em['title'], em, set(), [em['title']], ['Ada Quill'], None, (A.HC_CACHE.get(k) or {}).get('y'), True, update=upd)
                else: E.year_step766(x['id'], k, em, set(), x['path'], {'id': 7, 'year': 2011} if k in A.HC_CACHE else None)
        return list(W.out)
    W.go = go; W.year = lambda k: W.its[k][1]['media']['metadata']['publishedYear']
    return W


def blood(lib):
    lib.add('a_h', '2012', True, 'year_wikidata', old='2011'); lib.add('e_b', '2011', False, 'year_hc767', old='2012'); lib.ys['a_h'] = {'wd': [{'q': 'Q1', 'l': True, 'y': [2012], 's': []}], 'sig': 'blood song | quill'}
    A.HC_CACHE.update({k: {'id': 7, 'y': 2011, 'ey': [2011] * 28 + [2012]} for k in ('a_h', 'e_b')}); lib.yr['e_b'] = {'v': 'right', 'yv': Y.VERSION, 'yr': {'c': [2011], 'e': [2013]}}


def test_blood_song_and_no_pendulum(lib):
    blood(lib); assert lib.go(4) == [('a_h', '2011', Y.SOURCE)] and set(A.YEAR_IMPRINT1107) == {'a_h', 'e_b'} and A.YEAR_IMPRINT1107['a_h']['bad'] == '2012'
    lib.its['a_h'][1]['media']['metadata']['publishedYear'] = '2012'; assert lib.go(3) == [('a_h', '2011', Y.SOURCE)]                                # ABS read the file again
    os.remove(lib.tmp / Y.FILE); A.YEAR_IMPRINT1107.clear(); assert lib.go(3) == []                                                                       # state lost: the journal knows what it replaced
    lib.yr['e_b'] = {'v': 'right'}; assert lib.go(2) == [] and A.YEAR_IMPRINT1107['a_h']['y'] == '2011'                                                   # the file changed and waits to be read: the decision stays
    lib.yr['e_b'] = {'v': 'right', 'yv': Y.VERSION}; lib.go(); assert not A.YEAR_IMPRINT1107                                                              # read, no imprint any more


def test_the_ebook_moves_too_and_the_guard_f1106_gives_way(lib, monkeypatch):   # The Hidden Kingdom: F1106 held the e-book's 2012
    blood(lib); lib.yr['e_b']['yr'] = {'c': [2012], 'r': [2012]}; assert lib.go(3) == [('e_b', '2012', Y.SOURCE)] and lib.year('a_h') == '2012'
    up = lambda y, cur: E.twin_up1092('e', lib.its['e_b'][1], {'title': 'Blood Song', 'publishedYear': cur}, {'title': 'Blood Song', 'publishedYear': y}, 'a_h', {})[0].get('publishedYear')
    monkeypatch.setattr(E, 'ebook_updates', lambda em, am, *a: ({'publishedYear': am['publishedYear']}, [])); lib.J[('e_b', 'publishedYear')] = {'source': 'year_hc767', 'new': '2011', 'old': '2012'}
    assert up('2012', '2011') == '2012' and up('2013', '2012') is None; A.YEAR_IMPRINT1107.clear(); assert up('2012', '2011') is None   # the imprint does not decide: F1106 as before


@pytest.mark.parametrize('how', ['tag', 'hand', 'review', 'undone', 'wrong text', 'manual field', 'two e-books', 'collection'])
def test_left_alone(lib, how):
    blood(lib)
    if how == 'tag': lib.its['a_h'][1]['media']['tags'] = ['lock_year']
    if how == 'hand': lib.J[('a_h', 'publishedYear')]['source'] = 'manual: read in the book'
    if how == 'review': lib.J[('e_b', 'publishedYear')]['source'] = 'applied:book-1'
    if how == 'undone': lib.undone[('a_h', 'publishedYear')] = {'2011'}
    if how == 'wrong text': lib.yr['e_b']['v'] = 'unclear'
    if how == 'manual field': A.MANUAL_FIELDS['a_h'] = {'publishedYear': 1}
    if how == 'two e-books': lib.add('e_c', '2011', False, 'year_hc767'); lib.yr['e_c'] = {'v': 'right', 'yv': Y.VERSION, 'yr': {'c': [2009]}}
    if how == 'collection':
        for _, x in lib.its.values(): x['media']['metadata']['title'] = 'Blood Song / Tower Lord'
    assert not [x for x in lib.go(2) if x[2] == Y.SOURCE] and not A.YEAR_IMPRINT1107


def test_the_originals_volume_goes_before(lib, monkeypatch):
    blood(lib); monkeypatch.setattr(A, 'origin_year851', lambda k, t, c=None: '2012' if k == 'a_h' else None); assert not [x for x in lib.go(2) if x[2] == Y.SOURCE]


def test_changed_by_you_after_the_rule(lib):
    blood(lib); lib.go(); lib.its['a_h'][1]['media']['metadata']['publishedYear'] = '2010'; assert A.imprint_year1107('a_h', 'Blood Song', '2010') is None; assert not [x for x in lib.go() if x[2] == Y.SOURCE]


def test_changed_by_you_where_nothing_was_written(lib):   # the e-book's 2011 stood there already: no journal line of this rule
    blood(lib); lib.go(); lib.its['e_b'][1]['media']['metadata']['publishedYear'] = '2010'; assert A.imprint_year1107('e_b', 'Blood Song', '2010') is None
    lib.out.clear()
    for _ in range(3): E.imprint_pass1107(list(lib.its.values()), False, {}); assert not lib.out and A.YEAR_IMPRINT1107['e_b'].get('own') == '2010' == lib.year('e_b')
    lib.yr['e_b'] = {'v': 'right'}; (lib.tmp / 'ebook_content.json').write_text(json.dumps({'books': lib.yr})); E.imprint_pass1107(list(lib.its.values()), False, {}); assert A.YEAR_IMPRINT1107['e_b'].get('own') == '2010' and not lib.out


def test_a_waiting_file_keeps_the_decision_but_not_against_you_or_another_title(lib):
    blood(lib); lib.go(); lib.yr['e_b'] = {'v': 'right'}; lib.its['a_h'][1]['media']['metadata']['publishedYear'] = '2010'
    assert not [x for x in lib.go(2) if x[2] == Y.SOURCE] and not (A.YEAR_IMPRINT1107.get('a_h') or {}).get('y')
    lib.its['a_h'][1]['media']['metadata'].update(publishedYear='2012', title='Tower Lord'); lib.its['e_b'][1]['media']['metadata']['title'] = 'Tower Lord'
    assert not [x for x in lib.go(2) if x[2] == Y.SOURCE] and not [e for e in A.YEAR_IMPRINT1107.values() if e['y']]


def test_dry_run_plans_once_and_keeps_nothing(lib, monkeypatch):
    blood(lib); monkeypatch.setattr(A, 'DRY_RUN', True); st = {}; (lib.tmp / 'ebook_content.json').write_text(json.dumps({'books': lib.yr})); w_ = []; monkeypatch.setattr(A, 'abs_update', lambda *a, **k: w_.append(a) or True)
    for _ in range(3): E.imprint_pass1107(list(lib.its.values()), True, st)
    assert len(w_) == 1 and st == {'year_imprint': 1} and not (lib.tmp / Y.FILE).exists()


def test_wired():
    import brake, inspect
    s = inspect.getsource(A.abs_update); assert "'year_imprint1107'" in s and 'imprint_year1107(' in s and Y.SOURCE in brake.EVERY_RUN and Y.SOURCE in E.YEAR_OK_SOURCES
    for f in ('Dockerfile', '.github/workflows/docker.yml'): assert ' year_imprint.py ' in open(os.path.join(os.path.dirname(A.__file__), f)).read()
