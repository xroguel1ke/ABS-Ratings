"""F940 - F943: a description is tidied in build_description (every write of a text), nothing of the book is lost."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
PLOT = 'A young thief steals a crown from the king of the mountain and has to flee across the sea with the one man who wants him dead. '


def T(d):
    n = A.build_description(d, {}, {})
    assert A.build_description(n, {}, {}) == n, 'not idempotent'
    return n


def test_f940_escaped_tags():
    assert T('<p>&lt;p&gt;An undercover quest.&lt;/p&gt; &lt;p&gt;A &lt;i&gt;noble&lt;/i&gt; disguise.&lt;/p&gt;</p>') == '<p>An undercover quest.</p> <p>A <i>noble</i> disguise.</p>'
    assert 'SOURCE' not in T('<p>A new high concept murder mystery for everybody. &lt;a href="https://x.y/z"&gt;SOURCE&lt;/a&gt;</p>')
    hc = {'id': 1, 'title': 'X', 'description': '<p>' + PLOT + 'It is the best of all the books and the crown is not what it seems to be.</p>'}
    old, A.hc_sure_match = A.hc_sure_match, lambda *a: True
    try: assert '&lt;' not in A.hc_description_ok(hc, 'X', 'English')  # escaped a second time on the way in
    finally: A.hc_sure_match = old


def test_f940_real_signs_stay():
    for d in ('Innkeeper &lt;3 and organic&gt; food, 5 &lt; 7', '&gt;&gt;Etwas Neues&lt;&lt; sagte er'): assert T(d) == d


def test_f941_open_library():
    d = PLOT + '([source][1]) ---------- Also contained in: - [Four Past Midnight][2] [1]: https://a.b/c [2]: https://d.e/f'
    assert A._plain_text(T(d)) == PLOT.strip()
    assert T('He ran. --- Volume 1 of the [Otherland series](https://openlibrary.org/works/OL1W/)') == 'He ran.<br><br>Volume 1 of the Otherland series'


@pytest.mark.parametrize('d,want', [
    ('The epic Sword of Truth**In the aftermath of the murder he ran.', 'The epic Sword of Truth<br><br>In the aftermath of the murder he ran.'),
    ('‘An honour to read.’ ***** ‘Brilliant.’', '‘An honour to read.’ ★★★★★ ‘Brilliant.’'),
    ('“Great.” –_The New York Times_ and more of it', '“Great.” –The New York Times and more of it'),
    ('EDITORIAL REVIEW: This is the story of a horse and his boy.', 'This is the story of a horse and his boy.'),
    ('"It ends well for all of them in the end."--BOOK JACKET.', '"It ends well for all of them in the end."'),
    ('Steinbeckâ€™s tough yet charming portrait of the people', 'Steinbeck’s tough yet charming portrait of the people'),
    ('Richard Feynman \ufffd a genius \ufffd and Feynman\ufffds curiosity for the world', 'Richard Feynman – a genius – and Feynman’s curiosity for the world')])
def test_f941_f943_marks(d, want): assert T(d) == want


@pytest.mark.parametrize('d', [
    'This book is a f***ing riot and S**T happens to everybody in it.', 'The price is 5 * 3 = 15 coins* and no more than that. *as of 2020', 'Write to snake_case_name or me_too@x_y.com, see @some_user for all of it',
    'He waited -- and waited --- until the end of the day came for him', 'Jos\ufffd is not repaired by a guess', 'âme and Ã and Â stay as they are in this text', 'Summary judgement is the title of the first chapter'])
def test_f941_real_text_stays(d): assert T(d) == d


def test_f942_shop_page():
    press = 'From Publishers WeeklyMurders on the grounds of a monastery make the readers wonder. Copyright 2003 Reed Business Information, Inc. '
    assert A._plain_text(T(PLOT + press)) == PLOT.strip()  # the blurb in front stays alone
    assert A._plain_text(T('Review"Wonderfully fresh and funny." —GuardianProduct Description' + PLOT + PLOT + 'About the AuthorJohn Doe lives in Kent.')) == (PLOT + PLOT).strip()
    only = A._plain_text(T(press + 'From Library JournalWhen his commissioner is murdered he sends his sharpest lawyer to investigate the matter.'))
    assert only.startswith('Murders on') and 'Reed Business' not in only and 'From Library Journal: When his' in only  # no blurb: the reviews stay, readable
    assert T('About the Author') == 'About the Author'


@pytest.mark.parametrize('d', [
    PLOT + '“A triumph.” —From Booklist', PLOT + '"Smart and dark." - Kirkus Reviews A Los Angeles Times bestseller', '<p>' + PLOT + '</p><p>About the Author Rick Riordan has written many books.</p>',
    PLOT + 'About the author: John Doe lives in Kent.', PLOT + 'He writes a Review of the play and gets it wrong.', 'From the moment she saw him she knew. ' + PLOT])
def test_f942_no_shop_page(d): assert A._plain_text(T(d)) == A._plain_text(d)


def test_locked_text_and_rating_block_stay():
    d = '&lt;p&gt;' + PLOT + '&lt;/p&gt; ***** EDITORIAL REVIEW'
    assert A._plain_text(A.build_description(d, {}, {}, tidy=False)) == A._plain_text(d)


def test_f941_star_lines_and_lists():
    """'A Little Hatred': one star of the row stayed ('* <br><br>On the battlefields'); '1491': a list of star lines keeps its bullets."""
    assert T('He is back.<br /><br />* * * * *<br /><br />On the battlefields of the North.') == 'He is back.<br><br>On the battlefields of the North.' and '*' not in T('<b>* * * Pre-order the new book of the author</b> right now, it is good.')
    assert T('Among them:<br>* In 1491 there were more people.<br>* The cities had water.<br>*Witty: full of humor') == 'Among them:<br>• In 1491 there were more people.<br>• The cities had water.<br>• Witty: full of humor'


def test_f942_short_blurb_keeps_the_first_trade_review():
    """'UR': the blurb only says who the author is, the review tells the story; its sentences about the recording, the reviews behind it and the repeated blurb go."""
    blurb = 'Since his first novel was published in 1974, Stephen King has stretched the boundaries of the storyteller and nobody else can do what he does.'
    plot = 'Wesley Smith buys a reader to keep his mind off his recent nasty breakup, but he finds that his version is no ordinary device. It reveals the future and all the works his favorite authors have written in other worlds. When it tells of terrible events, he must decide if he should interfere.'
    d = f"{blurb} Amazon.com Review{blurb} From Publishers Weekly{plot} While listeners can easily follow the narration, the voice lacks energy. (Feb.) From Booklist{plot}"
    assert T(d) == f'{blurb}<br><br>From Publishers Weekly: {plot}' and T(T(d)) == T(d)
    assert T(f'{(blurb + " ") * 5}From Publishers Weekly{plot}') == ((blurb + ' ') * 5).strip()


def test_f940_very_long_text_is_left_alone():
    import time
    t = time.time(); d = '<br> * - ' * 9000; T(d); assert A.tidy940(d) == d and not A.fault942(d); assert time.time() - t < 5
