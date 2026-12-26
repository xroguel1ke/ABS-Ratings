"""F2457-F2459 (live sample 2, 2026-12-26): which genre stands first, and what a universe is.
  - 'Literary Fiction' (Audible files half of all fantasy there, too) or 'Thriller' in front of Epic or Urban Fantasy, LitRPG, Military Science Fiction or Space Opera goes behind those; only the order changes. It stays in front when
    Hardcover's readers name it at least as often as the fantasy / science fiction of the book (only 'Cloud Atlas'; 'The Fifth Season' has 18 votes for Fantasy and none for Literary Fiction, 'Hyperion' 23 for Science Fiction).
  - Warhammer 40,000 is Science Fiction: 'For the Emperor' stood as 'Fantasy' alone. 'Science Fiction' comes in as the first genre; 'Fantasy' may stay beside it.
One place for both libraries: abs_series.normalize_genres, rebuild_genres (without the votes) and ebook_meta.genre_pass985."""
import re

LATER = ('literaryfiction', 'thriller')
STRONG = frozenset({'epicfantasy', 'litrpg', 'militarysciencefiction', 'spaceopera', 'urbanfantasy'})  # F2502: 'Magic Strikes' (Kate Daniels)
KIND = STRONG | {'fantasy', 'sciencefiction'}
RE_40K = re.compile(r'(?i)\bwarhammer 40[., ]?(?:000|k)\b|\bhorus heresy\b')


def readers_first(votes, g):
    """Hardcover's readers name genre key g at least as often as every fantasy / science fiction one."""
    from abs_series import canonical_genre, genre_key
    n = {}
    for v in votes or ():
        if not isinstance(v, (list, tuple)) or len(v) < 2: continue
        try: c = int(v[1] or 0)
        except (TypeError, ValueError): continue
        k = genre_key(canonical_genre(str(v[0] or '')) or str(v[0] or '')); n[k] = max(n.get(k, 0), c)
    return n.get(g, 0) >= 3 and n[g] >= max([c for k, c in n.items() if k in KIND or 'fantasy' in k or 'sciencefiction' in k] or [0])


def order(genres, votes=None):
    """The same genres; 'Literary Fiction' / 'Thriller' in front goes behind the fantasy / science fiction ones."""
    from abs_series import genre_key
    out = list(genres or ()); ks = [genre_key(g) if isinstance(g, str) else '' for g in out]; n = next((i for i, k in enumerate(ks) if k not in LATER), len(ks))
    if not n or not STRONG & set(ks) or readers_first(votes, ks[0]): return out
    at = max(i for i, k in enumerate(ks) if k in KIND); return out[n:at + 1] + out[:n] + out[at + 1:]


def universe(genres, names, most=6):
    """'Science Fiction' for a book of Warhammer 40,000. names: its series, title and subtitle."""
    from abs_series import genre_key, HINT_KEYS, MAIN_GENRES, AUDIENCE_GENRES
    g = list(genres or ())
    if not g or not any(RE_40K.search(str(n or '')) for n in names or ()) or any(genre_key(x) == 'sciencefiction' for x in g if isinstance(x, str)): return g
    while most and len(g) >= most: g.pop(next((i for i in range(len(g) - 1, -1, -1) if genre_key(str(g[i])) not in {*HINT_KEYS, *MAIN_GENRES, *AUDIENCE_GENRES}), len(g) - 1))
    return ['Science Fiction', *g]


def names_of(r):
    """The names of one book of the series task."""
    return [r.get('title'), r.get('subtitle'), *((s.get('name') if isinstance(s, dict) else s) for s in r.get('series') or ())]


def tidy(genres, names=(), votes=None, most=6): return order(universe(genres, names, most), votes)
