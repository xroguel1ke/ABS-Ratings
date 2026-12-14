"""Turn a corpus (tools/corpus_fetch.py: corpus_<split>.json) into fake ABS items that look like fresh audiobook-chain imports, in
chunks for tools/corpus_run.sh. Offline, no network.

Per book (as ABS shows a chain import before abs_ratings ran):
  folder   'Author/Series/NN - Title {Narrator}' (Audible series with a number) or 'Author/Title {Narrator}'
  metadata title / subtitle = Audible's title / subtitle as the shop writes them (file tags), authors, narrators, Audible series +
           number (tags), publisher, year, language, ASIN set; genres ['Audiobook'] (placeholder); no description, no cover
  file     one .m4b, duration = Audible runtime, metaTags = the same values (tagTitle, tagSubtitle, tagAlbum, tagArtist ...), no chapters
  addedAt  one hour ago (new-book rules apply: NEW_BOOK_DAYS; the fresh data dir has no history)
Writes <out>/chunk_NNN.json ({library, items, list} = fake_abs.py --extra format) + chunk_NNN_keys.txt, and copies the two source-check
canary products from tests/private/recordings into the corpus recordings (if recorded there).
Usage: python -I tools/corpus_items.py --corpus /corpus/pilot/corpus_train.json --out /corpus/pilot/runs/r1 --chunk 500 [--limit N]
       [--messy normal|hard --seed N]: MESSY start values (tools/corpus_mess.py), truth per item in chunk_NNN_truth.json (corpus_eval.py --auto)"""
import argparse, hashlib, json, os, re, shutil, sys, time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import corpus_mess as CM


def seq_str(q):
    q = str(q or '').strip()
    if re.fullmatch(r'\d+', q): return f"{int(q):02d}"
    if re.fullmatch(r'\d+\.\d+', q): a, b = q.split('.'); return f"{int(a):02d}.{b}"
    return q


def clean(s): return re.sub(r'\s+', ' ', str(s or '').replace('/', '-').replace('\\', '-')).strip()


