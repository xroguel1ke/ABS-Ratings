"""tests/conftest.py: no test reaches a source, this machine stays reachable."""
import socket, subprocess, sys
import pytest, requests


def test_outside_is_closed():
    with pytest.raises(OSError): socket.create_connection(('api.hardcover.app', 443), timeout=5)
    with pytest.raises(requests.RequestException): requests.get('https://api.audible.com/', timeout=5)


def test_a_started_process_too():
    r = subprocess.run([sys.executable, '-c', "import requests\ntry: requests.get('https://api.audible.com/', timeout=5)\nexcept requests.exceptions.ProxyError: print('closed')"], capture_output=True, text=True, timeout=60)
    assert r.stdout.strip() == 'closed', r


def test_this_machine_is_open():
    s = socket.create_server(('127.0.0.1', 0)); c = socket.create_connection(('localhost' if socket.gethostbyname('localhost') == '127.0.0.1' else '127.0.0.1', s.getsockname()[1]), timeout=5); c.close(); s.close()
