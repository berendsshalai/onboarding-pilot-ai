from __future__ import annotations

import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from onboarding_pilot.adapters.registry import source_adapter, transport_adapter
from onboarding_pilot.delivery.outbox import message_key
from onboarding_pilot.delivery.safety import validate_delivery_safety
from onboarding_pilot.models import Message
from onboarding_pilot.rendering import TemplateRenderer
from onboarding_pilot.routing import route_message
from onboarding_pilot.rules import evaluate_condition
from onboarding_pilot.state.sqlite_backend import SQLiteStateBackend


@dataclass(frozen=True)
class WorkflowRunSummary:
    run_id: str
    processed: int
    skipped: int
    delivered: int
    failed: int


class WorkflowRunner:
    def __init__(self, workflow: dict[str, Any], live_authorized: bool = False):
        self.workflow = workflow
        self.root = Path(workflow["_workflow_root"])
        self.workflow_id = workflow["workflow"]["id"]
        state_options = workflow.get("state", {})
        state_path = self.root / state_options.get("path", "data/onboarding-pilot.db")
        self.state = SQLiteStateBackend(state_path)
        self.live_authorized = live_authorized

    def _source(self):
        cls = source_adapter(self.workflow["source"]["adapter"])
        return cls(self.workflow["source"].get("options", {}), self.workflow["mapping"], self.root)

    def _transport(self):
        cls = transport_adapter(self.workflow["delivery"]["transport"])
        return cls(self.workflow["delivery"].get("options", {}))

    def render_message(self, values: dict[str, Any]) -> Message:
        renderer = TemplateRenderer(self.root)
        template = self.workflow["template"]
        subject = renderer.render_string(template["subject"], values)
        text_body = renderer.render_file(template["text"], values)
        html_body = renderer.render_file(template["html"], values) if template.get("html") else None
        routed = route_message(self.workflow["routing"], values, self.workflow["safety"])
        return Message(subject, text_body, html_body, routed["to"], routed["cc"], routed["bcc"])

    def run_once(self) -> WorkflowRunSummary:
        run_id = str(uuid.uuid4())
        processed = skipped = delivered = failed = 0
        max_messages = int(self.workflow["safety"].get("maximum_messages_per_run", 25))
        transport_name = self.workflow["delivery"]["transport"]
        transport = self._transport()
        for record in self._source().fetch_records():
            if processed >= max_messages:
                break
            if self.state.has_processed(self.workflow_id, record):
                skipped += 1
                continue
            if not evaluate_condition(self.workflow.get("conditions"), record.values):
                skipped += 1
                continue
            try:
                message = self.render_message(record.values)
                validate_delivery_safety(
                    message, transport_name, self.workflow["safety"], self.live_authorized
                )
                key = message_key(self.workflow_id, record, message)
                if not self.state.enqueue(self.workflow_id, record, key):
                    skipped += 1
                    continue
                result = transport.send(message)
                self.state.mark_processed(self.workflow_id, record, result.status)
                delivered += 1 if result.success else 0
                failed += 0 if result.success else 1
                processed += 1
            except Exception:
                failed += 1
                if self.workflow["mapping"].get("on_invalid") == "stop":
                    raise
        return WorkflowRunSummary(run_id, processed, skipped, delivered, failed)
