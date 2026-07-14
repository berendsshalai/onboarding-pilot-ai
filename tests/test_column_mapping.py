from src.row_mapper import column_letter_to_index, map_candidate_row


def test_column_letter_to_index_supports_single_and_double_letters():
    assert column_letter_to_index("A") == 0
    assert column_letter_to_index("B") == 1
    assert column_letter_to_index("Z") == 25
    assert column_letter_to_index("AA") == 26
    assert column_letter_to_index("AH") == 33
    assert column_letter_to_index("AJ") == 35


def test_map_candidate_row_uses_exact_letter_columns():
    row = [""] * 36
    row[column_letter_to_index("D")] = "Jane"
    row[column_letter_to_index("E")] = "Doe"
    row[column_letter_to_index("K")] = "000-000-0000"
    row[column_letter_to_index("L")] = "jane.doe@example.invalid"
    row[column_letter_to_index("M")] = "Example Area"
    row[column_letter_to_index("R")] = "Brand A"
    row[column_letter_to_index("AC")] = "https://example.invalid/synthetic-profile"
    row[column_letter_to_index("AJ")] = "Yes"

    candidate = map_candidate_row(5, row)

    assert candidate.row_number == 5
    assert candidate.values["Potential Hire Name"] == "Jane"
    assert candidate.values["Surname"] == "Doe"
    assert candidate.values["Mobile Number (Calls & SMS)"] == "000-000-0000"
    assert candidate.values["Email Address"] == "jane.doe@example.invalid"
    assert candidate.values["Submitted Suburb"] == "Example Area"
    assert candidate.values["Brand(s) Willing to Work For"] == "Brand A"
    assert candidate.values["CV Link"] == "https://example.invalid/synthetic-profile"
    assert candidate.values["Work Authorisation Confirmed"] == "Yes"
    assert candidate.can_be_emailed is True
