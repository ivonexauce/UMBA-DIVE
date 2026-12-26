import Foundation
import Testing
@testable import FreefallClient
@testable import FreefallCore

/// Public #1182: the command-line client starts Live but never opens the
/// microphone, yet its overlay showed Listening. Offline: brain events are
/// handed to the session directly, no socket, no microphone.
@MainActor @Suite struct HeadlessLiveTests {
    func session(sendsMicrophone: Bool) -> ClientSession {
        var cfg = SessionConfig()
        cfg.sendsMicrophone = sendsMicrophone
        return ClientSession(config: cfg, overlay: OverlayController())
    }

    func liveOn(_ s: ClientSession) {
        s.handle(Envelope(type: EventType.liveState, ts: 0, data: ["on": true, "provider": "fake:x"]))
    }

    func label(_ s: ClientSession, _ l: String) {
        s.handle(Envelope(type: EventType.labelUpdated, ts: 0, data: ["label": .string(l)]))
    }

    @Test func aClientWithoutAMicrophoneNeverShowsListening() {
        let s = session(sendsMicrophone: false)
        liveOn(s)
        #expect(s.live != nil)  // Live is on
        #expect(s.overlay?.model.state == .idle)
        label(s, "Listening")
        #expect(s.overlay?.model.state == .idle)
        label(s, "Working")  // every other label is shown as before
        #expect(s.overlay?.model.state == .working)
    }

    @Test func theAppWithItsMicrophoneStillShowsListening() {
        let s = session(sendsMicrophone: true)
        liveOn(s)
        #expect(s.overlay?.model.state == .listening)
        label(s, "Thinking")
        label(s, "Listening")
        #expect(s.overlay?.model.state == .listening)
    }

    @Test func onlyListeningIsReplaced() {
        #expect(ClientSession.shownLabel("Listening", microphoneOpen: false) == "Idle")
        #expect(ClientSession.shownLabel("Listening", microphoneOpen: true) == "Listening")
        for other in ["Thinking", "Working", "Paused", "Waiting for you", "Idle"] {
            #expect(ClientSession.shownLabel(other, microphoneOpen: false) == other)
            #expect(ClientSession.shownLabel(other, microphoneOpen: true) == other)
        }
        #expect(SessionConfig().sendsMicrophone)  // the app's default
    }

    /// Even if the app says its mic is open, a client that streams none
    /// never shows Listening.
    @Test func noMicrophoneWinsOverTheAppsAnswer() {
        let s = session(sendsMicrophone: false)
        s.microphoneOpen = { true }
        liveOn(s)
        label(s, "Listening")
        #expect(s.overlay?.model.state == .idle)
    }

    /// The server still sends the completed transcript and all its voice
    /// chunks; a genuine interruption is what asks the client to drop its queue.
    @Test func completedLiveTranscriptDoesNotFlushButInterruptionDoes() {
        let s = session(sendsMicrophone: false)
        s.startLive(provider: "fake:x")
        liveOn(s)
        s.handle(Envelope(type: EventType.liveTranscript, ts: 0,
                          data: ["role": "agent", "text": "One two three.", "final": true]))
        #expect(s.livePlayback?.flushes.isEmpty == true)
        s.handle(Envelope(type: EventType.liveActivity, ts: 0,
                          data: ["who": "agent", "active": false, "interrupted": true]))
        #expect(s.livePlayback?.flushes[.interrupted] == 1)
        s.handle(Envelope(type: EventType.liveState, ts: 0, data: ["on": false, "provider": "fake:x"]))
        #expect(s.livePlayback?.flushes[.ended] == 1)
    }
}
