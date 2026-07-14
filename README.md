# Onboarding Pilot AI

Onboarding Pilot AI is a privacy-conscious Python workflow automation showcase for monitoring synthetic onboarding intake rows, mapping structured participant data, routing records to the right review recipients, and generating dry-run onboarding follow-up emails.

## Overview

This public edition demonstrates a local onboarding management workflow with mock Google Sheets input, a synthetic recipient directory, deterministic row mapping, location routing, email rendering, and state tracking for processed records.

The repository is designed as a sanitized public portfolio edition. Live integrations are disabled by default and all included records are synthetic.

## Core Capabilities

- Maps structured onboarding intake rows from configurable spreadsheet-style columns.
- Reads synthetic recipient and location-routing data from a local JSON fixture.
- Supports mock Google Sheets rows for local demonstration.
- Generates plain-text and HTML onboarding review emails.
- Tracks processed rows by fingerprint to avoid duplicate sends.
- Runs in dry-run mode by default, with no live email delivery.
- Includes unit tests for mapping, routing, email building, recipient override logic, and state management.

## Public Showcase Scope

This edition includes interfaces for Google Sheets and email delivery, but the default configuration uses local mock data. External integrations require your own credentials and explicit configuration.

Excluded from this public edition:

- Real credentials, service-account files, tokens, and environment values.
- Real spreadsheets, documents, screenshots, logs, exports, and databases.
- Employer, client, supplier, or company-specific branding.
- Live private integrations or production endpoints.

## System Architecture

```mermaid
flowchart LR
    A["Synthetic intake rows"] --> B["Row mapper"]
    C["Synthetic recipient directory"] --> D["Location router"]
    B --> E["Onboarding email builder"]
    D --> E
    E --> F["Dry-run or mock email sender"]
    B --> G["State manager"]
    G --> H["Processed-row ledger"]
```

## Technology Stack

- Python 3.11+
- pytest
- python-dotenv
- openpyxl for optional local workbook support
- Google Sheets API client libraries for opt-in external integration
- Standard-library SMTP email support and optional Windows Outlook automation

## Project Structure

```text
.
|-- app.py
|-- config/
|-- docs/
|-- samples/
|-- src/
|-- templates/
|-- tests/
|-- README.md
|-- SECURITY.md
|-- PRIVACY.md
|-- NOTICE.md
|-- LICENSE.md
|-- requirements.txt
`-- .env.example
```

## Local Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Environment Configuration

Copy `.env.example` to `.env` for local experimentation. The checked-in defaults use synthetic fixtures:

```dotenv
DRY_RUN=true
EMAIL_METHOD=mock
MOCK_GOOGLE_SHEET_JSON=samples/mock_google_sheet_rows.json
RECIPIENT_WORKBOOK=samples/recipient_directory.json
```

Use nonfunctional placeholders only in examples. Never commit real credentials or records.

## Running the Application

```powershell
python app.py
```

The default run uses local synthetic data and dry-run email output. Live Google Sheets, SMTP, or Outlook delivery must be deliberately configured with your own credentials outside the repository.

## Running Tests

```powershell
pytest
```

## Security and Privacy Design

- Dry-run and mock delivery are the public defaults.
- Live credentials are not included and are not required for tests.
- Processed rows are tracked locally in `data/processed_rows.json`, which is ignored by Git.
- Public sample data uses reserved `.invalid` email domains and generic names.
- External integrations are opt-in and should be configured only in local `.env` files.

## Synthetic Demonstration Data

All sample participants, recipients, locations, brands, and records are synthetic. They are included only to demonstrate workflow behavior.

## Known Limitations

- The showcase does not include a hosted user interface.
- AI-provider calls are not included in this sanitized edition.
- Live integrations require independent setup and your own credentials.
- The email template is intentionally generic and does not include private branding.

## Responsible Use

Do not use this repository with real personal, applicant, employee, customer, or organizational data unless you have independently implemented appropriate privacy, security, access-control, consent, and legal review processes.

## Independence and Non-Affiliation

This repository is an independent software demonstration. It does not represent, imply affiliation with, or claim endorsement by any employer, client, company, institution, professional group, or third party.

## Licence

This repository is source-available for public evaluation and portfolio review under the reserved-rights notice in `LICENSE.md`. It is not an OSI-approved open-source licence.
