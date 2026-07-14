from src.closest_store import ClosestStoreLookup
from src.email_builder import build_recruitment_email
from src.row_mapper import column_letter_to_index, map_candidate_row


def test_email_builder_uses_candidate_row_values_and_closest_store(tmp_path):
    row = [""] * 36
    values = {
        "D": "Jane",
        "E": "Doe",
        "K": "000-000-0000",
        "L": "jane.doe@example.invalid",
        "M": "Example Area",
        "O": "Taxi",
        "Q": "Onboarding Associate",
        "R": "Brand A",
        "S": "Example Department",
        "T": "2026-08-01",
        "U": "Day",
        "V": "No",
        "X": "Yes",
        "AA": "45",
        "AB": "Morning",
        "AC": "https://example.invalid/synthetic-profile",
        "AF": "No",
        "AG": "No",
        "AH": "No",
        "AI": "No",
        "AJ": "Yes",
    }
    for letter, value in values.items():
        row[column_letter_to_index(letter)] = value

    candidate = map_candidate_row(2, row)
    closest_store = ClosestStoreLookup(
        {"Example Area": ("Location 1", "Location 2", "Location 3")}
    ).lookup("Example Area")

    template = tmp_path / "template.html"
    template.write_text(
        """
        <html><body>
        <div>Candidate Profile for Review</div>
        <img src="data:image/jpeg;base64,abc" width="760" alt="Onboarding Pilot AI">
        <tr><td><div>Age</div><div>[Current Age]</div></td><td><div>Gender</div><div>[Gender]</div></td></tr>
        <tr><td><div>Email Address</div><div>[Email Address]</div></td></tr>
        [Candidate Name] [Surname]
        [Position(s) Applied For]
        [Position(s)]
        [Preferred Area]
        [Available Start Date]
        [Start Date]
        [Mobile Number]
        [Closest Store(s)]
        [Travel Method]
        [Brand(s)]
        [Hours Available]
        [Shift Availability]
        [Preferred Shift(s)]
        [Yes / No]
        [Yes / No — Details]
        [Yes / No — Store / Dates]
        [Yes / No — Details]
        [Yes / No — Details]
        [Yes / No — Details]
        [Yes / No]
        <div>Work Authorisation Confirmed</div></td></tr>
        mailto:[Candidate Email]
        <a href="tel:[Candidate Mobile Number]">CALL CANDIDATE</a>
        </body></html>
        """,
        encoding="utf-8",
    )
    footer_image = tmp_path / "footer.jpeg"
    footer_image.write_bytes(b"fake-jpeg")

    email = build_recruitment_email(
        candidate,
        closest_store,
        ["review.team@example.invalid"],
        template,
        footer_image,
    )

    assert email.subject == "New Onboarding Intake: Jane Doe - Location 1"
    assert "Participant Information:" in email.body
    assert "Name: Jane" in email.body
    assert "Surname: Doe" in email.body
    assert "Current Age:" not in email.body
    assert "Gender:" not in email.body
    assert "Closest Store(s): Location 1, Location 2, Location 3" in email.body
    assert "Email Address: jane.doe@example.invalid" in email.body
    assert "Suburb: Example Area" in email.body
    assert email.recipients == ["review.team@example.invalid"]
    assert email.html_body is not None
    assert "Candidate Profile for Review" in email.html_body
    assert "Jane Doe" in email.html_body
    assert "Age" not in email.html_body
    assert "[Candidate Name]" not in email.html_body
    assert "[Yes / No" not in email.html_body
    assert 'src="cid:onboarding_pilot_footer"' in email.html_body
    assert email.inline_images == {"onboarding_pilot_footer": footer_image}
    assert "Download / View CV" in email.html_body
    assert "https://example.invalid/synthetic-profile" in email.html_body
    assert ">Suburb<" in email.html_body
    assert ">Example Area<" in email.html_body
    assert "SET INTERVIEW DATE" in email.html_body
    assert "mailto:jane.doe@example.invalid?subject=Onboarding%20Follow-Up%20Invitation" in email.html_body
    assert "Meeting%20Time%3A%20%5Bselect%20time%3A%20HH%3AMM%5D" in email.html_body
