# Sourced by the test launchers (regress.sh, corpus_run.sh, pytest_all.sh): never START test containers while the weekly
# appdata.backup runs (cron Monday 01:50, ~10 min). The plugin stops every container that maps appdata - including our
# test containers - tars their volumes and fails on files that change (14.12.2026: abs_ratings_test_pytest). Wait until 02:30.
bw_cron=/boot/config/plugins/appdata.backup/appdata_backup.cron
if [ -r "$bw_cron" ] && [ "${SKIP_BACKUP_WAIT:-0}" != 1 ]; then
  while [ "$(date +%u)" = 1 ] && [ "$(date +%H%M)" -ge 0120 ] && [ "$(date +%H%M)" -lt 0230 ]; do
    echo "backup window (Mon 01:20-02:30): waiting" >&2; sleep 60
  done
fi
