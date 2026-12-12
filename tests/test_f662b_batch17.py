"""F662B (corpus batch 17 part B, reviews review300_g18 / g19 / g20 - 900 fresh imports): the replacement / matching search rejects sibling
parts and other sequences of the same series written with an edition bracket, HTML entities in names, 'Harper Audio' / 'To Be Confirmed'
narrators, no series from format labels or memoir '<name> #N' titles, more own-label forms and label numbers, Nils Noir's season / episode
numbers, a range sequence on a single book, and genres: weak fiction shelves on a romance, true crime / classic history works with fiction
shelves, more non-fiction signals, a novella without fiction shelves, a children's cross-listing next to one adult root."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f662b_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402


def ser(name, q=''):
    return {'name': name, 'sequence': q}


def nbs(sub, x, lang='German', title='T'):
    return A.new_book_subtitle(sub, [x], [{'name': x['name'], 'part': x['sequence']}], lang, title)


def test_matching_sibling_parts():
    # B0HJFKHZVH: ABS keeps Audible.de's '(German Edition)' series name, the candidate's series is written without it - #18 vs #19 conflicts
    own = [{'name': 'New York Alpha (German Edition)', 'sequence': '18'}]
    assert A.series_seq_conflict(own, [{'name': 'New York Alpha', 'part': '19'}])
    assert not A.series_seq_conflict(own, [{'name': 'New York Alpha', 'part': '18'}])
    assert not A.series_seq_conflict(own, [{'name': 'Another Series', 'part': '19'}])
    # the plain compare still decides when it finds the series ('Dune' #1 + 'The Dune Sequence' #12)
    assert not A.series_seq_conflict([{'name': 'Dune', 'sequence': '1'}], [{'name': 'Dune', 'part': '1'}, {'name': 'Dune (German Edition)', 'part': '12'}])


def test_entities_in_names():
    assert A.credit_names656('Mark O&#39;Neill') == ["Mark O'Neill"]
    assert A.credit_names656('Charlotte O&amp;#39;Farrell') == ["Charlotte O'Farrell"]  # escaped twice
    assert A.credit_names656('Simon & Schuster') == ['Simon & Schuster'] and A.unescape662('AT&T') == 'AT&T'
    assert S.strip_series_format('The History of Rock &amp; Roll') == 'The History of Rock & Roll'
    # author_normalize: three books with the escaped spelling never outvote the plain one behind the same Audible author record
    recs = [{'authors': ['Mark O&#39;Neill'], 'title': f'a{i}'} for i in range(3)] + [{'authors': ["Mark O'Neill"], 'title': f'b{i}'} for i in range(2)]
    fixes, _, _ = S.find_author_fixes(recs, links={'Mark O&#39;Neill': {'B074LCQN1D'}, "Mark O'Neill": {'B074LCQN1D'}})
    assert fixes == {'Mark O&#39;Neill': "Mark O'Neill"}
    fixes, _, _ = S.find_author_fixes(recs[:3])
    assert A._unescape647({'authors': [{'name': 'Charlotte O&amp;#39;Farrell'}]})['authors'][0]['name'] == "Charlotte O'Farrell"
    assert S.find_author_fixes([{'authors': ['Charlotte O&amp;#39;Farrell'], 'title': 'x'}])[0] == {'Charlotte O&amp;#39;Farrell': "Charlotte O'Farrell"}
    assert fixes == {'Mark O&#39;Neill': "Mark O'Neill"}


def test_label_narrators():
    assert A.narr_list_fix(['Harper Audio'])[0] == []
    assert A.narr_list_fix(['Harper Audio', 'Anna Thalbach'])[0] == ['Anna Thalbach']
    assert A.narr_list_fix(['To Be Confirmed'])[0] == []
    assert A.narr_list_fix(['Kate Harper', 'Harper Wilde'])[0] == ['Kate Harper', 'Harper Wilde']


def test_no_series_from_format_or_memoir():
    assert A.RE_FMT_SERIES662.match('Das Original-Hörspiel zur TV-Serie') and A.RE_FMT_SERIES662.match('Hörspiel')
    assert not A.RE_FMT_SERIES662.match('Die drei ???') and not A.RE_FMT_SERIES662.match('Hörspiel-Klassiker der Weltliteratur')
    assert A.memoir_hash662('How I Survived R. Kelly', [['Biographies & Memoirs', 'Entertainment & Celebrities']])
    assert A.memoir_hash662('', [['Biographies & Memoirs', 'Entertainment & Celebrities']])
    assert not A.memoir_hash662('', [['Science Fiction & Fantasy', 'Fantasy', 'Epic']])
    assert not A.memoir_hash662('', [])  # no ladders: the older rule decides


def test_label_forms():
    # '#UofJ, Book 2- <tagline> (U of J)': the own label + its alias bracket go, the tagline stays (part of the subtitle rules)
    assert nbs('#UofJ, Book 2- A Second Chance Romantic Comedy Sports Romance (U of J)', ser('UofJ', '2'), 'English') == 'A Second Chance Romantic Comedy Sports Romance'
    assert A.label660('The Wandering Inn, Book 1 - Parts 1 and 2', [ser('The Wandering Inn', '1')]) is None  # only the hashtag form
    assert nbs('A Legal Thriller (An Edward Mead Legal Thriller, Book 1)', ser('Edward Mead', '1'), 'English') == 'A Legal Thriller'
    assert nbs('An Edward Mead Legal Thriller, Book 2', ser('Edward Mead', '1'), 'English') != ''
    assert nbs('Roger and Isabel (German) 1', ser('Roger and Isabel', '1')) == ''
    assert nbs('DIe Hesen von Starry Hollow 13', ser('Die Hexen von Starry Hollow', '13')) == ''
    assert not A.name_eq660('Die Hesen von Starry Hollow', 'Die Hexen von Sleepy Hollow') and not A.name_eq660('Bad Boys', 'Bad Toys')
    assert nbs('Marquis de Leroux und seine Kinder (Band 1: 1789 - 1793)', ser('Marquis de Leroux und seine Kinder')) == '1789 - 1793'
    # an unnumbered Audible series: '#N', 'Folge N', '<name>, Band N' on 'Ein Fall für <name>' are labels and give the number
    for sub, nm, n in (('Schicksalhafte Schurken, #5', 'Schicksalhafte Schurken', '5'), ('My little Pony, Folge 75', 'My Little Pony (German Edition)', '75'),
                       ('Kostas Charitos, Band 16', 'Ein Fall für Kostas Charitos', '16'), ('Marquis de Leroux und seine Kinder (Band 1: 1789 - 1793)', 'Marquis de Leroux und seine Kinder', '1')):
        assert A.label_num659((sub,), ser(nm)) == n, sub
    assert A.label_num659(('A Caverns and Creatures Mini-Adventure Collection, Book 7',), ser('Caverns and Creatures')) is None  # a sub-collection
    assert nbs('Schicksalhafte Schurken, #5', ser('Schicksalhafte Schurken')) == ''
    assert nbs('Kostas Charitos, Band 16', ser('Ein Fall für Kostas Charitos')) == ''
    assert A.label659('Kostas Charitos, Band 16', [ser('Ein Fall für Kostas Charitos')], title_form=True) is None


def test_staffel_and_range_numbers():
    nn = 'Nils Noirs Sherlock Holmes'
    assert A.staffel_folge662(ser(nn, 'Staffel 9 - 4'), (f'{nn}, Staffel 9 - Folge 4: Der Napoleon des Verbrechens',))
    assert A.staffel_folge662(ser(nn, '8'), (f'{nn}, Staffel 8 - Folge 4: Der Antichrist aus der Downing Street',))
    assert A.staffel_folge662(ser(nn, '7'), (f'{nn}, Staffel 7, Folge 2',))
    assert not A.staffel_folge662(ser(nn, '28'), (f'{nn}, Band 28',))
    assert not A.staffel_folge662(ser(nn, '12'), (f'{nn}, Staffel 8 - Folge 4: X',))  # another number: not touched
    assert nbs(f'{nn}, Staffel 7, Folge 2', ser(nn, '7')) == ''
    assert A.range_label662(ser('Texas High', '1-3'), ('The Texas High Series: Abi Book 4',), 'Falling for the Boy Next Door') == '4'
    assert A.range_label662(ser('Texas High', '1-3'), ('The Texas High Series: Abi Book 2',), 'X') is None
    assert A.range_label662(ser('Texas High', '1-3'), ('The Texas High Series: Books 1-3',), 'Texas High Box Set') is None


def test_genres():
    # (a) KDP romance with weak fiction shelves -> Romance (B0CTDZ1YSM)
    rom = [['Literature & Fiction', 'Genre Fiction', 'Urban'], ['Literature & Fiction', 'World Literature'],
           ['Relationships, Parenting & Personal Development', 'Parenting & Families', 'Step Parenting & Blended Families'],
           ['Relationships, Parenting & Personal Development', 'Relationships']]
    assert 'Romance' in S.rebuild_genres(['Audiobook'], S.genre_fix662(rom, 'Second Chance Professor | A Secret Child, Surprise Pregnancy Romance'))
    assert S.genre_fix662(rom, 'Second Chance Professor | ') == rom  # no fiction word: unchanged
    assert S.genre_fix662(rom, 'How to Write a Romance Novel | ') == rom  # a writing guide
    # (b) true crime: the fiction shelves go (1705268021, 1624617654, B07WX1573K); a novel keeps them
    tc = [['Biographies & Memoirs', 'True Crime', 'Murder'], ['Literature & Fiction', 'Action & Adventure'], ['Literature & Fiction', 'Genre Fiction', 'Westerns'],
          ['Politics & Social Sciences', 'Social Sciences', 'Criminology'], ['Politics & Social Sciences', 'Social Sciences', 'Violence in Society']]
    assert S.genre_fix662(tc, "I'll Take Care of You | ") == [tc[0], tc[3], tc[4]]
    assert S.genre_fix662(tc, 'X | A Novel') == tc
    # a crime-fiction shelf needs a non-fiction word: 'The Edge of Guilt' (a legal thriller filed under True Crime) keeps it
    eg = [['Biographies & Memoirs', 'True Crime'], ['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Legal'], ['Politics & Social Sciences', 'Law', 'Judicial Systems']]
    assert S.genre_fix662(eg, 'The Edge of Guilt | (The Edge Of: Crime, Innocence, and Justice)') == eg
    wf = [['Biographies & Memoirs', 'True Crime'], ['Mystery, Thriller & Suspense', 'Mystery', 'Police Procedurals'], ['Sports & Outdoors', 'Outdoors & Nature']]
    assert S.genre_fix662(wf, 'Warden Force: Delta Ambush and Other True Game Warden Adventures | ') == [wf[0], wf[2]]
    # 'A Murder of Crows' (cozy mystery, as many fiction as non-fiction ladders) keeps its shelves
    mc = [['Biographies & Memoirs', 'True Crime', 'Con Artists, Hoaxes & Deceptions'], ['Mystery, Thriller & Suspense', 'Mystery', 'Cozy'],
          ['Sports & Outdoors', 'Outdoors & Nature']]
    assert S.genre_fix662(mc, 'A Murder of Crows | The start of a completely gripping British cozy mystery series') == mc
    # 'An Economic Romance' on an economics shelf: Literary Fiction, not Romance
    ih = [['Literature & Fiction', 'World Literature', 'United States'], ['Money & Finance', 'Economics']]
    assert 'Romance' not in S.rebuild_genres(['Audiobook'], S.genre_fix662(ih, 'The Invisible Heart | An Economic Romance'))
    ml = [['Business & Careers', 'Career Success'], ['Literature & Fiction', "Women's Fiction"], ['Travel & Tourism', 'North America']]
    assert 'Romance' in S.rebuild_genres(['Audiobook'], S.genre_fix662(ml, 'The Match List | Smut Over the Top Romance'))
    # (c) a classic history work on 'Classics' + 'Literary Fiction' shelves (Mayhew); a classic novel keeps them
    my = [['History', 'Europe', 'Great Britain'], ['History', 'World'], ['History', 'Modern', '19th Century'], ['Literature & Fiction', 'Classics'],
          ['Literature & Fiction', 'Genre Fiction', 'Literary Fiction'], ['Money & Finance', 'Economics', 'Economic History'],
          ['Politics & Social Sciences', 'Social Sciences', 'Poverty & Homelessness']]
    assert S.genre_fix662(my, 'London Labour and the London Poor | ') == [l_ for l_ in my if l_[0] != 'Literature & Fiction']
    assert S.genre_fix662(my, 'X | ', 'A classic novel of Victorian London') == my
    # (d) a novella without any fiction shelf (B0F1RGX89J)
    nv = [['Home & Garden', 'Pets & Animal Care'], ['Religion & Spirituality', 'Spirituality'], ['Sports & Outdoors', 'Equestrian Sports']]
    assert S.genre_fix662(nv, 'The Promise | A Short Christmas Novella') == [['Literature & Fiction', 'Literary Fiction']]
    assert S.genre_fix662(nv, 'The Promise | A Short Christmas Story') == nv
    # nf_rescue661: handbook / 'N-in-1' / 'true documented' / a guide in the subtitle; the Hitchhiker's Guide title is no signal
    hb = [['Literature & Fiction', 'Genre Fiction', 'Christian Fiction'], ['Religion & Spirituality', 'Religious Studies', 'Philosophy'],
          ['Religion & Spirituality', 'Spirituality', 'New Thought']]
    assert S.nf_rescue661(hb, 'The Neville Goddard Handbook | Manifestations, Techniques & Teachings') == hb[1:]
    assert S.nf_rescue661(hb, 'Beyond Life 2-in-1 | X') == hb[1:]
    assert S.nf_rescue661(hb, 'Devil in the House | A True Documented Terror') == hb[1:]
    assert S.nf_rescue661(hb, 'X | The Essential Guide to Neville') == hb[1:]
    assert S.nf_rescue661(hb, "The Hitchhiker's Guide to the Galaxy | ") == hb
    assert S.nf_rescue661(hb, 'True Scary Camping Horror Stories | Vol.3') == hb  # horror 'true stories'
    sx = [['Erotica', 'Sex Instruction'], ['Relationships, Parenting & Personal Development', 'Personal Development'],
          ['Relationships, Parenting & Personal Development', 'Relationships', 'Love, Dating & Attraction']]
    assert S.nf_rescue661(sx, 'The Mistress Manual | The Good Girl’s Guide to Female Dominance') == sx
    # kids_xlist659: three adult ladders of ONE root make the children's shelf a cross-listing (1469076837 'Buyer Personas')
    bp = [['Business & Careers', 'Marketing & Sales', 'Consumer Behavior & Market Research'], ['Business & Careers', 'Marketing & Sales', 'Marketing'],
          ['Business & Careers', 'Marketing & Sales', 'Sales & Selling'], ["Children's Audiobooks", 'Fairy Tales, Folk Tales & Myths']]
    assert S.kids_xlist659(bp, 'Buyer Personas | How to Gain Insight') == bp[:3]
    assert S.kids_xlist659(bp, 'Marketing for Kids | ') == bp
    assert S.kids_xlist659(bp[1:], 'X') == bp[1:]  # two adult ladders: unchanged
