"""Capa que habla con systemd a través de systemctl y journalctl.

No reinventa nada: envuelve los comandos del sistema y normaliza su salida
para que la interfaz no tenga que preocuparse por los detalles.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass


@dataclass
class Service:
    name: str
    load: str
    active: str
    sub: str
    description: str


def _run(args: list[str]) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(args, capture_output=True, text=True)
    except FileNotFoundError:
        return subprocess.CompletedProcess(args, returncode=127, stdout="", stderr="not found")


def list_services() -> list[Service]:
    """Devuelve todos los servicios (.service) con su estado actual."""
    proc = _run([
        "systemctl", "list-units", "--type=service", "--all",
        "--no-pager", "--output=json",
    ])
    services: list[Service] = []
    if proc.stdout.strip():
        try:
            for item in json.loads(proc.stdout):
                services.append(
                    Service(
                        name=item.get("unit", ""),
                        load=item.get("load", ""),
                        active=item.get("active", ""),
                        sub=item.get("sub", ""),
                        description=item.get("description", ""),
                    )
                )
        except json.JSONDecodeError:
            pass
    services.sort(key=lambda s: s.name)
    return services


def unit_file_states() -> dict[str, str]:
    """Mapa nombre -> estado del archivo de unidad (enabled/disabled/static...).

    Se obtiene en una sola llamada para no invocar systemctl por cada servicio.
    """
    proc = _run([
        "systemctl", "list-unit-files", "--type=service",
        "--no-pager", "--output=json",
    ])
    result: dict[str, str] = {}
    if proc.stdout.strip():
        try:
            for item in json.loads(proc.stdout):
                result[item.get("unit_file", "")] = item.get("state", "")
        except json.JSONDecodeError:
            pass
    return result


def _action(verb: str, name: str) -> tuple[bool, str]:
    proc = _run(["systemctl", verb, name])
    msg = proc.stderr.strip() or proc.stdout.strip()
    return proc.returncode == 0, msg


def start(name: str) -> tuple[bool, str]:
    return _action("start", name)


def stop(name: str) -> tuple[bool, str]:
    return _action("stop", name)


def restart(name: str) -> tuple[bool, str]:
    return _action("restart", name)


def enable(name: str) -> tuple[bool, str]:
    return _action("enable", name)


def disable(name: str) -> tuple[bool, str]:
    return _action("disable", name)


def logs(name: str, lines: int = 80) -> str:
    proc = _run([
        "journalctl", "-u", name, "-n", str(lines), "--no-pager",
    ])
    return proc.stdout.strip() or proc.stderr.strip()
