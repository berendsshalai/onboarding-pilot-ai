# Architecture

Onboarding Pilot AI is a configuration-driven email workflow framework.

## Runtime Flow

1. A source adapter fetches structured records.
2. Header mapping normalizes fields and applies type conversion.
3. Conditions decide whether a record should produce a message.
4. Routing rules resolve `to`, `cc` and `bcc` recipients.
5. Jinja2 templates render subject, text and optional HTML bodies.
6. Delivery safety validates transport and recipient limits.
7. SQLite state records fingerprints and outbox metadata.
8. A transport adapter performs mock, filesystem or explicitly authorized live delivery.

The core package uses generic terms such as record, workflow, source, recipient and message. The onboarding workflow is preserved only as an example.
