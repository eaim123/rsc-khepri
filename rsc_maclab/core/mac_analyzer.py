from __future__ import annotations

import re
from dataclasses import dataclass


MAC_RE = re.compile(
    r"^(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$"
)


LOCAL_OUI_DATABASE = {
    # Virtualización
    "00:0C:29": "VMware, Inc.",
    "00:50:56": "VMware, Inc.",
    "00:05:69": "VMware, Inc.",
    "00:1C:42": "Parallels, Inc.",
    "08:00:27": "Oracle VirtualBox",
    "52:54:00": "QEMU / KVM",
    "00:15:5D": "Microsoft Hyper-V",
    "00:16:3E": "Xen",

    # Cisco
    "00:00:0C": "Cisco Systems, Inc.",
    "00:01:42": "Cisco Systems, Inc.",
    "00:01:43": "Cisco Systems, Inc.",
    "00:01:63": "Cisco Systems, Inc.",
    "00:01:64": "Cisco Systems, Inc.",
    "00:02:4A": "Cisco Systems, Inc.",
    "00:02:4B": "Cisco Systems, Inc.",

    # Xerox - histórico de Ethernet
    "00:00:00": "Xerox Corporation",
    "00:00:01": "Xerox Corporation",
    "00:00:02": "Xerox Corporation",
    "00:00:03": "Xerox Corporation",
    "00:00:04": "Xerox Corporation",
    "00:00:AA": "Xerox Corporation",
}


@dataclass
class MacAnalysis:
    mac: str
    valid: bool
    oui: str | None
    vendor: str
    first_octet_binary: str | None
    individual_group: str
    universal_local: str
    address_scope: str


def normalize_mac(
    mac: str,
) -> str:

    mac = (
        mac.strip()
        .replace("-", ":")
        .upper()
    )

    return mac


def analyze_mac(
    mac: str,
) -> MacAnalysis:

    mac = normalize_mac(
        mac
    )

    if not MAC_RE.fullmatch(
        mac
    ):
        return MacAnalysis(
            mac=mac,
            valid=False,
            oui=None,
            vendor="Desconocido",
            first_octet_binary=None,
            individual_group="Desconocido",
            universal_local="Desconocido",
            address_scope="Inválida",
        )

    parts = mac.split(":")

    first_octet = int(
        parts[0],
        16,
    )

    first_octet_binary = format(
        first_octet,
        "08b",
    )

    #
    # Bit menos significativo:
    # 0 = Individual / Unicast
    # 1 = Group / Multicast
    #
    ig_bit = (
        first_octet
        & 0b00000001
    )

    #
    # Segundo bit menos significativo:
    # 0 = Universal
    # 1 = Locally Administered
    #
    ul_bit = (
        first_octet
        & 0b00000010
    )

    if ig_bit:
        individual_group = (
            "Grupo / Multicast"
        )
    else:
        individual_group = (
            "Individual / Unicast"
        )

    if ul_bit:
        universal_local = (
            "Administrada localmente"
        )
    else:
        universal_local = (
            "Universal"
        )

    oui = ":".join(
        parts[:3]
    )

    vendor = LOCAL_OUI_DATABASE.get(
        oui,
        "Fabricante no identificado",
    )

    if ig_bit:
        address_scope = (
            "Multicast"
        )

    elif ul_bit:
        address_scope = (
            "MAC local / posiblemente aleatoria"
        )

    else:
        address_scope = (
            "MAC universal"
        )

    return MacAnalysis(
        mac=mac,
        valid=True,
        oui=oui,
        vendor=vendor,
        first_octet_binary=first_octet_binary,
        individual_group=individual_group,
        universal_local=universal_local,
        address_scope=address_scope,
    )
