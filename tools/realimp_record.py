"""Record-mode entry of tools/realimp_run.sh (ENTRY_PY of tools/round_entry.sh): abs_ratings.py with stricter spacing of LIVE requests.
recorder.py waits 0.6 s per host (Hardcover 1.1 s) and abs_ratings.throttle() is skipped while recording; the network rules of the
real-import replay are stricter: Audible API >= 0.8 s, Audible web pages >= 3 s (live default), Hardcover >= 1.2 s, anything else >= 0.8 s,
per host. Run with WORKERS=1 (recorder's wait is not locked across threads). A Hardcover HTTP 429 stops the run at once (exit 9,
<DATA_DIR>/HC_429) - never retried into a rate limit."""
import os, runpy, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import requests
import recorder


class _Gap(dict):
    def get(self, host, default=None):
        if host in self: return self[host]
        if host.startswith('www.audible.'): return 3.0
        return 1.2 if 'hardcover' in host else 0.8


recorder._GAP = _Gap({'api.hardcover.app': 1.2, 'www.goodreads.com': 10.0})
_orig = requests.sessions.Session.request


def _guard(self, method, url, **kw):
    r = _orig(self, method, url, **kw)
    if r.status_code == 429 and 'hardcover' in url:
        open(os.path.join(os.environ.get('DATA_DIR', '/data'), 'HC_429'), 'w').write(url + '\n')
        print('realimp_record: Hardcover 429 - stop', flush=True)
        os._exit(9)
    return r


requests.sessions.Session.request = _guard  # recorder.install() (on import of abs_ratings) wraps this one
sys.argv[0] = 'abs_ratings.py'
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), run_name='__main__')
