"""A test never asks outside (2026-12-23: test_f825 / f828 asked Audible, f835c / f871 / f885 Hardcover, f885 also iTunes, f690 Wikidata, the web tests
GitHub's version check). Every name but this machine's fails at once like a machine without a network; processes a test starts get a dead proxy."""
import os, socket

LOCAL = {'', 'localhost', '127.0.0.1', '::1', '0.0.0.0', socket.gethostname()}
_real = socket.getaddrinfo


def _local_only(host, *a, **k):
    h = host.decode() if isinstance(host, bytes) else host
    if h is None or h in LOCAL or str(h).startswith('127.'): return _real(host, *a, **k)
    raise socket.gaierror(socket.EAI_NONAME, f'tests never ask outside ({h})')


socket.getaddrinfo = _local_only
for k_ in ('http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY'): os.environ[k_] = 'http://127.0.0.1:9'
for k_ in ('no_proxy', 'NO_PROXY'): os.environ[k_] = 'localhost,127.0.0.1,::1,0.0.0.0'
os.environ.setdefault('NET_WAIT_MINUTES', '0')  # net_guard.py waits for the network to come back - here it never does (these five tests hung for ever without a network)

# F1664 (2026-12-25: after every release test 12 files lay in the repository, cover_state.json, review_queue.json, reports/planned_changes_...; 108 test files wrote there): without DATA_DIR the tool keeps its data beside the program, and that is the
# mounted repository here. Every test process gets a folder of its own, set before the first import; a test that sets DATA_DIR itself keeps its own.
import atexit, shutil, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if not os.environ.get('DATA_DIR'):
    os.environ['DATA_DIR'] = _own = tempfile.mkdtemp(prefix='abs_test_'); atexit.register(shutil.rmtree, _own, ignore_errors=True)


def program_folder(root=ROOT):
    """{path: (size, time)} of what the tool would write there: the files beside the program and those in reports / logs."""
    out = {}
    for d in (root, os.path.join(root, 'reports'), os.path.join(root, 'logs')):
        for e in os.scandir(d) if os.path.isdir(d) else ():
            try:
                if e.is_file(): s = e.stat(); out[os.path.relpath(e.path, root)] = (s.st_size, s.st_mtime_ns)
            except FileNotFoundError: pass  # a temporary file of another test process, gone meanwhile
    return out


def left_behind(before, after): return sorted(f for f, s in after.items() if before.get(f) != s)


def pytest_sessionstart(session): session.config._folder1664 = program_folder()


def pytest_sessionfinish(session, exitstatus):
    """The check that keeps it so: a test file that writes beside the program fails (tools/pytest_all.sh runs it once more alone, so another file's litter is not blamed on it)."""
    if new := left_behind(getattr(session.config, '_folder1664', {}), program_folder()):
        print(f"\nFAILED: the tests wrote into the program folder: {', '.join(new[:12])} - use tmp_path"); session.exitstatus = 1
