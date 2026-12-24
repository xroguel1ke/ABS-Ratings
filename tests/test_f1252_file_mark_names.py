"""F1252 ('Isaac Asimov, Foundation and Earth (01 of 26)', 'WWC01S01'): marks named after the files of a download become 'Part 1' ..."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import chapter_audio as CA

N = lambda f, n, a=1: [f.format(i, n) for i in range(a, a + n)]
def F(ts, title, *own, lang='English'): return A.file_marks1252(ts, lang, title, A.chapter_words1252(title, *own))


@pytest.mark.parametrize('ts, title, own, word', [
    (N('Isaac Asimov, Foundation and Earth ({:02} of {})', 26), 'Foundation and Earth', ['Isaac Asimov'], 'Part'), (N('{:03}/{} Dragonsblood', 130), 'Dragonsblood', [], 'Part'), (N('Cities of the Plain {}-{}', 7), 'Cities of the Plain', [], 'Part'),
    (N('{:03} of {}', 102), 'The Road', [], 'Part'), (N('1984 - {:02}', 9), '1984', [], 'Part'), (N('Twilight Company {}-{}', 43), 'Battlefront: Twilight Company', [], 'Part'), (N('Pompeii {}', 9), 'Pompeii: A Novel', [], 'Part'), (N('Wundersmith Chapter {:02}', 29), 'Wundersmith: The Calling', [], 'Chapter'), (N('{0} - Loyalists: Chapter {0}', 94), 'Loyalists', [], 'Chapter'), (N('Dissolution - CD {:02}', 12), 'Dissolution', [], 'CD'),
    (N("{:02}_Rosemary's_Baby", 6), "Rosemary's Baby", [], 'Part'), (N('Butchers Crossing {:02}', 16), 'Butcher’s Crossing', [], 'Part'), (N('{:02} 14', 11), '14', [], 'Part'), (N('Path Of Destruction (Book 1) {:02}', 12), 'Path of Destruction', ['Darth Bane', '1'], 'Part'),
    ([f'WWC{a:02}S{b:02}' for a in range(1, 14) for b in (1, 2)], 'White Wolf', [], 'Part'), ([f'PS001P{i:02}' for i in range(1, 5)], 'Perfect Shadow', [], 'Part')])
def test_becomes_the_position(ts, title, own, word):
    new = F(ts, title, *own); assert new == [f'{word} {i + 1}' for i in range(len(ts))] and F(new, title, *own) == new


def test_german():
    assert F(N('Patrick Sueskind - Das Parfum - {:02}', 70), 'Das Parfum', 'Patrick Süskind', lang='German')[-1] == 'Teil 70' and F(N('Unterleuten Kapitel {}', 9), 'Unterleuten', lang='German')[0] == 'Kapitel 1'
    assert F(N('Ensel und Krete - Part {:02}', 94), 'Ensel und Krete', lang='German')[1] == 'Teil 2'


@pytest.mark.parametrize('ts, title', [
    (N('{:02}', 9), 'Nine'), (N('Chapter {}', 9), 'Nine'), (N('Wells {}', 9), 'The Lost Lamp'), (N('HTTYD 02 How to Be a Pirate -{:02}', 52), 'How to Be a Pirate'), (N('The Lost Lamp {:02}', 9, 0), 'The Lost Lamp'),
    (N('The Lost Lamp {:02}', 5) + N('The Lost Lamp {:02}', 4, 7), 'The Lost Lamp'), (N('The Lost Lamp - Chapter {}', 9) + ['The Lost Lamp - Epilogue'], 'The Lost Lamp'), (['The Lost Lamp Part 1, Chapter 1', 'The Lost Lamp Part 1, Chapter 2', 'The Lost Lamp Part 2, Chapter 1'], 'The Lost Lamp'),
    (['WWC01S01', 'WWC01S02', 'WWC02S01'], 'White Wolf'), ([f'QRC{a:02}S{b:02}' for a in (1, 2) for b in (1, 2)], 'White Wolf'), (['The Lost Lamp 1', 'The Lost Lamp 2'], 'The Lost Lamp'), (['PS001P01', 'PS001P02'], 'Perfect Shadow'), (N('Day {}', 9), 'The Lost Lamp'), (N('Scene {}', 9), 'The Lost Lamp'), (N('Der Schimmelreiter, Folge {}', 9), 'Der Schimmelreiter'),
    (N('Day {}', 9), 'The Day of the Jackal'), (N('Letter {}', 9), 'The Last Letter from Your Lover'), (N('{}', 9), '1984'), (N('Chapter {}', 9), '14'), (N('Night {}', 9), 'Night Shift: Stories')])
def test_stays(ts, title): assert F(ts, title) == ts


def test_the_decision_still_knows_the_names_of_the_file(monkeypatch):
    chs = [{'start': i * 10.0, 'end': i * 10.0 + 10, 'title': t} for i, t in enumerate(N('The Lost Lamp {:02}', 12))]; new = [dict(c, title=f'Part {i + 1}') for i, c in enumerate(chs)]
    monkeypatch.setattr(A, 'journal_last', lambda *a: {'source': A.CH_NAMES1251, 'old': chs, 'new': new}); assert [c['title'] for c in A.chapter_raw1252('k', new)] == [c['title'] for c in chs]
    moved = [dict(c, start=c['start'] + 3) for c in new]; assert A.chapter_raw1252('k', moved) is moved
    monkeypatch.setattr(A, 'journal_last', lambda *a: {'source': 'chapter_check', 'old': chs, 'new': new}); assert A.chapter_raw1252('k', new) is new
    assert CA.numbered_parts(chs) and CA.numbered_parts(new) and A.chapters_poor(new, 120) == A.chapters_poor(chs, 120)
