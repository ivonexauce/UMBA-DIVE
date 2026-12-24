"""Regression tests for Windows/Linux platform behavior.

The mocked tests monkeypatch `sys.platform` to "linux" and run on any CI host,
so the Linux code paths are exercised even from a macOS runner. The real X11 /
mss / libX11 tests only run on Linux.
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

from umbadive.safety.killswitch import KillSwitch


def _linux_sys(monkeypatch, module):
    monkeypatch.setattr(
        module,
        "sys",
        SimpleNamespace(platform="linux", stderr=sys.stderr, stdout=sys.stdout, stdin=sys.stdin),
    )


# ------------------------------------------------------------------ permissions
def test_linux_perm_checks_report_no_tcc_or_keychain(monkeypatch):
    from umbadive import cli

    _linux_sys(monkeypatch, cli)
    monkeypatch.setenv("DISPLAY", "")
    monkeypatch.setitem(sys.modules, "sounddevice", None)
    rows = cli._perm_checks()
    names = [name for name, _status, _why in rows]
    assert names == ["Screen capture", "Input injection", "Microphone"]
    flat = " ".join(why for _n, _s, why in rows)
    assert "TCC" not in flat and "Keychain" not in flat and ".app" not in flat
    assert any("X11" in why for _n, _s, why in rows if _n == "Screen capture")
    assert any("not implemented on Linux" in why for _n, _s, why in rows if _n == "Input injection")


# ------------------------------------------------------------- doctor units + wording
def test_linux_doctor_display_unit_and_brain_wording(monkeypatch, capsys):
    from umbadive import cli
    from umbadive.capture import displays
    from umbadive.types import DisplayGeometry

    _linux_sys(monkeypatch, cli)
    monkeypatch.setattr(displays, "list_displays", lambda: [DisplayGeometry(1, 100, 200, 1280, 720, 1.0, True)])
    monkeypatch.setattr(displays, "cursor_position", lambda: (150, 250))
    monkeypatch.setattr(cli, "_port_open", lambda *a, **k: False)
    monkeypatch.setattr(cli, "app_selection", lambda: (None, None))
    monkeypatch.setattr(cli, "_perm_checks", lambda: [])

    async def _fake_local_servers(cfg, transport=None):
        return []

    monkeypatch.setattr(cli, "_local_servers", _fake_local_servers)
    monkeypatch.setattr(cli, "chatgpt_plan_check", lambda cfg: ("not used", None))
    monkeypatch.setattr(cli, "agent_accounts_check", lambda: [])
    monkeypatch.setattr(cli, "doctor_fixes", lambda *a, **k: [])
    monkeypatch.setattr(cli, "doctor_notes", lambda cfg: [])
    monkeypatch.setattr(cli, "pointer_check", lambda cfg: ("off", None))
    monkeypatch.setattr(cli, "voice_check", lambda cfg: ("off", None))

    assert cli.main(["doctor"]) == 0
    out = capsys.readouterr().out
    assert " px @" in out, out  # px unit on Linux, not pt
    assert "start with umbadive serve" in out, out
    assert "UMBA DIVE.app" not in out, out


# ------------------------------------------------------------------ --live refusal
def test_linux_live_is_refused_before_confirmation(monkeypatch, capsys):
    from umbadive import cli

    _linux_sys(monkeypatch, cli)
    monkeypatch.setattr(
        cli,
        "_run_async",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("unexpected _run_async")),
    )
    code = cli.main(["run", "--live", "--yes-live", "--provider", "openai:gpt-test", "--text", "hi"])
    assert code == 2
    assert "not implemented on Linux" in capsys.readouterr().out


# --------------------------------------------------------------- bench live refusal
def test_linux_bench_live_refused(monkeypatch, capsys):
    from umbadive import cli

    _linux_sys(monkeypatch, cli)
    code = cli.main(["bench", "live"])
    assert code == 2
    err = capsys.readouterr().err
    assert "macOS app" in err, err


# ------------------------------------------------------------------- live agent prompt
def test_live_prompt_matches_host_platform():
    import umbadive.live.agent as agent

    expected_os = (
        "Linux PC" if sys.platform.startswith("linux") else ("Windows PC" if sys.platform == "win32" else "Mac")
    )
    expected_sa = "ctrl" if sys.platform != "darwin" else "cmd"
    assert expected_os in agent.LIVE_PROMPT, agent.LIVE_PROMPT
    assert f"press {expected_sa}+a" in agent.LIVE_PROMPT, agent.LIVE_PROMPT
    if sys.platform.startswith("linux"):
        assert "Mac" not in agent.LIVE_PROMPT and "cmd+a" not in agent.LIVE_PROMPT


# --------------------------------------------------------------- gemini ctrl+a
def test_gemini_clear_before_typing_ctrl_on_linux(monkeypatch):
    from umbadive.providers import gemini_computer_use as gcu

    _linux_sys(monkeypatch, gcu)
    lines = gcu.action_to_lines("type", {"text": "hi", "clear_before_typing": True}, width=800, height=600)
    assert lines == ["press ctrl+a", "press delete", 'type "hi"'], lines


# ------------------------------------------------------ local_speech wording off-macOS
def test_local_speech_wording_off_macos():
    import umbadive.audio.local_speech as ls

    if sys.platform == "darwin":
        assert "make app" in ls.NO_RUNTIME and "UMBA-DIVE.dmg" in ls.NO_RUNTIME
        assert "make app" in ls.UNSUPPORTED
    else:
        assert "pip install -e" in ls.NO_RUNTIME
        assert "make app" not in ls.NO_RUNTIME
        assert "UMBA-DIVE.dmg" not in ls.NO_RUNTIME
        assert "pip install -e" in ls.UNSUPPORTED


# ------------------------------------------------------------ capture backend refusals
def test_linux_capture_backend_refusals(monkeypatch):
    from umbadive.capture import backends

    _linux_sys(monkeypatch, backends)
    with pytest.raises(backends.CaptureError, match="sck is macOS-only; use --capture-backend mss on Linux"):
        backends.make_backend("sck")
    with pytest.raises(backends.CaptureError, match="--exclude-app requires macOS. Linux"):
        backends.make_backend("auto", ["com.secret.app"])


# ----------------------------------------------------- act.backend live_backend refusal
def test_act_backend_linux_live_refusal(monkeypatch):
    try:
        import umbadive.act.backend as backend  # imports Quartz; macOS-only import
    except ImportError:
        pytest.skip("act.backend imports Quartz, unavailable off macOS")
    _linux_sys(monkeypatch, backend)
    with pytest.raises(RuntimeError, match="not implemented on Linux"):
        backend.live_backend()


# ---------------------------------------------------- act.interrupt linux error, no Quartz
def test_act_interrupt_linux_no_quartz(monkeypatch):
    try:
        import umbadive.act.interrupt as interrupt  # imports Quartz; macOS-only import
    except ImportError:
        pytest.skip("act.interrupt imports Quartz, unavailable off macOS")
    _linux_sys(monkeypatch, interrupt)
    monitor = interrupt.UserInputMonitor(KillSwitch())
    monitor._run()
    assert monitor.error is not None
    assert "not implemented on Linux" in monitor.error
    assert monitor._ready.is_set()


# ----------------------------------------------------- brain prompt / loop return keys
def test_brain_prompt_linux_unit_px(monkeypatch):
    from umbadive import platforms
    from umbadive.brain import prompt

    monkeypatch.setattr(platforms, "local_platform", lambda: "linux")
    monkeypatch.setattr(prompt, "local_platform", lambda: "linux")
    from umbadive.types import Frame, DisplayGeometry

    d = DisplayGeometry(1, 0, 0, 1280, 720, 1.0, True)
    frame = Frame(b"", 1280, 720, 0.0, display=d)
    ctx = prompt.build_context(
        task="x",
        frame=frame,
        turn=1,
        max_turns=2,
        held="",
        confirmed=[],
        feedback=[],
        cursor_px=(10, 20),
    )
    assert "(1280x720 px)" in ctx, ctx
    assert "(1280x720 pt)" not in ctx, ctx


def test_loop_return_keys_by_platform():
    from umbadive.brain import loop

    if sys.platform.startswith("linux") or sys.platform == "win32":
        assert loop.RETURN_KEYCODES == frozenset({0x0D})
    else:
        assert loop.RETURN_KEYCODES == frozenset({36, 76})


# ---------------------------------------------------------------- real Linux: mss + libX11
_linux_only = pytest.mark.skipif(
    sys.platform != "linux" or not os.environ.get("DISPLAY"),
    reason="needs Linux with X11 display ($DISPLAY)",
)


@_linux_only
def test_linux_mss_display_enumeration_real():
    from umbadive.capture.displays import _list_displays_linux

    displays = _list_displays_linux()
    assert displays, "expected at least one X11 monitor"
    assert any(d.is_main for d in displays)
    assert all(d.width_pt > 0 and d.height_pt > 0 for d in displays)


@_linux_only
def test_linux_libx11_cursor_position_real():
    from umbadive.capture.displays import _cursor_position_linux

    x, y = _cursor_position_linux()
    assert x >= 0 and y >= 0
