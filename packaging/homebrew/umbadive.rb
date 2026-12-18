# Homebrew cask template, filled at release: the Release workflow sets `version`
# and `sha256` (the SHA-256 of UMBA-DIVE.dmg as listed in SHA256SUMS) and
# attaches the filled umbadive.rb to the release. The zero placeholder below
# never matches a real download, so an unfilled cask fails closed.
cask "umbadive" do
  version "0.0.0"
  sha256 "0000000000000000000000000000000000000000000000000000000000000000"

  url "https://github.com/ivonexauce/UMBA-DIVE/releases/download/v#{version}/UMBA-DIVE.dmg",
      verified: "github.com/ivonexauce/UMBA-DIVE/"
  name "UMBA DIVE"
  desc "UMBA DIVE: premium enterprise voice-and-screen computer-use agent for macOS, by UMBA Consulting Engineers"
  homepage "https://umbaconsulting.com"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on arch: :arm64
  depends_on macos: ">= :sonoma"

  app "UMBA DIVE.app"

  zap trash: [
    "~/.config/umbadive",
    "~/.umbadive",
    "~/Library/Application Support/UMBA DIVE",
    "~/Library/Logs/UMBA DIVE",
    "~/Library/Preferences/ai.umba.dive.plist",
  ]

  caveats <<~EOS
    UMBA DIVE is not notarized yet. The first time you open it, macOS blocks it:
    open System Settings > Privacy & Security and click Open Anyway.
  EOS
end
