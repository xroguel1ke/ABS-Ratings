"""F1270 / F1271: the order of the volumes of a series as a second witness for the year of a book.

A year outside the order of its series proves nothing by itself: many series are numbered by story time (Chalion, Civil War Trilogy, Hainish Cycle, Ranger's Apprentice, Enchanted Forest). So a year moves only when
  1. it contradicts a volume whose own year is PROVEN (Wikidata, the imprint of its text, your own),
  2. another source - the book's imprint - names a year that fits between all volumes that count, and
  3. no strong source has the present year (Wikidata, the imprint), and
  4. the series is numbered in the order of publication: its proven volumes do not contradict each other, and at most half of its volumes stand on the wrong side of a proven one (review: a new volume 1 told before the others).
An empty year, or one that no source has (the reprint's from the file), takes Hardcover's first year when the neighbour volumes say the same. Measured 2026-12-24 against Wikidata's years: plan() and first_year().
No request, no file: ebook_meta.order_plan1270 brings the stored answers; what is decided is kept in year_imprint1107.json, abs_ratings.imprint_year1107 is the gate for all other steps."""
from collections import Counter
import year_imprint as YI

VERSION = 1   # of the rules: a decision of an older one is not kept without its evidence


def chain(rows):
    """{(series, language): {whole number: [rows]}}. rows: see plan()."""
    out = {}
    for r in rows:
        for s, q in r['nums']: out.setdefault((s, r['lang']), {}).setdefault(q, []).append(r)
    return out


def wrong_side(vols, q, y, now, among=None):
    """The volumes that stand on the wrong side of year y at number q: every edition of a lower number is later or of a higher one earlier. among: only these volumes count."""
    out = []
    for j, rs in vols.items():
        ys = [v for r in rs for v in now(r)]
        if j != q and ys and (among is None or j in among) and (min(ys) > y if j < q else max(ys) < y): out.append(j)
    return out


def near(vols, q, now):
    """(latest year of the nearest lower number, earliest year of the nearest higher one), None = there is none."""
    lo = max((j for j in vols if j < q and any(now(r) for r in vols[j])), default=None); hi = min((j for j in vols if j > q and any(now(r) for r in vols[j])), default=None)
    return (None if lo is None else min(v for r in vols[lo] for v in now(r))), (None if hi is None else max(v for r in vols[hi] for v in now(r)))


def page_years(r):
    """The years the imprint offers, the best first: the first printing when Open Library and the single most frequent year of Hardcover's editions (three or more) are the same ('The Final Day' © 2016, first printing
    2017: a book of January), then the year of the page (year_imprint.answer)."""
    yr = r['page'] or {}; a = YI.answer(yr); c = r['c']; out = []; U = {*yr.get('r', ()), *yr.get('e', ())}
    if not a: return out
    top = max(c.values(), default=0)
    if U and (u := min(U)) == a[0] + 1 and u in r['ol'] and c[u] == top >= 3 and list(c.values()).count(top) == 1: out.append(u)
    return out + [a[0]]


def first_year(r, lo, hi):
    """Hardcover's first year for a book without a proven one -> (year, why) or None. lo / hi: the years of the nearest volumes. Counted against Wikidata: between both volumes and as frequent as any other year: 33 of 38
    with one or two editions, 607 of 615 with more; two early editions and reprints from two years later on: 7 of 7; one early edition and no main year: 5 of 5; one or two editions in all, before 2005: 11 of 11
    (from 2005 on ebook_meta.hc_year827 does it)."""
    c = r['c']
    if not c or not r['hc'] or r['wd'] or r['tr']: return None
    y, n, top = min(c), sum(c.values()), max(c.values()); after = min((v for v in c if v > y), default=9999); page = YI.answer(r['page'] or {})
    # F1302 ('The Exiled Earthborn': editions 2013 twice and 2015 twice, volumes of 2012 and 2016 around it): Open Library's 2015 is the edition whose copyright line lies here, no word against the first one
    copy = {page[0]} if page and r['sure'] and page[1] not in ('first', 'print') and page[0] >= y + 2 and c[y] == top >= 2 and None not in (lo, hi) else set()
    if y not in r['hc'] or r['ol'] - {y} - copy or r['aud'] and y > r['aud']: return None
    if lo is not None and y < lo or hi is not None and y > hi: return None
    close = lo is not None and y - lo <= 2 or hi is not None and hi - y <= 2
    if r['ln'] and not (c[y] == 1 and close and after - y >= 2): return None   # of a light novel only the lone early edition, the original's
    if c[y] == top and lo is not None and hi is not None and (y < 2005 or c[y] > 1): return y, f"Hardcover's first year, between the volumes around it ({lo}-{hi})"
    if close and after - y >= 2 and c[y] >= 2 and top <= 2 * c[y]: return y, "Hardcover's first year, next to the neighbour volume; the others are reprints"
    if close and after - y >= 2 and n >= 4 and 2 * top <= n and not (page and page[0] != y): return y, "Hardcover's first year, next to the neighbour volume; the others are reprints"
    if n < 3 and (y < 2005 or r['orig']) and not r['ln']: return y, "Hardcover's only year, Wikidata has none"
    return None


