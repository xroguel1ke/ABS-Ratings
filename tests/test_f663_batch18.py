"""F663 (corpus batch 18, reviews review300_g21 / g22 / g23 - 900 fresh imports): series_merge never merges names that differ by a whole
content word or only by a number / season word, all-caps brands and initialisms keep their case, the format-label cut keeps '<series> N',
no bare part label as title, the edition bracket after a label cut, no dangling comma, no generic rest of a series-prefix cut, series-like
names for subtitle labels, own labels in more forms, reader credits in series names, credit / shop / prize subtitles, a short real part of a
blurb line, junk subtitles, and genres: true crime / memoir words, a biography's poetry shelf, named fiction shelves on a novel."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f663_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402


def rel(a, b):
    x, y = S.Series(a), S.Series(b)
    return S.name_relation(x, y), S.loosely_similar(x, y)


def test_series_merge_word_and_number():
    # B0H4H2LVGW: young vs old Holmes - two series; B0HT9BCDBN / B0HT9MBZT7: another season is another series
    assert rel('Die Abenteuer des jungen Sherlock Holmes', 'Die Abenteuer des alten Sherlock Holmes') == (None, None)
    assert rel('KIBU – Staffel 2', 'KIBU – Staffel 1') == (None, None)
    assert rel('Foo Band 3', 'Foo Band 4')[0] is None
    # the live library's three 'similar' merges stay
    assert rel('Realm of the Elderlings', 'Realms of the Elderlings')[0] == 'similar'
    assert rel('Where the Hell Is Tesla_', 'Where the Hell Is Tesla?')[0] == 'similar'
    assert rel("Konosuba: God's Blessing on This Wonderful World! (Light Novel)",
               "この素晴らしい世界に祝福を! Konosuba: God's Blessing on This Wonderful World! Light Novel")[1]
    assert S.word_diff663('harry potter', 'harry poter') is None


def test_caps_brand_authors():
    assert S.caps_name_fix('ZEIT SPRACHEN') is None and S.caps_name_fix('LCF NS') is None and S.caps_name_fix('BBC RADIO') is None
    assert S.caps_name_fix('RYAN HAYES') == 'Ryan Hayes' and S.caps_name_fix('TOMMY YEO') == 'Tommy Yeo'
    assert S.caps_name_fix('MN SMITH') == 'MN Smith' and S.caps_name_fix('JRR TOLKIEN') == 'JRR Tolkien'


def test_titles():
    assert A.own_prefix660a('Die Feenspiele 2 - Feen Hörbuch', [{'name': 'Die Feenspiele', 'sequence': '2'}]) == 'Die Feenspiele 2'
    assert A.own_prefix660a('Drachenschwestern 3 - Magisches Hörbuch', [{'name': 'Drachenschwestern', 'sequence': '3'}]) == 'Drachenschwestern 3'
    assert A.own_prefix660a('Toy Story 5. Das Original Hörbuch zum Disney/Pixar-Film', [{'name': 'Toy Story', 'sequence': '5'}]) == 'Toy Story 5'
    assert A.own_prefix660a('Drachenschwestern 3 - Das Hörbuch der Drachen', [{'name': 'Drachenschwestern', 'sequence': '3'}]) == 'Das Hörbuch der Drachen'
    # B0HLPRQT8F: a bare part label never becomes the title
    assert A.brand_title660a('Sherlock Holmes - Der Blaue Tod', 'Teil III', [{'name': 'Sherlock Holmes - Der Blaue Tod', 'sequence': '3'}], []) is None
    # B0F2J85MJF: no dangling comma after the edition cut
    assert A.title_edition_cut639('SCA: A Program of Recovery - 3rd Edition, (Revised and Expanded)', 'English') == 'SCA: A Program of Recovery'
    # B00W3C62W8: a generic rest is no volume name; B005Q0JX9I 'The Lost Stories' still is
    assert A.own_prefix_title574('Patrick Melrose: The Novels', [{'name': 'Patrick Melrose', 'sequence': '1-4'}]) is None
    assert A.own_prefix_title574("Ranger's Apprentice: The Lost Stories", [{'name': "Ranger's Apprentice", 'sequence': '11'}]) == 'The Lost Stories'


def test_series_labels():
    # B0HQDHSBXD / B0DX1MJZFY: no series from a name a number completes or a book-kind word
    assert A.label_series_bad663('Das Geheimnis von Wolke', 'Das Geheimnis von Wolke 24')
    assert A.label_series_bad663('Die Autobiografie', 'Die Autobiografie - Teil 1')
    assert not A.label_series_bad663('Die Kinder von Bullerbü', 'Die Kinder von Bullerbü, Band 2')
    assert not A.label_series_bad663('Kommissar Kluftinger', 'Kommissar Kluftinger 12')
    assert A.new_book_subtitle('Das Geheimnis von Wolke 24', [], [], 'German', 'Die Wolkenwäscherei') == 'Das Geheimnis von Wolke 24'
    # B0HJW3JRNS: two own labels joined by ' / '
    two = [{'name': 'Die Streitenden Götter', 'part': '8'}, {'name': 'Der Prinz von Staub und Schatten', 'part': '3'}]
    assert A.new_book_subtitle('Die Streitenden Götter, Band 8 / Der Prinz von Staub und Schatten, Band 3', [{'name': 'Die Streitenden Götter', 'sequence': '8'}],
                               two, 'German', 'Hoffnung') == ''
    one = lambda n, q: ([{'name': n, 'sequence': q}], [{'name': n, 'part': q}])
    assert A.new_book_subtitle('Der dritte Roman der Jarrow-Trilogie', *one('Jarrow-Trilogie', '3'), 'German', 'Rückkehr Nach Jarrow') == ''
    assert A.new_book_subtitle('Jules Verne, Die neuen Abenteuer des Phileas Fogg, Folge 51', *one('Die neuen Abenteuer des Phileas Fogg', '51'), 'German',
                               'Der Blaue Lotus', authors=['Marc Freund']) == ''
    assert A.new_book_subtitle('Götterdämmerung 4 (LitRPG Roman)', *one('Götterdämmerung', '4'), 'German', 'Ioquilans Schicksal') == ''
    assert A.new_book_subtitle('Die Dales Detective Agentur - Teil 4 & 5, Sammelband 2', *one('Die Dales Detective Agentur', '4-5'), 'German',
                               'Nur die Menge macht das Gift / Ein Wolf unter den Schafen') == ''
    # another number is no own label
    assert A.new_book_subtitle('Götterdämmerung 5 (LitRPG Roman)', *one('Götterdämmerung', '4'), 'German', 'X') != ''
    assert S.strip_series_format('Sherlock Holmes - Die galaktischen Fälle (Gelesen von Rupert Pichler)') == 'Sherlock Holmes - Die galaktischen Fälle'


def test_subtitles():
    nb = lambda s, au=(): A.new_book_subtitle(s, [], [], 'German', 'T', authors=list(au))
    assert nb('Ein englischer Landhauskrimi von Tobias Riedel', ['Tobias Riedel']) == ''
    assert nb('Ein englischer Landhauskrimi von Tobias Riedel', ['Someone Else']) != ''
    assert nb('Unheimliche Geschichten von Oliver Susami', ['Oliver Susami']) == ''
    assert nb('»Faserland« für das 21. Jahrhundert: Der neue Roman von Kaleb Erdmann', ['Kaleb Erdmann']) == ''
    assert nb('Meisterwerke der europäischen Literatur und Philosophie. Herausgegeben und eingeleitet von Sven Görtz') == \
        'Meisterwerke der europäischen Literatur und Philosophie'
    assert nb('Mit einem Beitrag von Hermann Ulferts') == '' and nb('Neu-Übersetzung basierend auf dem ungekürzten Originaltext von Anne Lefort') == ''
    assert A.new_book_subtitle('novelization by Eric Wilson', [], [], 'English', 'Facing the Giants') == ''
    assert nb('Mein Leben - Die Autobiografie - Inklusive Booklet mit bisher unveröffentlichten Fotos - Exklusiv auf diesem Hörbuch: X im Gespräch mit') == \
        'Mein Leben - Die Autobiografie'
    assert nb('Lieblingsbuch des unabhängigen Buchhandels 2023') == '' and nb('+') == ''
    assert nb('Eine warmherzige Geschichte über Solidarität und Toleranz​') == 'Eine warmherzige Geschichte über Solidarität und Toleranz'
    assert nb('Eine Reise mit dem Fahrrad von Sachsen durch Europa mit Zelt und ohne Smartphone [A Journey by Bike') == \
        'Eine Reise mit dem Fahrrad von Sachsen durch Europa mit Zelt und ohne Smartphone'
    assert nb('Mörderische Geheimnisse - Auftakt der packenden Mystery-Thriller-Dilogie der »Inheritance Games«-Autorin') == 'Mörderische Geheimnisse'
    assert nb('Fantasy-Abenteuer für Kinder ab 10 – Drei Geschwister und der Drache ohne Farben') == 'Drei Geschwister und der Drache ohne Farben'
    assert nb('Eine Geschichte von Liebe und Verlust') == 'Eine Geschichte von Liebe und Verlust'


def test_genres():
    tc = [['Biographies & Memoirs', 'True Crime', 'Murder', 'Serial Killers'], ['Mystery, Thriller & Suspense', 'Thriller & Suspense', 'Crime Thrillers'],
          ['Politics & Social Sciences', 'Social Sciences', 'Criminology']]
    assert S.genre_fix662(tc, 'Serial Killers of the American Heartland: Dark Stories from the Small Towns | ', 'a gripping exploration') == [tc[0], tc[2]]
    tc2 = [['Biographies & Memoirs', 'True Crime', 'Murder'], ['Mystery, Thriller & Suspense', 'Crime Fiction'], ['Politics & Social Sciences', 'Law']]
    assert S.genre_fix662(tc2, 'Similar Transactions | ', 'Similar Transactions is a gripping memoir about the author') == [tc2[0], tc2[2]]
    assert S.genre_fix662(tc2, 'The Edge of Guilt | ', 'a legal thriller') == tc2  # crime fiction filed under True Crime stays
    bio = [['Biographies & Memoirs', 'Art & Literature', 'Authors'], ['Literature & Fiction', 'Poetry']]
    assert S.genre_fix663(bio, '»Zwei Menschen sind in mir« | Ingeborg Bachmann. Die Biografie') == [bio[0]]
    assert S.genre_fix663(bio, 'Gedichte | Gesammelte Werke') == bio
    nov = [['Home & Garden', 'Pets & Animal Care'], ['Literature & Fiction', 'Genre Fiction', 'Animals'], ['Literature & Fiction', "Women's Fiction"],
           ['Sports & Outdoors', 'Equestrian Sports']]
    story = "In the heart of New Orleans, where Southern charm meets equestrian elegance, Juliette's world is about to be turned upside down by a stranger."
    assert S.genre_fix663(nov, 'Juliette | ', story) == [nov[1], nov[2], ['Literature & Fiction', 'Literary Fiction']]
    assert S.genre_fix663(nov, 'Horse Care | A Guide for Beginners', story) == nov


def test_label_head_title():
    own = [{'name': 'Wahre Verbrechen (True Crimes)', 'sequence': '19'}]
    t = ('Wahre Verbrechen: Band 19 - (True Crime Case Histories): Zwölf wahre Verbrechen, die verstören (German Edition) '
         '(Wahre Verbrechen (True Crime Case Histories))')
    assert A.label_head_title663(t, own) == 'Zwölf wahre Verbrechen, die verstören'
    assert A.label_head_title663(t, [{'name': 'Wahre Verbrechen (True Crimes)', 'sequence': '18'}]) is None  # another number
    assert A.label_head_title663('Mord im Orient: Band 3 - Die Rückkehr', [{'name': 'Kommissar X', 'sequence': '3'}]) is None
