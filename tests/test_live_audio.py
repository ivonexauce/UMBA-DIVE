"""Regression tests for Live voice playback, interruptions and opt-in logs.

Offline only: fake backend, captured client socket, no audio device or model.
"""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from test_live import local_session, silence

from umbadive.config import Config
from umbadive.live.agent import LiveAgent
from umbadive.live.base import LiveEvent
from umbadive.live.fake import FakeLiveBackend
from umbadive.server.session import HEADER, Session
from umbadive.telemetry import read_run


class WS:
    def __init__(self):
        self.sent = []

    async def send(self, message):
        self.sent.append(message)


def _events(sent):
    return [json.loads(m) for m in sent if isinstance(m, str)]


def _media(sent):
    return [(m[0], m[HEADER.size :]) for m in sent if isinstance(m, bytes)]


def test_completed_live_turn_delivers_all_queued_voice_chunks():
    first = b"RAW-PCM-FIRST--" + bytes(1_920 - 15)  # 40 ms at 24 kHz PCM16
    second = b"RAW-PCM-SECOND-" + bytes(2_880 - 15)  # 60 ms
    async def run():
        s, _ = local_session()
        ws = WS()
        s.ws, s.local = ws, False
        agent = LiveAgent(s, FakeLiveBackend(), None, None, speak=True)
        try:
            await agent._on_event(LiveEvent("transcript_out", text="One two three."))
            await agent._on_event(LiveEvent("audio_out", audio=first))
            await agent._on_event(LiveEvent("audio_out", audio=second))
            await agent._on_event(LiveEvent("turn_complete"))
            return ws.sent, agent
        finally:
            await agent.close()

    sent, agent = asyncio.run(run())
    # Both chunks still go to the client after turn_complete; nothing asks the
    # client to flush them (no interruption and no Live-off).
    assert _media(sent) == [(3, first), (3, second)]
    events = _events(sent)
    assert [(e["type"], e["data"]) for e in events] == [
        ("live.transcript", {"role": "agent", "text": "One two three.", "final": False}),
        ("live.transcript", {"role": "agent", "text": "One two three.", "final": True}),
    ]
    assert not any(e["type"] == "live.activity" and e["data"].get("interrupted") for e in events)
    assert agent.agent_text == ""
    assert agent.audio.audio_out_chunks == 2 and agent.audio.voice_chunks == 2
    assert agent.audio.audio_out_bytes == len(first) + len(second) == agent.audio.voice_bytes
    assert agent.audio.audio_out_s == pytest.approx(0.1) and agent.audio.voice_s == pytest.approx(0.1)


def test_genuine_live_interruption_signals_client_and_next_voice_chunk_plays():
    first = b"RAW-PCM-BEFORE--" + bytes(1_920 - 16)
    second = b"RAW-PCM-AFTER---" + bytes(2_880 - 16)
    async def run():
        s, _ = local_session()
        ws = WS()
        s.ws, s.local = ws, False
        agent = LiveAgent(s, FakeLiveBackend(), None, None, speak=True)
        try:
            await agent._on_event(LiveEvent("transcript_out", text="I was going to "))
            await agent._on_event(LiveEvent("audio_out", audio=first))
            await agent._on_event(LiveEvent("interrupted"))
            assert agent.agent_text == "" and agent.metrics.interrupts == 1
            await agent._on_event(LiveEvent("audio_out", audio=second))
            await agent._on_event(LiveEvent("transcript_out", text="Okay."))
            await agent._on_event(LiveEvent("turn_complete"))
            return ws.sent, agent
        finally:
            await agent.close()

    sent, agent = asyncio.run(run())
    events = _events(sent)
    interruptions = [e for e in events if e["type"] == "live.activity" and e["data"].get("interrupted")]
    assert interruptions == [{
        "type": "live.activity",
        "id": interruptions[0]["id"],
        "session": interruptions[0]["session"],
        "ts": interruptions[0]["ts"],
        "data": {"who": "agent", "active": False, "interrupted": True},
    }]
    # The interruption reaches the client before the next turn's voice chunk,
    # and that following chunk is still delivered normally.
    activity_at = next(i for i, m in enumerate(sent)
                       if isinstance(m, str) and json.loads(m)["type"] == "live.activity")
    media = [(i, m[0], m[HEADER.size :]) for i, m in enumerate(sent) if isinstance(m, bytes)]
    assert media == [(1, 3, first), (3, 3, second)]
    assert activity_at == 2
    finals = [e for e in events if e["type"] == "live.transcript" and e["data"].get("final")]
    assert [e["data"]["text"] for e in finals] == ["Okay."]
    assert agent.audio.audio_out_chunks == 2 and agent.audio.voice_chunks == 2
    assert agent.audio.voice_s == pytest.approx(0.1)
    assert agent.metrics.interrupts == 1


