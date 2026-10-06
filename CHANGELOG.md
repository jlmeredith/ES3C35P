# Changelog

All notable changes to ES3C35P are recorded here, newest first. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/): record each change under `## [Unreleased]` in the commit that makes it; when you cut a release, rename that heading to `## [x.y.z] - YYYY-MM-DD` and start a new `## [Unreleased]`.

## [Unreleased]

### Added

- This changelog (2026-10-06).
- Talk page shows received intercom messages on every panel, queued newest-first, the newest large; the panel wakes and switches to Talk when one lands (panel-ui `talk-queue-aa`, HA relay clears the broadcast after 3 s). Documented in `docs/intercom.md` §7.

### Fixed

- Fonts render anti-aliased (`bpp: 4`; ESPHome's default 1-bit glyphs were the jagged text on every page).
