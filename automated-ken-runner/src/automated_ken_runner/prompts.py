"""Clear stuck authentication prompts from the runner's desktop session.

The runner's session is unattended, so a keyring-unlock or polkit
"Authentication required" dialog that appears (e.g. gnome-keyring asking
to unlock the login keyring after autologin) sits on screen forever and
gets captured in every test screenshot. ``desktop_setup`` suppresses the
usual sources at onboarding; this is the runtime backstop that dismisses
whatever still gets through.

The prompt UIs are separate, D-Bus-activated helper processes owned by
the user (gcr-prompter for keyring/secret prompts, standalone polkit
agents on non-GNOME-Shell sessions), so terminating them closes the
dialog and the requester just sees the prompt cancelled. They are
respawned on demand. GNOME Shell's built-in polkit agent can't be killed
without taking down the session, so it is intentionally left alone.
"""

from __future__ import annotations

import logging
import os
import re
import subprocess

logger = logging.getLogger(__name__)

_PROMPT_PROCESS_NAMES = [
    "gcr-prompter",
    "gcr4-prompter",
    "gcr-ssh-askpass",
    "gcr4-ssh-askpass",
    "gnome-keyring-prompt",
    "polkit-gnome-authentication-agent-1",
    "polkit-mate-authentication-agent-1",
    "lxqt-policykit-agent",
    "polkit-kde-authentication-agent-1",
    "ssh-askpass",
    "gnome-ssh-askpass",
]


def _argv0_pattern(name: str) -> str:
    # ``pkill -x`` compares against the kernel's 15-character process name,
    # so it silently never matched long names like
    # ``polkit-gnome-authentication-agent-1``. Match the program name in
    # argv[0] instead (anchored, so unrelated command lines don't match).
    return rf"^(\S*/)?{re.escape(name)}( |$)"


def dismiss_auth_prompts() -> list[str]:
    """Terminate any running auth-prompt helper owned by the current user.

    Returns the process names that were running and got signalled. Never
    raises — this runs from background loops and must not break them.
    """
    uid = str(os.getuid())
    dismissed: list[str] = []
    for name in _PROMPT_PROCESS_NAMES:
        try:
            result = subprocess.run(
                ["pkill", "-TERM", "-u", uid, "-f", _argv0_pattern(name)],
                capture_output=True, timeout=5, check=False,
            )
        except (OSError, subprocess.SubprocessError):
            logger.debug("Could not run pkill for %s", name, exc_info=True)
            continue
        if result.returncode == 0:
            dismissed.append(name)
    if dismissed:
        logger.info("Dismissed stuck auth prompt(s): %s", ", ".join(dismissed))
    return dismissed
