#!/bin/bash
. /mnt/user/appdata/abs_ratings_dev/tools/backup_window_wait.sh  # weekly appdata.backup: no test containers
# Real-import replay (2026-12-14): every REAL chain import replayed from its ORIGINAL (as-imported) state through the code in REPO, compared
# with the current (known-good) state by tools/realimp_eval.py. Data: tools/realimp_extract.py (live, read only) -> tools/realimp_items.py
# --dataset -> this script -> tools/realimp_eval.py. Why: the corpus test starts every book from CLEAN Audible data; real imports arrive messy.
# Usage: tools/realimp_run.sh <run_name> [chunk=30] [jobs=6] [mode=replay|record] [limit=0]   (KEYS=<file under $RI>: only these books)
#   CHUNK: replay with the SAME chunk size (and KEYS) as the record run - the requests depend on which books share a run (2026-12-14:
#           chunk 40 over a chunk-30 recording = 3272 misses, chunk 30 = 0)
#   replay  offline: containers --network none, REPLAY_DIR = <RI>/recordings (Audible AND Hardcover; a missing answer = HTTP 599 + misses)
#   record  fills the recordings: ONE sequential container (WORKERS=1, chunk by chunk, newest imports first) with network, every chunk under
#           flock /mnt/dl_cache/claude_work/abs_ratings/abs_corpus/net.lock, RECORD_REUSE=1 (known answers offline), spacing per host by tools/realimp_record.py (Audible API 0.8 s, web 3 s, Hardcover 1.2 s; 429 = stop),
#           Hardcover budget: HC_BUDGET (default 1500) on top of today's live hardcover_usage.json; DEADLINE=<epoch s> stops before the next chunk.
#           HC_USED=<requests in the live hardcover_usage.json today> is required (read it busy-gated before the start).
#           The Hardcover token is read from the live settings.json like tools/run_round.sh (only into the container env, never printed).
# HC_FULL_QUERY=1: Hardcover asked with the LIVE query (release_year, editions, tags, roles), not the old regress-recording one.
# RUNS (default 1; 2 needs a record run with RUNS=2 too): script runs per container one after the other (live: quick run of the import, then the regular runs).
# Both modes: fake ABS = the CURRENT library (snapshot_live.json) with the chunk's books replaced by their original state, FAKE_WRITE=1
# (writes only into the in-container fake ABS, patches.jsonl), live web UI metadata settings, Hardcover ON, Goodreads / chapters off.
set -e
[ "${4:-replay}" != record ] || [[ "$HC_USED" =~ ^[0-9]+$ ]] || { echo "record mode: HC_USED=<today's live Hardcover requests> (busy-gated read of /config/hardcover_usage.json)" >&2; exit 2; }
RUN="$1"; CHUNK="${2:-30}"; JOBS="${3:-6}"; MODE="${4:-replay}"; LIMIT="${5:-0}"
[[ "$RUN" =~ ^[A-Za-z0-9_.-]+$ ]] || { echo "usage: $0 <run_name> [chunk] [jobs<=6] [replay|record] [limit]" >&2; exit 2; }
[ "$JOBS" -le 6 ] || { echo "jobs > 6 not allowed" >&2; exit 2; }
RI=${RI:-/mnt/dl_cache/claude_work/abs_ratings/abs_corpus/realimp}
REPO=${REPO:-$(cd "$(dirname "$0")/.." && pwd)}
DEV=/mnt/user/appdata/abs_ratings_dev
IMG=${IMG:-ghcr.io/xroguel1ke/abs_ratings:latest}
OUT="$RI/runs/$RUN"
[ -e "$OUT" ] && { echo "$OUT exists - choose a new run name" >&2; exit 2; }
[ -f "$RI/dataset.json" ] || { echo "$RI/dataset.json missing (tools/realimp_items.py --dataset)" >&2; exit 2; }
mkdir -p "$OUT" "$RI/recordings"; touch "$RI/recordings/_misses.jsonl"
docker run --rm --network none --name "abs_ratings_test_realimp_${RUN}_items" -e PYTHONDONTWRITEBYTECODE=1 -v "$REPO":/src:ro -v "$RI":/r -w /src $IMG \
  python -I tools/realimp_items.py --dir /r --out /r/runs/$RUN --chunk "$CHUNK" --limit "$LIMIT" ${KEYS:+--keys /r/$KEYS}
