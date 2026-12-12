"""F661A (corpus batch 16 part A, reviews review300_g15 / g16 / g17, code dfb2fdb): title and subtitle text rules - the brand_title660a
regression on a kind subtitle ('Lederstrumpf' + 'Der Romanzyklus'), a narrower marketing regex (real subtitles with 'Prepare for',
'Sensation', 'Heart-warming', 'Groundbreaking'), a wider bilingual blurb / credit / shop-line check, and new-book title fixes (author =
title without series, garbled catalogue heads, keyword / genre-tag brackets, trope taglines, own series + 'Buch N' at the end, full-width
colon, no letterless volume swap, no genre tagline left by a series-prefix cut, an unclosed bracket after the ' | ' split)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f661a_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402


def ser(name, q):
    return [{'name': name, 'sequence': q}]


def aud(name, q):
    return [{'name': name, 'part': q}]


def test_brand_title_kind_subtitle_not_promoted():
    bt = A.brand_title660a
    # B0FRS8YP5T (regression of F660A): a cycle / omnibus kind is no volume name
    assert bt('Lederstrumpf', 'Der Romanzyklus', aud('Lederstrumpf', '4'), ['James Fenimore Cooper']) is None
    for s in ('Die Trilogie', 'Die Gesamtausgabe', 'The Omnibus', 'Die Romanreihe', 'Der große Zyklus', 'The Complete Cycle'):
        assert bt('Lederstrumpf', s, aud('Lederstrumpf', '4'), ['X Y']) is None, s
    # real volume names stay promotable (test_f660a)
    assert bt('Temptation', 'The Aftermath', aud('Temptation', '2'), ['X Y']) == ('The Aftermath', None)
    assert bt('DAS NETZWERK', 'Dritter Teil: DER GEKOPPELTE', aud('Das Netzwerk', '3'), ['Marius Erdmann']) == ('DER GEKOPPELTE', None)


def test_brand_title_author_without_series():
    bt = A.brand_title660a
    assert bt('City Surf', 'Toronto: St. Lawrence Market Audio Walk', [], ['City Surf']) == ('Toronto: St. Lawrence Market Audio Walk', None)
    assert bt('St. Maximus the Confessor', 'The Ascetic Life, The Four Centuries on Charity', [], ['St. Maximus the Confessor']) \
        == ('The Ascetic Life, The Four Centuries on Charity', None)
    # the name is the title of a memoir / career collection / one-word author
    assert bt('Andy Rooney', '60 Years of Wisdom and Wit', [], ['Andy Rooney']) is None
    assert bt('Dolly Parton', 'My Life in Lyrics', [], ['Dolly Parton']) is None
    assert bt('Tina Turner', 'Die Autobiografie', [], ['Tina Turner']) is None
    assert bt('Kate Bush', 'Her Life and Music', [], ['Kate Bush']) is None
    assert bt('Konfuzius', 'Gespräche', [], ['Konfuzius']) is None
    assert bt('Frank Lloyd Wright', 'A Life', [], ['Ada Louise Huxtable']) is None  # another author: a biography


def test_marketing_narrowed():
    mk = S._MARKETING.search
    for s in ('9 Epic Ways to Prepare for Adulthood, Build Self-Confidence', 'The High Sensation Seeking Highly Sensitive Person',
              'Advice & Inspiration from YouTube Sensation Chelsea Crockett', 'The Heart-warming Tale of a Life-saving Friendship',
              "The Groundbreaking Story of the World's First Talking Dog", 'Sensational Stories of the Sea'):
        assert not mk(s), s
    for s in ('Prepare for the ride of your life', 'The TikTok sensation', 'The BookTok Sensation everyone is talking about',
              'A heart-warming festive romance', 'A Heart-warming Read', 'The groundbreaking new novel from the author of X',
              'The Sunday Times bestseller', 'Now a major Netflix series',
              'The epic fantasy sensation – prepare for a wickedly dark and twisted adventure',  # library: The Devils
              'A hilarious and heart-warming story of love, second chances and the importance of not taking life for granted',
              'A heartwarming story of love from MULTI-MILLION COPY SENSATION Jessica Redland for 2026'):
        assert mk(s), s
    csl = S.clean_series_label_subtitle
    assert csl('The Heart-warming Tale of a Life-saving Friendship', [], 'English') == 'The Heart-warming Tale of a Life-saving Friendship'
    assert A.new_book_subtitle("The Groundbreaking Story of the World's First Talking Dog", [], [], 'english', 'How Stella Learned to Talk') \
        == "The Groundbreaking Story of the World's First Talking Dog"


def test_blurb_lines_dropped():
    nb = lambda s, au, lang='english', t='X', fs=None, aser=None: A.new_book_subtitle(s, fs or [], aser or [], lang, t, authors=au)
    for s, au, lang in [('From the familiar and much-loved face on our television screens since the 1990s', ['Martin Clunes'], 'english'),
                        ('Translated and Narrated by Stanley Lombardo', ['Stanley Lombardo'], 'english'),
                        ('Translated from the German by Anthea Bell', ['X Y'], 'english'),
                        ('An emotional historical family saga from Fenella J Miller', ['Fenella J Miller'], 'english'),
                        ('A laugh-out-loud getaway romance full of sunshine from Leonie Mack', ['Leonie Mack'], 'english'),
                        ('A BRAND NEW heartwarming story of family secrets, sisterhood and second chances from Helen Rolfe', ['Helen Rolfe'], 'english'),
                        ('A BRAND NEW sweeping Cornish mystery of doomed love from Lauren Westwood', ['Lauren Westwood'], 'english'),
                        ('Practical Magic meets Bridgerton in this witchy historical romance from Darcy McGuire for 2026', ['Darcy McGuire'], 'english'),
                        ('A brilliantly subversive, darkly funny crime thriller, for fans of Katy Brent, CJ Skuse and Bella Mackie', ['Sarah Bonner'], 'english'),
                        ('Roman heroes Macro and Cato face a fight to the death in the 25th Eagles of the Empire novel!', ['Simon Scarrow'], 'english'),
                        ('Collect them all!', ['Matt Oldfield'], 'english'),
                        ('Sometimes, truth is stranger than fiction. Read to me book for the entire family to enjoy.', ['Steven Doornbos'], 'english'),
                        ('Read the EPIC Roman historical action-adventure of war, battle and a quest for hidden gold, BRAND NEW for 2026!', ['Adam Lofthouse'], 'english'),
                        ('Friendship can blossom in unexpected places...a heartwarming and uplifting staycation treat of a read!', ['Erin Green'], 'english'),
                        ('by Michael C. Stone (2007-05-03)', ['Michael C. Stone'], 'english'),
                        ('A Crime Novel', ['Penn Jillette'], 'english'),
                        ('A Mystery', ['Elsa Hart'], 'english'),
                        ('Die große Fortsetzung des Weltbestsellers »Die Firma«', ['John Grisham'], 'german'),
                        ('Roman - Nominiert für den SPIEGEL-Buchpreis 2026 - Der Autor von "Der Glaspalast" mit seinem neuen Gesellschaftsroman', ['Amitav Ghosh'], 'german'),
                        ('Ein Romantasy-Roman der Atlas-Six-Autorin', ['Olivie Blake'], 'german'),
                        ('Spannendes und witziges Vampirhörbuch ab 10 – ein Muss für Grusel- und Wednesday-Fans!', ['Emma Carroll'], 'german')]:
        assert nb(s, au, lang) == '', s


def test_real_subtitles_kept():
    nb = lambda s, au, lang='english', t='X': A.new_book_subtitle(s, [], [], lang, t, authors=au)
    for s, au in [('From Factory to Front Door', ['X Y']), ('Art and Decadence from Nefertiti to Emily Dickinson', ['Camille Paglia']),
                  ('My Secret Journey from the Streets to the Boardroom', ['X Y']), ("Notes from a Writer's Eden", ['X Y']),
                  ('A True Story from Nazi Germany', ['X Y']), ('The High Sensation Seeking Highly Sensitive Person', ['Tracy M. Cooper']),
                  ('Advice & Inspiration from YouTube Sensation Chelsea Crockett', ['Chelsea Crockett']),
                  ('9 Epic Ways to Prepare for Adulthood, Build Self-Confidence, Achieve Personal Growth', ['Journey Wells']),
                  ('A Psychological Thriller', ['X Y']), ('Stories from the Heart of Ireland', ['X Y']),
                  ('The Translator of Desires', ['X Y']), ('Die Fortsetzung der Geschichte', ['X Y'])]:
        assert nb(s, au) == s, s
    # the ' | ' split never leaves a bracket open
    assert S.shop_cut642('Broken Down Sentence by Sentence in Today’s Language from the KJV of the Bible (Breaking Down the Bible | A ... of the Bible '
                         'Books into Modern English, 31)', 'english') == 'Broken Down Sentence by Sentence in Today’s Language from the KJV of the Bible'


def test_title_tails():
    tc = A.title_edition_cut639
    assert tc('Sex in Marriage: Spice It Up and Make It Wild! (sex, adult, relationship counseling, sex guide, sex tips, sex positions)', 'english') \
        == 'Sex in Marriage: Spice It Up and Make It Wild!'
    assert tc("Alien Commander's Bride: Draconians (Dragon Shifter Scifi BBW BWWM Romance)", 'english') == "Alien Commander's Bride: Draconians"
    assert tc('Wage Slave to Archmage：An Isekai LitRPG Adventure (BOOK 5)', 'english') == 'Wage Slave to Archmage: An Isekai LitRPG Adventure (BOOK 5)'
    # real brackets stay: capitalised, fewer than 3 parts, a year
    for t in ('Love, Loss, and What We Ate (A Memoir)', 'The Book (and, or, not)', 'Rome (Ancient History)', 'Dune (Part One, Two)'):
        assert tc(t, 'english') == t, t


def test_garbled_and_glued_titles():
    assert A.garbled_title660a('010/Gute-Nacht-Geschichten Folge 19+20 - Jule und das Einhorn / Schatzsuche im Dschungel',
                               ser('Prinzessin Lillifee Gute-Nacht-Geschichten', '19 & 20')) == 'Jule und das Einhorn / Schatzsuche im Dschungel'
    # another number / other series words: no cut
    assert A.garbled_title660a('010/Gute-Nacht-Geschichten Folge 19+20 - Jule und das Einhorn', ser('Prinzessin Lillifee Gute-Nacht-Geschichten', '21 & 22')) is None
    assert A.garbled_title660a('010/Abenteuer Folge 19 - Jule', ser('Prinzessin Lillifee Gute-Nacht-Geschichten', '19')) is None
    assert A.own_tail661a('Schleier der Erinnerung, Macht der Fünf Buch 5', ser('Macht der Fünf', '5')) == 'Schleier der Erinnerung'
    assert A.own_tail661a('Schleier der Erinnerung, Macht der Fünf Buch 4', ser('Macht der Fünf', '5')) is None
    assert A.own_tail661a('Krieg und Frieden, Buch 5', ser('Macht der Fünf', '5')) is None
    tr = A.trope_tail661a
    assert tr('Apollo: Enemies to more, a woman who refuses to be rescued, and forced proximity from the savannas of Africa to a royal palace.') == 'Apollo'
    for t in ('Apollo: The Untold Story of the Mission', 'The Witcher: Blood of Elves', 'Love: A Fake Dating Story',
              'Leadership: Lessons from the Field, the Office, and the Home',
              'Manipulation: The Most Powerful Techniques to Influencing People, Persuasion, Mind Control, Reading People, NLP. How to Analyze People.'):
        assert tr(t) is None, t


def test_prefix_cut_keeps_genre_tagline_title():
    assert A.own_prefix_title574('Sick F*ck: Extreme Horror', ser('Sick F*ck', '1')) is None
    assert A.own_prefix_title574('Lockwood & Co.: The Hollow Boy', ser('Lockwood & Co.', '3')) == 'The Hollow Boy'


def test_corpus_review_guards():
    # a ' | ' line is judged part by part: the first part stays (fresh6 B0CP9Y3FNP, fresh5 B0C49S5Y2R)
    nb = lambda s, lang='german': A.new_book_subtitle(s, [], [], lang, 'X', authors=['X Y'])
    assert nb('Easy ans Ziel kommen ohne Selbstoptimierung | Der neue Anti-Ratgeber der SPIEGEL-Bestsellerautorin') == 'Easy ans Ziel kommen ohne Selbstoptimierung'
    assert nb('Schottische Highlands und große Gefühle | Die neue Reihe der SPIEGEL-Bestsellerautorin') == 'Schottische Highlands und große Gefühle'
    assert S._MARKETING.search('Die Thriller-Sensation aus Deutschland')
    # a genre-tag bracket after ':' is the title's tagline (F647 moves it), not cut away (fresh6 B0HPZ7FWMT)
    t = 'Shifter Wolves of Pleasant Valley: (Paranormal Small Town Shifter Romance)'
    assert A.title_edition_cut639(t, 'english') == t
    # the author's own testimonies: the name is the title (fresh6 335950304X)
    assert A.brand_title660a('Friedrich der Große', 'In Selbstzeugnissen und Anekdoten', [], ['Friedrich der Große']) is None
    # an article-led genre tagline is left to the tagline rules
    assert A.trope_tail661a('Crossing The Line: An MM Enemies To Lovers Romance') is None
    # a ' - ' line keeps its front when only a later part is a blurb (fresh3 B0CW9Z4BBG); a kids' age shop line goes (fresh15 B0GY98WQG1)
    assert S.shop_cut642('Roman - Große Gefühle treffen auf elektrisierende Spannung – der Auftakt der New-Adult-Suspense-Trilogie der '
                         'SPIEGEL-Bestsellerautorin!', 'german') == 'Große Gefühle treffen auf elektrisierende Spannung'
    assert S.shop_cut642('Spannendes und witziges Vampirhörbuch ab 10 – ein Muss für Grusel- und Wednesday-Fans!', 'german') == ''
