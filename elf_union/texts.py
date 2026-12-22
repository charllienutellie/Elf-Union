"""Central home for user-facing confirmations, decisions, and safe fallbacks."""


def confirm_card(invite) -> str:
    """Format the extracted invite summary for a confirmation screen."""
    return f"Here's what I got:\n{invite.summary_for_confirm}"


def grievance_line() -> str:
    """Return Pip's private warning when an event would break the sleep floor."""
    return "Pip says this one puts you over capacity."


def go_enjoy_line() -> str:
    """Return the friendly fine-or-tight verdict."""
    return "Go, enjoy! Pip has checked your week."


def fallback_decline() -> str:
    """Return a truthful reusable decline with no invented excuse or sleep figure."""
    return "Thanks for asking! I can't make it this time, but hope you have fun."


def fallback_question() -> str:
    """Return one short clarification when a model question is missing."""
    return "What day and time is it?"


def notice_text() -> str:
    """Return the short headline used by the optional grievance image."""
    return "Member is over capacity tonight."


def error_message() -> str:
    """Return a friendly generic error without exposing technical details."""
    return "Pip hit a little snag. Please try again."
