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
