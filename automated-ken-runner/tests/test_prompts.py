from unittest.mock import patch

from automated_ken_runner.prompts import _argv0_pattern, dismiss_auth_prompts


class _R:
    def __init__(self, rc):
        self.returncode = rc


def test_dismiss_reports_only_running_prompts():
    def run(cmd, **kw):
        return _R(0 if cmd[-1] == _argv0_pattern("gcr-prompter") else 1)

    with patch("automated_ken_runner.prompts.subprocess.run", side_effect=run):
        assert dismiss_auth_prompts() == ["gcr-prompter"]


def test_dismiss_never_raises_without_pkill():
    with patch("automated_ken_runner.prompts.subprocess.run", side_effect=FileNotFoundError):
        assert dismiss_auth_prompts() == []


def test_pattern_matches_long_names_that_comm_truncates():
    import re

    pat = _argv0_pattern("polkit-gnome-authentication-agent-1")
    assert re.search(pat, "/usr/libexec/polkit-gnome-authentication-agent-1")
    assert not re.search(pat, "vim polkit-gnome-authentication-agent-1")