def test_live_audio_diagnostics_are_opt_in_private_and_have_counts(tmp_path, monkeypatch):
    secret_key = "AQ.synthetic-secret-key-1234567890"
    text_secret = "SECRET-REPLY-TEXT"
    monkeypatch.setenv("GEMINI_API_KEY", secret_key)
    voice_one = b"RAW-PCM-MARKER-A" + bytes(1_920 - 16)  # 40 ms
    voice_two = b"RAW-PCM-MARKER-B" + bytes(2_880 - 16)  # 60 ms

    async def run():
        cfg = Config(
            provider="fake:scripted",
            decider="local",
            grounder="",
            live_provider="fake:fixture",
            log_sessions=True,
            runs_dir=str(tmp_path),
        )
        s = Session(cfg)
        ws = WS()
        s.ws, s.local = ws, False
        s.capabilities = {"ax.query"}
        agent = LiveAgent(s, FakeLiveBackend(), None, None, speak=True)
        s.live = agent
        await agent.start()
        try:
            agent.feed_audio(silence(0.04))
            for _ in range(100):
                if agent.metrics.audio_s >= 0.04 - 1e-6:
                    break
                await asyncio.sleep(0.01)
            assert agent.metrics.audio_s == pytest.approx(0.04)
            await agent._on_event(LiveEvent("transcript_out", text=text_secret))
            await agent._on_event(LiveEvent("audio_out", audio=voice_one))
            await agent._on_event(LiveEvent("turn_complete"))
            await agent._on_event(LiveEvent("transcript_out", text="Unfinished"))
            await agent._on_event(LiveEvent("audio_out", audio=voice_two))
            await agent._on_event(LiveEvent("interrupted"))
            path = s.telemetry.path
            await s.live_stop(reason="escape")
        finally:
            await s.close()
        return path

    path = asyncio.run(run())
    rows = [e for e in read_run(path) if e["type"] == "live_audio"]
    assert [r["event"] for r in rows] == ["start", "turn_complete", "interrupted", "close"]
    assert all(isinstance(r["t"], (int, float)) for r in rows)
    assert [r["t"] for r in rows] == sorted(r["t"] for r in rows)
    assert all(r["provider"] == "fake:fixture" for r in rows)

    start, complete, interrupted, closed = rows
    assert start["audio_out_chunks"] == start["voice_chunks"] == start["mic_chunks"] == 0
    assert complete["audio_out_chunks"] == 1
    assert complete["audio_out_bytes"] == complete["voice_bytes"] == len(voice_one)
    assert complete["audio_out_s"] == pytest.approx(0.04)
    assert complete["voice_chunks"] == 1 and complete["voice_s"] == pytest.approx(0.04)
    assert complete["mic_chunks"] == 1 and complete["mic_s"] == pytest.approx(0.04)
    assert complete["mic_dropped"] == 0 and complete["send_errors"] == 0
    assert complete["interrupts"] == 0 and complete["errors"] == 0

    assert interrupted["audio_out_chunks"] == 2 and interrupted["voice_chunks"] == 2
    assert interrupted["audio_out_bytes"] == sum(len(x) for x in (voice_one, voice_two))
    assert interrupted["audio_out_s"] == pytest.approx(0.1)
    assert interrupted["interrupts"] == 1
    assert closed["event"] == "close" and closed["close_reason"] == "escape"
    assert closed["audio_out_chunks"] == 2 and closed["interrupts"] == 1

    text = path.read_text()
    assert text_secret not in text
    assert "RAW-PCM-MARKER" not in text
    assert secret_key not in text


def test_live_audio_diagnostics_are_off_unless_log_sessions(tmp_path):
    async def run():
        cfg = Config(
            provider="fake:scripted", decider="local", grounder="", live_provider="fake:fixture",
            log_sessions=False, runs_dir=str(tmp_path),
        )
        s = Session(cfg)
        ws = WS()
        s.ws, s.local = ws, False
        agent = LiveAgent(s, FakeLiveBackend(), None, None, speak=True)
        try:
            assert s.telemetry is None
            await agent._on_event(LiveEvent("audio_out", audio=b"\x01\x02" * 480))
            await agent._on_event(LiveEvent("turn_complete"))
            assert _media(ws.sent)
        finally:
            await agent.close()
            await s.close()

    asyncio.run(run())
    assert not list(tmp_path.rglob("*.jsonl"))


def test_live_audio_log_failure_never_blocks_voice():
    async def run():
        s, _ = local_session()
        ws = WS()
        s.ws, s.local = ws, False
        s.telemetry = Mock()
        s.telemetry.event.side_effect = OSError("disk full")
        agent = LiveAgent(s, FakeLiveBackend(), None, None, speak=True)
        try:
            await agent._on_event(LiveEvent("audio_out", audio=b"\x01\x02" * 480))
            await agent._on_event(LiveEvent("turn_complete"))
            await agent._on_event(LiveEvent("interrupted"))
            assert _media(ws.sent) == [(3, b"\x01\x02" * 480)]
            assert agent.metrics.interrupts == 1
        finally:
            await agent.close()

    asyncio.run(run())


@pytest.mark.parametrize(
    ("action", "reason"),
    [
        ("live.stop", "client_stop"),
        ("escape", "escape"),
        ("guard", "guard"),
        ("provider_closed", "provider_closed"),
        ("session_closed", "session_closed"),
    ],
)
def test_live_close_reason_is_logged(tmp_path, action, reason):
    async def run():
        cfg = Config(
            provider="fake:scripted", decider="local", grounder="", live_provider="fake:fixture",
            log_sessions=True, runs_dir=str(tmp_path),
        )
        s = Session(cfg)
        ws = WS()
        s.ws, s.local = ws, False
        s.capabilities = {"ax.query"}
        await s.live_start()
        path = s.telemetry.path
        if action == "live.stop":
            await s.receive(json.dumps({"type": "live.stop", "data": {}}))
        elif action == "escape":
            await s.receive(json.dumps({"type": "computer.input.nack",
                                        "data": {"scope": "escape", "cmd_ids": [], "released": []}}))
        elif action == "guard":
            s.frame_guard = SimpleNamespace(tripped=True)
            await s.stop_for_guard()
        elif action == "provider_closed":
            old = s.live
            await old.backend.q.put(LiveEvent("closed"))
            await asyncio.wait_for(old.loops[0], 2)
        try:
            return path
        finally:
            await s.close()

    path = asyncio.run(run())
    rows = [e for e in read_run(path) if e["type"] == "live_audio"]
    closes = [r for r in rows if r["event"] == "close"]
    assert len(closes) == 1 and closes[0]["close_reason"] == reason
