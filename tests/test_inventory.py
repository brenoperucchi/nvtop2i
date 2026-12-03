import json

from nvtop2i import inventory


def gpu(**kw):
    g = {"index": 0, "name": "NVIDIA GeForce RTX 5090", "board": "ASUS ROG Astral OC",
         "board_subsystem": "0x89E31043", "pci_bus_id": "00000000:01:00.0",
         "uuid": "GPU-aaa", "vbios": "98.02.2E.40.E1", "driver": "620.70.06",
         "memory_total_mb": 32607.0}
    g.update(kw)
    return g


def read():
    with open(inventory.inventory_path()) as f:
        return json.load(f)


def test_a_new_gpu_is_added_with_its_details():
    changed = inventory.record("debian", [gpu()], now=1000.0)
    assert changed == [("debian", 0, "new")]
    e = read()["debian/GPU-aaa"]
    assert e["host"] == "debian" and e["name"] == "NVIDIA GeForce RTX 5090"
    assert e["board"] == "ASUS ROG Astral OC" and e["pci_bus_id"] == "00000000:01:00.0"
    assert e["vbios"] == "98.02.2E.40.E1" and e["first_seen"] == e["last_seen"] == 1000.0


def test_seeing_the_same_gpu_again_only_moves_last_seen():
    inventory.record("debian", [gpu()], now=1000.0)
    assert inventory.record("debian", [gpu()], now=2000.0) == []
    e = read()["debian/GPU-aaa"]
    assert e["first_seen"] == 1000.0 and e["last_seen"] == 2000.0 and "changes" not in e


def test_a_changed_driver_or_slot_is_noted():
    inventory.record("debian", [gpu()], now=1000.0)
    out = inventory.record("debian", [gpu(driver="620.80.01", pci_bus_id="00000000:02:00.0")], now=3000.0)
    assert out == [("debian", 0, "changed")]
    e = read()["debian/GPU-aaa"]
    assert e["driver"] == "620.80.01" and e["pci_bus_id"] == "00000000:02:00.0"
    assert {c["field"] for c in e["changes"]} == {"driver", "pci_bus_id"}
    assert e["changes"][0]["old"] in ("620.70.06", "00000000:01:00.0")


def test_gpu_without_uuid_is_keyed_by_slot_and_two_hosts_do_not_mix():
    inventory.record("a", [gpu(uuid=None)], now=1.0)
    inventory.record("b", [gpu(uuid=None)], now=1.0)
    assert set(read()) == {"a/00000000:01:00.0", "b/00000000:01:00.0"}


def test_gpu_with_no_identity_at_all_is_skipped():
    assert inventory.record("x", [{"index": 0, "name": "G"}], now=1.0) == []


def test_a_broken_inventory_file_is_replaced_not_fatal():
    import os
    p = inventory.inventory_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write("{not json")
    assert inventory.record("debian", [gpu()], now=1.0) == [("debian", 0, "new")]
    assert "debian/GPU-aaa" in read()
