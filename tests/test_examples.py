from pathlib import Path

from onboarding_pilot.configuration import load_workflow
from onboarding_pilot.engine import WorkflowRunner


def test_all_examples_validate_and_preview():
    for workflow_path in Path("examples").glob("*/workflow.yml"):
        workflow = load_workflow(workflow_path)
        runner = WorkflowRunner(workflow)
        record = next(iter(runner._source().fetch_records()))
        message = runner.render_message(record.values)
        assert message.subject
        assert message.recipient_count >= 1
