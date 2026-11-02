#!/usr/bin/env python3
"""Główny program Raspberry Pi Kiosk Dashboard.

Odpowiada za uruchomienie dashboardu, cykl odświeżania,
pobieranie DashboardState, aktualizację układu Rich i zakończenie programu.
Collectory, cache i modele pozostają niezależne od UI.
"""

from __future__ import annotations

import sys
import time
import traceback

from rich.console import Console, Group
from rich.live import Live
from rich.text import Text

import config
from services.collector_manager import collector_manager


# Wyjście dashboardu trafia na konsolę TTY; błędy kierujemy osobno do journald.
console = Console(highlight=False)
error_console = Console(stderr=True, highlight=False)


def create_dashboard(state):
    """Tworzy początkowy Layout; jego struktura nie zmienia się w pętli."""
    from panels import create_dashboard_layout

    return create_dashboard_layout(state)


def update_dashboard(layout, state) -> None:
    """Aktualizuje zawartość istniejących paneli bez budowania nowego Layout."""
    from panels import (
        create_cpu_panel,
        create_fan_panel,
        create_footer,
        create_header,
        create_memory_panel,
        create_network_panel,
        create_pihole_panel,
        create_proxmox_panel,
        create_storage_panel,
        create_temperature_panel,
    )

    layout["header"].update(create_header(state))
    layout["cpu"].update(create_cpu_panel(state.cpu))
    layout["memory"].update(create_memory_panel(state.memory))
    layout["temperature"].update(create_temperature_panel(state.temperatures))
    layout["footer"].update(create_footer(state))

    if config.SHOW_NETWORK_PANEL:
        layout["network"].update(create_network_panel(state.network))
    else:
        layout["network"].update(Text(""))

    if config.SHOW_STORAGE_PANEL:
        layout["storage"].update(create_storage_panel(state.disks))
    else:
        layout["storage"].update(Text(""))

    if config.SHOW_COOLING_PANEL:
        layout["cooling"].update(create_fan_panel(state.fan))
    else:
        layout["cooling"].update(Text(""))

    service_panels = []
    if config.SHOW_PIHOLE_PANEL:
        service_panels.append(create_pihole_panel(state.pihole))
    if config.SHOW_PROXMOX_PANEL:
        service_panels.append(create_proxmox_panel(state.proxmox))

    layout["services"].update(
        Group(*service_panels) if service_panels else Text("")
    )


def run() -> None:
    """Uruchamia dashboard z jednym, ręcznie sterowanym odświeżaniem."""
    state = collector_manager.force_update()
    dashboard = create_dashboard(state)

    with Live(
        dashboard,
        console=console,
        screen=True,
        auto_refresh=False,
        refresh_per_second=1,
        transient=False,
        vertical_overflow="crop",
    ) as live:
        live.refresh()

        try:
            while True:
                cycle_started = time.monotonic()
                state = collector_manager.update()
                update_dashboard(dashboard, state)
                live.refresh()

                elapsed = time.monotonic() - cycle_started
                sleep_time = max(0.05, config.LIVE_REFRESH - elapsed)
                time.sleep(sleep_time)
        except KeyboardInterrupt:
            # Ctrl+C jest normalnym sposobem zakończenia programu.
            pass


def main() -> int:
    try:
        run()
    except KeyboardInterrupt:
        return 0
    except Exception:
        # StandardError=journal w kiosk.service; pełny traceback pozwala
        # ustalić dokładne miejsce awarii zamiast ukrywać wyjątek na TTY.
        error_console.print("[bold red]Dashboard crashed; traceback follows:[/]")
        traceback.print_exc(file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
