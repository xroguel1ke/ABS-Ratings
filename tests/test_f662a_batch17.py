"""F662A (corpus batch 17 part A, reviews review300_g18 / g19 / g20, code a4e43b5): title and subtitle text rules - the brand_title660a
regression on a biography ('Jerry Bird' + 'The Making of a Skydiving Legend'), one shared ad / blurb / award / credit test for German
new releases (anywhere in a line or part, a real first sentence kept, pipes without spaces, the rest of a partial cut judged again), and
new-book title fixes (publisher format tails, '<X>krimi <Y>krimi', episode heads, promo / own-series brackets, more tropes, no pack tagline
left by the series-prefix cut, keyword brackets and a truncated own-series tail in the subtitle)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f662a_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402


def ser(name, q):
    return [{'name': name, 'sequence': q}]


def aud(name, q):
    return [{'name': name, 'part': q}]


def nb(s, au, lang='german', t='X', fs=None, aser=None):
    return A.new_book_subtitle(s, fs or [], aser or [], lang, t, authors=au)


def test_brand_title_biography_subject():
    bt = A.brand_title660a
    # B0G75X7LMT (regression of F661A): the title person is the 2nd of several authors / the subject of a biography
    assert bt('Jerry Bird', 'The Making of a Skydiving Legend', [], ['Linda Collison', 'Jerry Bird', 'Sam Alexander']) is None
    assert bt('Jerry Bird', 'The Making of a Skydiving Legend', [], ['Jerry Bird']) is None  # biography form
    # the autobiography by its first author still promotes (F661A corpus case)
    assert bt('Glenn McGrath', 'Line and Strength', [], ['Glenn McGrath', 'Daniel Lane']) == ('Line and Strength', None)
    for s in ('The Life of a Legend', 'A Life', 'The Jerry Bird Story', 'An American Legend'):
        assert bt('Jerry Bird', s, [], ['Jerry Bird']) is None, s
    # the only / first author still promotes (test_f661a)
    assert bt('City Surf', 'Toronto: St. Lawrence Market Audio Walk', [], ['City Surf']) == ('Toronto: St. Lawrence Market Audio Walk', None)
    assert bt('St. Maximus the Confessor', 'The Ascetic Life, The Four Centuries on Charity', [], ['St. Maximus the Confessor', 'X Y']) \
        == ('The Ascetic Life, The Four Centuries on Charity', None)
    # with a series the author may stand anywhere (test_f660a 'Otfried Preussler')
    assert bt('Otfried Preussler', 'Hotzeplotz, Folge 3', ser('Der Räuber Hotzenplotz', '3'), ['Erich Vock', 'Otfried Preussler']) == ('Hotzeplotz 3', None)


def test_german_ad_lines_dropped():
    for s, au in [('Die deutsche Ausgabe der Wohlfühlromance von der TikTok-Erfolgsautorin', ['Sarah Adams']),
                  ('Was macht das Leben auf der Erde aus? Ein Buch für junge Menschen ab 14, die große Fragen stellen| Einzigartige Mischung aus '
                   'Coming-of-Age-Roman und Science-Fiction', ['Christopher Tauber']),
                  ('Roman - Atmosphärisch und dramatisch von Bestellerautrin Corina Bomann', ['Corina Bomann']),
                  ('Das packende Psychothriller Hörbuch, das dich nicht mehr loslässt', ['Keri Beevis']),
                  ('Der neue große Familienroman aus den USA', ['X Y']),
                  ('Spannender YA Mörder Mystery ab 14 – Thriller im Kleinstadt-Setting voller unerwarteter Twists', ['Ravena Guron']),
                  ('Eine große Coming-of-Age-Saga der Autorin von »Über mir der Himmel«', ['Jandy Nelson']),
                  ('Die neue Gay Romance von »Nightmare-Before-Kissmas«-Autorin Sara Raasch', ['Sara Raasch']),
                  ('Feelgood-Romance von »Zimt«-Autorin Dagmar Bach: Rom-Com at its best mit einem Hauch Magie', ['Dagmar Bach']),
                  ('Atemberaubender magischer Thriller mit Academy-Setting des bekannten BookTok-Duos Elizabeth Sagan und James Trevino',
                   ['Elizabeth Sagan', 'James Trevino']),
                  ('Das Prequel der preisgekrönten »Rico und Oskar«-Geschichten ab 5 Jahren', ['Andreas Steinhöfel']),
                  ('Das fulminante Finale der grandiosen neuen Dilogie zum Dystopie-Welterfolg »Die Bestimmung – Divergent«', ['Veronica Roth']),
                  ('Nominiert für den SPIEGEL Buchpreis 2026. Shortlist Deutscher Buchpreis 2026. Ausgezeichnet mit dem Literaturpreis der '
                   'Jürgen Ponto-Stiftung 2026 und', ['Valeria Gordeev']),
                  ('Der Klassiker aus Japan, endlich auf Deutsch: Über 3 Millionen verkaufte Bücher und mehr als 130 Auflagen!', ['Shigehiko Toyama']),
                  ('Das Buchereignis des Jahres: ein überwältigender Coming-of-Age-Roman von Bestsellerautor Jonas Ems', ['Jonas Ems']),
                  ('Volltextlesung von Axel Grube.', ['Friedrich Nietzsche', 'Axel Grube']),
                  ('Ein spannender Weltraum-Thriller voller Insiderwissen von einem der bekanntesten und erfahrensten As', ['Chris Hadfield']),
                  ('Roman - Romantisch, warmherzig und herrlich erfrischend – das perfekte Sommerhörbuch für den Urlaub!', ['Karoline Karstens']),
                  ('Der perfekte Thriller für die Sommerferien mit einem Twist, den niemand kommen sieht | Düstere Geheimisse der Reichen', ['X Y']),
                  ('Nervenkitzel garantiert! | Märchen-Horror für Fans von Christina Henry', ['Lindsay Lovise']),
                  ('Der Londoner Bobby und Zauberlehrling Peter Grant ist Kult!', ['Ben Aaronovitch']),
                  ('Roman - Achtung es wird heiß! Die Feuerwehrmänner der Sky Ridge Fire Station bringen Herzen zum Schmelzen.', ['Danielle Baker']),
                  ('Must-Listen Romantasy voller Magie, Götter und einer prickelnden Strangers-to-Lovers-Romance', ['Rachel Howzell Hall']),
                  ('Roman - Die dänische Antwort auf "Downton Abbey" – opulent, dramatisch, skandinavisch!', ['Thomas Rydahl']),
                  ('Die Fortsetzung der epischen Dark Fantasy mit Hexen, Fae, Drachen und tödlichen Wettkämpfen | Deutsche Ausgabe', ['Emberly Ash']),
                  ('Das geniale episch-romantischen Fantasy-Abenteuer des jungen Ausnahmetalents geht weiter!', ['Braidee Otto']),
                  ('Politische SciFi vom Erfolgsautor von »Kinder der Zeit«', ['Adrian Tchaikovsky']),
                  ('Das atemberaubende Finale der grandiosen Near-Future-Dystopie', ['Alexis Patton']),
                  ('Das Debüt der irischen Kultautorin', ['Liz Nugent']),
                  ('Der neue Roman der großen Autorin über die letzten Fragen', ['Monika Maron']),
                  ('Finale der griechischen Mythologie-Romantasy von BookTok-Autorin Julia Holz!', ['Julia Holz']),
                  ('Historischer Roman. Spannend und temporeich – eine Mordserie zu Beginn des 17. Jahrhunderts', ['Alexander Hartung']),
                  ('Zum ersten Mal erscheinen die drei zuvor veröffentlichten Abteilung-89-Romane — Der Botschafter des Friedens', ["Mark O'Neill"]),
                  ('Fantasy-Trilogie in einem Reich voller wundersamer Biester. Spannender Abenteuer-Roman. Für Kinder ab 10 Jahren', ['Jess French']),
                  ('Fesselnde Dark Academia Fantasy ab 12 Jahren über Liebe, Verrat und dunkle Magie', ['Sabrina J. Kirschner']),
                  ('Roman - Der humorvoll-düstere Fantasy-Sensationsroman auf Deutsch!', ['Tiffany Hunt']),
                  ('Märchenhafte Fantasy für alle »Nussknacker«-Fans', ['Maja Köllinger']),
                  ('Kriminalroman - Witzig, spannend, very British', ['C.L. Miller']),
                  ('Das packende Domestic Thriller Hörbuch, das dich an deinem Verstand zweifeln lässt', ['Valerie Keogh']),
                  ('Ein packendes Fantasy-Abenteuer ab 10', ['Mathias Siebel']),
                  ('Eine hochemotionale YA!', ['Maxine Reuker']),
                  ('Roman - Cozy Small-Town-Vibes, zarte Kirschblüten und große Gefühle – die Seasonal-Romance mit Suchtpotenzial!', ['X Y'])]:
        assert nb(s, au) in ('', 'Cozy Small-Town-Vibes, zarte Kirschblüten und große Gefühle'), s
    # English
    for s, au in [('A tale of love in the darkest of times by Fenella J. Miller', ['Fenella J Miller']),
                  ('Read the brilliant prison thriller from the Queen of Crime Drama', ['Lynda La Plante']),
                  ('Foreword by Alice Waters', ['Fanny Singer']), ('Crime Grant Finalist', ['Fiona Leitch']),
                  ('A gorgeously uplifting story of new beginnings!', ['Helen Rolfe']), ('Includes bonus story "The Music Room"', ['X Y'])]:
        assert nb(s, au, 'english') == '', s


def test_real_first_part_kept():
    assert nb('Das Wikinger-Mysterium. Ein spannender Abenteuerroman für Jungen und Mädchen ab 10', ['Michael Lutz']) == 'Das Wikinger-Mysterium'
    assert nb('Ein Küsten-Cosy-Krimi. Der vierte Fall für Hobbydetektivin Anni Gade – beste Küstenkrimi-Unterhaltun', ['Inga Schneider']) \
        == 'Ein Küsten-Cosy-Krimi. Der vierte Fall für Hobbydetektivin Anni Gade'  # the ad part goes (the label is part B's)
    assert nb('Roman - Die Sky Ridge Firefighters – Heiß, heldenhaft und unwiderstehlich. Mit exklusivem Bonuskapitel!', ['X Y']) == 'Die Sky Ridge Firefighters'
    # a pipe without a space before it: the whole line is judged first (batch 16's fix of B0HT4YL3LM stays)
    assert nb('Gefahr, Geheimnisse und ein unwiderstehlicher Highlander| Gefühl- und Spice-Garantie von der Besteseller-Autorin der Adairs-Reihe',
              ['Samantha Young']) == ''
    # a teaser question / exclamation in front is no real part
    assert S.first_part662a('Erlebe, wie sich der Sohn des Teufels schlägt! Höllisch lustiges Hörbuch für Kinder ab 10 Jahren') == ''


def test_real_subtitles_kept():
    for s, au, lang in [('Die Fortsetzung der Geschichte', ['X Y'], 'german'), ('Das Finale des Zweiten Weltkriegs', ['X Y'], 'german'),
                        ('Eine Antwort auf die Klimakrise', ['X Y'], 'german'), ('Die beste Ernährung für Sportler', ['X Y'], 'german'),
                        ('Die spannende Geschichte der Raumfahrt', ['X Y'], 'german'), ('Das spannende Abenteuer der Evolution', ['X Y'], 'german'),
                        ('Briefe von Franz Kafka', ['Max Brod'], 'german'), ('Ein Leben mit Goethe', ['X Y'], 'german'),
                        ('Fans und Fankultur im Fußball', ['X Y'], 'german'), ('Abenteuer ab Werk', ['X Y'], 'german'),
                        ('Advice & Inspiration from YouTube Sensation Chelsea Crockett', ['Chelsea Crockett'], 'english'),
                        ('A Very Short Introduction', ['X Y'], 'english'), ('The Must-Have Guide to Sourdough', ['X Y'], 'english'),
                        ('An Emotional Journey Through Grief', ['X Y'], 'english'),
                        # corpus guards: the author named in a real subtitle, a non-fiction age line, 'ein perfekter Roman'
                        ('Die gesammelten Schriften von Jeff Bezos', ['Jeff Bezos'], 'german'), ('And Other Poems by Maya Angelou', ['Maya Angelou'], 'english'),
                        ('A New Translation by Caroline Alexander', ['Homer', 'Caroline Alexander'], 'english'),
                        ('Insights on Work and Life by Arthur C. Brooks', ['Arthur C. Brooks'], 'english'),
                        ('Manifestieren mit dem Gesetz der Annahme nach Neville Goddard', ['Neville Goddard'], 'german'),
                        ('Wie aus einer guten Idee ein perfekter Roman wird', ['X Y'], 'german'),
                        ('55 kreative Lernangebote für Kinder von 3 bis 10 Jahren', ['X Y'], 'german')]:
        assert nb(s, au, lang) == s, s


def test_title_tails():
    tc = A.title_edition_cut639
    assert tc('Die versaute Sexsklavin / Erotik Audio Story / Erotisches Hörbuch', 'german') == 'Die versaute Sexsklavin'
    assert tc('Unberechenbare Gier / 11 geile erotische Geschichten / Erotik Audio Story / Erotisches Hörbuch', 'german') == 'Unberechenbare Gier'
    assert tc('Julia - Das Buch der erotischen Ausschweifungen / Erotik SM-Audio Story / Erotisches SM-Hörbuch', 'german') \
        == 'Julia - Das Buch der erotischen Ausschweifungen'
    assert tc('Die verfickte Hexe! Erotische Geschichte / Erotik Audio Story / Erotisches Hörbuch', 'german') == 'Die verfickte Hexe!'
    assert tc('Team SYLT - Mördersucher: Das Schweigen der Nordsee - Nordseekrimi Küstenkrimi (Sylt KRIMI - Fischer & Kalkhoff ermitteln)', 'german') \
        == 'Team SYLT - Mördersucher: Das Schweigen der Nordsee (Sylt KRIMI - Fischer & Kalkhoff ermitteln)'
    # two real titles joined by ' / ' / one krimi word: unchanged
    for t in ('Endlich Schule! / Das Sportfest', 'Offen für Alles / Prinzessinnen-Urlaub', 'Mord an der Küste - Ostseekrimi'):
        assert tc(t, 'german') == t, t


def test_episode_heads_and_brackets():
    eh = A.episode_head662a
    assert eh('Nils Noirs Sherlock Holmes, Staffel 8 - Folge 3: Zwei tote Männer & eine Frau', ser('Nils Noirs Sherlock Holmes', '3')) == 'Zwei tote Männer & eine Frau'
    assert eh('Nils Noirs Sherlock Holmes, Staffel 8 - Folge 4: Der Antichrist aus der Downing Street', ser('Nils Noirs Sherlock Holmes', '8')) \
        == 'Der Antichrist aus der Downing Street'
    assert eh('Nils Noirs Sherlock Holmes, Staffel 9 - Folge 1: Das sonderbare Verhalten', ser('Nils Noirs Sherlock Holmes', '')) is None  # no number: kept
    assert eh('Nils Noirs Sherlock Holmes, Staffel 8 - Folge 3: Zwei tote Männer', ser('Nils Noirs Sherlock Holmes', '5')) is None
    assert eh('Folge 52: Fall 103: Der Fall der Felle/Fall 104: Der komische Besuch', ser('Die Fuchsbande', '52')) == 'Der Fall der Felle / Der komische Besuch'
    assert eh('Folge 52: Fall 103: Der Fall der Felle', ser('Die Fuchsbande', '51')) is None
    ob = A.own_brackets662a
    assert ob('Always my Girl: Ein Enemies-to-Lovers Second Chance, New Adult, Sport-Liebesroman (Western Wildcats Hockey) (OBO Christmas Hearts - Tag 18 1)',
              ser('Western Wildcats Hockey', '')) == 'Always my Girl: Ein Enemies-to-Lovers Second Chance, New Adult, Sport-Liebesroman'
    assert ob('Always my Girl (Western Wildcats Hockey)', ser('Western Wildcats Hockey', '')) is None  # one own bracket: the older rules decide
    assert ob('Always my Girl (Western Wildcats Hockey) (Book Club Edition)', ser('Western Wildcats Hockey', '')) is None


def test_tropes():
    tr = A.trope_tail661a
    assert tr('Iris: An Athlete Hero, Forced Proximity, International Race to Save Lives') == 'Iris'
    assert tr('Devil May Care: Enemies-to-Lovers Standalone Romance') == 'Devil May Care'
    assert tr('Druckfrisch Verliebt: Eine Second-Chance-Romanze zwischen Rivalen, die zu Liebenden werden. (Romantik am Arbeitsplatz)') == 'Druckfrisch Verliebt'
    assert tr('Always my Girl: Ein Enemies-to-Lovers Second Chance, New Adult, Sport-Liebesroman') == 'Always my Girl'
    for t in ('Crossing The Line: An MM Enemies To Lovers Romance', 'Love: A Fake Dating Story', 'Apollo: The Untold Story of the Mission',
              'Second Chances: A Guide to Starting Over After Divorce'):
        assert tr(t) is None, t


def test_prefix_cut_keeps_pack_tagline_title():
    p = A.own_prefix_title574
    assert p('Zerbrochener Himmel: Die komplette apokalyptische Horrorsaga', ser('Zerbrochener Himmel', '1-8')) is None
    assert p('Dead Drift: The First Season', ser('Dead Drift', '1-5')) is None
    assert p('Sick F*ck: Extreme Horror', ser('Sick F*ck', '1')) is None
    assert p('Lockwood & Co.: The Hollow Boy', ser('Lockwood & Co.', '3')) == 'The Hollow Boy'
    assert p('Dune: The Final Battle', ser('Dune', '3')) == 'The Final Battle'


def test_subtitle_brackets_and_truncated_tail():
    assert nb('The Essential Guide for Understanding the Sharks of the World (Shark Week Author, Ocean Biology Books, Great White Shark, '
              'Aquatic History, Science and Nature Books,', ['Greg Skomal'], 'english') == 'The Essential Guide for Understanding the Sharks of the World'
    assert nb('Poems (Love, Loss, Hope)', ['X Y'], 'english') == 'Poems (Love, Loss, Hope)'
    # an ad bracket at the end goes alone, a credit bracket stays
    assert nb('Weltkriegs-Thriller über ein deutsches U-Boot im Einsatz (Spannende U-Boot Romane von EK-2 Publishing)', ['X Y']) \
        == 'Weltkriegs-Thriller über ein deutsches U-Boot im Einsatz'
    assert nb('Reflections on the Nature of Science, Reality and Paradigm Shifts (Reflections by Jeff Carreira)', ['Jeff Carreira'], 'english') \
        == 'Reflections on the Nature of Science, Reality and Paradigm Shifts (Reflections by Jeff Carreira)'
    assert A.new_book_subtitle('Wie Sie Ihre Hormone Ins Gleichgewicht Bringen Und Abnehmen Können, Ohne Auf Ihre Lieblingsspeisen ... Menschen! 2)',
                               ser('Intermittierendes Fasten Für Außergewöhnliche Menschen!.', '2'), [], 'german', 'X', authors=['Allan Le Grand']) \
        == 'Wie Sie Ihre Hormone Ins Gleichgewicht Bringen Und Abnehmen Können, Ohne Auf Ihre Lieblingsspeisen'
    # another number: unchanged
    assert A.new_book_subtitle('Wie Sie Ihre Hormone Ins Gleichgewicht Bringen Und Abnehmen Können ... Menschen! 3)',
                               ser('Intermittierendes Fasten Für Außergewöhnliche Menschen!.', '2'), [], 'german', 'X', authors=['X Y']).endswith('3)')
