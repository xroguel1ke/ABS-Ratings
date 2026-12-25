"""F2050 - F2055 (import 2026-12-25 'Rule of Wolves': the text began with an outdated 'The Grishaverse will be coming to Netflix soon ...'): announcements at either end of a description, both kinds, both languages."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A

TEXT = 'Mara knows that her mother is unusual. There are no doors in their house, and nobody may visit. When both move into the manor of a wealthy squire, she has to decide. Whom does she want to save, and what is she ready to give for it when nobody else in the whole village believes a single word of what she says about the house?'
YES = ['The Grishaverse will be coming to Netflix soon with Shadow and Bone, an original series!', 'Now a Peacock series adaptation starring Oscar winner Eddie Redmayne', 'SOON TO BE A MAJOR MOTION PICTURE STARRING JAKE GYLLENHAAL, JOHN C. REILLY AND JOAQUIN PHOENIX',
       "Don't Miss the Original Series Tom Clancy's Jack Ryan Starring John Krasinski!", 'Watch Silo , the Apple TV+ series based on the bestselling Silo Saga!', 'Season 2 of Good Omens coming soon!', 'The book that inspired the major motion picture Mandela: Long Walk to Freedom .',
       "A new era of Hogwarts begins. The HBO Original Series Harry Potter and the Philosopher's Stone is coming this Christmas to HBO Max.", 'Jetzt als Serie bei Netflix!', 'Das Buch zum Film mit Jeremy Irons', 'Eragon – Verfilmung mit Jeremy Irons und John Malkovich.', 'Jetzt im Kino!',
       'Preorder the hotly anticipated sequel, Empire of the Damned, now.', 'Grab your copy today!', "And don't miss The Fates Divide , Veronica Roth's powerful sequel to the bestselling Carve the Mark !", 'Jetzt vorbestellen!', "Sign up for the author's newsletter at www.example.com/news",
       'The fifth volume of the hit LitRPG fantasy series—with more than a million views on Royal Road—now available on Kindle, Kindle Unlimited, and Audible!', '#1 New York Times Bestseller and #1 International Bestseller • Now a Peacock Original Series starring Harvey Keitel and Melanie Lynskey',
       'NATIONAL BESTSELLER', 'The New York Times and USA Today best-selling series', '300,000 copies sold worldwide', 'WINNER OF THE BAFTA FOR OUTSTANDING BRITISH FILM', 'Der SPIEGEL-Bestseller', "Don't miss Magpie Murders on PBS's MASTERPIECE Mystery!", 'The inspiration for the major motion picture A Haunting in Venice, directed by and starring Kenneth Branagh, coming in 2023!',
       'New York Times Notable Book of 2016', 'A New York Times "Ten Best Books of the Year"', "Perfect for fans of J.R.R. Tolkien’s Lord of the Rings, T.H. White’s The Sword in the Stone, and George R. R. Martin’s Game of Thrones/A Song of Ice and Fire series.", "It's Perfect for fans of Arcane Ascension, Red Rising, and Will of the Many!", 'Perfect for fans of mystery, crime fiction, and timeless whodunits.', 'Für Fans von Tad Williams und Markus Heitz',
       'Includes a sneak peek—in both PDF and audio—of Edge of the Woods, book one of The Lost Edge series', 'Mit einer Leseprobe aus dem zweiten Band']
NO = ['The basis for the film starring Academy Award nominee Will Smith, I Am Legend is a classic of horror and suspense.', "Now a major motion picture, Stephen King's novel of a girl with a gift.", 'Winner of the Pulitzer Prize and a New York Times Bestseller, a landmark biography of George Washington.',
      'New York Times Bestseller: A rogue terrorist in Northern Ireland prepares to assassinate the pope in this thriller from the author of Rain on the Dead .', 'A DANGEROUS PRIZE', 'A TOURNAMENT. A PRIZE. ONE WINNER.', 'For all fans of The Hunger Games - an epic YA dystopian romantic thriller',
      'Perfect for fans of A Game of Thrones , The Stormlight Archives, and The Fatemarked Epic, Endfall concludes a 5,000+-page epic fantasy adventure for the ages. Start your journey today!', 'For fans of Tolkien and Redwall, the Ranger delivers fantasy-adventure thrills.',
      'Includes an exclusive excerpt of an original song written by Peter Orullian and performed by Luke Daniels!', 'BONUS AUDIO: Includes an exclusive introduction written and read by author Jack Campbell.', 'Includes bonus story The Fall .', 'This edition includes a new foreword by the author.', "Don't miss the start of this Isekai LitRPG adventure about a young man with a second chance.",
      "Don't miss the new novel in the award-winning cozy fantasy mystery series.", 'Soon the two sides will clash in the Challenge of Donnyton.', 'The Netflix founder Reed Hastings lost his job.', 'Read by Hugh Fraser', '"A horror story for all midnights." — The Boston Globe', 'HE DISAPPEARED. NOW HE IS BACK.',
      'Now a major Netflix film starring Alicia Vikander and Riley Keough, a haunting psychological thriller set in Tokyo probing deep into the mind of a murder suspect', 'For fans of Tom Clancy and Lee Child, a heart-pumping thriller of betrayal, revenge, and conspiracy by Steven Konkoly.',
      'For fans of Caitlin Doughty, Mary Roach, and CSI shows, a renowned forensic scientist on death and mortality.', 'Das Buch zur ARD-Eventserie DAVOS 1917: Der Erste Weltkrieg verwüstet Europa.', 'Brought to you by Penguin Flo is sick of Tokyo.',
      "One of The Economist's 2011 Books of the Year THE TRUE BUT UNLIKELY STORIES OF LIVES DEVOTED―ABSURDLY!", 'Over 70 million records sold worldwide.', 'With over 1.15 million copies sold, Peter Clines returns with a smart and propulsive novel of action and horror.', 'Der Film ihres Lebens ist gerissen.', 'Jetzt muss Mara sich entscheiden.', 'Named One of the 50 Best Thriller Books of the 21st Century by', 'Watch out for the man in the movie house.', 'A brand-new, haunting thriller from Freida McFadden!',
      # review: what is no announcement of another book / a film, and the excerpt with a reader of its own (Inkheart)
      'The hit series Seinfeld, from pilot to finale', 'The major motion picture that changed America: Jaws', 'See the world of Disney', 'Watch the birdie on Sky', "Don't miss the other side of the moon", "And don't miss her chance at love",
      'The making of the major motion picture Jaws.', 'Includes an excerpt of the diary of Anne Frank', 'With an excerpt from the letters of Lincoln', 'Includes an excerpt from Inkspell, the sequel to Inkheart, read by Brendan Fraser.', 'Der Film zum Buch',
      'Now a major motion picture about the U.S. Navy', 'Named by Dr. Smith the best book of the year']
# decision 2026-12-25: a literary award is information, no advertising
AWARD = ['Winner of the Hugo, Nebula, and Arthur C. Clarke Awards', 'Audie Award, History/Biography, 2016', "WINNER OF THE PULITZER PRIZE • WINNER OF THE WOMEN'S PRIZE FOR FICTION", 'A Goodreads Choice Award finalist.', '2022 MYSTERY AUDIE AWARD WINNER!', 'Man Booker Prize, Fiction, 2002',
         'Shortlisted for the 2018 Royal Society Investment Science Book Prize', 'Nominee, Audie Awards - Audiobook of the Year, 2018', 'Earphones Award Winner ( AudioFile Magazine )', 'WINNER of the EDGAR AWARD for BEST NOVEL and #1 NEW YORK TIMES BESTSELLER!', 'NATIONAL BESTSELLER • WINNER OF THE PULITZER PRIZE',
         'A New York Times Notable Book • Longlisted for the Man Booker Prize • 300,000 copies sold']


@pytest.mark.parametrize('s', YES)
def test_goes_at_both_ends(s):
    for d in (f'<p>{s}</p><p>{TEXT}</p>', f'<p><b>{s}</b></p> <p>{TEXT}</p>', f'<p>{TEXT}</p><p>{s}</p>', f'<p>{TEXT}</p> <p> <strong>{s}</strong> </p>', f'<p><b>{s}</b> {TEXT}</p>'):
        t = A.desc_tidy940(d); assert t == f'<p>{TEXT}</p>' and A.desc_tidy940(t) == t
    assert A.desc_tidy940(f'{s}<br><br>{TEXT}') == TEXT == A.desc_tidy940(f'{TEXT}<br><br>{s}')
    for d in (f'<p>{TEXT}</p><p>{s}</p><p>{TEXT}</p>', f'<p>{s}</p><p>Too short.</p>', f'<p>{s}</p>'): assert A.strip_promo_tail(A.strip_promo_lead(d)) == d  # in the middle; nothing would be left


@pytest.mark.parametrize('s', NO)
def test_stays(s):
    for d in (f'<p>{s}</p><p>{TEXT}</p>', f'<p>{TEXT}</p><p>{s}</p>', f'<p><b>{s}</b> {TEXT}</p>'): assert A.strip_promo_tail(A.strip_promo_lead(d)) == d


@pytest.mark.parametrize('s', AWARD)
def test_an_award_stays_and_the_lines_around_it_go(s):
    test_stays(s)
    d = f'<p>NATIONAL BESTSELLER</p><p><b>{s}</b></p><p>300,000 copies sold</p><p>{TEXT}</p>'; t = A.desc_tidy940(d)
    assert t == f'<p><b>{s}</b></p><p>{TEXT}</p>' and A.desc_tidy940(t) == t
    assert A.strip_promo_lead(f'<p><b>{s}</b><br />Now an MGM+ Original Series!<br />{TEXT}</p>') == f'<p><b>{s}</b><br />{TEXT}</p>'


def test_award_and_bestseller_in_one_line_in_two_bold_parts():
    d = f'<p><b>NATIONAL BESTSELLER</b> • <b>WINNER OF THE PULITZER PRIZE</b></p><p>{TEXT}</p>'; assert A.desc_tidy940(d) == d


def test_a_text_set_by_hand_and_a_locked_one_stay(monkeypatch):
    import test_f944_description_source as W
    d = f'<p>NATIONAL BESTSELLER</p><p>{TEXT}</p>'; new = lambda **x: W.World(monkeypatch, [('h', 'HB', 'F', 'Mara', d, x)])
    w = new(); w.run(); assert w.writes == [('h', 'desc_tidy940')] and w['h'] == f'<p>{TEXT}</p>'; w.run(); assert len(w.writes) == 1
    w = new(); monkeypatch.setattr(A, 'MANUAL_FIELDS', {'HB_h': {'description': 1}}); w.run(); assert not w.writes and w['h'] == d
    w = new(); monkeypatch.setattr(A, 'undone_before', lambda k, f, v: f == 'description'); w.run(); assert not w.writes  # our cut was taken back (journal)
    monkeypatch.undo()
    for tag in ('lock_description', 'lock_all', 'lock_metadata'): w = new(tags=[tag]); w.run(); assert not w.writes


def test_the_source_text_does_not_bring_it_back():
    """Audible's summary and the text that stands here are compared behind the same rule: no write in the next run, none back."""
    d = f'<p><b>NATIONAL BESTSELLER</b></p><p>{TEXT}</p><p>Grab your copy today!</p>'; here = A.build_description(d, {}, {})
    assert here == f'<p>{TEXT}</p>' and A._sum_norm(A.desc_tidy940(A.strip_promo_lead(d))) == A._sum_norm(here) and A.build_description(here, {}, {}) == here


