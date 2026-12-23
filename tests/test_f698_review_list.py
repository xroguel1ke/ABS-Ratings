"""F698 (user 2026-12-15: "speziell darauf achten dass nicht ständig schon erledigte sachen auf der prüfliste liegen bleiben"): every run
re-checks all open review entries (listing + caches) and closes the done ones; duplicates of one book + kind merge; length problems of a
verified recording are chain download orders; short single stories keep their one chapter; Audible's authors of the same verified
recording win; franchise books raise no folder-number question; abs_verify skips another edition of the same title as a same-length
sibling (Homo Deus); a weak Hardcover match without a year still gets the Open Library year (Path of Destruction).
Fixtures = the live review_queue.json entries of 2026-12-15 (titles, candidates, reasons, lengths)."""
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
os.environ.setdefault('CONFIG_DIR', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
import abs_ratings as A  # noqa: E402
import year_source as Y  # noqa: E402
from test_shadow_p1 import run_book, _product, last  # noqa: E402

L = 'L698'
OLD = '2026-11-10T06:50:30+00:00'


def _ts(hours_ago):
    return (datetime.now(timezone.utc) - timedelta(hours=hours_ago)).isoformat(timespec='seconds')


def _item(iid, title, minutes, asin=None, chapters=0, files=1, authors=('A',), narrators=('N',), series='', rel=None, tags=()):
    return {'id': iid, 'relPath': rel or f"X/{title}", 'mediaType': 'book',
            'media': {'metadata': {'title': title, 'asin': asin, 'authorName': ', '.join(authors), 'narratorName': ', '.join(narrators),
                                   'seriesName': series, 'publishedYear': '2021'},
                      'duration': minutes * 60.0, 'numChapters': chapters, 'numAudioFiles': files, 'tags': list(tags)}}


def _entry(iid, title, kind, cand, reason='', ts=OLD, run='r1', **kw):
    return dict({'key': f"{L}_{iid}", 'title': title, 'kind': kind, 'candidate': cand, 'reason': reason, 'evidence': [], 'run': run,
                 'created_run': run, 'ts': ts, 'status': 'open'}, **kw)


class _Env:
    """Temp review / redownload / export files, a chapter cache and results; restored afterwards."""
    def __init__(self, queue, rd=None, chapters=None, results=None, dry=False):
        self.d = tempfile.mkdtemp()
        self.q, self.rd, self.ch, self.res, self.dry = queue, rd or {}, chapters or {}, results or {}, dry

    def __enter__(self):
        self.saved = (A.REVIEW_FILE, A.REDOWNLOAD_FILE, A.REVIEW_EXPORT_FILE, A.RESULTS_FILE, A.DRY_RUN, list(A._AUDCH698), dict(A.RESULTS),
                      dict(A.MANUAL_FIELDS), A.abs_update, A.BROKEN_AUDIO_FILE)
        A.REVIEW_FILE, A.REDOWNLOAD_FILE = os.path.join(self.d, 'review_queue.json'), os.path.join(self.d, 'redownload.json')
        A.REVIEW_EXPORT_FILE, A.RESULTS_FILE = os.path.join(self.d, 'review.json'), os.path.join(self.d, 'results.json')
        A.BROKEN_AUDIO_FILE = os.path.join(self.d, 'broken_audio.tsv')
        json.dump(self.q, open(A.REVIEW_FILE, 'w')); json.dump(self.rd, open(A.REDOWNLOAD_FILE, 'w'))
        json.dump(self.res, open(A.RESULTS_FILE, 'w'))
        A._AUDCH698[:] = [self.ch]; A.RESULTS.clear(); A.RESULTS.update(self.res); A.DRY_RUN = self.dry
        self.writes = []
        A.abs_update = lambda iid, key, title, upd, old, src, *a, **k: self.writes.append((key, upd, old, src)) or True
        for k_ in A.REVAL698: A.REVAL698[k_] = 0
        return self

    def __exit__(self, *a):
        (A.REVIEW_FILE, A.REDOWNLOAD_FILE, A.REVIEW_EXPORT_FILE, A.RESULTS_FILE, A.DRY_RUN, ch_, res_, mf_, A.abs_update, A.BROKEN_AUDIO_FILE) = self.saved
        A._AUDCH698[:] = ch_; A.RESULTS.clear(); A.RESULTS.update(res_); A.MANUAL_FIELDS.clear(); A.MANUAL_FIELDS.update(mf_)

    def queue(self):
        return json.load(open(A.REVIEW_FILE))

    def by(self, title, cand=None):
        return [x for x in self.queue() if x['title'] == title and (cand is None or x['candidate'] == cand)]


def _aud(minutes, extra=()):
    """A cached Audible chapter list of that length (chapter_check's cache form)."""
    chs, t = [[0.0, 15.0, 'Opening Credits']], 15.0
    body = minutes * 60.0 - 15.0 - sum(e[1] for e in extra)
    chs.append([t, body, 'Chapter One']); t += body
    for name, ln in extra: chs.append([t, ln, name]); t += ln
    return {'ts': 1, 'aud': [chs, 2.0, 2.0]}


# ------------------------------------------------------------------------------------------------------------------- 1 re-validation
def test_length_entries_close_when_the_file_fits_now():
    q = [_entry('hr', "Heaven's River", 'too_long', '26', "the audio is 26 min longer than Audible's edition of 1017 min: 11 min of audio from "
                "5h 21m are in the file twice (97 pauses repeat 24m 58s later)", ts='2026-12-10T13:03:35+00:00'),
         _entry('bw', 'The Book That Wouldn’t Burn', 'too_long', '29', "the audio is 29 min longer than Audible's edition of 1348 min: 5 min "
                "of audio from 13h 47m are in the file twice (66 pauses repeat 29m 2s later)"),
         _entry('ss', 'Shadow Scale', 'too_long', '9', "the audio is 9 min longer than Audible's edition of 1089 min: 8 min of audio from 12m 13s "
                "are in the file twice (91 pauses repeat 8m 18s later)"),
         _entry('cm', 'Crown of Midnight', 'incomplete', '23', "the audio file is 23 min shorter than its chapters and Audible's runtime - "
                "incomplete download or a shorter edition?")]
    items = [_item('hr', "Heaven's River", 1018.2, 'B088C4DBYP'), _item('bw', 'The Book That Wouldn’t Burn', 1348, 'B0B9P72LZC'),
             _item('ss', 'Shadow Scale', 1098, 'B00RET0WYY'), _item('cm', 'Crown of Midnight', 722, 'B00FN1QOD8')]
    rd = {f"{L}_ss": {'kind': 'too_long', 'asin': 'B00RET0WYY'}, f"{L}_bw": {'kind': 'too_long', 'asin': 'B0B9P72LZC'},
          f"{L}_cm": {'kind': 'incomplete', 'asin': 'B00FN1QOD8'}}
    # Heaven's River: only the result's whole-minute runtime is cached (compare column) - The Book That Wouldn't Burn: the chapter cache
    res = {f"{L}_hr": {'asin': 'B088C4DBYP', 'status': 'ok', 'compare': {'Laufzeit': ['1043 min', '1017 min', '']}}}
    with _Env(q, rd, {'B0B9P72LZC': _aud(1348), 'B00RET0WYY': _aud(1089), 'B00FN1QOD8': _aud(745)}, res) as e:
        assert A.review_revalidate698(L, items) == 4
        hr, bw = e.by("Heaven's River")[0], e.by('The Book That Wouldn’t Burn')[0]
        assert hr['status'] == 'resolved' and "as long as Audible's edition now (1017 min)" in hr['closed_reason'], hr
        assert bw['status'] == 'resolved' and bw['closed_by'] == 'revalidate698' and bw['closed_run'] == A.RUN_ID and bw['closed_ts']
        assert e.by('Shadow Scale')[0]['status'] == 'open'  # still 9 min longer
        assert e.by('Crown of Midnight')[0]['status'] == 'open'  # still 23 min short
        rd2 = json.load(open(A.REDOWNLOAD_FILE))
        assert f"{L}_bw" not in rd2 and f"{L}_ss" in rd2 and f"{L}_cm" in rd2  # the chain drops record + job of the fixed book
        assert A.REVAL698['resolved'] == 2 and A.REVAL698['redownload'] == 1


def test_incomplete_core_runtime_and_duplicates_merge():
    # Wolves of the Calla / Archmage / The Magicians' Guild: Nov 10 + Dec 12 entries of the same book + kind - the newest stays
    q = [_entry('wc', 'Wolves of the Calla', 'incomplete', '32'), _entry('mg', "The Magicians' Guild", 'incomplete', '64'),
         _entry('am', 'Archmage', 'incomplete', '27'),
         _entry('wc', 'Wolves of the Calla', 'incomplete', '18', ts='2026-12-12T01:31:27+00:00', run='20261212-023009'),
         _entry('am', 'Archmage', 'incomplete', '28', ts='2026-12-12T01:31:51+00:00', run='20261212-023009'),
         _entry('mg', "The Magicians' Guild", 'incomplete', '63', ts='2026-12-12T01:32:58+00:00', run='20261212-023009'),
         _entry('ec', 'Legends & Lattes', 'incomplete', '50')]
    items = [_item('wc', 'Wolves of the Calla', 1548, 'B002UUMS76'), _item('am', 'Archmage', 834, 'B0118JEFUW'),
             _item('mg', "The Magicians' Guild", 859, 'B002UZZE6S'), _item('ec', 'Legends & Lattes', 440, 'B0EC')]
    # Legends & Lattes: 57 min end credits - the core runtime (without extra chapters) decides, like chapter_check's core_len
    ch = {'B002UUMS76': _aud(1566), 'B0118JEFUW': _aud(862), 'B002UZZE6S': _aud(922), 'B0EC': _aud(497, [('End Credits', 57 * 60)])}
    with _Env(q, {}, ch) as e:
        A.review_revalidate698(L, items)
        for t_, old_, new_ in (('Wolves of the Calla', '32', '18'), ('Archmage', '27', '28'), ("The Magicians' Guild", '64', '63')):
            assert e.by(t_, old_)[0]['status'] == 'merged' and f"('{new_}')" in e.by(t_, old_)[0]['closed_reason'], e.by(t_)
            assert e.by(t_, new_)[0]['status'] == 'open'
        assert e.by('Legends & Lattes')[0]['status'] == 'resolved'
        assert A.REVAL698['merged'] == 3


def test_duplicate_file_chapters_asin_authors_applied():
    q = [_entry('qw', 'The Quantum War', 'duplicate_file', '03 - The Quantum War {Kunsken, Derek}.m4b'),
         _entry('ch', 'The Martian', 'chapters', 'no chapters', 'the book has no chapters ...'),
         _entry('ce', 'Cell', 'asin', 'B0036MRIRM', 'weak evidence for an ASIN change'),
         _entry('ir', 'Iron Gold', 'asin', 'B0DWVBTHZM', 'weak evidence for an ASIN change'),
         _entry('wq', 'Dissolution', 'authors', 'Richard Lee Byers', ctx={'authors': ['Richard Lee Byers']})]
    items = [_item('qw', 'The Quantum War', 1200, files=1), _item('ch', 'The Martian', 650, chapters=31),
             _item('ce', 'Cell', 600, 'B0036MRIRM'), _item('ir', 'Iron Gold', 1500, 'B07'),
             _item('wq', 'Dissolution', 700, authors=('Richard Lee Byers',))]
    with _Env(q) as e:
        A.review_revalidate698(L, items)
        assert e.by('The Quantum War')[0]['status'] == 'resolved'
        assert e.by('The Martian')[0]['closed_reason'] == 'the book has 31 chapters now'
        assert e.by('Cell')[0]['status'] == 'resolved' and e.by('Iron Gold')[0]['status'] == 'open'
        assert e.by('Dissolution')[0]['status'] == 'resolved'
    # a doubled listing stays (ABS still lists the file twice)
    it = _item('qw', 'The Quantum War', 2400, files=2)
    it['media']['audioFiles'] = [{'ino': '7', 'metadata': {'filename': 'a.m4b'}}, {'ino': '7', 'metadata': {'filename': 'a.m4b'}}]
    with _Env([_entry('qw', 'The Quantum War', 'duplicate_file', 'a.m4b')]) as e:
        A.review_revalidate698(L, [it])
        assert e.by('The Quantum War')[0]['status'] == 'noted'  # F1114: kept, but no question for you


def test_series_folder_question_franchise_and_agreement():
    q = [_entry('lj', 'Light of the Jedi', 'series', 'folder 1 / Audible #4', ts='2026-12-15T13:32:59+00:00'),
         _entry('rs', 'The Rising Storm', 'series', 'folder 2 / Audible #5'),
         _entry('xx', 'Some Book', 'series', 'folder 3 / Audible #4'),
         _entry('yy', 'Other Book', 'series', 'folder 3 / Audible #4')]
    items = [_item('lj', 'Light of the Jedi', 600, authors=('Charles Soule',), series='Star Wars: The High Republic Phase I #1, Star Wars',
                   rel='Charles Soule/Star Wars/01 - Light of the Jedi {Marc Thompson}'),
             # the fixed list alone decides (no franchise series in the listing)
             _item('rs', 'The Rising Storm', 600, authors=('Cavan Scott',), rel='Cavan Scott/02 - The Rising Storm {Marc Thompson}'),
             _item('xx', 'Some Book', 600, series='Some Series #3', rel='A/Some Series/03 - Some Book {N}'),
             _item('yy', 'Other Book', 600, series='Other Series #4', rel='A/Other Series/04 - Other Book {N}')]
    with _Env(q) as e:
        A.review_revalidate698(L, items)
        assert e.by('Light of the Jedi')[0]['status'] == 'resolved' and 'franchise' in e.by('Light of the Jedi')[0]['closed_reason']
        assert e.by('The Rising Storm')[0]['status'] == 'resolved'
        assert e.by('Some Book')[0]['status'] == 'open'  # folder 3 still differs from Audible's #4
        assert e.by('Other Book')[0]['status'] == 'resolved'  # the folder was renamed to 04


def test_short_single_story_accepted_longer_book_not():
    q = [_entry('gu', 'Guns', 'chapters', 'replaced_file', 'the audio file was replaced and its 1 chapters sit at only 0% of its pauses'),
         _entry('rv', 'The Road Virus Heads North', 'chapters', 'replaced_file', 'its 1 chapters sit at only 0%'),
         _entry('cp', 'A Change of Plans', 'chapters', 'replaced_file', 'its 3 chapters sit at only 50%'),
         _entry('st', 'Stiff', 'chapters', 'no chapters', 'the book has no chapters ...'),
         _entry('fr', 'Fresh Story', 'chapters', 'no chapters', ts=_ts(3))]
    items = [_item('gu', 'Guns', 48, 'B00BC02IH0', chapters=1), _item('rv', 'The Road Virus Heads North', 63, 'B002V1A0JM', chapters=1),
             _item('cp', 'A Change of Plans', 44, 'B088X5X8XJ', chapters=3), _item('st', 'Stiff', 479, 'B002V0AAEI', chapters=0),
             _item('fr', 'Fresh Story', 30, 'B0FR', chapters=0)]
    rd = {f"{L}_gu": {'kind': 'chapters'}, f"{L}_st": {'kind': 'chapters'}}
    with _Env(q, rd) as e:
        A.review_revalidate698(L, items)
        for t_ in ('Guns', 'The Road Virus Heads North'):
            x = e.by(t_)[0]
            assert x['status'] == 'accepted' and 'one chapter is fine' in x['closed_reason'], x
        assert e.by('A Change of Plans')[0]['status'] == 'open'  # 3 chapters
        assert e.by('Stiff')[0]['status'] == 'open'  # 8 h: no short story
        assert e.by('Fresh Story')[0]['status'] == 'open'  # not one night old: the night's F631 alignment comes first
        rd2 = json.load(open(A.REDOWNLOAD_FILE))
        assert f"{L}_gu" not in rd2 and f"{L}_st" in rd2
        # an accepted short story gets no chapter entry again; a resolved entry reopens when the problem comes back
        A._add_review(f"{L}_gu", 'Guns', 'chapters', 'replaced_file', 'again')
        A._add_review(f"{L}_gu", 'Guns', 'chapters', 'a single chapter', 'again')
        assert [x['status'] for x in e.by('Guns')] == ['accepted']
    assert A.short_single698(48 * 60, 1) and A.short_single698(70 * 60, 0)
    assert not A.short_single698(71 * 60, 1) and not A.short_single698(44 * 60, 3) and not A.short_single698(0, 0)


def test_add_review_reopens_resolved_and_merges_older():
    q = [_entry('hr', "Heaven's River", 'too_long', '26', status='resolved', closed_reason='x', closed_run='r', closed_by='revalidate698'),
         _entry('wc', 'Wolves of the Calla', 'incomplete', '32')]
    with _Env(q) as e:
        A._add_review(f"{L}_hr", "Heaven's River", 'too_long', '26', 'longer again')
        x = e.by("Heaven's River")[0]
        assert x['status'] == 'open' and 'closed_reason' not in x and x['reason'] == 'longer again'
        A._add_review(f"{L}_wc", 'Wolves of the Calla', 'incomplete', '18', 'still short')
        assert e.by('Wolves of the Calla', '32')[0]['status'] == 'merged' and e.by('Wolves of the Calla', '18')[0]['status'] == 'open'
        A._add_review(f"{L}_wc", 'Wolves of the Calla', 'incomplete', '18', 'still short')
        assert len(e.by('Wolves of the Calla')) == 2


def test_dry_run_counts_but_writes_nothing():
    q = [_entry('qw', 'The Quantum War', 'duplicate_file', 'x.m4b')]
    with _Env(q, dry=True) as e:
        A.review_revalidate698(L, [_item('qw', 'The Quantum War', 1200, files=1)])
        assert e.by('The Quantum War')[0]['status'] == 'open' and A.REVAL698['resolved'] == 1
        A.review_summary698()
        assert A.REVAL698['resolved'] == 0


# ------------------------------------------------------------------------------------------------------------------- 5 authors
EOTW = 'The End of the World As We Know It'


def test_authors_entry_live_end_of_the_world_closes_without_write():
    # live 2026-12-15: ABS has 'Christopher Golden, Brian Keene, Stephen King' since the co-author write of 2026-12-12, and Audible's own
    # credits of B0DPJJM5NJ name Stephen King too ('Stephen King - introduction', 'Stephen King') - the question is settled, nothing removed
    q = [_entry('ew', EOTW, 'authors', 'Christopher Golden, Brian Keene', 'Audible names other authors for the same recording (ABS: Stephen King)',
                ctx={'authors': ['Christopher Golden', 'Brian Keene']}, ts='2026-12-12T01:31:32+00:00')]
    res = {f"{L}_ew": {'asin': 'B0DPJJM5NJ', 'status': 'ok', 'compare': {
        'Autor': ['Stephen King', 'Christopher Golden - editor, Brian Keene - editor, Stephen King - introduction, Stephen King', ''],
        'Sprecher': ['Sean Patrick Hopkins, Adenrele Ojo', 'Sean Patrick Hopkins, Adenrele Ojo', ''], 'Laufzeit': ['1633 min', '1632 min', '']}}}
    it = _item('ew', EOTW, 1633, 'B0DPJJM5NJ', authors=('Christopher Golden', 'Brian Keene', 'Stephen King'), narrators=('Sean Patrick Hopkins', 'Adenrele Ojo'))
    with _Env(q, results=res) as e:
        A.review_revalidate698(L, [it])
        x = e.by(EOTW)[0]
        assert not e.writes and x['status'] == 'resolved' and 'Stephen King' in x['closed_reason'], x
    # ABS 'Stephen King' alone while Audible credits him (introduction): no write, the question stays yours
    it = _item('ew', EOTW, 1633, 'B0DPJJM5NJ', authors=('Stephen King',), narrators=('Sean Patrick Hopkins',))
    with _Env([dict(q[0])], results=res) as e:
        A.review_revalidate698(L, [it])
        assert not e.writes and e.by(EOTW)[0]['status'] == 'open'


def test_authors_entry_writes_audible_authors_of_the_verified_recording():
    q = [_entry('ew', EOTW, 'authors', 'Christopher Golden, Brian Keene', 'Audible names other authors for the same recording (ABS: Stephen King)',
                ctx={'authors': ['Christopher Golden', 'Brian Keene']})]
    res = {f"{L}_ew": {'asin': 'B0DPJJM5NJ', 'status': 'ok', 'compare': {
        'Autor': ['Stephen King', 'Christopher Golden, Brian Keene', ''], 'Sprecher': ['Ray Porter', 'Ray Porter, Jason Culp', ''],
        'Laufzeit': ['1500 min', '1500 min', '']}}}
    it = _item('ew', EOTW, 1500.5, 'B0DPJJM5NJ', authors=('Stephen King',), narrators=('Ray Porter',))
    with _Env(q, results=res) as e:
        A.review_revalidate698(L, [it])
        assert e.writes == [(f"{L}_ew", {'authors': [{'name': 'Christopher Golden'}, {'name': 'Brian Keene'}]},
                             {'authors': [{'name': 'Stephen King'}]}, 'audible_authors698')]
        assert e.by(EOTW)[0]['status'] == 'resolved' and A.REVAL698['authors'] == 1
    # not: another recording (runtime 10 min off), lock_authors, authors you set, another ASIN than the result's
    for it_, mf_, res_ in ((_item('ew', EOTW, 1510, 'B0DPJJM5NJ', authors=('Stephen King',), narrators=('Ray Porter',)), {}, res),
                           (_item('ew', EOTW, 1500, 'B0DPJJM5NJ', authors=('Stephen King',), narrators=('Ray Porter',), tags=('lock_authors',)), {}, res),
                           (_item('ew', EOTW, 1500, 'B0DPJJM5NJ', authors=('Stephen King',), narrators=('Ray Porter',)), {f"{L}_ew": {'authors': {}}}, res),
                           (_item('ew', EOTW, 1500, 'B0OTHER', authors=('Stephen King',), narrators=('Ray Porter',)), {}, res)):
        with _Env([dict(q[0])], results=res_) as e:
            A.MANUAL_FIELDS.update(mf_)
            A.review_revalidate698(L, [it_])
            assert not e.writes and e.by(EOTW)[0]['status'] == 'open'


def test_book_step_audible_authors_win():
    p = _product('B0DPJJM5NJ', EOTW, ['Christopher Golden', 'Brian Keene'], ['Ray Porter'], 1500)
    A.DRY_REVIEW.clear()
    c = run_book(f"Stephen King/{EOTW} {{Ray Porter}}", {'title': EOTW, 'authors': [{'name': 'Stephen King'}], 'narrators': ['Ray Porter'],
                                                          'asin': p['asin']}, p, new=False)
    assert [x['name'] for x in last(c, 'authors')] == ['Christopher Golden', 'Brian Keene'], c
    assert not [x for x in A.DRY_REVIEW if x['kind'] == 'authors']
    # Audible credits the ABS author in a role (introduction): no replacement, the review question as before
    p = _product('B0DPJJM5N2', EOTW, ['Christopher Golden', 'Brian Keene', 'Stephen King - introduction'], ['Ray Porter'], 1500)
    A.DRY_REVIEW.clear()
    c = run_book(f"Stephen King/{EOTW} 2 {{Ray Porter}}", {'title': EOTW, 'authors': [{'name': 'Stephen King'}], 'narrators': ['Ray Porter'],
                                                            'asin': p['asin']}, p, new=False)
    w_ = last(c, 'authors')
    assert w_ is None or 'Stephen King' in [u['name'] for u in w_], c  # never removed while Audible credits him
    # F621's control: two people one letter apart is a spelling question - never replaced
    assert A.near_names698(['Ann Smith'], ['Ann Smyth'])
    assert not A.near_names698(['Stephen King'], ['Christopher Golden', 'Brian Keene']) and not A.near_names698(['Ann Smith'], ['Ann Smith'])


# ------------------------------------------------------------------------------------------------------------------- 2 chain orders
def test_download_kind698():
    ok = {'asin': 'B1', 'status': 'ok'}
    tl = lambda why, **kw: dict({'kind': 'too_long', 'candidate': '9', 'reason': why}, **kw)
    f638 = "the audio is 9 min longer than Audible's edition of 1089 min: 8 min of audio from 12m 13s are in the file twice (91 pauses repeat 8m 18s later)"
    gc5 = "the audio is 844 min longer than Audible's edition of 359 min - content twice, a collection or another edition?"
    plain = "the audio is 400 min longer than Audible's edition of 600 min - content twice, a collection or another edition?"
    assert A.download_kind698(tl(f638), ok) == 'too_long'
    assert A.download_kind698(tl(gc5), ok) == 'wrong_file'  # The Great Cleric 5: 1203 of 359 min (chain note 2026-12-08)
    assert A.download_kind698(tl(plain), ok) is None  # 1.67 x: a collection or another edition - your question
    assert A.download_kind698(tl(f638), {'asin': 'B1', 'status': 'other_edition'}) is None  # not the verified recording
    assert A.download_kind698(tl(f638, fix='user'), ok) is None  # you said: no download
    assert A.download_kind698({'kind': 'incomplete', 'candidate': '23'}, {'asin': 'B1'}) == 'incomplete'
    assert A.download_kind698({'kind': 'chapters', 'candidate': 'replaced_file'}, ok) is None  # F293
    assert A.download_kind698({'kind': 'chapters', 'candidate': 'no chapters'}, ok) == 'chapters'
    assert A.download_kind698({'kind': 'incomplete', 'candidate': '23'}, {}) is None  # no ASIN
    assert A.download_kind698({'kind': 'authors', 'candidate': 'X'}, ok) is None


def test_export_review_download_orders():
    q = [_entry('ss', 'Shadow Scale', 'too_long', '9', "the audio is 9 min longer than Audible's edition of 1089 min: 8 min of audio from 12m 13s "
                "are in the file twice (91 pauses repeat 8m 18s later)"),
         _entry('gc', 'The Great Cleric: Volume 5', 'too_long', '844', "the audio is 844 min longer than Audible's edition of 359 min - "
                "content twice, a collection or another edition?"),
         _entry('co', 'Sherlock Holmes', 'too_long', '4916', "the audio is 4916 min longer than Audible's edition of 4317 min - content twice, "
                "a collection or another edition?"),
         _entry('us', 'User Says No', 'incomplete', '30', 'short', fix='user'),
         _entry('ew', EOTW, 'authors', 'Christopher Golden, Brian Keene')]
    res = {f"{L}_{k}": {'asin': 'B' + k, 'status': 'ok', 'title': t} for k, t in (('ss', 'Shadow Scale'), ('gc', 'GC5'), ('co', 'SH'), ('us', 'U'), ('ew', 'E'))}
    with _Env(q, {}, results=res):
        A.export_review()
        out = json.load(open(A.REVIEW_EXPORT_FILE))
    assert (out[f"{L}_ss"]['fix'], out[f"{L}_ss"]['kind']) == ('download', 'too_long')
    assert (out[f"{L}_gc"]['fix'], out[f"{L}_gc"]['kind']) == ('download', 'wrong_file')
    assert out[f"{L}_co"]['fix'] == 'user' and out[f"{L}_us"]['fix'] == 'user' and out[f"{L}_ew"]['fix'] == 'user'
    assert out[f"{L}_ss"]['item_id'] == 'ss' and out[f"{L}_ss"]['asin'] == 'Bss'


# ------------------------------------------------------------------------------------------------------------------- series in the book step
def test_book_step_franchise_folder_number_no_review():
    p = _product('0593215508', 'Light of the Jedi', ['Charles Soule'], ['Marc Thompson'], 900,
                 series=[('Star Wars', '4', 'SW698'), ('Star Wars: The High Republic', '', 'HR698')])
    A.DRY_REVIEW.clear()
    run_book('Charles Soule/Star Wars/01 - Light of the Jedi {Marc Thompson}',
             {'title': 'Light of the Jedi', 'authors': [{'name': 'Charles Soule'}], 'narrators': ['Marc Thompson'], 'asin': p['asin'],
              'publishedYear': '2021', 'series': [{'id': 's', 'name': 'Star Wars: The High Republic Phase I', 'sequence': '1'}]}, p)
    assert not [x for x in A.DRY_REVIEW if x['kind'] == 'series' and x['candidate'].startswith('folder')], A.DRY_REVIEW
    # a non-franchise book still asks
    p = _product('B0F698SER1', 'Some Book', ['Jane Doe'], ['Nick Reader'], 600, series=[('Some Series', '4', 'SS698')])
    A.DRY_REVIEW.clear()
    run_book('Jane Doe/Some Series/03 - Some Book {Nick Reader}',
             {'title': 'Some Book', 'authors': [{'name': 'Jane Doe'}], 'narrators': ['Nick Reader'], 'asin': p['asin'],
              'series': [{'id': 's', 'name': 'Some Series', 'sequence': '3'}]}, p)
    assert [x['candidate'] for x in A.DRY_REVIEW if x['kind'] == 'series'] == ['folder 3 / Audible #4'], A.DRY_REVIEW


# ------------------------------------------------------------------------------------------------------------------- 6 abs_verify
def test_abs_verify_other_edition_of_the_same_title_is_no_sibling():
    env0, langs0 = dict(os.environ), list(A.BOOK_LANGUAGES)
    os.environ.setdefault('DATA_DIR', tempfile.mkdtemp())
    try: import abs_verify as V
    finally:
        os.environ.clear(); os.environ.update(env0)
        A.BOOK_LANGUAGES[:] = langs0
    prods = {'B075LQNR2D': {'asin': 'B075LQNR2D', 'title_raw': 'Homo Deus: A Brief History of Tomorrow', 'authors_raw': ['Yuval Noah Harari'],
                            'narrators_raw': ['Derek Perkins'], 'runtime_sec': 52000, 'domain': 'www.audible.com',
                            'meta_raw': {'language': 'english', 'format': 'unabridged', 'series': []}},
             'B01HH0PH6M': {'asin': 'B01HH0PH6M', 'title_raw': 'Homo Deus', 'authors_raw': ['Yuval Noah Harari'], 'narrators_raw': ['Derek Perkins'],
                            'runtime_sec': 52010, 'meta_raw': {'series': []}},
             'B0OTHERVOL': {'asin': 'B0OTHERVOL', 'title_raw': 'Sapiens', 'authors_raw': ['Yuval Noah Harari'], 'runtime_sec': 52005,
                            'meta_raw': {'series': []}}}
    saved = (A.get_audible_data, A.series_candidates, A.audible_chapters)
    try:
        A.get_audible_data = lambda asin, lang, *a, **k: prods.get(asin)
        A.audible_chapters = lambda *a, **k: None
        req = {'expect': {'title': 'Homo Deus', 'author': 'Yuval Noah Harari', 'asin': 'B075LQNR2D'}, 'probe': {'duration': 52003}, 'library': []}
        A.series_candidates = lambda *a, **k: ['B075LQNR2D', 'B01HH0PH6M']
        out = V.verify(req)
        assert not any('same length' in r_ for r_ in out['reasons']), out
        A.series_candidates = lambda *a, **k: ['B075LQNR2D', 'B01HH0PH6M', 'B0OTHERVOL']
        out = V.verify(req)  # another book of the same length still blocks
        assert any('another product of the series has the same length: Sapiens' in r_ for r_ in out['reasons']), out
    finally:
        A.get_audible_data, A.series_candidates, A.audible_chapters = saved
    assert V._tw('Héllo,  Wörld!') == 'hello world'


# ------------------------------------------------------------------------------------------------------------------- 7 year
def test_decide_weak_hardcover_without_year():
    assert Y.decide([], None, {'y': 2006, 't': 'Path of Destruction : Star Wars Legends'}, 2012, hc_weak='2 ratings')[:2] == (2006, 'year_ol697')
    assert Y.decide([], None, {'y': 2006}, 2012, hc_weak='')[0] is None  # a strong match without a year: unchanged
    assert Y.decide([], None, {'y': 2015}, 2012, hc_weak='2 ratings')[0] is None  # never after this recording
    assert Y.decide([], 2007, {'y': 2008}, 2012, hc_weak='2 ratings')[0] is None  # Rule of Two stays (Open Library later)


def test_year690_weak_match_without_year_asks_open_library():
    saved = (A.YS.ENABLED, A.YS.lookup, A.user_year666)
    asked = []

    def lk(key, titles, authors, want_ol=False, **k):
        asked.append(want_ol)
        return ({'wd': [], 'ol': {'y': 2006, 't': 'Path of Destruction : Star Wars Legends'}} if want_ol else {'wd': []}), None
    try:
        A.YS.ENABLED, A.YS.lookup, A.user_year666 = True, lk, lambda *a, **k: False
        meta, w = {'publishedYear': '2012'}, []
        hcw = A.hc_weak697({'title': 'Darth Bane, Path of Destruction: A Novel of the Old Republic', 'count': 2}, 'English')
        assert hcw
        assert A.year690('i', 'L_f698', 'Path of Destruction', meta, [], ['Path of Destruction'], ['Drew Karpyshyn'], 2012, None, True,
                         update=lambda *a, **k: w.append(a[3]) or True, hc_weak=hcw)
        assert asked == [False, True] and w == [{'publishedYear': '2006'}]
        asked.clear()  # no weak match, no Hardcover year: Open Library is not asked (as before)
        assert not A.year690('i', 'L_f698b', 'Path of Destruction', {'publishedYear': '2012'}, [], ['Path of Destruction'], ['Drew Karpyshyn'],
                             2012, None, True, update=lambda *a, **k: True, hc_weak='')
        assert asked == [False]
    finally:
        A.YS.ENABLED, A.YS.lookup, A.user_year666 = saved


# ------------------------------------------------------------------------------------------------------------------- web UI
def test_webui_auto_closed():
    from webui import core
    d = tempfile.mkdtemp()
    saved = core.CONFIG_DIR
    try:
        core.CONFIG_DIR = d
        q = [_entry('a', 'Old', 'too_long', '1', status='resolved', closed_by='revalidate698', closed_ts='2020-01-01T00:00:00+00:00'),
             _entry('b', "Heaven's River", 'too_long', '26', status='resolved', closed_by='revalidate698', closed_ts=_ts(1), closed_reason='fits'),
             _entry('c', 'Open', 'incomplete', '5'), _entry('d', 'Swept', 'asin', 'B1', status='obsolete')]
        json.dump(q, open(os.path.join(d, 'review_queue.json'), 'w'))
        assert [x['title'] for x in core.auto_closed()] == ["Heaven's River"]
    finally:
        core.CONFIG_DIR = saved
