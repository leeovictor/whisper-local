"""Escolha do microfone: lógica pura sobre a lista de dispositivos (sem áudio de verdade).

O Windows lista cada aparelho uma vez por API de áudio (MME, DirectSound, WASAPI...).
A MME corta os nomes em 31 caracteres; a WASAPI traz o nome completo. Por isso a lista
mostrada ao usuário vem só da WASAPI.
"""

from __future__ import annotations

from dataclasses import dataclass

WASAPI = "Windows WASAPI"


class NoMicrophoneError(Exception):
    """Não existe nenhum dispositivo de entrada de áudio."""


@dataclass(frozen=True)
class InputDevice:
    index: int
    name: str
    hostapi: str  # nome da API de áudio (ex.: "Windows WASAPI")


@dataclass(frozen=True)
class DeviceChoice:
    index: int | None  # None = padrão do Windows
    fell_back: bool = False  # o microfone pedido não foi encontrado


def list_microphones(devices: list[InputDevice]) -> list[str]:
    """Nomes dos microfones (só WASAPI, sem repetidos, na ordem do Windows)."""
    names: list[str] = []
    for device in devices:
        if device.hostapi == WASAPI and device.name not in names:
            names.append(device.name)
    return names


def choose_device(devices: list[InputDevice], wanted: str) -> DeviceChoice:
    """Decide qual dispositivo abrir para o microfone `wanted` ("" = padrão do Windows)."""
    if not devices:
        raise NoMicrophoneError("nenhum dispositivo de entrada")
    if not wanted:
        return DeviceChoice(None)
    for device in devices:
        if device.hostapi == WASAPI and device.name == wanted:
            return DeviceChoice(device.index)
    return DeviceChoice(None, fell_back=True)
