"""Test persistent awards and reset isolation."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest


def test_repeat(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Concurrent retries pay once, reset clears the ledger and reloads seed."""
    from elf_union import store
    monkeypatch.setenv("ELF_DB_PATH", str(tmp_path / "test.db"))
    store.reset_demo("demo")
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda _: store.award("demo", "nice", "2027-01-14"), range(6)))
    assert sum(r.earned for r in results) == 8
    assert store.get_profile("demo").coins == 118
    assert not store.list_commitments("other")
    store.reset_demo("demo")
    assert store.get_profile("demo").coins == 110
    assert len(store.list_commitments("demo")) == 13
    assert store.award("demo", "nice", "2027-01-14").earned == 8
