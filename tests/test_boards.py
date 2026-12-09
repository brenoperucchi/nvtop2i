from nvtop2i import boards


def test_known_board_gets_vendor_and_model():
    assert boards.board_label("0x89E31043") == "ASUS ROG Astral OC"


def test_unknown_model_of_a_known_vendor_shows_the_subsystem_id():
    assert boards.board_label("0x89EE1043") == "ASUS TUF Gaming OC"
    assert boards.board_label("0x89EF1043") == "ASUS 89ef"   # listed as TUF non-OC elsewhere, not in the table
    assert boards.board_label("0x40811458") == "Gigabyte AORUS RTX 3080 Ti MASTER"
    assert boards.board_label("0x40821458") == "Gigabyte 4082"
    assert boards.board_label("0x881D1043") == "ASUS Dual RTX 3060 V2 OC"
    assert boards.board_label("0x89031043") == "ASUS Dual RTX 4060 OC"
    assert boards.board_label("0x88B01043") == "ASUS Dual RTX 3060 Ti O8GD6X"


def test_unknown_vendor_and_missing_values_give_no_label():
    assert boards.board_label("0x12341234") is None
    assert boards.board_label("0x00000000") is None      # reference card, nothing set
    assert boards.board_label("0x00000000") is None
    for bad in ("", "[N/A]", "[Not Supported]", None, "zz"):
        assert boards.board_label(bad) is None


def test_subsystem_id_is_split_into_vendor_and_device():
    assert boards.split_subsystem("0x89EE1043") == (0x1043, 0x89EE)
    assert boards.split_subsystem("[N/A]") is None
