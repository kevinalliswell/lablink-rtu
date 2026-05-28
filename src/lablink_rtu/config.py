from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any, Mapping


SUPPORTED_READ_FUNCTIONS = {"holding_registers", "coils"}


@dataclass(frozen=True)
class SerialConfig:
    port: str = "COM1"
    baudrate: int = 9600
    bytesize: int = 8
    parity: str = "N"
    stopbits: int = 1
    timeout: float = 2.0
    verbose: bool = False


@dataclass(frozen=True)
class DeviceConfig:
    name: str
    slave_address: int
    read_register_address: int = 0
    count: int = 1
    read_function: str = "holding_registers"
    registers: Mapping[str, Any] | None = None

    @classmethod
    def from_mapping(cls, name: str, data: Mapping[str, Any]) -> "DeviceConfig":
        read_function = str(data.get("READ_FUNCTION", "holding_registers")).lower()
        if read_function not in SUPPORTED_READ_FUNCTIONS:
            raise ValueError(f"Unsupported READ_FUNCTION for {name!r}: {read_function!r}")
        return cls(
            name=name,
            slave_address=int(data["SLAVE_ADDRESS"]),
            read_register_address=int(data.get("READ_REGISTER_ADDRESS", 0)),
            count=int(data.get("COUNT", 1)),
            read_function=read_function,
            registers=dict(data),
        )

    def register(self, key: str) -> int:
        if not self.registers or key not in self.registers:
            raise KeyError(f"Device {self.name!r} has no register {key!r}")
        return int(self.registers[key])


def load_device_configs(source: str | Path | Mapping[str, Mapping[str, Any]]) -> dict[str, DeviceConfig]:
    if isinstance(source, Mapping):
        raw = source
    else:
        with Path(source).open("r", encoding="utf-8") as file:
            raw = json.load(file)
    return {name: DeviceConfig.from_mapping(name, data) for name, data in raw.items()}