def make_item(asin, e, lib, folder_id, now_ms, messy='none', seed=1, name_pool=(), only=None):
    """-> (item id, item, listing, truth). messy: a tools/corpus_mess.py profile - the START values (metadata + file tags) get the
    mess real chain imports bring; the folder and the truth stay the clean Audible product."""
    p = e['product']
    title, sub = p.get('title'), p.get('subtitle') or None
    # 2026-12-11: real chain imports carry a subtitle tag rarely (live logs since 12-05: 4 tag subtitles vs 40 empty) - 1 in 10 keeps it
    if int(hashlib.sha1(('sub' + asin).encode()).hexdigest()[:8], 16) % 10: sub = None
    authors = [x['name'] for x in p.get('authors') or [] if x.get('name')]
    narr = [x['name'] for x in p.get('narrators') or [] if x.get('name')]
    ser = next((s for s in p.get('series') or [] if s.get('title') and s.get('sequence')), None)
    ntag = f" {{{', '.join(narr[:3])}}}" if narr else ''
    folder = (f"{clean(authors[0])}/{clean(ser['title'])}/{seq_str(ser['sequence'])} - {clean(title)}{ntag}" if ser
              else f"{clean(authors[0])}/{clean(title)}{ntag}")
    year = str(p.get('release_date') or p.get('issue_date') or '')[:4] or None
    dur = float((p.get('runtime_length_min') or 0) * 60)
    series = [{'id': f"ser-{ser['asin'] if ser.get('asin') else ser['title']}", 'name': ser['title'], 'sequence': str(ser['sequence'])}] if ser else []
    st = {'title': title, 'subtitle': sub, 'authors': authors, 'narrators': narr, 'series': series, 'year': year, 'language': e['lang'],
          'asin': asin, 'genres': ['Audiobook']}
    muts = CM.mutate(st, p, e['lang'], asin, messy, seed, name_pool, only) if messy != 'none' else []
    # messy: the item id must not carry the true ASIN (nothing may read it back); clean runs keep 'corpus-<ASIN>' (old runs / golden)
    iid = f"corpus-{asin}" if messy == 'none' else f"corpus-m{hashlib.sha1(f'{seed}:{asin}'.encode()).hexdigest()[:12]}"
    ino_src = asin if messy == 'none' else iid  # clean runs: the same inodes as before 2026-12-14
    title, sub, authors, narr, series, year = st['title'], st['subtitle'], st['authors'], st['narrators'], st['series'], st['year']
    md = {'title': title, 'subtitle': sub, 'authors': [{'id': f"au-{a}", 'name': a} for a in authors], 'narrators': narr, 'series': series,
          'genres': st['genres'], 'publishedYear': year, 'publishedDate': None, 'publisher': p.get('publisher_name'), 'description': None,
          'isbn': None, 'asin': st['asin'], 'language': st['language'], 'explicit': bool(p.get('is_adult_product')), 'abridged': False}
    names = lambda xs: ', '.join(xs)
    tags = {'tagTitle': title, 'tagSubtitle': sub, 'tagAlbum': title, 'tagArtist': names(authors), 'tagAlbumArtist': names(authors),
            'tagComposer': names(narr), 'tagGenre': ', '.join(st['genres']) or None, 'tagSeries': series[0]['name'] if series else None,
            'tagSeriesPart': series[0]['sequence'] if series else None, 'tagASIN': st['asin'], 'tagDate': year, 'tagPublisher': p.get('publisher_name'),
            'tagLanguage': st['language']}
    tags = {k: v for k, v in tags.items() if v}
    path = f"/data/media/books/audiobooks/{folder}"
    fname = f"{clean(title)[:60]}.m4b"
    af = {'index': 1, 'ino': str(int(hashlib.sha1(ino_src.encode()).hexdigest()[:15], 16)), 'metadata': {'filename': fname, 'ext': '.m4b', 'path': f"{path}/{fname}", 'relPath': fname,
          'size': int(dur * 8000), 'mtimeMs': now_ms, 'ctimeMs': now_ms, 'birthtimeMs': 0}, 'addedAt': now_ms, 'updatedAt': now_ms,
          'format': 'QuickTime / MOV', 'duration': dur, 'bitRate': 64000, 'language': 'deu' if e['lang'] == 'German' else 'eng', 'codec': 'aac',
          'chapters': [], 'metaTags': tags, 'exclude': False, 'error': None}
    media = {'id': f"m-{iid}", 'metadata': md, 'coverPath': None, 'tags': [], 'audioFiles': [af], 'chapters': [], 'duration': dur,
             'size': int(dur * 8000), 'numTracks': 1, 'numAudioFiles': 1, 'numChapters': 0, 'libraryItemId': iid}
    item = {'id': iid, 'ino': str(int(hashlib.sha1(('d' + ino_src).encode()).hexdigest()[:15], 16)), 'libraryId': lib, 'folderId': folder_id, 'path': path, 'relPath': folder,
            'isFile': False, 'mtimeMs': now_ms, 'ctimeMs': now_ms, 'birthtimeMs': 0, 'addedAt': now_ms, 'updatedAt': now_ms,
            'isMissing': False, 'isInvalid': False, 'mediaType': 'book', 'media': media, 'tags': []}
    lmd = dict(md, authorName=names(authors), narratorName=names(narr),
               seriesName=', '.join(f"{s['name']} #{s['sequence']}" for s in series), titleIgnorePrefix=title)
    lmd.pop('authors'); lmd.pop('narrators'); lmd.pop('series')
    listing = dict(item, media={k: v for k, v in media.items() if k not in ('audioFiles', 'chapters')} | {'metadata': lmd})
    truth = {'asin': asin, 'store': e.get('store'), 'lang': e['lang'], 'mutations': muts}
    return iid, item, listing, truth


