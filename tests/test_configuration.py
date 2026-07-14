from pathlib import Path

import pytest

from onboarding_pilot.configuration import load_workflow, validate_workflow_dict
from onboarding_pilot.exceptions import ConfigurationError


def test_valid_example_workflow_loads():
    workflow = load_workflow(Path("examples/onboarding/workflow.yml"))
    assert workflow["workflow"]["id"] == "onboarding-review"


def test_invalid_schema_reports_path():
    with pytest.raises(ConfigurationError, match="workflow validation failed"):
        validate_workflow_dict({"version": 1})


def test_live_transport_requires_safety():
    workflow = load_workflow(Path("examples/onboarding/workflow.yml"))
    workflow["delivery"]["transport"] = "smtp"
    with pytest.raises(ConfigurationError):
        validate_workflow_dict(workflow)
