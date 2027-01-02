from app.verifier import check_name_match, normalize_name


def test_normalize_name_strips_legal_suffixes():
    assert normalize_name("M/S Super Mech Engineers Pvt Ltd") == "super mech"


def test_check_name_match_accepts_trade_and_legal_variants():
    assert check_name_match(
        "Super Mech Engineers Chennai Private Limited",
        "Super Mech Engineers",
    )


def test_check_name_match_rejects_unrelated_companies():
    assert not check_name_match(
        "Super Mech Engineers Chennai Private Limited",
        "Western Piping Solutions Private Limited",
    )
