"""
Test connectivity helper by mocking socket.create_connection.
"""
import socket
import pytest

from modules import online_helpers


def test_is_connected_success(monkeypatch):
    class DummySocket:
        def __enter__(self): return self
        def __exit__(self, *a): pass

    def fake_create_connection(addr, timeout):
        return DummySocket()

    monkeypatch.setattr(socket, "create_connection", fake_create_connection)
    assert online_helpers.is_connected(timeout=1) is True


def test_is_connected_failure(monkeypatch):
    def fake_create_connection(addr, timeout):
        raise OSError("network unreachable")

    monkeypatch.setattr(socket, "create_connection", fake_create_connection)
    assert online_helpers.is_connected(timeout=1) is False