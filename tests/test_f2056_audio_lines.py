"""F2056 - F2059 (2026-12-26, e-books 'Morgawr' 'NOW IN A NEW UNABRIDGED AUDIO EDITION, READ BY RAPHAEL CORKHILL', 'Apollo 13' 'An all-new recording of the landmark #1 bestseller!'): lines that speak only of the recording, e-books alone."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abs_ratings as A
import ebook_meta as E
import test_f944_description_source as W

TEXT = 'Mara knows that her mother is unusual. There are no doors in their house, and nobody may visit. When both move into the manor of a wealthy squire, she has to decide. Whom does she want to save, and what is she ready to give for it when nobody else in the whole village believes a single word of what she says about the house?'
GERMAN = 'Mara weiß, dass ihre Mutter ungewöhnlich ist. Es gibt keine Türen in ihrem Haus, und niemand darf zu Besuch kommen. Als beide in das Schloss eines reichen Herrn ziehen, muss sie sich entscheiden: Wen will sie retten, und was ist sie bereit dafür zu geben, wenn ihr sonst niemand im ganzen Dorf auch nur ein Wort glaubt?'
YES = ['NOW IN A NEW UNABRIDGED AUDIO EDITION, READ BY RAPHAEL CORKHILL', 'An all-new recording of the landmark #1 bestseller!', 'Read by Hugh Fraser', 'READ BY ACTOR CHARLIE THURSTON', 'Narrated by Lesley Manville', 'Narrated in duet style.', 'Gelesen von Andreas Fröhlich.', 'Performed by a full cast',
       'Includes a PDF of the Family Tree', '*Includes a Bonus PDF with charts and images.', '* This audiobook edition includes a downloadable PDF that contains a map from the book.', 'A bonus PDF is included, with maps, a Chain of Command hierarchy, a glossary, and other interesting facts and information.',
       'PLEASE NOTE: When you purchase this title, the accompanying PDF will be available in your Audible Library along with the audio.', 'For appendices with further details on the magic and characters, please download the supplementary PDF.', 'This audiobook includes forewords read by the authors, Frank Verstraete and Céline Broeckaert.',
       'Audible Original', 'An Audible Original drama', 'Exclusively from Audible', 'NOW AVAILABLE ON AUDIO!', 'Unabridged edition', 'A full-cast recording', 'The complete list of narrators includes Lindy Nettleton, Charles Carroll, and Fred Sullivan.', 'A Macmillan Audio production from Tor.com',
       'Penguin presents the audiobook edition of A Map of Days by Ransom Riggs', 'Written by Dan Abnett. Narrated by Toby Longworth. Run time 11hrs 29mins (approx).', 'Audio exclusive! Three bonus essays!', 'DIGITAL DOWNLOAD EXCLUSIVE: CHRISTOPHER PAOLINI AUTHOR INTERVIEW INCLUDED AT THE END OF RECORDING!',
       'Winner of the 2020 Audio Publishers Association Lifetime Achievement Award', '2016 Audie Award Finalist for Best Male Narrator', '"The pairing of Reynolds\'s narration with Sullivan\'s multilayered storytelling is outstanding." — AudioFile Magazine',
       'Erstmals in vollständiger Lesung', 'Endlich – Frank Schätzings Bestseller als Lesung', 'Ungekürzte Lesung mit Andreas Fröhlich', '(13 CDs, Laufzeit: 16h 20)', 'NATIONAL BESTSELLER • Read by Hugh Fraser']
NO = ['Read by millions around the world', 'READ BY MILLIONS', 'Narrated by Death', 'Narrated by the dead girl herself, the story moves backwards.', 'Narrated in two different wisecracking voices, and with adventures spanning the globe, this second installment is nothing short of a thrill ride.',
      'The recording of a murder', 'A new recording surfaces.', 'Listen to the silence...', 'Winner of the Hugo Award for Best Novel', 'Audie Murphy won the Medal of Honor.', 'This audiobook includes the novellas The Ice and The Fall.', 'This recording was the last sign of life of her father.', 'Includes a map of Middle-earth',
      "JRR Tolkien’s legacy of short stories which inhabit the realm of The Hobbit, for the first time.", 'The Ice is a companion novella. Previous books in the series should be listened to first.', 'Performed by Shakespeare’s company in 1603', 'Includes an introduction by the author.', 'Anna liest das Tagebuch.',
      'This audiobook features a compelling essay on free will from an internationally recognized authority on atheism.', 'Audiobook two of the Dark Imperium trilogy.', 'Gelesen wird nur nachts.', 'Penguin presents the audiobook edition of Only Human by Sylvain Neuvel, read', 'Includes a PDF of the map. Mara knows that her mother is unusual.', 'Unabridged and unafraid, she walks on.', 'Now available in paperback']


@pytest.mark.parametrize('s', YES)
def test_goes_at_an_ebook_and_stays_at_an_audiobook(s):
    for d in (f'<p>{s}</p><p>{TEXT}</p>', f'<p><b>{s}</b></p> <p>{TEXT}</p>', f'<p>{TEXT}</p><p><i>{s}</i></p>', f'<p><b>{s}</b> {TEXT}</p>', f'<p>{TEXT} <b>{s}</b></p>'):
        t = A.strip_audio_notes2056(d); assert t == f'<p>{TEXT}</p>' and A.strip_audio_notes2056(t) == t
        if 'BESTSELLER' not in s and 'A Macmillan Audio production' not in s and 'when you purchase' not in s.lower(): assert A.desc_tidy940(d) == d and A.build_description(d, {}, {}) == d  # the audiobook
    for d in (f'<p>{TEXT}</p><p>{s}</p><p>{TEXT}</p>', f'<p>{s}</p>', f'<p>{s}</p><p>Too short.</p>'): assert A.strip_audio_notes2056(d) == d


@pytest.mark.parametrize('s', NO)
def test_stays(s):
    for d in (f'<p>{s}</p><p>{TEXT}</p>', f'<p>{TEXT}</p><p>{s}</p>', f'<p>{TEXT} {s}</p>'): assert A.strip_audio_notes2056(d) == d


def test_capitals_whose_bold_print_got_lost():
    d = 'NOW IN A NEW UNABRIDGED AUDIO EDITION, READ BY RAPHAEL CORKHILL '
    for t in (f'“The action is fast.”— Booklist {TEXT}', TEXT, f'A young woman comes home. {TEXT}'): assert A.strip_audio_notes2056(d + t) == t
    t = f'<b>{d}For more than twenty years Terry Brooks has been a master.</b> {TEXT}'; assert A.strip_audio_notes2056(t) == '<b>' + t[3 + len(d):]
    for t in (f'THE DEAD ARE READ BY THE LIVING {TEXT}', f'HE DISAPPEARED. NOW HE IS BACK. {TEXT}'): assert A.strip_audio_notes2056(t) == t
    assert A.strip_audio_notes2056(None) is None and A.strip_audio_notes2056('') == ''


@pytest.mark.parametrize('line', ['An all-new recording of the landmark #1 bestseller!', 'Narrated in duet style.', 'NOW IN A NEW UNABRIDGED AUDIO EDITION, READ BY RAPHAEL CORKHILL', 'Includes a PDF of the Family Tree', 'READ BY ACTOR CHARLIE THURSTON'])
def test_the_stock_and_the_hand_over(monkeypatch, line):
    d = f'<p><b>{line}</b></p><p>{TEXT}</p>'; good = f'<p>{TEXT}</p>'
    w = W.World(monkeypatch, [('e', 'EB', 'F', 'Mara', d), ('h', 'HB', 'F', 'Mara', d, {'narr': 'Raphael Corkhill'})]); W.once(w, 'e'); assert w['e'] == good and w['h'] == d
    w = W.World(monkeypatch, [('e', 'EB', 'F', 'Mara', 'Too short.'), ('h', 'HB', 'F', 'Mara', d, {'narr': 'Raphael Corkhill'})]); W.once(w, 'e'); assert w['e'] == good and w['h'] == d
    for x in ({'tags': ['lock_description']},): W.once(W.World(monkeypatch, [('e', 'EB', 'F', 'Mara', d, x)]))
    w = W.World(monkeypatch, [('e', 'EB', 'F', 'Mara', d)]); monkeypatch.setattr(A, 'MANUAL_FIELDS', {'EB_e': {'description': 1}}); W.once(w)
    assert E.desc_choice755(d, 'English')[0] == good == E.desc_choice755('', 'English', '', '', d)[0] == E.desc_choice755('', 'English', d)[0] and E.desc_choice755(good, 'English', '', '', d)[0] is None


def test_german():
    for s in ('Erstmals in vollständiger Lesung', 'Gelesen von Andreas Fröhlich'): assert E.desc_choice755(f'<p><b>{s}</b></p><p>{GERMAN}</p>', 'German')[0] == f'<p>{GERMAN}</p>'


def test_advertising_alone_is_not_a_line_about_the_recording():
    """'Hounded' (dry run 2026-12-26): the list of the series went with the reason 'line about the recording removed'."""
    ad = "<p>Don’t miss any of Kevin Hearne’s phenomenal Iron Druid Chronicles novels: <i>Hounded</i> | <i>Hexed</i> | <i>Hammered</i></p>"
    d = f'<p>{TEXT}</p> {ad}'
    assert A.strip_promo_tail(d) != d and A.strip_audio_notes2056(d) == d and E.desc_choice755(d, 'English') == (None, '', None)
    assert A.strip_audio_notes2056(f'<p><b>Narrated in duet style.</b></p><p>{TEXT}</p>') == f'<p>{TEXT}</p>'


# ---- second review
@pytest.mark.parametrize('s', ['Penguin presents the audiobook edition of the story of a girl who loses her brother in the war and finds him again.', 'Written by candlelight in a cell. Narrated by the prisoner himself, this is a story of guilt.', 'Written by a dying man. Read by his daughter, the letters change everything.',
    'Written by Agatha Christie. Narrated by Captain Hastings, the case leads to Styles.', '“A gripping story of love and war, with an unforgettable heroine.” – AudioFile', '"A complex mystery with a twist that nobody will see coming." (AudioFile magazine)', 'Duration: 3 days, the time she has to find the bomb', 'Running time: 48 hours until the city drowns',
    "Mara reads the new recording of her dead father's voice", "An all-new recording of the president's last call is found", 'This recording was recorded by the killer himself and sent to Detective Marsh', 'The recording includes the voice of the murdered girl', 'This recording contains a secret message that will change the war',
    'This program is performed by androids who believe they are human', 'Read by the Queen of England', 'Winner of the 2015 Audie Award and the Hugo Award', 'A full-cast production of Hamlet goes wrong at the school', 'Narrated by Lady Mara Squire'])
def test_a_sentence_of_the_story_stays(s): test_stays(s)


@pytest.mark.parametrize('s', ['Written by Sandy Mitchell. Run time 9 hours and 30 minutes.', 'Written by Dan Abnett. Narrated by Toby Longworth', 'Penguin presents the audiobook edition of The Humans by Matt Haig, read by Mark Meadows', 'This program is read by the author', 'The audio includes an interview between the author and the narrator.', 'Running Time: 9:30',
    '"Fry\'s Holmes is crisp and high-handed, his Watson enthusiastic and bemused, and the rest of the narration colorful without being mannered. Have fun. Winner of AudioFile Earphones Award." (<i>AudioFile </i>magazine)', '“Narrator Ann Reed is a delight.” – AudioFile Magazine'])
def test_a_line_about_the_recording_goes(s):
    for d in (f'<p>{s}</p><p>{TEXT}</p>', f'<p>{TEXT}</p><p>{s}</p>'): assert A.strip_audio_notes2056(d) == f'<p>{TEXT}</p>'
