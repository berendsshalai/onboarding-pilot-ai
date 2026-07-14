# Architecture

Onboarding Pilot AI is organized as a small Python workflow service.

## Data Flow

1. `GoogleSheetsClient` reads either synthetic JSON rows or an opt-in Google Sheets integration.
2. `row_mapper` maps spreadsheet-style columns into a normalized participant record.
3. `RecipientWorkbook` reads either a synthetic JSON recipient directory or an optional local workbook.
4. `ClosestStoreLookup` routes a participant to relevant synthetic locations.
5. `email_builder` renders a review email from the participant and routing result.
6. `EmailSender` uses dry-run or mock delivery by default.
7. `StateManager` records row fingerprints to avoid repeat processing.

## Integration Boundaries

External Google Sheets and email delivery are extension points. The public defaults do not connect to live services.
