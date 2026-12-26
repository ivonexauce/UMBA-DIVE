import Foundation
import FreefallCore

/// Counts only. Player callbacks can race a flush or a new Live session.
final class LivePlaybackDiagnostics: @unchecked Sendable {
    typealias FlushReason = DiagnosticReport.LivePlayback.FlushReason
    private typealias Counts = DiagnosticReport.LivePlayback

    private let lock = NSLock()
    private var counts = Counts()
    private var generation = 0
    private var active = false
    private var awaitingStart = false
    private var pending = 0
    private var peakPending = 0

    var snapshot: DiagnosticReport.LivePlayback? {
        lock.withLock {
            guard generation != 0 else { return nil }
            var counts = counts
            counts.queued = pending
            counts.peakQueued = peakPending
            return counts
        }
    }

    func begin() {
        lock.withLock {
            awaitingStart = true
            resetCounts()
        }
    }

    /// A previous stop can be acknowledged between our start request and Live-on.
    /// Keep any early audio unless that acknowledgement closed the new counters.
    func confirmStart() {
        lock.withLock {
            guard awaitingStart else { return }
            awaitingStart = false
            if !active { resetCounts() }
        }
    }

    private func resetCounts() {
        generation += 1
        counts = Counts()
        pending = 0
        peakPending = 0
        active = true
    }

    func receive(bytes: Int, dropped: Bool) {
        lock.withLock {
            guard active else { return }
            counts.received += 1
            counts.bytes += bytes
            if dropped { counts.dropped += 1 }
        }
    }

    func drop(startFailed: Bool = false) {
        lock.withLock {
            guard active else { return }
            counts.dropped += 1
            if startFailed { counts.startFailures += 1 }
        }
    }

    /// Count a buffer queued for playback and return its generation ticket.
    func scheduled(engineRunning: Bool = true, nodePlaying: Bool = true) -> Int? {
        lock.withLock {
            guard active else { return nil }
            counts.scheduled += 1
            if !engineRunning { counts.engineStopped += 1 }
            if !nodePlaying { counts.nodeStopped += 1 }
            pending += 1
            peakPending = max(peakPending, pending)
            return generation
        }
    }

    func playedBack(_ ticket: Int) {
        lock.withLock {
            if active, ticket == generation {
                counts.playedBack += 1
                pending = max(0, pending - 1)
            }
        }
    }

    func flush(_ reason: FlushReason) {
        lock.withLock {
            if reason == .stopped { awaitingStart = false }
            guard active else { return }
            // Invalidate callbacks before node.stop() can release pending buffers.
            generation += 1
            counts.flushes[reason, default: 0] += 1
            pending = 0
            if reason == .stopped || reason == .ended { active = false }
        }
    }
}
