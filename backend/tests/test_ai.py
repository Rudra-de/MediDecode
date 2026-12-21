import json

import pytest

from app.services.ai import parse_explanations


def test_explanation_formats_and_alignment():
    row = dict(test_name="Sample", what_test_is="Test", result_meaning="Example",
               why_performed="Example", range_note="None", general_factors="Unknown",
               doctor_questions=["What does this mean?"])
    results = [{"test_name": "Sample"}]
    for payload in ([row], {"explanations": [row]}):
        assert parse_explanations(json.dumps(payload), results) == [row]
    for payload in ([], [{**row, "test_name": "Other"}], [{**row, "doctor_questions": "text"}]):
        with pytest.raises(ValueError):
            parse_explanations(json.dumps(payload), results)
