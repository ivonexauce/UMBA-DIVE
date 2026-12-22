import Foundation

/// Detects a `model` field that actually holds an API key instead of a model
/// name (the key/model configuration trap). Pure: no Keychain, no UI, no
/// network, so it is testable without windows or credentials.
///
/// Never inspects or exposes a key value; it only looks at the shape of the
/// `model` string. A real model name such as `gemini-3.1-flash-lite` or
/// `anthropic/claude-haiku-5.5` never starts with a known key prefix.
public enum ModelKeyShape {
    /// API-key prefixes the brain and the app know. Values are not secrets;
    /// they are only prefix shapes used to recognize a mis-filled `model`.
    private static let keyPrefixes = ["AQ.", "sk-", "sk-or-", "sk-ant-", "sk-proj-",
                                      "gsk_", "xai-", "AIza", "eyJ"]

    /// Characters allowed in a key-shaped value (letters, digits, `-`, `_`, `.`).
    /// A real model name such as `gemini-3.1-flash-lite` or `anthropic/claude-haiku-5.5`
    /// never starts with a known key prefix, so this check never misfires on one.
    private static let allowedCharacters: CharacterSet =
        CharacterSet(charactersIn: "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-.")

    /// True when `value` looks like an API key rather than a model name:
    /// starts with a known key prefix and uses only base64url-ish characters,
    /// long enough to be a key.
    public static func isKeyShaped(_ value: String) -> Bool {
        let trimmed = value.trimmingCharacters(in: .whitespacesAndNewlines)
        guard trimmed.count >= 16 else { return false }
        guard keyPrefixes.contains(where: { trimmed.hasPrefix($0) }) else { return false }
        return trimmed.unicodeScalars.allSatisfy { allowedCharacters.contains($0) }
    }
}
