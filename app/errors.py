"""Base class for business-rule violations shared by the booking and SOP modules."""


class RuleViolation(Exception):
    """A request that breaks a booking or SOP rule.

    str(error) is written for end users and is safe to flash on a page.
    http_status is used by the JSON API.
    """

    http_status = 422


class NotFound(RuleViolation):
    http_status = 404


class Forbidden(RuleViolation):
    http_status = 403
