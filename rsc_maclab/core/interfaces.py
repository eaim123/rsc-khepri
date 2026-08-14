from __future__ import annotations

import ipaddress
import socket
from dataclasses import dataclass
from pathlib import Path


SYS_CLASS_NET = Path("/sys/class/net")


@dataclass
class NetworkInterface:
    name: str
    state: str
    mac_current: str
    mac_permanent: str | None
    interface_type: str
    ipv4: list[str]


def _read_text(path: Path) -> str:
    try:
        return path.read_text(
            encoding="utf-8"
        ).strip()
    except Exception:
        return ""


def _detect_type(
    interface_path: Path,
    name: str,
) -> str:

    if name == "lo":
        return "Loopback"

    if (
        interface_path
        / "wireless"
    ).exists():
        return "Wireless"

    type_value = _read_text(
        interface_path
        / "type"
    )

    if type_value == "1":
        return "Ethernet"

    return "Other"


def _get_ipv4_addresses(
    interface_name: str,
) -> list[str]:

    addresses: list[str] = []

    try:
        import psutil

        data = psutil.net_if_addrs().get(
            interface_name,
            [],
        )

        for item in data:
            if item.family == socket.AF_INET:
                try:
                    address = str(
                        ipaddress.ip_address(
                            item.address
                        )
                    )
                except ValueError:
                    continue

                addresses.append(
                    address
                )

    except ImportError:
        pass

    return addresses


def _get_permanent_mac(
    interface_path: Path,
) -> str | None:

    perm_address = (
        interface_path
        / "perm_address"
    )

    if perm_address.exists():
        value = _read_text(
            perm_address
        )

        if value:
            return value

    return None


def list_interfaces() -> list[NetworkInterface]:

    interfaces: list[NetworkInterface] = []

    if not SYS_CLASS_NET.exists():
        return interfaces

    for interface_path in sorted(
        SYS_CLASS_NET.iterdir(),
        key=lambda item: item.name,
    ):
        name = interface_path.name

        state = _read_text(
            interface_path
            / "operstate"
        ) or "unknown"

        mac_current = _read_text(
            interface_path
            / "address"
        )

        mac_permanent = _get_permanent_mac(
            interface_path
        )

        interface_type = _detect_type(
            interface_path,
            name,
        )

        ipv4 = _get_ipv4_addresses(
            name
        )

        interfaces.append(
            NetworkInterface(
                name=name,
                state=state,
                mac_current=mac_current,
                mac_permanent=mac_permanent,
                interface_type=interface_type,
                ipv4=ipv4,
            )
        )

    return interfaces
