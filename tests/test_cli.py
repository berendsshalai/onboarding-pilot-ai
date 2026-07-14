from onboarding_pilot.cli import main


def test_cli_validate_example():
    assert main(["validate", "examples/onboarding/workflow.yml"]) == 0


def test_cli_preview_example(tmp_path):
    assert main(["preview", "examples/onboarding/workflow.yml", "--output-dir", str(tmp_path)]) == 0
    assert (tmp_path / "preview.txt").exists()


def test_cli_doctor_example():
    assert main(["doctor", "examples/onboarding/workflow.yml"]) == 0
