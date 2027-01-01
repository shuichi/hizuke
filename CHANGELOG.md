# Changelog

## 0.3.0

### Added

- GitHub Releases now provides native Linux x64, macOS Apple Silicon, Windows ARM64 and Windows x64 archives with SHA-256 checksums and download links from the project page.
- MP4 renaming uses creation dates from 32-bit and 64-bit `mvhd` headers, with local or UTC conversion and modification time as a fallback. No external video tools are required.
- Preview and JSON summaries now count files dated from MP4 headers.

### Changed

- JSON mode no longer prompts. Use `--yes` to apply, undo or recover changes. If exact duplicates are found during apply, specify `--duplicates keep-all` or `--duplicates skip`.
- `undo --dry-run` and `recover --dry-run` now report changed files and occupied paths. Recovery previews resolve interrupted moves without updating history and show only files that still need restoration.
- New scans and renames inside `.git` are rejected. Existing history remains available for inspection, undo and recovery.
- On Windows, new renames and restorations that rely on recorded file IDs require a volume identified as NTFS or ReFS. This prevents files from being stranded in staging when a move changes their ID. Preview and history remain available on FAT and exFAT.
- The Cargo license identifier now matches the bundled GNU GPL v3 license (`GPL-3.0-only`).

### Fixed

- Repeated journal write failures no longer prevent recovery. Pending `HEAD` records are synced before the next revision is published.
- Concurrent duplicate selections can no longer archive every copy. The collection stays locked from the post-confirmation checks through commit.
- Rollback and recovery leave files already at their original paths in place, including files that could not be staged.
- All renamed files and archived duplicates are checked again before the transaction is marked complete.
- Windows file identities are preserved across confirmation, undo and recovery. Older journals remain readable.
- Directory arguments are checked for symlinks in every component, including paths such as `link/..` and `link/child`. macOS temporary paths under the standard `/tmp` and `/var` aliases remain supported.
- A failed destination or volume check on the first apply no longer creates a collection and blocks independent work in its subdirectories.
- Detailed history remains readable after a media directory is moved. Restore previews and actual restores still validate the current paths.
- A broken stderr pipe during review now stops apply, undo or recovery with a nonzero exit code. Closing a pipe that receives results still allows successful completion.
- Windows now rejects writes to a hard-linked transaction lock or `HEAD` file.
- Planning checks candidate names against the filesystem, including Unicode aliases on APFS, before choosing a collision suffix.
- Updated the locked Serde crates and pin-project-lite to remove yanked dependency warnings. CI now checks for these warnings during installation.
- WebP EXIF dates are read with or without the JPEG-style `Exif\0\0` prefix.
- Out-of-bounds HEIC metadata offsets trigger a warning and a fallback to modification time. Device errors still stop the scan.
- Regular `.DS_Store` files no longer block transaction history. Errors identify unexpected entries by path.

### Performance

- Reusing the locked scan verification saves one full read per moved file during apply.
- Discovery skips excluded directories before opening them and lists each visited directory once.

## 0.2.0

- Renamed the project, executable, crate, documentation, and shell completions to `hizuke`.
- New collections use `.hizuke` for recoverable state. Existing `.imgrename` histories remain usable in place; ambiguous collections containing both state directories are rejected.
- Added the default `hizuke [DIRECTORY]` workflow: terminal review and confirmation, read-only preview otherwise. No arguments selects the current directory.
- Added adaptive progress/color, `NO_COLOR`, quiet/verbose output, grouped warnings, and byte/count/date summaries.
- Added cooperative interrupt handling: apply rolls back on the first interrupt; interrupted undo/recover remains resumable. Cancellation exits with code 130.
- Added JSON runtime errors, explicit schema versions, dry-run restoration, and detailed transaction inspection.
- Bounded scan concurrency to at most four workers while preserving deterministic results and full-content verification.
- Removed quadratic same-second collision allocation and quadratic journal phase validation.
- Added overlapping-directory coordination and independent collection boundaries.
- Made history fully read-only, added durable journal-tail digests and stronger state validation, and retained v0.1 journal reading/upgrading.
- Expanded validation to 87 Rust tests, ten terminal scenarios, four interruption scenarios, five EXIF container formats, malformed input, generated planning cases, and legacy-name state compatibility.
- Bundled shell completions, third-party notices, and reproducible benchmark/validation scripts.

## 0.1.0

Initial EXIF-first CLI with mtime fallback, exact duplicate decisions, no-clobber renaming, undo, and crash recovery.
