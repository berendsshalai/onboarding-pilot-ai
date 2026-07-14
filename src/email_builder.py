from __future__ import annotations

import html
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from src.closest_store import ClosestStoreResult
from src.row_mapper import CandidateRow


@dataclass(frozen=True)
class BuiltEmail:
    subject: str
    body: str
    recipients: list[str]
    html_body: str | None = None
    inline_images: dict[str, Path] | None = None


def _escape(value: str) -> str:
    return html.escape(value or "Not provided", quote=True)


def _replace_once(text: str, placeholder: str, value: str) -> str:
    return text.replace(placeholder, _escape(value), 1)


def _remove_age_gender_row(template: str) -> str:
    pattern = re.compile(
        r"\s*<tr>\s*<td[^>]*>\s*<div[^>]*>Age</div>.*?<div[^>]*>\[Gender\]</div>\s*</td>\s*</tr>",
        re.IGNORECASE | re.DOTALL,
    )
    return pattern.sub("", template, count=1)


def _cv_link_row(cv_link: str) -> str:
    escaped_link = _escape(cv_link)
    if cv_link == "Not provided":
        link_value = "Not provided"
    else:
        link_value = (
            f'<a href="{escaped_link}" target="_blank" '
            'style="color:#0a2448;text-decoration:underline;font-weight:800;">'
            "Download / View CV"
            "</a>"
        )
    return f"""
                <tr>
                  <td colspan="2" valign="top" style="padding:8px 0 8px 0;border-top:1px solid #edf1f5;">
                    <div style="font-size:11px;color:#7990aa;text-transform:uppercase;letter-spacing:.8px;">CV</div>
                    <div style="font-size:14px;line-height:21px;color:#162d4b;font-weight:700;">{link_value}</div>
                  </td>
                </tr>
"""


def _insert_cv_link(rendered: str, cv_link: str) -> str:
    marker = "Work Authorisation Confirmed"
    marker_index = rendered.find(marker)
    if marker_index == -1:
        return rendered
    insert_index = rendered.find("</tr>", marker_index)
    if insert_index == -1:
        return rendered
    insert_index += len("</tr>")
    return rendered[:insert_index] + _cv_link_row(cv_link) + rendered[insert_index:]


def _suburb_row(suburb: str) -> str:
    return f"""
                <tr>
                  <td colspan="2" valign="top" style="padding:8px 0 8px 0;border-top:1px solid #edf1f5;">
                    <div style="font-size:11px;color:#7990aa;text-transform:uppercase;letter-spacing:.8px;">Suburb</div>
                    <div style="font-size:14px;line-height:21px;color:#162d4b;font-weight:700;">{_escape(suburb)}</div>
                  </td>
                </tr>
"""


def _insert_suburb(rendered: str, suburb: str) -> str:
    marker = "Email Address"
    marker_index = rendered.find(marker)
    if marker_index == -1:
        return rendered
    insert_index = rendered.find("</tr>", marker_index)
    if insert_index == -1:
        return rendered
    insert_index += len("</tr>")
    return rendered[:insert_index] + _suburb_row(suburb) + rendered[insert_index:]


def _interview_mailto(candidate: CandidateRow, closest_store: ClosestStoreResult) -> str:
    fields = candidate.values
    candidate_email = fields["Email Address"].strip()
    subject = "Onboarding Follow-Up Invitation"
    body = f"""Dear {fields["Potential Hire Name"]},

Thank you for completing the onboarding intake form.

We would like to invite you to a follow-up conversation.

Meeting Date: [select date: YYYY-MM-DD]
Meeting Time: [select time: HH:MM]
Relevant Location: [select location from: {closest_store.display_value}]

Please reply to confirm whether you are available.

Kind regards,
Onboarding Team
"""
    return (
        f"mailto:{candidate_email}"
        f"?subject={quote(subject)}"
        f"&body={quote(body)}"
    )


def _insert_interview_button(
    rendered: str,
    candidate: CandidateRow,
    closest_store: ClosestStoreResult,
) -> str:
    marker = "CALL CANDIDATE</a>"
    marker_index = rendered.find(marker)
    if marker_index == -1:
        return rendered
    cell_end = rendered.find("</td>", marker_index)
    if cell_end == -1:
        cell_end = rendered.find("</a>", marker_index)
        if cell_end == -1:
            return rendered
        cell_end += len("</a>")
    else:
        cell_end += len("</td>")
    button = f"""
                        <td width="10">&nbsp;</td>
                        <td style="background:#ffffff;border-radius:9px;border:1px solid #9eb4ce;">
                          <a href="{_interview_mailto(candidate, closest_store)}" style="display:inline-block;padding:11px 20px;font-size:13px;line-height:18px;color:#0a2448;text-decoration:none;font-weight:800;letter-spacing:.3px;">SET INTERVIEW DATE</a>
                        </td>"""
    return rendered[:cell_end] + button + rendered[cell_end:]


