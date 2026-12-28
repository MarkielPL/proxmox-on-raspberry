"""Ekran Textual Raspberry Pi Kiosk Dashboard."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Grid, Vertical
from textual.widgets import Static

import config

from models import DashboardState
from services.alerts import alert_manager


# ==========================================================
# FORMATOWANIE
# ==========================================================

def format_bytes(value: float) -> str:

    amount = float(value)

    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):

        if amount < 1024 or unit == "TiB":
            return f"{amount:.1f} {unit}"

        amount /= 1024

    return f"{amount:.1f} TiB"


def format_speed(value: float) -> str:
    return f"{format_bytes(value)}/s"


# ==========================================================
# DASHBOARD SCREEN
# ==========================================================

class DashboardScreen(Vertical):

    DEFAULT_CSS = """
    DashboardScreen {
        height: 1fr;
        padding: 0 1;
    }

    #cards {
        width: 1fr;
        height: 1fr;

        grid-size: 3 3;
        grid-columns: 1fr 1fr 1fr;
        grid-rows: 1fr 1fr 1fr;

        grid-gutter: 1 1;
    }

    .card {
        border: round $primary;
        padding: 0 1;
        height: 1fr;
        min-height: 5;
        overflow-y: auto;
    }

    .card-title {
        text-style: bold;
        color: $accent;
    }

    #alerts {
        height: 4;
        border: round $warning;
        padding: 0 1;
    }

    #diagnostics {
        height: 2;
        color: $text-muted;
    }
    """

    # ------------------------------------------------------
    # COMPOSE
    # ------------------------------------------------------

    def compose(self) -> ComposeResult:

        with Grid(id="cards"):

            yield Static(
                "CPU\nOczekiwanie na dane",
                id="cpu",
                classes="card",
            )

            yield Static(
                "RAM\nOczekiwanie na dane",
                id="memory",
                classes="card",
            )

            yield Static(
                "TEMPERATURY\nOczekiwanie na dane",
                id="temperatures",
                classes="card",
            )

            yield Static(
                "SIEĆ\nOczekiwanie na dane",
                id="network",
                classes="card",
            )

            yield Static(
                "WENTYLATOR\nOczekiwanie na dane",
                id="fan",
                classes="card",
            )

            yield Static(
                "DYSKI\nOczekiwanie na dane",
                id="storage",
                classes="card",
            )

            yield Static(
                "NVMe\nOczekiwanie na dane",
                id="nvme",
                classes="card",
            )

            yield Static(
                "PROXMOX\nOczekiwanie na dane",
                id="proxmox",
                classes="card",
            )

            yield Static(
                "PI-HOLE\nOczekiwanie na dane",
                id="pihole",
                classes="card",
            )

        yield Static(
            "Alarmy: oczekiwanie na dane",
            id="alerts",
        )

        yield Static(
            "Status: inicjalizacja",
            id="diagnostics",
        )

    # ------------------------------------------------------
    # CPU
    # ------------------------------------------------------

    def _update_cpu(
        self,
        state: DashboardState,
    ) -> None:

        cpu = state.cpu

        self.query_one("#cpu", Static).update(
            "CPU\n"
            f"Użycie: {cpu.usage:.1f}%\n"
            f"Temperatura: {cpu.temperature:.1f} °C\n"
            f"Częstotliwość: {cpu.frequency_current:.0f} MHz\n"
            f"Rdzenie: {cpu.core_count}\n"
            f"Load: {cpu.load_1m:.2f} / "
            f"{cpu.load_5m:.2f} / {cpu.load_15m:.2f}"
        )

    # ------------------------------------------------------
    # MEMORY
    # ------------------------------------------------------

    def _update_memory(
        self,
        state: DashboardState,
    ) -> None:

        memory = state.memory

        self.query_one("#memory", Static).update(
            "RAM\n"
            f"Użycie: {memory.percent:.1f}%\n"
            f"Zajęte: {format_bytes(memory.used)}\n"
            f"Całkowite: {format_bytes(memory.total)}\n"
            f"Dostępne: {format_bytes(memory.available)}\n"
            f"SWAP: {memory.swap_percent:.1f}%\n"
            f"Zajęte SWAP: {format_bytes(memory.swap_used)}"
        )

    # ------------------------------------------------------
    # TEMPERATURES
    # ------------------------------------------------------

    def _update_temperatures(
        self,
        state: DashboardState,
    ) -> None:

        sensors = state.temperatures.sensors

        if not sensors:
            content = "Brak odczytów"
        else:
            content = "\n".join(
                f"{sensor.name}: "
                f"{sensor.temperature:.1f} °C"
                for sensor in sensors
            )

        self.query_one("#temperatures", Static).update(
            "TEMPERATURY\n" + content
        )

    # ------------------------------------------------------
    # NETWORK
    # ------------------------------------------------------

    def _update_network(
        self,
        state: DashboardState,
    ) -> None:

        network = state.network

        self.query_one("#network", Static).update(
            "SIEĆ\n"
            f"Interfejs: {network.interface or '—'}\n"
            f"IP: {network.ip_address or '—'}\n"
            f"Łącze: {'UP' if network.is_up else 'DOWN'}\n"
            f"↓ {format_speed(network.download_speed)}\n"
            f"↑ {format_speed(network.upload_speed)}\n"
            f"Internet: "
            f"{'OK' if network.internet_available else 'BRAK'}"
        )

    # ------------------------------------------------------
    # FAN
    # ------------------------------------------------------

    def _update_fan(
        self,
        state: DashboardState,
    ) -> None:

        fan = state.fan

        if not fan.available:
            content = "Niewykryty"
        else:
            content = (
                f"Stan: {fan.status}\n"
                f"RPM: {fan.rpm}\n"
                f"PWM: {fan.pwm}\n"
                f"PWM: {fan.pwm_percent:.1f}%\n"
                f"Sterowanie: "
                f"{'ON' if fan.pwm_enabled == 1 else 'OFF'}"
            )

        self.query_one("#fan", Static).update(
            "WENTYLATOR\n" + content
        )

    # ------------------------------------------------------
    # STORAGE
    # ------------------------------------------------------

    def _update_storage(
        self,
        state: DashboardState,
    ) -> None:

        if not state.disks:
            content = "Brak danych"
        else:
            content = "\n".join(
                f"{disk.mountpoint}: {disk.percent:.1f}%\n"
                f"{format_bytes(disk.used)} / "
                f"{format_bytes(disk.total)}"
                for disk in state.disks
            )

        self.query_one("#storage", Static).update(
            "DYSKI\n" + content
        )

    # ------------------------------------------------------
    # NVME
    # ------------------------------------------------------

    def _update_nvme(
        self,
        state: DashboardState,
    ) -> None:

        nvme = state.nvme

        if not nvme.available:
            content = "Niedostępny"
        else:
            content = (
                f"Model: {nvme.model or '—'}\n"
                f"Temperatura: {nvme.temperature:.1f} °C\n"
                f"Zużycie: {nvme.percent_used:.1f}%\n"
                f"Czas pracy: {nvme.power_on_hours} h\n"
                f"Cykle: {nvme.power_cycles}"
            )

        self.query_one("#nvme", Static).update(
            "NVMe\n" + content
        )

    # ------------------------------------------------------
    # PROXMOX
    # ------------------------------------------------------

    def _update_proxmox(
        self,
        state: DashboardState,
    ) -> None:

        proxmox = state.proxmox

        if not proxmox.available:
            content = "Niedostępny"
        else:
            guests = list(proxmox.containers) + list(proxmox.vms)

            running = sum(
                1 for guest in guests
                if guest.status == "running"
            )

            lines = [
                f"Węzeł: {proxmox.node or '—'}",
                f"Wersja: {proxmox.version or '—'}",
                f"CPU: {proxmox.node_cpu:.1f}%  "
                f"Goście: {running}/{len(guests)} działa",
            ]

            lines.append("─" * 16)

            for guest in guests:
                dot, label = self._guest_health(
                    guest.status
                )
                name = (
                    f"CT {guest.vmid}"
                    if guest.kind == "lxc"
                    else f"VM {guest.vmid}"
                )
                if guest.name:
                    name = f"{name} {guest.name}"
                lines.append(
                    f"{dot} {name}  {label}"
                )

            content = "\n".join(lines)

        self.query_one("#proxmox", Static).update(
            "PROXMOX\n" + content
        )

    @staticmethod
    def _guest_health(
        status: str,
    ) -> tuple[str, str]:
        """
        Zwraca (kropka, opis) dla statusu gościa.
        """

        status_lower = status.lower()

        if status_lower == "running":
            return "[green]●[/green]", "running"

        if status_lower in ("stopped", "shutdown"):
            return "[red]○[/red]", "stopped"

        if status_lower in ("paused", "suspended"):
            return "[yellow]◐[/yellow]", status_lower

        return "[yellow]?[/yellow]", status_lower or "unknown"

    # ------------------------------------------------------
    # PI-HOLE
    # ------------------------------------------------------

    def _update_pihole(
        self,
        state: DashboardState,
    ) -> None:

        pihole = state.pihole

        if not pihole.available:
            content = f"Niedostępny\nStatus: {pihole.status}"
        else:
            content = (
                f"Usługa: {pihole.status}\n"
                f"DNS: {pihole.dns_status}\n"
                f"Zapytania: {pihole.queries_total:,}\n"
                f"Zablokowane: {pihole.queries_blocked:,}\n"
                f"Blokowanie: {pihole.blocked_percentage:.1f}%"
            )

        self.query_one("#pihole", Static).update(
            "PI-HOLE\n" + content
        )

    # ------------------------------------------------------
    # ALERTS
    # ------------------------------------------------------

    def _update_alerts(
        self,
        state: DashboardState,
    ) -> None:

        try:
            alerts = alert_manager.check(state)

            if not alerts:
                content = "Brak aktywnych ostrzeżeń"
            else:
                content = "\n".join(
                    f"[{item.severity.upper()}] "
                    f"{item.source}: {item.message}"
                    for item in alerts
                )

        except Exception as exc:
            content = (
                f"Błąd modułu alarmów: "
                f"{type(exc).__name__}: {exc}"
            )

        self.query_one("#alerts", Static).update(
            "ALARMY\n" + content
        )

    # ------------------------------------------------------
    # UPDATE STATE
    # ------------------------------------------------------

    def update_state(
        self,
        state: DashboardState,
    ) -> None:

        self._update_cpu(state)
        self._update_memory(state)
        self._update_temperatures(state)
        self._update_network(state)
        self._update_fan(state)
        self._update_storage(state)
        self._update_nvme(state)
        self._update_proxmox(state)
        self._update_pihole(state)
        self._update_alerts(state)

        from datetime import datetime

        last_update = (
            datetime.now().strftime(config.TIME_FORMAT)
            if state.last_update > 0
            else "—"
        )
        self.query_one("#diagnostics", Static).update(
            f"Status: ONLINE | "
            f"Błędy: {state.error_count} | "
            f"Ostatnia aktualizacja: "
            f"{last_update}"
        )

    # ------------------------------------------------------
    # UI ERROR
    # ------------------------------------------------------

    def show_error(
        self,
        message: str,
    ) -> None:

        self.query_one("#diagnostics", Static).update(
            f"BŁĄD UI: {message}"
        )