def test_the_case_and_the_html():
    d = ('<p><b>The Grishaverse will be coming to Netflix soon with </b><b><i>Shadow and Bone</i></b><b>, an original series! </b></p> <p><b>The wolves are circling, and a young king will face his greatest challenge in the explosive finale of the '
         f'instant number-one <i>New York Times</i> best-selling King of Scars Duology.</b></p> <p>{TEXT}</p>')
    assert A.desc_tidy940(d).startswith('<p><b>The wolves are circling')
    d = f'<p>{TEXT}</p> <p><b>Book 7 of the hit series with nearly 30 Million views on Royal Road. Grab your</b><b><i> </i></b><b>copy today!</b></p>'
    assert A.desc_tidy940(d) == f'<p>{TEXT}</p> <p><b>Book 7 of the hit series with nearly 30 Million views on Royal Road.</b></p>'
    assert A.desc_tidy940(f'<p><b>Read by Hugh Fraser</b></p><p><b>Now an Amazon Prime original limited series!</b></p><p>{TEXT}</p>') == f'<p><b>Read by Hugh Fraser</b></p><p>{TEXT}</p>'


def test_what_stays_begins_with_a_sentence():
    for d in (f'<p><b>Now a major motion picture</b>, the story of a girl. {TEXT}</p>', f'<p><b>National Bestseller</b> and a wonder: {TEXT}</p>'): assert A.strip_promo_lead(d) == d


