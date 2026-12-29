"""Test-wide setup: tests never touch the network.

Anything that needs downloaded data reads it from tests/fixtures/ (see tests/offline.py). A test that tries to
open a connection to another host fails at once instead of quietly downloading.
"""
import socket
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_LOCAL = ("127.0.0.1", "::1", "localhost")
_connect = socket.socket.connect


def _guarded_connect(self, address):
    host = address[0] if isinstance(address, tuple) else address
    if isinstance(host, str) and host not in _LOCAL and self.family in (socket.AF_INET, socket.AF_INET6):
        raise OSError(f"tests are offline: blocked a connection to {host}")
    return _connect(self, address)


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: re-runs whole analyses on fixture data (golden verdicts, ~6 min)")
    socket.socket.connect = _guarded_connect
