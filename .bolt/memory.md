# Project memory

## Product intent & audience

- Python terminal dashboard (Textual) for a Raspberry Pi 5 running as a kiosk, monitoring the local system plus external services (Proxmox, Pi-hole).
- Personal/single-owner project; user is non-native English speaker, works in English. UI text is partly Polish (e.g. "Ostatnia aktualizacja").

## Brand personality & voice

- Functional utility tool; no strong brand identity expressed yet.

## Visual design & UX direction

- Kiosk-style terminal dashboard; status/diagnostics bar at bottom shows last-update time as a readable clock ("—" before first update).
- Proxmox card: node info header (name, version, CPU %), a running-guests count ("Goście: N/M działa"), then one line per guest with a colored health dot — green filled ● running, red hollow ○ stopped, yellow ◐ paused/suspended, yellow ? unexpected — plus per-guest CPU/RAM. Stopped guests should be obvious at a glance.
- Pattern to keep: status indicators use colored glyphs with text labels; summary counts in section headers.

## Decisions, constraints & rationale

- Repo has two near-identical copies: `kiosk/` (in `trixie_13.6/`) and `zmiany/kiosk/`; `zmiany/` is treated as the newer/correct reference copy.
- Proxmox collector reworked: enumerates all guests (LXC + Qemu VMs) in one `pvesh` pass (fewer subprocess calls) recording status, CPU, memory, uptime, network totals; Pi-hole container selected from the full list by configured ID so the existing "Kontener CT 100 nie działa" alarm still works. Previously only checked one container and the `containers` data model list was never filled.
- Health-dot mapping logic covered by mocked-data tests; parse failures fall back to "CT {vmid} LXC{vmid}" naming when Proxmox reports no guest name.
- Prior fixes (compile-verified): Pi-hole collector syntax error; diagnostics timestamp instead of raw monotonic clock + missing config import; `APP_VERSION` aligned to 0.2.3.
- Rejected/not-applied: redundant app-level refresh guard duplicating worker's `exclusive=True` locking (flagged, left as-is).
- Live testing requires actual Pi hardware with `psutil`, Textual, and reachable Proxmox/Pi-hole endpoints — not possible in this environment; verification is via mocked data and compile checks only.
- npm errors are irrelevant: Python project, no `package.json`.

## Open questions & assumptions

- Assumed `zmiany/` copy is authoritative; confirm whether the duplicate folder should be merged or deleted.
- Whether the redundant refresh guard should be removed for cleaner locking (flagged, unfixed).
- New Proxmox guest enumeration and health dots not yet verified against a real Proxmox host; first live dashboard load will confirm values.
- Pi-hole collector error handling and full end-to-end runtime on hardware remain unverified.