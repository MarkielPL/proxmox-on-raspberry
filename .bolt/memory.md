# Project memory

## Product intent & audience

- Python terminal dashboard (Textual) for a Raspberry Pi 5 running as a kiosk, monitoring the local system plus external services (Proxmox, Pi-hole).
- Personal/single-owner project; user is non-native English speaker, works in English.

## Brand personality & voice

- Functional utility tool; no strong brand identity expressed yet.

## Visual design & UX direction

- Kiosk-style terminal dashboard with a status/diagnostics bar at the bottom showing last-update time (should render as a readable clock, "—" before first update).
- UI text includes Polish labels (e.g. "Ostatnia aktualizacja").

## Decisions, constraints & rationale

- Repo has two near-identical copies: `kiosk/` (in `trixie_13.6/`) and `zmiany/kiosk/`; only the Pi-hole collector differed. `zmiany/` is treated as the newer/correct reference copy.
- Fixed bugs (compile-verified, not live-tested on hardware):
  - Fatal syntax error in `kiosk/collectors/pihole.py` (dangling `from shutil` import) that blocked startup — repaired.
  - Diagnostics line showed a raw monotonic clock value instead of a timestamp — repaired; added missing config import to the screen file.
  - Version drift resolved: `APP_VERSION` aligned to 0.2.3 to match README's 0.2.x scheme (was "2.2").
- Rejected/not-applied ideas: redundant app-level refresh guard duplicating worker's `exclusive=True` locking was flagged but left as-is.
- Live testing requires actual Pi hardware with `psutil`, Textual, and reachable Proxmox/Pi-hole endpoints — not possible in this environment.
- npm errors are irrelevant: Python project, no `package.json`.

## Open questions & assumptions

- Assumed `zmiany/` copy is authoritative for the Pi-hole collector; confirm whether the duplicate `zmiany/` folder should be merged or deleted.
- Whether the redundant refresh guard should be removed for cleaner locking (flagged, unfixed).
- App has not been run end-to-end on target hardware; runtime behavior unverified.
- No external service endpoints tested; collectors' error handling unverified.