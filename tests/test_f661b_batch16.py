"""F661B (corpus batch 16 part B, reviews review300_g15 / g16 / g17 - 900 fresh imports): the F660B pre-filled-subtitle drop only for
label reasons (not for ad / blurb words), own series labels with kind words / word numbers / junk series-name brackets / a tagline series
name, 'Staffel II' and '2 (Dramatized Adaptation)' sequences, the series kept after a series-prefix title cut, role / placeholder / junk
credits, and genres: a fiction format shelf on how-to / course / philosophy books, one fiction ladder on a memoir / true story, the
summary-backed and 'Medical' fiction rescue, adult fiction roots against one children's ladder."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f661b_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402


def ser(name, q):
    return [{'name': name, 'sequence': q}]


def aud(*xs):
    return [{'name': n, 'part': q} for n, q in xs]


def test_prefilled_drop_not_for_ads():
    # B07VB5V7QK / 0008353514: new_book_subtitle drops these for the old _MARKETING words - no label reason, the file tag stays
    # merged with F661A: _MARKETING no longer matches these real subtitles at all, so they are no ad line and stay
    assert not A.ad_line661('The High Sensation Seeking Highly Sensitive Person')
    assert not A.ad_line661('The Heart-warming Tale of a Life-saving Friendship')
    for s in ('Hanni und Nanni Klassiker 7 (1974)', "The Women's Murder Club", 'A Novel', 'Book 3'):
        assert not A.ad_line661(s), s


def test_label_forms():
    nbs = A.new_book_subtitle
    # word number + '(12 book series)' in Audible's series name (g16 #69)
    assert nbs('Beasts of the Kindred, Book Eleven', ser('Beasts of the Kindred (12 book series)', '11'),
               aud(('Beasts of the Kindred (12 book series)', '11'), ('Kindred Tales', '60')), 'English', 'Kidnapped by the Beast') == ''
    assert S.strip_series_format('Beasts of the Kindred (12 book series)') == 'Beasts of the Kindred'
    assert A.word_num661('Beasts of the Kindred, Book Eleven') == 'Beasts of the Kindred, Book 11'
    assert A.ser_clean661('Jack Reacher (abridged)') == 'Jack Reacher' and A.ser_clean661('Riftwar Cycle [Chronological Order]') == 'Riftwar Cycle'
    # own series + kind words + own number (g16 #154); another number / a ':' volume subtitle stays
    assert nbs('Sookie Stackhouse Southern Vampire Mystery #11', ser('Sookie Stackhouse', '11'), aud(('Sookie Stackhouse', '11')), 'English', 'Dead Reckoning') == ''
    assert nbs('Sookie Stackhouse Southern Vampire Mystery #12', ser('Sookie Stackhouse', '11'), aud(('Sookie Stackhouse', '11')), 'English', 'Dead Reckoning') != ''
    assert nbs('Legend of the Five Rings: The Collected Novellas, Volume 2', ser('Legend of the Five Rings', 'Volume 2'),
               aud(('Legend of the Five Rings', 'Volume 2')), 'English', 'The Great Clans of Rokugan') == 'Legend of the Five Rings: The Collected Novellas, Volume 2'
    # tagline as series name + the real series in a label bracket (g15 #235): subtitle goes, series renamed
    tg = 'The Classic Edition Reimagined Just-for-Kids!'
    assert nbs(f'{tg} (Kid Classic #5)', ser(tg, '5'), aud((tg, '5')), 'English', "Grimm's Fairy Tales - Kid Classics") == ''
    assert A.tagline_series661(tg, '5', f'{tg} (Kid Classic #5)', "Grimm's Fairy Tales - Kid Classics") == 'Kid Classics'
    assert A.tagline_series661(tg, '6', f'{tg} (Kid Classic #5)', 'X') is None
    assert A.tagline_series661('Very Short Introductions', '12', 'A Very Short Introduction', 'Logic') is None


def test_sequences_and_series():
    assert A.seq_fmt653('2 (Dramatized Adaptation)') == '2' and A.seq_fmt653('2, Dramatized Adaptation') == '2'
    assert A.seq_fmt653('2 (Part One)') is None
    assert A.seq_garbled658('Staffel II', 'Flüsterwald', ('Flüsterwald 6', 'Die versteinerten Katzen')) == '6'
    assert A.seq_garbled658('Staffel II', 'Flüsterwald', ('Ein Flüsterwald 6 Abenteuer',)) is None
    assert A.new_book_subtitle('Flüsterwald 6', ser('Flüsterwald', 'Staffel II'), aud(('Flüsterwald', 'Staffel II')), 'German', 'Die versteinerten Katzen') == ''
    # the series stays after the series-prefix title cut (Ladybird)
    assert A.prefix_cut661('Ladybird Audio Adventures', 'Ladybird Audio Adventures: Explorers', 'Explorers')
    assert not A.prefix_cut661('Ladybird Audio Adventures', 'Ladybird Audio Adventures: Explorers', 'Ladybird Audio Adventures: Explorers')


def test_credits():
    assert S.is_role_credit('Mitch Horowitz - abridgement and introduction') and S.role_base('Mitch Horowitz - abridgement and introduction') == 'Mitch Horowitz'
    assert A.credit_names656('Editor C.H. Klotz (38 authors Canaries)') == ['C.H. Klotz']
    assert A.credit_names656('Dr. Angus Dalgleish and More....') == ['Dr. Angus Dalgleish']
    for n in ('Thomas More', 'Editor', 'Tom Editor Smith', 'Ann Moore and More'):
        assert A.credit_names656(n) == [n], n
    assert A.real_author_filter(['uncredited', 'I. B. Horner']) == ['I. B. Horner']
    assert A.real_author_filter(['uncredited']) == ['uncredited']  # alone: no change here
    assert A.narr_list_fix(['unknown'])[0] == []
    # every credit a role / placeholder: the editors are the main credits (not learned as role names)
    bw = ['Linda Goler Blount - foreword', 'Stephanie Y. Evans - editor', 'Kanika Bell - editor', 'Nsenga K. Burton - editor']
    assert A.anthology_editors(bw) == ['Stephanie Y. Evans', 'Kanika Bell', 'Nsenga K. Burton']
    tn = ['Matthew Goldman -edited by', 'Chris Bain -edited by']
    assert A.anthology_editors(tn) == ['Matthew Goldman', 'Chris Bain']
    assert S.all_role_editors661(['various', 'James Aquilone - editor']) == ['James Aquilone']
    assert A.anthology_editors(['J.R.R. Tolkien', 'Christopher Tolkien - editor']) == []  # Unfinished Tales: a real author first


def test_genres():
    # 'Voiceover Narration': a Drama & Plays shelf on an acting how-to
    vo = [['Arts & Entertainment', 'Entertainment & Performing Arts', 'Acting & Auditioning'], ['Arts & Entertainment', 'Entertainment & Performing Arts', 'Theater'],
          ['Literature & Fiction', 'Drama & Plays']]
    assert S.nf_rescue661(vo) == vo[:2]
    # a play with arts ladders but no how-to leaf, a novel with one format shelf: unchanged
    play = [['Arts & Entertainment', 'Entertainment & Performing Arts', 'Theater'], ['Arts & Entertainment', 'Art'], ['Literature & Fiction', 'Drama & Plays']]
    assert S.nf_rescue661(play) == play
    # memoir / true story: one fiction ladder goes; 'A Novel Based on True Events' keeps it
    mem = [['Biographies & Memoirs', 'Women'], ['Home & Garden', 'Pets & Animal Care'], ['Mystery, Thriller & Suspense', 'Mystery', 'Women Sleuths']]
    assert S.nf_rescue661(mem, 'Chosen by a Horse | A Memoir') == mem[:2]
    assert S.nf_rescue661(mem, 'X | A Novel Based on True Events') == mem
    assert S.nf_rescue661(mem, 'X | Y') == mem
    gogol = [['Education & Learning', 'Education'], ['Education & Learning', 'Language Learning', 'Russian'], ['Literature & Fiction', 'Classics']]
    assert S.nf_rescue661(gogol, 'Memoirs of a Madman | ') == gogol
    comedy = [['Biographies & Memoirs', 'Entertainment & Celebrities'], ['Relationships, Parenting & Personal Development', 'Relationships'],
              ['Comedy & Humor', 'Performing Arts']]
    assert S.nf_rescue661(comedy, 'No Shame | The hilarious and candid memoir from one of our best-loved comedians') == comedy
    # fic_rescue660: a summary calling it a thriller; 'Genre Fiction > Medical' as the only genre
    th = [['Literature & Fiction', 'Literary History & Criticism'], ['Literature & Fiction', 'World Literature', 'Middle Eastern'],
          ['Politics & Social Sciences', 'Politics & Government', 'International Relations', 'Arms Control']]
    assert S.fic_rescue660(th) == th
    assert ['Literature & Fiction', 'Literary Fiction'] in S.fic_rescue660(th, 'Two journalists ... in this riveting thriller about ...')
    med = [['Literature & Fiction', 'Genre Fiction', 'Family Life'], ['Literature & Fiction', 'Genre Fiction', 'Medical']]
    assert 'Literary Fiction' in S.rebuild_genres(['Audiobook'], S.fic_rescue660(med))
    # kids_adult660: four adult Mystery / Thriller ladders count (Connelly 'Fair Warning')
    fw = [["Children's Audiobooks", 'Fairy Tales, Folk Tales & Myths'], ['Mystery, Thriller & Suspense', 'Mystery', 'Amateur Sleuths'],
          ['Mystery, Thriller & Suspense', 'Mystery', 'Police Procedurals'], ['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Crime Thrillers'],
          ['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Legal']]
    assert S.kids_adult660(fw, 'Fair Warning') == fw[1:]
    assert S.kids_adult660(fw[:4], 'X') == fw[:4]


def test_batch16_guards():
    # a blurb in the file tag still goes (blurb660a is no _MARKETING-only reason); a tagline series without the title tail stays
    assert not A.ad_line661('The darkly funny, twisted thriller from Sarah Bonner', ['Sarah Bonner'])
    assert A.tagline_series661('An Orphan X Novel', '3', 'An Orphan X Novel (Evan Smoak, Book 3)', 'Hellbent') is None
    nbs = A.new_book_subtitle
    # an own-series bracket with a tagline head ('A ... Cozy Mystery') keeps the tagline as before; F573's tagline bracket stays
    assert nbs('A Sam & Mr. Nosy K-9 Cozy Mystery (The Sam & Mr. Nosy K-9 Cozy Mysteries, Book 1)', ser('The Sam & Mr. Nosy K-9 Cozy Mysteries', '1'),
               aud(('The Sam & Mr. Nosy K-9 Cozy Mysteries', '1')), 'English', 'Come Calling') == 'A Sam & Mr. Nosy K-9 Cozy Mystery'
    assert A.label660('This Trilogy Is Broken (A Comedy LitRPG Adventure, Book 3)', ser('This Trilogy is Broken', '3')) is None


def test_summary_rescue_guard():
    # a study guide's summary naming the book it explains ('this unparalleled novel') is no fiction signal; a summary opening 'A novel' is
    gd = [['Literature & Fiction', 'Literary History & Criticism'], ['Literature & Fiction', 'World Literature', 'European'], ['Politics & Social Sciences', 'Social Sciences']]
    assert S.fic_rescue660(gd, "In The Guide to James Joyce's Ulysses, Patrick Hastings ... the mischievous genius of this unparalleled novel.") == gd
    assert S.fic_rescue660(gd, '<p>A novel inspired by a family story.</p> | ') != gd
