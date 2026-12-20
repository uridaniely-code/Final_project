from src.corrections import apply_manual_point, reset_manual_point


def test_manual_correction_reset():
    corrections = apply_manual_point(
        {},
        "A1",
        "maximum",
        3.0,
        2.5,
        2.0,
        2.8,
        "baseline subtraction",
        0.0,
        6.0,
    )
    assert corrections[("A1", "maximum")]["Status"] == "Manual"
    reset = reset_manual_point(corrections, "A1", "maximum")
    assert ("A1", "maximum") not in reset
