import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abs_ratings as A, ebook_meta as E
import test_f835_review_package14c as T


def _it(folder, title, series, author='RinoZ', sf='X'): return {'path': f'/data/media/books/ebooks/{author}/{sf}/{folder}', 'media': {'metadata': {'title': title, 'seriesName': series, 'authorName': author}}}


def test_folder_of_series_and_number(monkeypatch):
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(E, '_AUDIO_BY750', {}); M = lambda *a, **k: E.folder_mismatch(_it(*a, **k))
    for f, t, s in (('06 - Chrysalis 6', 'Antvance into the Unknown', 'Chrysalis #6'), ('05 - 12 Miles Below V', 'The Warlock', '12 Miles Below #5'), ('04 - 12 Miles Below IV', 'The Mite Forge', '12 Miles Below #4'),
                    ("03 - Jake's Magical Market 3", 'Home Sweet Home', "Jake's Magical Market #3"), ('03 - The Dark Tower III', 'The Waste Lands', 'The Dark Tower #3'), ('Elydes, Book Two', 'Tides of Change', 'Elydes #2')):
        assert M(f, t, s) == '', f
        assert not E.hidden738(_it(f, t, s))                                       # the file's title 'Chrysalis 6' wiped year, genres and text
    for f, t, s in (('06 - Chrysalis 6', 'Season of Storms', 'The Witcher #6'), ('06 - Chrysalis 6', 'Season of Storms', 'Chrysalis #4'), ('04 - Chrysalis 6', 'Season of Storms', 'Chrysalis #6'), ('06 - Chrysalis 6', 'Season of Storms', '')):
        assert M(f, t, s), (f, s)
    it = _it('06 - Chrysalis 6', 'Season of Storms', 'Chrysalis #6'); it['media']['metadata']['authorName'] = 'Andrzej Sapkowski'; assert E.folder_mismatch(it)


REAL = E.folder_mismatch


def _state(monkeypatch, tmp_path, path=None, title='Nothing Alike', repaired=None, sub=None):
    """One run over a known e-book -> (is it due?, its state)."""
    seen = []; monkeypatch.setattr(E, 'series_folder885', lambda it: False); monkeypatch.setattr(E, 'repair_from_opf731', lambda *a: seen.append(1) or bool(repaired))
    real_run = E.run_task
    def run(mod, libs, sf, **k):
        monkeypatch.setattr(E, 'folder_mismatch', REAL); items = E.items
        monkeypatch.setattr(E, 'items', lambda l: [dict(i, path=path or i['path'], media={**i['media'], 'metadata': {**i['media']['metadata'], 'title': title}}) if l == 'E' else dict(i, media={**i['media'], 'metadata': {**i['media']['metadata'], 'subtitle': sub}}) for i in items(l)])
        monkeypatch.setattr(E, 'fields_step733', lambda lid, it, dry, st: None if repaired is not None else it['media']['metadata'].update(title='Other Folder Third Place'))
        seen.append(real_run(mod, libs, sf, **k)['due'])
    monkeypatch.setattr(E, 'run_task', run)
    try: s = T._run(monkeypatch, tmp_path)[0]
    finally: monkeypatch.setattr(E, 'run_task', real_run)
    return next(x for x in reversed(seen) if x is not None), s


def test_checked_book_is_not_due_in_every_run(monkeypatch, tmp_path):
    S = lambda **k: _state(monkeypatch, tmp_path, path=k.pop('path', '/m/ebooks/Terry Pratchett/Other Folder'), **k)
    due, s = S(); assert due == 1 and s.get('fm') and not s.get('mm')
    assert S()[0] == 0                                                              # was due for ever
    assert S(title='Another Book')[0] == 1 and S(title='Another Book')[0] == 0      # a changed title is another question
    assert S(title='Another Book', path='/m/ebooks/Terry Pratchett/Third Place')[0] == 1  # a moved folder too


def test_repair_that_does_not_stick_stops(monkeypatch, tmp_path):
    S = lambda: _state(monkeypatch, tmp_path, path='/m/ebooks/Terry Pratchett/Other Folder', repaired=True)[0]
    assert [S(), S(), S(), S()] == [1, 1, 0, 0]


def test_audiobook_in_the_folder_is_known_before_the_due_list(monkeypatch, tmp_path):
    p = '/m/ebooks/Terry Pratchett/Reaper Man'; monkeypatch.setattr(E, '_AUDIO_BY750', {})
    assert _state(monkeypatch, tmp_path, path=p, sub='Nothing Alike')[0] == 0        # the audiobooks were listed after the due list: due in every run
    assert _state(monkeypatch, tmp_path, path=p, sub='Something Else')[0] == 1
