import AVFoundation
import Foundation
import Testing
@testable import FreefallClient

/// PCM16 that rises by `step` each frame, so every rendered frame shows which
/// buffer it came from and where in it.
private func ramp(from first: Int16, step: Int16, frames: Int) -> [Int16] {
    (0..<frames).map { first + Int16($0) * step }
}

private func data(_ samples: [Int16]) -> Data {
    samples.map(\.littleEndian).withUnsafeBytes { Data($0) }
}

private func offlinePlayer() throws -> VoicePlayer {
    let player = VoicePlayer()
    try player.engine.enableManualRenderingMode(.offline, format: player.format, maximumFrameCount: 256)
    return player
}

private func render(_ player: VoicePlayer, _ frames: AVAudioFrameCount) throws -> [Float] {
    try #require(player.engine.isRunning)
    let output = try #require(AVAudioPCMBuffer(pcmFormat: player.format, frameCapacity: frames))
    #expect(try player.engine.renderOffline(frames, to: output) == .success)
    let samples = try #require(output.floatChannelData).pointee
    return Array(UnsafeBufferPointer(start: samples, count: Int(output.frameLength)))
}

private func matches(_ rendered: [Float], _ expected: [Int16]) -> Bool {
    rendered.count == expected.count && zip(rendered, expected).allSatisfy { abs($0 - Float($1) / 32768) < 0.0001 }
}

@Suite struct VoicePlayerTests {
    /// Core Audio can stop the engine while its nodes stay attached. The next
    /// reply chunk must restart the engine and player, not schedule in silence.
    @Test func voicePlayerResumesAfterTheEngineOrPlayerStops() throws {
        let player = try offlinePlayer()
        defer { player.stop() }
        let old = ramp(from: 1_000, step: 20, frames: 256)
        let new = ramp(from: -1_000, step: -30, frames: 256)
        for interrupt in [{ player.engine.stop() }, { player.flush() }, { player.stop() }] {
            player.play(data(old))
            // Only part of the first buffer: its rest must not come back.
            let started = try render(player, 100)
            #expect(matches(started, Array(old.prefix(100))))
            interrupt()
            player.play(data(new))
            let resumed = try render(player, 256)
            #expect(matches(resumed, new))
            player.flush()
        }
    }

    /// A completed turn with chunks still queued keeps playing them. A genuine
    /// interruption flushes the queued tail; the next turn plays normally.
    @Test func completedTurnQueuedAudioPlaysAndInterruptionDropsOnlyTheQueuedTail() throws {
        let player = try offlinePlayer()
        defer { player.stop() }
        let first = ramp(from: 500, step: 10, frames: 256)
        let second = ramp(from: -500, step: -10, frames: 256)
        let interrupted = ramp(from: 1_500, step: 5, frames: 256)
        let nextTurn = ramp(from: -1_500, step: -5, frames: 256)

        // Both chunks of one reply arrive before playback finishes.
        player.play(data(first))
        player.play(data(second))
        #expect(matches(try render(player, 256), first))
        #expect(matches(try render(player, 256), second))

        // Genuine barge-in partway through the reply drops its queued rest.
        player.play(data(interrupted))
        // Offline rendering can need several quanta before a newly scheduled
        // buffer reaches the chain. Drain up to 4 quanta looking for the
        // interrupted content, skipping any leading silence from priming.
        var found = false
        for _ in 0..<4 {
            var primed = try render(player, 256)
            var start = 0
            while start < primed.count && abs(primed[start]) < 0.0001 { start += 1 }
            if start < primed.count {
                #expect(matches(Array(primed[start..<min(start + 256, primed.count)]), interrupted))
                found = true
                break
            }
        }
        #expect(found, "interrupted audio never reached the render chain")
        player.flush()
        player.play(data(nextTurn))
        #expect(matches(try render(player, 256), nextTurn))
    }

    /// Two lines can reach a new player at once (stop, then speak again): the
    /// second must not schedule on a node that is attached but not yet connected.
    @Test func voicePlayerSetsUpOnceWhenPlaybackStartsConcurrently() throws {
        let samples = ramp(from: 1_000, step: 20, frames: 256)
        let pcm = data(samples)
        for _ in 0..<25 {
            let player = try offlinePlayer()
            DispatchQueue.concurrentPerform(iterations: 4) { i in
                if i == 3 { player.flush() } else { player.play(pcm) }
            }
            player.flush()
            player.play(pcm)
            let rendered = try render(player, 256)
            #expect(matches(rendered, samples))
            player.stop()
        }
    }
}
