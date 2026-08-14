from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from rsc_maclab.core.mac_analyzer import (
    analyze_mac,
    normalize_mac,
)


INTERFACE_RE = re.compile(
    r"^[A-Za-z0-9_.:-]+$"
)

PKEXEC = Path(
    "/usr/bin/pkexec"
)


class MacChangeError(Exception):
    pass


@dataclass
class MacChangeResult:
    interface: str
    previous_mac: str
    requested_mac: str
    current_mac: str
    changed: bool


def _validate_interface(
    interface: str,
) -> str:

    interface = interface.strip()

    if not interface:
        raise MacChangeError(
            "Debe indicar una interfaz."
        )

    if not INTERFACE_RE.fullmatch(
        interface
    ):
        raise MacChangeError(
            "El nombre de la interfaz no es válido."
        )

    path = (
        Path("/sys/class/net")
        / interface
    )

    if not path.exists():
        raise MacChangeError(
            f"La interfaz {interface} no existe."
        )

    if interface == "lo":
        raise MacChangeError(
            "No se permite modificar la interfaz loopback."
        )

    return interface


def get_current_mac(
    interface: str,
) -> str:

    interface = _validate_interface(
        interface
    )

    path = (
        Path("/sys/class/net")
        / interface
        / "address"
    )

    try:
        mac = path.read_text(
            encoding="utf-8"
        ).strip()

    except OSError as exc:
        raise MacChangeError(
            f"No fue posible leer la MAC "
            f"de {interface}: {exc}"
        ) from exc

    return normalize_mac(
        mac
    )



def get_permanent_mac(
    interface: str,
) -> str:

    """
    Obtiene la dirección MAC permanente reportada
    por el driver mediante ethtool.

    Esta dirección no cambia aunque la MAC activa
    haya sido modificada temporalmente.
    """

    interface = _validate_interface(
        interface
    )

    ethtool = Path(
        "/usr/sbin/ethtool"
    )

    if not ethtool.is_file():

        ethtool = Path(
            "/usr/bin/ethtool"
        )

    if not ethtool.is_file():
        raise MacChangeError(
            "ethtool no está disponible."
        )

    try:
        result = subprocess.run(
            [
                str(ethtool),
                "-P",
                interface,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )

    except subprocess.TimeoutExpired as exc:
        raise MacChangeError(
            "La consulta de la MAC permanente "
            "excedió el tiempo de espera."
        ) from exc

    except OSError as exc:
        raise MacChangeError(
            "No fue posible consultar "
            f"la MAC permanente: {exc}"
        ) from exc

    if result.returncode != 0:

        error = (
            result.stderr.strip()
            or result.stdout.strip()
        )

        raise MacChangeError(
            error
            or (
                "El driver no permitió obtener "
                "la MAC permanente."
            )
        )

    output = result.stdout.strip()

    match = re.search(
        r"Permanent address:\s*"
        r"([0-9A-Fa-f]{2}"
        r"(?::[0-9A-Fa-f]{2}){5})",
        output,
        re.IGNORECASE,
    )

    if not match:
        raise MacChangeError(
            "ethtool no devolvió una "
            "MAC permanente reconocible."
        )

    permanent = normalize_mac(
        match.group(1)
    )

    analysis = analyze_mac(
        permanent
    )

    if not analysis.valid:
        raise MacChangeError(
            "La MAC permanente obtenida "
            "no es válida."
        )

    return permanent


def is_mac_modified(
    interface: str,
) -> bool:

    current = get_current_mac(
        interface
    )

    permanent = get_permanent_mac(
        interface
    )

    return current != permanent


def restore_permanent_mac(
    interface: str,
) -> MacChangeResult:

    interface = _validate_interface(
        interface
    )

    permanent = get_permanent_mac(
        interface
    )

    return set_mac(
        interface,
        permanent,
    )


def validate_target_mac(
    mac: str,
) -> str:

    analysis = analyze_mac(
        mac
    )

    if not analysis.valid:
        raise MacChangeError(
            "La nueva dirección MAC no es válida."
        )

    if (
        analysis.individual_group
        != "Individual / Unicast"
    ):
        raise MacChangeError(
            "La nueva MAC debe ser "
            "Individual / Unicast."
        )

    return analysis.mac


def _get_native_helper() -> Path:

    #
    # Desarrollo:
    #
    # ~/rsc-maclab/
    # ├── native/rsc-maclab-helper
    # └── rsc_maclab/core/mac_changer.py
    #
    project_root = (
        Path(__file__)
        .resolve()
        .parents[2]
    )

    helper = (
        project_root
        / "native"
        / "rsc-maclab-helper"
    )

    if not helper.is_file():
        raise MacChangeError(
            "No se encontró el motor nativo "
            "de RSC MacLab."
        )

    if not helper.stat().st_mode & 0o111:
        raise MacChangeError(
            "El motor nativo de RSC MacLab "
            "no tiene permiso de ejecución."
        )

    return helper


def _run_native_change(
    interface: str,
    requested: str,
) -> None:

    if not PKEXEC.is_file():
        raise MacChangeError(
            "pkexec no está disponible."
        )

    helper = _get_native_helper()

    command = [
        str(PKEXEC),
        str(helper),
        interface,
        requested,
    ]

    try:
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=45,
        )

    except subprocess.TimeoutExpired as exc:
        raise MacChangeError(
            "La operación excedió "
            "el tiempo de espera."
        ) from exc

    except OSError as exc:
        raise MacChangeError(
            "No fue posible ejecutar "
            f"el motor nativo: {exc}"
        ) from exc

    if result.returncode != 0:

        error = (
            result.stderr.strip()
            or result.stdout.strip()
        )

        if result.returncode in (
            126,
            127,
        ):
            raise MacChangeError(
                "La autorización administrativa "
                "fue cancelada o no pudo obtenerse."
            )

        raise MacChangeError(
            error
            or (
                "El motor nativo de RSC MacLab "
                "no pudo modificar la MAC."
            )
        )


def set_mac(
    interface: str,
    new_mac: str,
) -> MacChangeResult:

    interface = _validate_interface(
        interface
    )

    requested = validate_target_mac(
        new_mac
    )

    previous = get_current_mac(
        interface
    )

    if previous == requested:
        return MacChangeResult(
            interface=interface,
            previous_mac=previous,
            requested_mac=requested,
            current_mac=previous,
            changed=False,
        )

    #
    # Una única autorización administrativa.
    #
    # A partir de aquí NO utilizamos macchanger.
    #
    _run_native_change(
        interface,
        requested,
    )

    #
    # Verificación independiente después
    # de la operación privilegiada.
    #
    current = get_current_mac(
        interface
    )

    if current != requested:
        raise MacChangeError(
            "El motor finalizó la operación, "
            "pero la MAC actual no coincide "
            "con la solicitada."
        )

    return MacChangeResult(
        interface=interface,
        previous_mac=previous,
        requested_mac=requested,
        current_mac=current,
        changed=True,
    )
