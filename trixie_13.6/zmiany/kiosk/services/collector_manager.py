"""Centralny, niezależny od UI manager collectorów."""
from __future__ import annotations

from datetime import datetime
import threading
import time
import traceback
from dataclasses import dataclass
from typing import Any

import config
from models import DashboardState

from collectors.cpu import cpu_collector
from collectors.fan import fan_collector
from collectors.memory import memory_collector
from collectors.network import network_collector
from collectors.nvme import nvme_collector
from collectors.pihole import pihole_collector
from collectors.proxmox import proxmox_collector
from collectors.sensors import sensor_collector
from collectors.storage import storage_collector
from collectors.system import system_collector
from services.cache import DataCache, cache


@dataclass(frozen=True)
class CollectorSpec:
    name: str
    collector: Any
    interval_setting: str
    state_attribute: str
    visibility_setting: str | None = None


class CollectorManager:
    """Jeden mechanizm obsługi dla wszystkich źródeł danych."""

    def __init__(
        self,
        state: DashboardState | None = None,
        data_cache: DataCache | None = None,
    ) -> None:
        self.state = state if state is not None else DashboardState()
        self.cache = data_cache if data_cache is not None else cache
        self._update_lock = threading.Lock()
        self._specs = (
            CollectorSpec("cpu", cpu_collector, "CPU_INTERVAL", "cpu"),
            CollectorSpec("memory", memory_collector, "RAM_INTERVAL", "memory"),
            CollectorSpec("network", network_collector, "NETWORK_INTERVAL", "network"),
            CollectorSpec("temperature", sensor_collector, "TEMPERATURE_INTERVAL", "temperatures"),
            CollectorSpec("fan", fan_collector, "FAN_INTERVAL", "fan", "SHOW_COOLING_PANEL"),
            CollectorSpec("system", system_collector, "SYSTEM_INTERVAL", "system", "SHOW_SYSTEM_PANEL"),
            CollectorSpec("storage", storage_collector, "DISK_INTERVAL", "disks", "SHOW_STORAGE_PANEL"),
            CollectorSpec("nvme", nvme_collector, "NVME_INTERVAL", "nvme"),
            CollectorSpec("proxmox", proxmox_collector, "PROXMOX_INTERVAL", "proxmox", "SHOW_PROXMOX_PANEL"),
            CollectorSpec("pihole", pihole_collector, "PIHOLE_INTERVAL", "pihole", "SHOW_PIHOLE_PANEL"),
        )

    @staticmethod
    def _enabled(spec: CollectorSpec) -> bool:
        if spec.visibility_setting is None:
            return True
        return bool(getattr(config, spec.visibility_setting, True))

    def _record_error(self, name: str, exc: Exception) -> None:
        message = f"{name}: {type(exc).__name__}: {exc}"
        self.state.error_count += 1
        self.state.last_error = message
        self.cache.set_error(name, message)
        if getattr(config, "ENABLE_LOGGING", False):
            try:
                config.LOG_DIR.mkdir(parents=True, exist_ok=True)
                timestamp = datetime.now().strftime(config.DATETIME_FORMAT)
                with config.LOG_FILE.open("a", encoding="utf-8") as log:
                    log.write(f"[{timestamp}] {message}\n")
                    log.write(traceback.format_exc())
                    log.write("\n")
            except OSError:
                # Błąd logowania nie może zatrzymać dashboardu.
                pass

    def _run_one(self, spec: CollectorSpec) -> None:
        if not self._enabled(spec):
            return

        interval = float(getattr(config, spec.interval_setting))
        if not self.cache.needs_update(spec.name, interval):
            return

        self.cache.mark_attempt(spec.name)
        try:
            value = spec.collector.collect()
            self.cache.set(spec.name, value)
            setattr(self.state, spec.state_attribute, value)
            updated_attribute = {
                "temperature": "temperature_updated",
                "storage": "storage_updated",
            }.get(spec.name, f"{spec.name}_updated")
            setattr(self.state, updated_attribute, time.monotonic())

            # CPUInfo i TemperaturesInfo przechowują temperaturę CPU.
            if spec.name == "temperature" and getattr(value, "cpu", 0) > 0:
                self.state.cpu.temperature = value.cpu

        except Exception as exc:
            self._record_error(spec.name, exc)

    def update(self) -> DashboardState:
        """Wykonuje tylko collectory, których interwał już upłynął."""
        # Chroni cache i DashboardState przed równoległym wywołaniem update().
        with self._update_lock:
            for spec in self._specs:
                self._run_one(spec)
            self.state.last_update = time.monotonic()
            self.state.running = True
            return self.state

    def force_update(self) -> DashboardState:
        """Wymusza ponowny odczyt bez kasowania ostatnich dobrych danych."""
        self.cache.invalidate()
        return self.update()


collector_manager = CollectorManager()
