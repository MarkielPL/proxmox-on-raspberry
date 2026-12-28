"""
collectors/proxmox.py

Monitoring lokalnego Proxmox VE.

Architektura:

Debian Trixie
    └── Proxmox VE 9
        └── LXC CT100
            └── Pi-hole

Collector korzysta z lokalnych narzędzi:
    pveversion
    pct
    pvesh

Nie korzysta z zewnętrznego API.
"""

from __future__ import annotations

import json
import shutil
import socket
import subprocess

import config

from models import (
    ProxmoxContainerInfo,
    ProxmoxInfo,
)


class ProxmoxCollector:
    """
    Collector lokalnego Proxmox VE.
    """

    # ======================================================
    # COMMAND
    # ======================================================

    @staticmethod
    def _available(
        command: str,
    ) -> bool:

        return shutil.which(
            command
        ) is not None

    # ======================================================
    # RUN
    # ======================================================

    @staticmethod
    def _run(
        command: list[str],
        timeout: float = 3.0,
    ) -> str:

        try:

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=timeout,
            )

            if result.returncode != 0:
                return ""

            return result.stdout.strip()

        except (
            OSError,
            subprocess.SubprocessError,
        ):

            return ""

    # ======================================================
    # VERSION
    # ======================================================

    def _get_version(self) -> str:

        if not self._available(
            "pveversion"
        ):
            return ""

        output = self._run(
            [
                "pveversion",
                "--verbose",
            ]
        )

        for line in output.splitlines():

            if line.startswith(
                "pve-manager:"
            ):

                return line.split(
                    ":",
                    1,
                )[1].strip()

        return ""

    # ======================================================
    # GUESTS (LXC + QEMU)
    # ======================================================

    def _get_guests(
        self,
        node: str,
    ) -> tuple[
        list[ProxmoxContainerInfo],
        list[ProxmoxContainerInfo],
    ]:
        """
        Pobiera wszystkie goście węzła:
        kontenery LXC oraz maszyny Qemu.

        Zwraca (containers, vms).
        """

        containers: list[ProxmoxContainerInfo] = []
        vms: list[ProxmoxContainerInfo] = []

        for guest_type, bucket in (
            ("lxc", containers),
            ("qemu", vms),
        ):

            output = self._run(
                [
                    "pvesh",
                    "get",
                    f"/nodes/{node}/{guest_type}",
                    "--output-format",
                    "json",
                ],
                timeout=5.0,
            )

            if not output:
                continue

            try:

                data = json.loads(output)

            except ValueError:
                continue

            if not isinstance(data, list):
                continue

            for item in data:

                try:

                    vmid = int(
                        item.get("vmid", 0)
                    )

                except (
                    ValueError,
                    TypeError,
                ):
                    vmid = 0

                status = str(
                    item.get("status", "unknown")
                )

                info = ProxmoxContainerInfo(
                    vmid=vmid,
                    name=str(
                        item.get("name", "")
                    )
                    or f"{guest_type.upper()}{vmid}",
                    kind=guest_type,
                    status=status,
                    cpu=float(
                        item.get("cpu", 0.0) or 0.0
                    ),
                    memory=int(
                        item.get("mem", 0) or 0
                    ),
                    max_memory=int(
                        item.get("maxmem", 0) or 0
                    ),
                    uptime=int(
                        item.get("uptime", 0) or 0
                    ),
                    disk=int(
                        item.get("disk", 0) or 0
                    ),
                    max_disk=int(
                        item.get("maxdisk", 0) or 0
                    ),
                    network_in=int(
                        item.get("netin", 0) or 0
                    ),
                    network_out=int(
                        item.get("netout", 0) or 0
                    ),
                )

                bucket.append(info)

        containers.sort(
            key=lambda item: item.vmid
        )
        vms.sort(
            key=lambda item: item.vmid
        )

        return containers, vms

    # ======================================================
    # PI-HOLE CONTAINER
    # ======================================================

    def _find_pihole(
        self,
        containers: list[ProxmoxContainerInfo],
    ) -> ProxmoxContainerInfo | None:

        for container in containers:

            if container.vmid == config.PIHOLE_CTID:
                return container

        return None

    # ======================================================
    # COLLECT
    # ======================================================

    def collect(self) -> ProxmoxInfo:
        """
        Pobiera stan Proxmox oraz wszystkich gości.
        """

        node = (
            config.PROXMOX_NODE
            or socket.gethostname()
        )

        version = self._get_version()

        if not version:

            return ProxmoxInfo(
                available=False,
                node=node,
                status="unavailable",
            )

        containers, vms = self._get_guests(
            node
        )

        return ProxmoxInfo(
            available=True,
            status="running",
            node=node,
            version=version,
            containers=containers,
            vms=vms,
            pihole=self._find_pihole(
                containers
            ),
        )


proxmox_collector = ProxmoxCollector()