docker run --rm --network none --name "abs_ratings_test_realimp_${RUN}_canary" -e PYTHONDONTWRITEBYTECODE=1 -v $DEV:/src:ro \
  -v "$RI/recordings":/rec -w /src $IMG python -I -c "import sys; sys.path[:0]=['/src','/src/tools']; import corpus_items as C; print('canaries copied:', C.copy_canaries('/rec'))"
LIBS=$(jq -r '[.libraries.libraries[] | select(.name=="Audiobooks" or .name=="Non-Fiction Audiobooks") | .id] | join(",")' "$RI/snapshot_live.json")
echo "$(date '+%F %T') $MODE start: $(ls $OUT/chunk_*_keys.txt | wc -l) chunk(s), $JOBS parallel, repo $(git -C "$REPO" rev-parse --short HEAD)" | tee "$OUT/run.log"
t0=$(date +%s)
SET=/mnt/user/appdata/audiobookshelf/abs_scripts/settings.json  # read only (record mode: Hardcover token)
run_chunk() {
  local c=$1 d="$OUT/$1"; mkdir -p "$d/logs"; : > "$d/_misses.jsonl"
  [ -f /mnt/user/appdata/abs_scripts_test/series_index.json ] && cp /mnt/user/appdata/abs_scripts_test/series_index.json "$d/"
  [ -f $DEV/tests/private/audible_series.json ] && cp $DEV/tests/private/audible_series.json "$d/"
  # F681 (replay b35: siblings had no Audible ladders, so the series genre steps never ran like live): the live genre_ladders.json
  # (copied by hand next to snapshot_live.json, read only) without this chunk's books - their ladders come from the replay itself
  local LAD="${LADDERS:-$RI/genre_ladders_live.json}"
  [ -f "$LAD" ] && jq --rawfile ks "$OUT/${c}_keys.txt" '($ks | split("\n") | map(select(length > 0))) as $k | with_entries(select(.key as $x | ($k | index($x)) == null))' "$LAD" > "$d/genre_ladders.json"
  local NET=(--network none) REC=(-v "$RI/recordings":/rec:ro -v "$d/_misses.jsonl":/rec/_misses.jsonl -e REPLAY_DIR=/rec) HC=(-e HARDCOVER_TOKEN=replay) W=${WORKERS:-4}
  if [ "$MODE" = record ]; then
    local used; used=$(cat "$OUT/hc_used" 2>/dev/null || echo "$HC_USED")
    printf '{"day": "%s", "requests": %s}\n' "$(date -u +%F)" "$used" > "$d/hardcover_usage.json"
    NET=(--network bridge); W=1
    REC=(-v "$RI/recordings":/rec -e RECORD_DIR=/rec -e RECORD_REUSE=1 -e RECORD_ALLOW_LIVE=1 -e ENTRY_PY=tools/realimp_record.py
         -e HARDCOVER_DAILY_LIMIT=$(( HC_USED + ${HC_BUDGET:-1500} + 25 )))
    HC=(-e HARDCOVER_TOKEN)  # value from the docker CLI's environment (set below), never on a command line
  fi
  local CMD=(timeout ${CHUNK_TIMEOUT:-7200} docker run --rm "${NET[@]}" --memory 4g --cpuset-cpus=${ABS_CPUS:-0-9,12-31} --name "abs_ratings_test_realimp_${RUN}_$c"
    -e PYTHONDONTWRITEBYTECODE=1 -v "$REPO":/src:ro "${REC[@]}" -v "$d":/data
    -v "$RI/snapshot_live.json":/snap/snapshot.json:ro -v "$OUT/$c.json":/snap/extra.json:ro
    -e SNAPSHOT=/snap/snapshot.json -e SYNTH_FILE=/snap/extra.json -e FAKE_PORT=18999 -e DATA_DIR=/data
    -e ONLY_ITEMS="$(paste -sd, "$OUT/${c}_keys.txt")" -e LIBRARY_IDS="$LIBS" -e WORKERS=$W "${HC[@]}"
    -e HARDCOVER_ENABLED=true -e GOODREADS_ENABLED=false -e MISSING_SERIES=false -e SOURCE_CANARY=false -e FOLLOW_UP_TASKS=true -e FAKE_WRITE=1 -e RUNS=${RUNS:-1} -e HC_FULL_QUERY=1
    -e MATCH_CHAPTERS=false -e CHAPTER_AUDIO=false -e EMBED_NEW_BOOKS=false -e EMBED_SIM=true -e ABS_BACKUP=false -e LIBRARY_REPORT=false -e NET_WAIT_MINUTES=0
    -e REFRESH_DAYS=0 -e BATCH_SIZE=100000 -e SLEEP_TIMER=0 -e NEW_BOOK_DAYS=30
    -e AUDIBLE_MARKETPLACES=com,co.uk,ca,com.au,de -e BOOK_LANGUAGES="English, German" -e RUNTIME_TOLERANCE_PCT=15 -e RUNTIME_TOLERANCE_MIN=20
    -e FILL_COVERS=true -e UPDATE_COVERS=true -e COVERS_TO_METADATA=true -e GENRE_LANGUAGE=en -e GENRE_MAX=6 -e GENRE_CLEANUP=true
    -e SERIES_MERGE=true -e AUTHOR_NORMALIZE=true -e REMOVE_ROLE_CREDITS=true
    $IMG sh /src/tools/round_entry.sh)
  if [ "$MODE" = record ]; then
    HARDCOVER_TOKEN="$(jq -r '.HARDCOVER_TOKEN // ""' "$SET")" flock /mnt/dl_cache/claude_work/abs_ratings/abs_corpus/net.lock "${CMD[@]}" > "$d/console.log" 2>&1 && rc=0 || rc=$?
    jq -r '.requests' "$d/hardcover_usage.json" > "$OUT/hc_used" 2>/dev/null || true  # carried into the next chunk's budget
  else "${CMD[@]}" > "$d/console.log" 2>&1 && rc=0 || rc=$?; fi
  [ "$MODE" = record ] && misses=$(grep -c . "$RI/recordings/_misses.jsonl" || true) || misses=$(wc -l < "$d/_misses.jsonl")
  echo "$(date '+%F %T') $c done (exit $rc), misses $misses" >> "$OUT/run.log"
}
for k in "$OUT"/chunk_*_keys.txt; do
  c=$(basename "$k" _keys.txt)
  if [ "$MODE" = record ]; then
    [ -n "$DEADLINE" ] && [ "$(date +%s)" -ge "$DEADLINE" ] && { echo "$(date '+%F %T') deadline reached before $c" >> "$OUT/run.log"; break; }
    grep -q '"disabled"\|own daily budget' "$OUT"/chunk_*/console.log 2>/dev/null && { echo "$(date '+%F %T') Hardcover budget used - stop" >> "$OUT/run.log"; break; }
    run_chunk "$c"
    [ -f "$OUT/$c/HC_429" ] && { echo "$(date '+%F %T') Hardcover 429 - stop" >> "$OUT/run.log"; break; }
  else
    while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ]; do sleep 2; done
    run_chunk "$c" &
  fi
done
wait
echo "$(date '+%F %T') all chunks done in $(( $(date +%s) - t0 )) s" | tee -a "$OUT/run.log"
