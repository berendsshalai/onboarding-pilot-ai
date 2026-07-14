class OnboardingPilotError(Exception):
    """Base exception for framework errors."""


class ConfigurationError(OnboardingPilotError):
    """Workflow configuration is invalid."""


class RecordValidationError(OnboardingPilotError):
    """A source record failed validation."""


class DeliverySafetyError(OnboardingPilotError):
    """Delivery was blocked by a safety policy."""


class TemplateRenderError(OnboardingPilotError):
    """A template could not be rendered safely."""
