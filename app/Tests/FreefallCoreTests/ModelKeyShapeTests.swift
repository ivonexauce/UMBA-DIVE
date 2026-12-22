import Foundation
import Testing
@testable import FreefallCore

/// The key-shaped model detector: a `model` field that actually holds an API
/// key (the key/model trap), never a real model name. No Keychain, no UI,
/// no network.
@Suite struct ModelKeyShapeTests {
    @Test func keyShapedValuesAreDetected() {
        #expect(ModelKeyShape.isKeyShaped("AQ." + String(repeating: "x", count: 48)))  // 51 chars
        #expect(ModelKeyShape.isKeyShaped("sk-or-v1-" + String(repeating: "a", count: 32)))
        #expect(ModelKeyShape.isKeyShaped("gsk_" + String(repeating: "B", count: 32)))
        #expect(ModelKeyShape.isKeyShaped("xai-" + String(repeating: "9", count: 32)))
        #expect(ModelKeyShape.isKeyShaped("AIza" + String(repeating: "c", count: 40)))
        #expect(ModelKeyShape.isKeyShaped("eyJ" + String(repeating: "d", count: 40)))
    }

    @Test func realModelNamesAreNotKeyShaped() {
        for m in ["gemini-3.1-flash-lite", "anthropic/claude-haiku-5.5",
                  "google/gemini-3.1-flash-lite", "gpt-6-luna", "qwen3-vl:4b-instruct",
                  "deepseek-flash", "demo", "default"] {
            #expect(!ModelKeyShape.isKeyShaped(m), "\(m) is a model, not a key")
        }
    }

    @Test func shortOrPrefixedButNonKeyValuesAreNotKeyShaped() {
        #expect(!ModelKeyShape.isKeyShaped("AQ."))                 // too short
        #expect(!ModelKeyShape.isKeyShaped("sk-"))                 // too short
        #expect(!ModelKeyShape.isKeyShaped(""))                    // empty
        #expect(!ModelKeyShape.isKeyShaped("openrouter"))          // no key prefix
        #expect(!ModelKeyShape.isKeyShaped("sk-or-v1-too short"))  // space breaks base64url
    }
}
