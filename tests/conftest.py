import pytest


@pytest.fixture(autouse=True)
def _inventory_in_tmp(tmp_path, monkeypatch):
    """No test may write the real GPU inventory under ~/.local/state."""
    monkeypatch.setenv("NVTOP2I_INVENTORY", str(tmp_path / "inventory" / "gpu-inventory.json"))
