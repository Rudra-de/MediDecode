from app.services.labs import parse_pdf_text, status_for
from app.services.time_utils import is_expired
from datetime import datetime, timezone


def test_status_uses_only_supplied_range():
    assert status_for(5, "4 - 10") == "normal"
    assert status_for(3, "4 - 10") == "low"
    assert status_for(11, "4 - 10") == "high"
    assert status_for(5, "") == "not_available"


def test_single_sided_reference_range():
    assert status_for(6, "< 5") == "high"
    assert status_for(4, "< 5") == "normal"
    assert status_for(6, "> 5") == "normal"
    assert status_for(4, "> 5") == "low"


def test_parser_does_not_invent_missing_reference_ranges():
    rows = parse_pdf_text("Hemoglobin 13.8 g/dL 12 - 16\nPlatelets 240")
    assert len(rows) == 2
    assert rows[0]["test_name"] == "Hemoglobin"
    assert rows[0]["value"] == 13.8
    assert rows[0]["reference_range"] == "12 - 16"
    assert rows[0]["status"] == "normal"
    assert rows[1]["test_name"] == "Platelets"
    assert rows[1]["value"] == 240
    assert rows[1]["reference_range"] == ""
    assert rows[1]["status"] == "not_available"


def test_parser_supports_rows_with_optional_ranges_units_and_flags():
    text = (
        "Test Name    Result    Unit    Reference Range\n"
        "Hemoglobin 13.8 g/dL 12 - 16\n"
        "Platelet Count 240\n"
        "Glucose: 108 mg/dL (70-99) H\n"
    )
    rows = parse_pdf_text(text)
    assert [(r["test_name"], r["value"]) for r in rows] == [
        ("Hemoglobin", 13.8),
        ("Platelet Count", 240.0),
        ("Glucose", 108.0),
    ]
    assert rows[0]["unit"] == "g/dL"
    assert rows[1]["reference_range"] == ""
    assert rows[1]["status"] == "not_available"
    assert rows[2]["reference_range"] == "70-99"
    assert rows[2]["status"] == "high"


def test_parser_ignores_patient_metadata_and_dates_around_report_tables():
    text = """SAMPLE LABORATORY REPORT
Patient Name      Demo Patient (Fictional)                    Patient ID          DEMO-001
Collection Date      20-Dec-2026
1. Complete Blood Count (CBC)
Test                                  Result          Unit            Reference Range          Flag
Hemoglobin                             11.2            g/dL             12.0 – 15.5          LOW
White Blood Cell Count                    7.8              10³/µL           4.0 – 11.0                Normal
Platelet Count                        250             10³/µL          150 – 400                Normal
Sample Notes
This sample contains fictional data.
"""
    rows = parse_pdf_text(text)
    assert [row["test_name"] for row in rows] == [
        "Hemoglobin", "White Blood Cell Count", "Platelet Count"
    ]
    assert [row["status"] for row in rows] == ["low", "normal", "normal"]
    assert rows[1]["unit"] == "10³/µL"


def test_expiration_handles_mongodb_naive_utc_datetime():
    now = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)
    assert is_expired(datetime(2026, 12, 21, 11), now)
    assert not is_expired(datetime(2026, 12, 21, 13), now)

def test_split_pdf_cells_exclude_metadata_and_notes():
    header = "Test\nResult\nUnit\nIllustrative reference interval\n"
    rows = parse_pdf_text("Page 1\nDEMO-2026-001\n" + header +
                          "WBC Count\n7,200\ncells/uL\n4,000-11,000\nNotes for 2 months\n" +
                          header + "Example\n103\nU\nBelow 100\n")
    assert [(r["test_name"], r["value"], r["status"]) for r in rows] == [
        ("WBC Count", 7200, "normal"), ("Example", 103, "high")]

def test_five_column_sample_preserves_printed_flags():
    text = """Page 1
DEMO-2026-002
Test
Example result
Unit
Example reference interval
Flag
Hemoglobin
11.2
g/dL
12.0-15.5
BORDERLINE
WBC Count
12,400
cells/uL
4,000-11,000
HIGH
Page 2"""
    rows = parse_pdf_text(text)
    assert [(r["test_name"], r["value"], r["status"]) for r in rows] == [
        ("Hemoglobin", 11.2, "borderline"), ("WBC Count", 12400, "high")]
