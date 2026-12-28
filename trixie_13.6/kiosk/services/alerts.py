"""Reguły alarmowe; moduł nie zależy od biblioteki UI."""
from __future__ import annotations

from dataclasses import dataclass

import config
from models import DashboardState


@dataclass(frozen=True)
class Alert:
    source: str
    message: str
    severity: str
    value: float | None = None


class AlertManager:
    def __init__(self) -> None:
        self.alerts: list[Alert] = []

    def check(self, state: DashboardState) -> list[Alert]:
        alerts: list[Alert] = []

        def threshold(source: str, label: str, value: float,
                      warning: float, critical: float) -> None:
            if value >= critical:
                alerts.append(Alert(source, f"{label}: {value:.1f}", "critical", value))
            elif value >= warning:
                alerts.append(Alert(source, f"{label}: {value:.1f}", "warning", value))

        threshold("CPU", "CPU", state.cpu.usage, config.CPU_WARNING, config.CPU_CRITICAL)
        threshold("RAM", "RAM", state.memory.percent, config.RAM_WARNING, config.RAM_CRITICAL)

        for sensor in state.temperatures.sensors:
            warning, critical = config.CPU_TEMP_WARNING, config.CPU_TEMP_CRITICAL
            if sensor.name == "NVMe":
                warning, critical = config.NVME_TEMP_WARNING, config.NVME_TEMP_CRITICAL
            elif sensor.name == "RP1":
                warning, critical = config.RP1_TEMP_WARNING, config.RP1_TEMP_CRITICAL
            threshold(sensor.name, f"{sensor.name} °C", sensor.temperature, warning, critical)

        for disk in state.disks:
            threshold("DISK", disk.mountpoint, disk.percent,
                      config.DISK_WARNING, config.DISK_CRITICAL)

        fan = state.fan
        if fan.available:
            if fan.status == "stopped" and fan.pwm > 0:
                alerts.append(Alert("FAN", "PWM jest aktywne, ale wentylator nie obraca się", "critical", fan.rpm))
            elif fan.status == "low" and fan.pwm > 0:
                alerts.append(Alert("FAN", f"Niska prędkość: {fan.rpm} RPM", "warning", fan.rpm))

        if config.SHOW_PROXMOX_PANEL and not state.proxmox.available:
            alerts.append(Alert("PROXMOX", "Proxmox niedostępny", "critical"))
        if config.SHOW_PIHOLE_PANEL:
            pihole = state.pihole
            if not pihole.available:
                alerts.append(Alert("PIHOLE", "Pi-hole niedostępny", "warning"))
            elif pihole.dns_status.lower() not in {"enabled", "active", "running", "ok"}:
                alerts.append(Alert("PIHOLE", f"DNS: {pihole.dns_status}", "warning"))

        if config.SHOW_PROXMOX_PANEL and state.proxmox.available:
            container = state.proxmox.pihole
            if container is not None and container.status != "running":
                alerts.append(Alert("PIHOLE", f"Kontener CT {container.vmid} nie działa", "critical"))

        self.alerts = alerts
        return list(self.alerts)

    def has_critical(self) -> bool:
        return any(item.severity == 'critical' for item in self.alerts)

    def has_warning(self) -> bool:
        return any(item.severity == 'warning' for item in self.alerts)

    def is_ok(self) -> bool:
        return not self.alerts


alert_manager = AlertManager()