def test_the_rating_block_and_a_locked_text():
    block = {'Goodreads': '⭐ 4.10 / 5 (1,234) - Goodreads'}; d = f'<p>NATIONAL BESTSELLER</p><p>{TEXT}</p>'
    a, b = A.build_description(d, {}, block), A.build_description(f'<p>{TEXT}</p>', {}, block)
    assert a == b and '4.10' in a and 'NATIONAL' in A.build_description(d, {}, block, tidy=False)


def test_a_line_of_an_open_paragraph_and_an_empty_paragraph_behind():
    assert A.strip_promo_lead(f'<p><b>Soon to be adapted into major motion picture!</b><br /><b><br />The first book.</b> {TEXT}</p>') == f'<p><b><br />The first book.</b> {TEXT}</p>'
    d = A.build_description(f'<p><b>NATIONAL BESTSELLER</b></p> <p></p> <p>{TEXT}</p>', {}, {}); assert d == f'<p>{TEXT}</p>'
    assert A.strip_promo_lead(f'<p><b>NATIONAL BESTSELLER</b> • “Captivating.” {TEXT}</p>') == f'<p>“Captivating.” {TEXT}</p>'


def test_text_outside_the_bold_print_is_a_sentence_of_its_own():
    more = 'Past the rusted gates and untrimmed hedges, Hill House broods and waits.'; d = f'<p><b>Now a hit Netflix miniseries starring Carla Gugino</b> {more}</p><p>{TEXT}</p>'
    assert A.strip_promo_lead(d) == f'<p>{more}</p><p>{TEXT}</p>'
