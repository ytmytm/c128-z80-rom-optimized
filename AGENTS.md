# Working on C128 Z80 ROM Optimized

- Documentation is English. Preserve archival sources and binary fixtures byte-for-byte; source manifests are SHA-256 pinned.
- Build from the top-level Makefile; retain `make help`. Do not depend on sibling repositories or modify them for a ROM change.
- `private-roms/` and `build/` must remain ignored. Never stage private ROM inputs, their outputs, or private reports. Release packaging uses the public manifest allowlist; quarantine is excluded.
- After ROM changes run `make verify`, `make test`, `make test-runtime`, and `make test-z64k Z64K_JAR=...`. Use Z64K for VDC correctness and timings, including 16/64 KiB configurations and short-fill recovery.
- Preserve reset, loader, public entry points and the CPU-switch template/destinations. Check emitted bytes and branch ranges as well as assembly success.
- For performance changes run `make benchmark` and `make benchmark-z64k Z64K_JAR=...`. Compare identical OS, emulator, drive and workload with original vs optimized ROM. Headline results use unmodified official Commodore CP/M; incremental historical gains are secondary evidence.
- Update docs/changes.md, compatibility.md, performance.md and the release notes with shipped changes and their provenance. Do not claim universal hardware coverage from emulator tests.
- A suspect archival dump belongs in quarantine until boot correctness is demonstrated independently of the optimization. Do not guess native KERNAL repairs.
- Keep published documentation self-contained: link to bundled references or public upstreams, not private development history. Use the current recorded reports for performance figures.
