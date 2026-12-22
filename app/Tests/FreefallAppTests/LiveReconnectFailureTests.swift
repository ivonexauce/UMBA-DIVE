import Foundation
import FreefallClient
import FreefallCore
import Testing
@testable import FreefallApp

/// Follow-up to the #435 port: a mode change reconnects Live, and if the
/// brain then fails to start, Live must turn off and close the mic instead of
/// staying on and showing Listening with audio going nowhere.
@MainActor
@Test func liveTurnsOffWhenTheBrainFailsToStartOnReconnect() {
    let state = onboardingState()
    state.autoStartBrain = true
    state.brainURL = "ws://127.0.0.1:8765/v1/session"
    var starts = 0
    state.ensureBrain = { _, done in
        starts += 1
        done(.failed("The brain could not start."))
    }
    state.mode = .background
    state.session = ClientSession(config: SessionConfig())  // an open session, as when Live is on
    state.live = true
    state.consent = Disclosure.Consent(accepted: Set(state.recipients(includeLive: true)))  // Live's company accepted
    state.overlay.model.set(state: .listening)

    state.mode = .guide  // closes the session and reconnects because Live is on

    #expect(starts == 1)
    #expect(state.status == .unreachable("The brain could not start."))
    #expect(!state.live && state.liveDetail == nil)
    #expect(state.overlay.model.state != .listening)
}

/// Without Live the same failure leaves Live off and only reports the brain.
@MainActor
@Test func aFailedBrainStartWithoutLiveChangesNoLiveState() {
    let state = onboardingState()
    state.autoStartBrain = true
    state.brainURL = "ws://127.0.0.1:8765/v1/session"
    state.ensureBrain = { _, done in done(.failed("The brain could not start.")) }
    state.connect()
    #expect(state.status == .unreachable("The brain could not start.") && !state.live)
}

/// Live reports "no Gemini API key": the failure reason persists in
/// `liveProblem` (naming GEMINI_API_KEY and Settings > Models) while
/// `liveDetail` is cleared by endLive, so the failed-reconnect contract holds.
@MainActor
@Test func liveMissingKeyPersistsTheProblemButClearsLiveDetail() async throws {
    let state = onboardingState()
    state.autoStartBrain = true
    state.brainURL = "ws://127.0.0.1:8765/v1/session"
    state.live = true
    state.consent = Disclosure.Consent(accepted: Set(state.recipients(includeLive: true)))
    let s = ClientSession(config: SessionConfig())
    state.session = s
    state.wire(s)

    let keyError = "no Gemini API key (set GEMINI_API_KEY)"
    let data = Data("{\"on\":false,\"error\":\"\(keyError)\"}".utf8)
    let l = try JSONDecoder().decode(LiveState.self, from: data)
    s.events.liveState(l)

    #expect(!state.live)
    #expect(state.liveDetail == nil)
    #expect(try #require(state.liveProblem).contains("GEMINI_API_KEY"))
    #expect(state.liveProblem?.contains("Settings > Models") == true)
    #expect(!state.liveProblem!.contains("AQ."))  // no key value leaks
}
