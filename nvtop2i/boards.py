"""Name the card maker and model from the PCI subsystem id nvidia-smi reports.

`pci.sub_device_id` is one number: the device id in the high 16 bits and the vendor
id in the low 16 (0x89E31043 is device 0x89E3 of vendor 0x1043, ASUS). The vendor
is enough to say who made the board. The model needs a table, and the table only
holds ids that a public source or the owner confirmed; any other id of a known
vendor shows as "<vendor> <device id>" so two different boards never look alike.
"""

VENDORS = {
    0x1043: "ASUS", 0x1458: "Gigabyte", 0x1462: "MSI", 0x3842: "EVGA", 0x19DA: "Zotac",
    0x1569: "Palit", 0x196E: "PNY", 0x10B0: "Gainward", 0x1682: "XFX", 0x1849: "ASRock",
    0x1B4C: "Galax", 0x7377: "Colorful", 0x1028: "Dell", 0x103C: "HP", 0x17AA: "Lenovo",
    0x1025: "Acer", 0x107D: "Leadtek", 0x1771: "Inno3D",
}

# (vendor id, device id) -> model name, without the vendor.
MODELS = {
    (0x1043, 0x89E3): "ROG Astral OC",   # RTX 5090, per public VBIOS and monitoring-tool listings
    (0x1043, 0x88B0): "Dual RTX 3060 Ti O8GD6X",   # RTX 3060 Ti; PPID DUAL-RTX3060TI-O8GD6X-WHITE on TechPowerUp 266993 (unverified upload)
    (0x1043, 0x8903): "Dual RTX 4060 OC",   # RTX 4060, per a TechPowerUp VGA BIOS listing (search summary)
    (0x1043, 0x881D): "Dual RTX 3060 V2 OC",   # RTX 3060, per TechPowerUp VGA BIOS listings (search summary)
    (0x1458, 0x4081): "AORUS RTX 3080 Ti MASTER",   # GV-N308TAORUS M-12GD, per TechPowerUp BIOS page
    (0x1043, 0x89EE): "TUF Gaming OC",   # RTX 5090, named by the owner; no public source found
}


def split_subsystem(value):
    """(vendor id, device id) from "0x89E31043", or None when it is not a number."""
    try:
        n = int(str(value).strip(), 16)
    except (TypeError, ValueError):
        return None
    return n & 0xFFFF, (n >> 16) & 0xFFFF


def board_label(value):
    """"ASUS ROG Astral OC", "ASUS 89ef" for an unlisted model, or None."""
    ids = split_subsystem(value)
    if ids is None or ids == (0, 0):
        return None
    vendor_id, device_id = ids
    vendor = VENDORS.get(vendor_id)
    if vendor is None:
        return None
    model = MODELS.get((vendor_id, device_id))
    return f"{vendor} {model}" if model else f"{vendor} {device_id:04x}"
