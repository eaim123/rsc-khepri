from __future__ import annotations

import secrets

from rsc_maclab.core.mac_analyzer import (
    LOCAL_OUI_DATABASE,
    MAC_RE,
    normalize_mac,
)


def _format_mac(
    octets: list[int],
) -> str:
    return ":".join(
        f"{value:02X}"
        for value in octets
    )


def generate_random_mac() -> str:
    """
    Genera una MAC aleatoria válida para uso local.

    - I/G = 0 -> Individual / Unicast
    - U/L = 1 -> Administrada localmente
    """

    octets = [
        secrets.randbelow(256)
        for _ in range(6)
    ]

    #
    # Limpiar I/G y activar U/L.
    #
    octets[0] &= 0b11111110
    octets[0] |= 0b00000010

    return _format_mac(
        octets
    )


def generate_same_oui(
    mac: str,
) -> str:
    """
    Conserva los primeros tres octetos (OUI)
    y genera aleatoriamente los últimos tres.
    """

    normalized = normalize_mac(
        mac
    )

    if not MAC_RE.fullmatch(
        normalized
    ):
        raise ValueError(
            "La MAC indicada no es válida."
        )

    parts = normalized.split(":")

    octets = [
        int(part, 16)
        for part in parts[:3]
    ]

    octets.extend(
        secrets.randbelow(256)
        for _ in range(3)
    )

    return _format_mac(
        octets
    )


def generate_for_vendor(
    vendor: str,
) -> str:
    """
    Genera una MAC utilizando uno de los OUI
    conocidos para el fabricante solicitado.
    """

    requested = (
        vendor.strip().lower()
    )

    matches = [
        oui
        for oui, name
        in LOCAL_OUI_DATABASE.items()
        if requested in name.lower()
    ]

    if not matches:
        raise ValueError(
            f"No se encontró el fabricante: {vendor}"
        )

    oui = secrets.choice(
        matches
    )

    prefix = [
        int(part, 16)
        for part in oui.split(":")
    ]

    prefix.extend(
        secrets.randbelow(256)
        for _ in range(3)
    )

    return _format_mac(
        prefix
    )


def list_known_vendors() -> list[str]:
    return sorted(
        set(
            LOCAL_OUI_DATABASE.values()
        )
    )