def plan(rows):
    """{index of the row: (year, why)}. A row = one book with all its editions here: nums [(series, whole number)], lang, now {years its editions have}, page (years of the imprint, year_imprint.years), sure (its text is
    the book's), wd / ol / hc {years}, ey, aud (Audible's first release or 0), asked (Wikidata has answered), ln, tr (translated: the original may be older), orig (its author writes in the language of the book), gone (the present year came from an
    entry Wikidata no longer names for it), stated ((year, why) of year_source.decide for an empty one, else None), fixed (locked, yours, decided elsewhere: a witness only), known (the present year is proven elsewhere)."""
    for r in rows: r['c'] = Counter(int(v) for v in r['ey'] or () if str(v).isdigit() and 1450 <= int(v))
    out = {}; new = {}; at = {id(r): i for i, r in enumerate(rows)}; ch = chain(rows); now = lambda r: {new[id(r)]} if id(r) in new else r['now']
    def proven(r):
        n = now(r); a = YI.answer(r['page'] or {}) if r['sure'] else None
        return id(r) in new or len(n) == 1 and (r['known'] or bool(n & r['wd']) or bool(a) and a[0] in n)
    for _ in range(12):  # a year put right is a witness for the next volume
        was = len(new); P = {s: {j for j, rs in v.items() if all(proven(r) for r in rs if now(r)) and any(now(r) for r in rs)} for s, v in ch.items()}
        bad = {s: {j for j, rs in v.items() if j not in P[s] and any(wrong_side(v, j, y, now, P[s]) for r in rs for y in now(r))} for s, v in ch.items()}
        for s, v in ch.items():
            if bad[s] and (2 * len(bad[s]) > sum(1 for rs in v.values() if any(now(r) for r in rs)) or any(wrong_side(v, j, y, now, P[s]) for j in P[s] for r in v[j] for y in now(r))): bad[s] = set()
        for i, r in enumerate(rows):
            if id(r) in new or r['fixed'] or not r['asked']: continue
            S = [((s, r['lang']), q) for s, q in r['nums'] if len(ch[(s, r['lang'])]) >= 3]; ys = r['now']; got = None
            fits = lambda y: all(not wrong_side(ch[s], q, y, now, ch[s].keys() - bad[s] - {q}) for s, q in S)
            if ys and S and not r['wd'] and not r['known'] and any(q in bad[s] for s, q in S):
                a = YI.answer(r['page'] or {}) if r['page'] else None
                if a and a[0] not in ys:
                    for y in page_years(r):
                        if y not in ys and not (r['aud'] and y > r['aud']) and (y - min(ys) <= 10 or r['c'][y] > 2) and fits(y):  # a page of 2015 for a book of 1929 is a reprint's ('The Courts of the Morning')
                            got = (y, 'the imprint and the order of the series'); break
            if not ys and r['stated']: got = r['stated']
            if not got:
                said = r['wd'] | r['ol'] | r['hc'] | set(r['c']) | {int(v) for vs in (r['page'] or {}).values() if isinstance(vs, list) for v in vs} | ({r['aud']} if r['aud'] else set())
                if not ys or r['gone'] and S and any(q in bad[s] for s, q in S) or not ys & said and not r['known']:
                    lo, hi = near(ch[S[0][0]], S[0][1], now) if S else (None, None); f = first_year(r, lo, hi)
                    if f and fits(f[0]) and (not ys or r['gone'] or f[0] < min(ys) and (lo, hi) != (None, None)): got = f
            if got: new[id(r)] = got[0]; out[at[id(r)]] = got
        if len(new) == was: break
    return out