def _render_html_template(
    template_path: Path,
    candidate: CandidateRow,
    closest_store: ClosestStoreResult,
) -> str | None:
    if not template_path.exists():
        return None

    fields = candidate.values
    rendered = template_path.read_text(encoding="utf-8")
    rendered = re.sub(
        r'(<img\b(?=[^>]*alt="Onboarding Pilot AI")[^>]*\bsrc=")[^"]*(")',
        r"\1cid:onboarding_pilot_footer\2",
        rendered,
        count=1,
        flags=re.IGNORECASE | re.DOTALL,
    )
    rendered = _remove_age_gender_row(rendered)

    replacements = {
        "[Candidate Name]": fields["Potential Hire Name"],
        "[Surname]": fields["Surname"],
        "[Position(s) Applied For]": fields["Position(s) Applied For"],
        "[Position(s)]": fields["Position(s) Applied For"],
        "[Preferred Area]": fields["Preferred Area(s) to Work"],
        "[Available Start Date]": fields["Earliest Available Start Date"],
        "[Start Date]": fields["Earliest Available Start Date"],
        "[Mobile Number]": fields["Mobile Number (Calls & SMS)"],
        "[Candidate Mobile Number]": fields["Mobile Number (Calls & SMS)"],
        "[Email Address]": fields["Email Address"],
        "[Candidate Email]": fields["Email Address"],
        "[Closest Store(s)]": closest_store.display_value,
        "[Travel Method]": fields["Method of Transport to Work"],
        "[Brand(s)]": fields["Brand(s) Willing to Work For"],
        "[Hours Available]": fields["Maximum Hours Available to Work"],
        "[Shift Availability]": fields["Shift(s) Willing to Work"],
        "[Preferred Shift(s)]": fields["Preferred Shift(s)"],
    }
    for placeholder, value in replacements.items():
        rendered = rendered.replace(placeholder, _escape(value))

    rendered = _replace_once(
        rendered,
        "[Yes / No]",
        fields["Currently Employed"],
    )
    rendered = _replace_once(
        rendered,
        "[Yes / No — Details]",
        fields["Previous Fast Food Experience"],
    )
    rendered = _replace_once(
        rendered,
        "[Yes / No — Store / Dates]",
        fields["Previously Participated in Related Programme"],
    )
    rendered = _replace_once(
        rendered,
        "[Yes / No — Details]",
        fields["Previous Dismissals"],
    )
    rendered = _replace_once(
        rendered,
        "[Yes / No — Details]",
        fields["Current Employer Warnings or Disciplinary Actions"],
    )
    rendered = _replace_once(
        rendered,
        "[Yes / No — Details]",
        fields["Previous Convictions for Theft or Fraud"],
    )
    rendered = _replace_once(
        rendered,
        "[Yes / No]",
        fields["Work Authorisation Confirmed"],
    )
    rendered = _insert_suburb(rendered, fields["Submitted Suburb"])
    rendered = _insert_cv_link(rendered, fields["CV Link"])
    rendered = _insert_interview_button(rendered, candidate, closest_store)
    rendered = rendered.replace("[Current Age]", "")
    rendered = rendered.replace("[Gender]", "")
    return rendered


def build_recruitment_email(
    candidate: CandidateRow,
    closest_store: ClosestStoreResult,
    recipients: list[str],
    template_path: Path | None = None,
    footer_image_path: Path | None = None,
) -> BuiltEmail:
    subject = (
        "New Onboarding Intake: "
        f"{candidate.name} {candidate.surname} - {closest_store.subject_location}"
    )

    fields = candidate.values
    body = f"""Dear Onboarding Team,

Please find below the details of a synthetic onboarding intake record. Review the information and decide whether a follow-up conversation is appropriate.

When suitable, contact the participant through the configured communication channel to complete screening and schedule the next onboarding step.

Participant Information:

Name: {fields["Potential Hire Name"]}
Surname: {fields["Surname"]}
Mobile Number (Calls & SMS): {fields["Mobile Number (Calls & SMS)"]}
Email Address: {fields["Email Address"]}
Suburb: {fields["Submitted Suburb"]}
Closest Store(s): {closest_store.display_value}
Preferred Area(s) to Work: {fields["Preferred Area(s) to Work"]}
Method of Transport to Work: {fields["Method of Transport to Work"]}
Brand(s) Willing to Work For: {fields["Brand(s) Willing to Work For"]}
Position(s) Applied For: {fields["Position(s) Applied For"]}
Earliest Available Start Date: {fields["Earliest Available Start Date"]}
Shift(s) Willing to Work: {fields["Shift(s) Willing to Work"]}
Preferred Shift(s): {fields["Preferred Shift(s)"]}
Currently Employed: {fields["Currently Employed"]}
Previous Fast Food Experience: {fields["Previous Fast Food Experience"]}
Maximum Hours Available to Work: {fields["Maximum Hours Available to Work"]}
CV: {fields["CV Link"]}
Previously Participated in Related Programme: {fields["Previously Participated in Related Programme"]}
Previous Dismissals: {fields["Previous Dismissals"]}
Previous Convictions for Theft or Fraud: {fields["Previous Convictions for Theft or Fraud"]}
Current Employer Warnings or Disciplinary Actions: {fields["Current Employer Warnings or Disciplinary Actions"]}
Work Authorisation Confirmed: {fields["Work Authorisation Confirmed"]}

Kindly assess the above information together with the configured onboarding criteria for the relevant location(s).

Where the participant is considered suitable, proceed by contacting them via telephone or email to complete the necessary screening, schedule a follow-up, and communicate the next steps.

Please record the outcome and update the onboarding tracker once contact has been made.

Kind regards,
"""
    html_body = (
        _render_html_template(template_path, candidate, closest_store)
        if template_path
        else None
    )
    inline_images = None
    if html_body and footer_image_path and footer_image_path.exists():
        inline_images = {"onboarding_pilot_footer": footer_image_path}
    return BuiltEmail(
        subject=subject,
        body=body,
        recipients=recipients,
        html_body=html_body,
        inline_images=inline_images,
    )