def copy_canaries(rec_dir):
    """The source-check products (source_health.AUDIBLE_CANARIES) from the regular recordings, so a breaker check in replay finds them."""
    from recorder import _key
    import source_health as SH
    src = re.search(r'^AUDIBLE_API_GROUPS = "([^"]+)"', open(os.path.join(ROOT, 'abs_ratings.py'), encoding='utf-8').read(), re.M).group(1)
    n = 0
    for asin, dom in SH.AUDIBLE_CANARIES:
        url = f"https://{dom.replace('www.', 'api.')}/1.0/catalog/products/{asin}"
        k = _key('GET', url, {"response_groups": src, "image_sizes": "500,1215"}, None) + '.json'
        s, d = os.path.join(ROOT, 'tests', 'private', 'recordings', k), os.path.join(rec_dir, k)
        if os.path.exists(s) and not os.path.exists(d): shutil.copyfile(s, d); n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--corpus', required=True); ap.add_argument('--out', required=True); ap.add_argument('--chunk', type=int, default=500)
    ap.add_argument('--limit', type=int, default=0); ap.add_argument('--snapshot', default=os.path.join(ROOT, 'tests', 'private', 'abs_snapshot.json'))
    ap.add_argument('--recordings', default='', help='corpus recordings dir (default: <corpus dir>/recordings)')
    ap.add_argument('--messy', default='none', choices=sorted(CM.PROFILES), help='tools/corpus_mess.py profile for the START values (truth stays clean)')
    ap.add_argument('--seed', type=int, default=1, help='--messy: seed of the mutation draws')
    ap.add_argument('--only', default='', help='--messy: comma list of mutation names to apply (ablation; the rest off)')
    a = ap.parse_args()
    corpus = json.load(open(a.corpus, encoding='utf-8'))
    snap = json.load(open(a.snapshot, encoding='utf-8'))
    lib = snap['libraries']['libraries'][0]['id'] if isinstance(snap['libraries'], dict) else snap['libraries'][0]['id']
    folder_id = ((snap['libraries']['libraries'][0] if isinstance(snap['libraries'], dict) else snap['libraries'][0]).get('folders') or [{}])[0].get('id')
    now_ms = int(time.time() * 1000) - 3600_000
    asins = sorted(corpus)
    if a.limit: asins = asins[:a.limit]
    os.makedirs(a.out, exist_ok=True)
    n_chunks, n_mut = 0, {}
    # role-credit names: authors of OTHER corpus books (real names, deterministic)
    name_pool = sorted({x['name'] for v in corpus.values() for x in (v['product'].get('authors') or [])[:1] if x.get('name')})
    for c in range(0, len(asins), a.chunk):
        items, lst, keys, truth = {}, [], [], {}
        for asin in asins[c:c + a.chunk]:
            iid, it, li, tr = make_item(asin, corpus[asin], lib, folder_id, now_ms, a.messy, a.seed, name_pool, set(filter(None, a.only.split(','))) or None)
            items[iid] = it; lst.append(li); keys.append(f"{lib}_{iid}"); truth[iid] = tr
            for m in tr['mutations']: n_mut[m] = n_mut.get(m, 0) + 1
        name = f"chunk_{c // a.chunk:03d}"
        json.dump({'library': lib, 'items': items, 'list': lst}, open(os.path.join(a.out, name + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        open(os.path.join(a.out, name + '_keys.txt'), 'w').write('\n'.join(keys) + '\n')
        json.dump({'messy': a.messy, 'seed': a.seed, 'items': truth}, open(os.path.join(a.out, name + '_truth.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        n_chunks += 1
    rec = a.recordings or os.path.join(os.path.dirname(os.path.abspath(a.corpus)), 'recordings')
    print(f"{len(asins)} books -> {n_chunks} chunk(s) in {a.out} (library {lib}); canary recordings copied: {copy_canaries(rec)}")
    if a.messy != 'none':
        print(f"messy profile {a.messy} seed {a.seed}: " + ', '.join(f"{k} {v} ({100 * v / max(1, len(asins)):.1f} %)" for k, v in sorted(n_mut.items(), key=lambda x: -x[1])))


if __name__ == '__main__': main()
