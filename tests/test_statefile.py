"""State files read and replaced at the same moment (engine/statefile.py).

Windows refuses a replacement while the file is open, and a read while it is
being replaced. The first test meets that for real on Windows; the others play
the refusals, so every platform checks what is done about them.
"""

from __future__ import annotations

import os
import threading

import pytest

import appdata
import statefile
from blocklist_store import JsonBlocklistStore


def test_a_save_and_a_read_never_get_in_each_others_way(tmp_path):
    """The kid-safe file: written from two places, read by every request."""
    path = str(tmp_path / "kidsafe.json")
    appdata.atomic_write_json(path, {"pin": "x", "terms": ["a"]})
    store = JsonBlocklistStore(path, lock=appdata.lock_for(path))
    wrong, done = [], threading.Event()

    def reader():
        while not done.is_set():
            if (appdata.read_json(path, {}) or {}).get("pin") != "x":
                wrong.append("the PIN was not there")
            if not store.get():
                wrong.append("the terms were not there")

    readers = [threading.Thread(target=reader) for _ in range(3)]
    for t in readers:
        t.start()
    try:
        for i in range(40):
            store.put([f"t{i}"])
            appdata.atomic_write_json(path, {"pin": "x", "terms": ["b"]})
    finally:
        done.set()
        for t in readers:
            t.join()
    assert wrong == []


def _refusing(real, times):
    """``real``, refused the first ``times`` times."""
    calls = []

    def step(*args, **kwargs):
        calls.append(args)
        if len(calls) <= times:
            raise PermissionError(13, "refused")
        return real(*args, **kwargs)
    return step, calls


def test_a_refused_save_is_tried_again(tmp_path, monkeypatch):
    path = str(tmp_path / "state.json")
    step, calls = _refusing(os.replace, 3)
    monkeypatch.setattr(statefile, "REFUSALS_PASS", True)
    monkeypatch.setattr(statefile.os, "replace", step)
    appdata.atomic_write_json(path, {"v": 1})
    assert len(calls) == 4
    assert appdata.read_json(path) == {"v": 1}


def test_a_refused_read_is_tried_again_and_is_not_an_empty_file(tmp_path, monkeypatch):
    path = str(tmp_path / "state.json")
    appdata.atomic_write_json(path, {"pin": "x"})
    step, _ = _refusing(open, 2)
    monkeypatch.setattr(statefile, "REFUSALS_PASS", True)
    monkeypatch.setattr(statefile, "open", step, raising=False)
    assert appdata.read_json(path, {}) == {"pin": "x"}


def test_a_refusal_that_lasts_is_reported_and_leaves_the_old_file(tmp_path, monkeypatch):
    path = str(tmp_path / "state.json")
    appdata.atomic_write_json(path, {"v": 1})
    step, _ = _refusing(os.replace, 10 ** 9)
    monkeypatch.setattr(statefile, "REFUSALS_PASS", True)
    monkeypatch.setattr(statefile, "REPLACE_PATIENCE", 0.03)
    monkeypatch.setattr(statefile.os, "replace", step)
    with pytest.raises(PermissionError):
        appdata.atomic_write_json(path, {"v": 2})
    assert appdata.read_json(path) == {"v": 1}
    assert os.listdir(tmp_path) == ["state.json"]


def test_where_a_refusal_is_a_real_answer_it_is_not_repeated(tmp_path, monkeypatch):
    step, calls = _refusing(os.replace, 10 ** 9)
    monkeypatch.setattr(statefile, "REFUSALS_PASS", False)
    monkeypatch.setattr(statefile.os, "replace", step)
    with pytest.raises(PermissionError):
        appdata.atomic_write_json(str(tmp_path / "state.json"), {"v": 1})
    assert len(calls) == 1
