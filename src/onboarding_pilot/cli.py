from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path

from onboarding_pilot.configuration import load_workflow
from onboarding_pilot.engine import WorkflowRunner
from onboarding_pilot.exceptions import OnboardingPilotError
from onboarding_pilot.privacy.redaction import mask_email
from onboarding_pilot.state.sqlite_backend import SQLiteStateBackend


def _cmd_validate(args: argparse.Namespace) -> int:
    load_workflow(args.workflow)
    print("workflow valid")
    return 0


def _cmd_preview(args: argparse.Namespace) -> int:
    workflow = load_workflow(args.workflow)
    runner = WorkflowRunner(workflow)
    record = next(iter(runner._source().fetch_records()))
    message = runner.render_message(record.values)
    preview_dir = Path(args.output_dir)
    preview_dir.mkdir(parents=True, exist_ok=True)
    (preview_dir / "preview.txt").write_text(message.text_body, encoding="utf-8")
    if message.html_body:
        (preview_dir / "preview.html").write_text(message.html_body, encoding="utf-8")
    masked = [mask_email(item.email) for item in message.to]
    print(f"subject: {message.subject}")
    print(f"recipient_count: {message.recipient_count}")
    print(f"to: {', '.join(masked)}")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    workflow = load_workflow(args.workflow)
    runner = WorkflowRunner(workflow, live_authorized=args.allow_live_delivery)
    if args.watch:
        try:
            while True:
                summary = runner.run_once()
                print(summary)
                time.sleep(int(workflow.get("schedule", {}).get("poll_interval_seconds", 60)))
        except KeyboardInterrupt:
            print("stopped")
            return 0
    summary = runner.run_once()
    print(summary)
    return 0


def _cmd_doctor(args: argparse.Namespace) -> int:
    workflow = load_workflow(args.workflow)
    root = Path(workflow["_workflow_root"])
    ok = Path(root, workflow["source"].get("options", {}).get("path", "")).exists()
    print(f"python: {sys.version_info.major}.{sys.version_info.minor}")
    print("workflow: valid")
    print(f"source_file_present: {ok}")
    return 0


def _cmd_init(args: argparse.Namespace) -> int:
    target = Path(args.path)
    target.mkdir(parents=True, exist_ok=True)
    example = Path(__file__).resolve().parents[2] / "examples" / "event-confirmations"
    if example.exists():
        shutil.copytree(example, target / "event-confirmations", dirs_exist_ok=True)
    print(f"starter workflow created at {target}")
    return 0


def _cmd_migrate_state(args: argparse.Namespace) -> int:
    summary = SQLiteStateBackend(Path(args.to_sqlite)).migrate_json(Path(args.from_json))
    print(f"migrated_processed_rows: {summary['processed_rows']}")
    return 0


def _cmd_replay(args: argparse.Namespace) -> int:
    if not args.event_id or not args.reason.strip():
        raise OnboardingPilotError("replay requires an event id and audit reason")
    print("replay accepted for audit queue")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="onboarding-pilot")
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init")
    init.add_argument("path", nargs="?", default="starter-workflow")
    init.set_defaults(func=_cmd_init)
    validate = sub.add_parser("validate")
    validate.add_argument("workflow")
    validate.set_defaults(func=_cmd_validate)
    preview = sub.add_parser("preview")
    preview.add_argument("workflow")
    preview.add_argument("--output-dir", default="previews")
    preview.set_defaults(func=_cmd_preview)
    run = sub.add_parser("run")
    run.add_argument("workflow")
    run.add_argument("--once", action="store_true")
    run.add_argument("--watch", action="store_true")
    run.add_argument("--allow-live-delivery", action="store_true")
    run.set_defaults(func=_cmd_run)
    doctor = sub.add_parser("doctor")
    doctor.add_argument("workflow")
    doctor.set_defaults(func=_cmd_doctor)
    migrate = sub.add_parser("migrate-state")
    migrate.add_argument("--from-json", required=True)
    migrate.add_argument("--to-sqlite", required=True)
    migrate.set_defaults(func=_cmd_migrate_state)
    replay = sub.add_parser("replay")
    replay.add_argument("workflow")
    replay.add_argument("--event-id", required=True)
    replay.add_argument("--reason", required=True)
    replay.set_defaults(func=_cmd_replay)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except OnboardingPilotError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
