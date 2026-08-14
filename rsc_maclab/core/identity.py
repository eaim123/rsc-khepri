from __future__ import annotations

from dataclasses import dataclass

from rsc_maclab.core.interfaces import (
    NetworkInterface,
    list_interfaces,
)
from rsc_maclab.core.mac_analyzer import (
    MacAnalysis,
    analyze_mac,
)


@dataclass
class NetworkIdentity:
    interface: NetworkInterface
    mac_analysis: MacAnalysis


def get_network_identities(
    include_loopback: bool = False,
) -> list[NetworkIdentity]:

    identities: list[NetworkIdentity] = []

    for interface in list_interfaces():
        if (
            not include_loopback
            and interface.name == "lo"
        ):
            continue

        analysis = analyze_mac(
            interface.mac_current
        )

        identities.append(
            NetworkIdentity(
                interface=interface,
                mac_analysis=analysis,
            )
        )

    return identities
