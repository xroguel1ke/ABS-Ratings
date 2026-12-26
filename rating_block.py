"""F1620 (user 2026-12-25: 'the ratings at the END of every description'): everything about WHERE the rating block stands, in one place. Pure text, no imports of the tool: abs_ratings, abs_series, ebook_meta
and the web UI read the block with the same pattern.
A block: its head line, then only lines of the sources ('Audible (120):' and icon lines), then the closing line. Because every line is recognised, a block whose closing line was taken off by hand is still found (and
gets it back), and a line of dashes or the word 'Ratings' in the book's own text never take the description with them."""
import html, re

RULE = '─' * 3
END = '─' * 15  # the closing line
_BR, _GAP = r'<br\s*/?>', r'(?:\s|<br\s*/?>)'
_LINE = r'(?:(?:(?:Audible|Goodreads|Hardcover|Apple Books|GraphicAudio) \(|(?:<a\b[^>]*>\s*)?(?:🏆|🎙️|🎙|📖)(?:\s*</a>)?)[^<\n]*|[^<\n]{0,40}(?:\d(?:\.\d)? / 5\b[^<\n]*|\d\.\d)(?=\s*<br))'  # the last: a rating line without its icon
_CLOSE = rf'{_BR}\s*(?:⭐|─{{3,}})(?=\s*(?:<|$))'
RE_BLOCK = re.compile(rf'(?:{_BR}\s*)*(?:⭐|─{{3,}})\s*(?:Ratings|Bewertungen)\b[^<\n]*(?:(?:{_BR}\s*{_LINE})+(?:{_CLOSE})?|{_CLOSE}){_GAP}*')  # top or bottom, EN or DE head, also the old '⭐' frame
RE_HEAD = re.compile(rf'(?:^|>)\s*(?:⭐|─{{3,}})\s*(?:Ratings|Bewertungen) &(?:amp;)? Infos\b')
RE_CLOSED = re.compile(rf'\s*{_CLOSE}\s*$')
_TAIL = re.compile(r'(?:\s|&nbsp;|<[^<>]*>)*$')


def filled(html):
    """Is there any text (not only tags, blanks and line breaks)?"""
    return bool(re.sub(r'\s|&nbsp;|<[^<>]*>', '', html or ''))


def cut(desc):
    """(text before the block, the block without the line breaks around it, text behind it), or None."""
    m = RE_BLOCK.search(desc or '')
    if not m: return None
    b, a = desc[:m.start()], desc[m.end():]
    if (p := re.search(r'(?i)<p>\s*$', b)) and (q := re.match(r'(?i)\s*</p>', a)): b, a = b[:p.start()], a[q.end():]  # ABS's editor puts the block into a paragraph of its own: that goes with it
    return b, re.sub(rf'^{_GAP}+|{_GAP}+$', '', m.group(0)), a


def side(desc):
    """'top' / 'bottom', None: no block, or no text beside it."""
    c = cut(desc); b, a = (filled(c[0]), filled(c[2])) if c else (0, 0)
    return 'bottom' if b else 'top' if a else None


def without(desc):
    """The text without its block(s), letter for letter; text on both sides of the block stays two paragraphs."""
    c = cut(desc)
    if not c: return desc or ''
    b, _, a = c
    return RE_BLOCK.sub('', b + (_breaks(b) if filled(b) and filled(a) else '') + a)


def _breaks(text, br='<br>'):
    """The line breaks that make ONE empty line behind this text. ABS keeps only p, ol, ul, li, a, b, i, em, strong, del, br: a </p> / </ul> ends the line itself, a </div> is gone after the save."""
    tail = _TAIL.search(text).group(0); m = re.search(r'(?i)</(?:p|ul|ol)>', tail); n = lambda t: len(re.findall(rf'(?i){_BR}', t))
    if not m: return br * max(0, 2 - n(tail))
    return br * (max(0, n(tail[:m.start()]) - 1) + n(tail[m.end():]) + len(re.findall(r'(?i)<p>(?:\s|&nbsp;)*(?:\xa0|&nbsp;)', tail[m.end():])) < 1)  # '<br><br></p>' shows an empty line already


def _closed(text):
    """Tags left open are closed, else ABS closes them BEHIND the block (the block bold, or inside the last paragraph)."""
    st = []
    for m in re.finditer(r'(?i)<(/?)(p|ol|ul|li|a|strong|em|del|b|i)\b[^<>]*>', text):
        t = m.group(2).lower()
        if not m.group(1):
            if t == 'p' and 'p' in st: del st[st.index('p'):]  # a new paragraph ends the one before
            st.append(t)
        elif t in st: del st[len(st) - 1 - st[::-1].index(t):]
    return text + ''.join(f'</{t}>' for t in reversed(st))


def join(text, block, pos):
    """Text and block at 'top' / 'bottom', the block with its closing line. No block: the text alone."""
    text = text or ''
    if not block: return text
    br = '<br />' if '<br />' in block else '<br>'
    if not RE_CLOSED.search(block): block += br + END
    if pos != 'bottom': return block + br + re.sub(rf'^{_GAP}+', '', text)
    text = _closed(re.sub(rf'^{_GAP}+|{_GAP}+$', '', text)) if filled(text) else ''
    return text + (_breaks(text, br) if text else '') + block


def same(a, b):
    """Two descriptions with one block at the end that differ only in the line breaks (or the paragraph) between text and block: nobody rewrites a book for that."""
    if side(a) != 'bottom' or side(b) != 'bottom': return False
    f = lambda d: [re.sub(rf'(?i){_BR}', '<br>', html.unescape(re.sub(rf'^{_GAP}+|{_GAP}+$', '', x))) for x in cut(d)]
    return f(a) == f(b)


def move(desc, pos):
    """-> (the description with its block at pos, '') or (None, why not): 'right' it stands there, 'none' no block, 'two' blocks, 'damaged': no closing line in front of a text, or a head whose lines cannot be read."""
    n = len(RE_BLOCK.findall(desc or ''))
    if n != 1 or RE_HEAD.search(RE_BLOCK.sub('', desc)): return None, 'two' if n > 1 else 'damaged' if RE_HEAD.search(desc or '') else 'none'
    b, block, a = cut(desc)
    if not re.search(_LINE, block) or not RE_CLOSED.search(block) and not filled(b) and filled(a): return None, 'damaged'
    if RE_CLOSED.search(block) and not filled(a if pos == 'bottom' else b): return None, 'right'
    return join(without(desc), block, pos), ''
