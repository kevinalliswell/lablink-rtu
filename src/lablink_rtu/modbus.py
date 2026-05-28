from __future__ import annotations

import logging
import threading
from typing import Any

from .config import SerialConfig

logger = logging.getLogger(__name__)


class ModbusRtuClient:
    def __init__(self, config: SerialConfig, master: Any | None = None):
        self.config = config
        self.master = master
        self._serial = None
        self._lock = threading.Lock()

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    def connect(self) -> None:
        if self.master is not None:
            return

        import modbus_tk.modbus_rtu as modbus_rtu
        import serial

        self._serial = serial.Serial(
            port=self.config.port,
            baudrate=self.config.baudrate,
            bytesize=self.config.bytesize,
            parity=self.config.parity,
            stopbits=self.config.stopbits,
            timeout=self.config.timeout,
            xonxoff=0,
        )
        self.master = modbus_rtu.RtuMaster(self._serial)
        self.master.set_timeout(self.config.timeout)
        self.master.set_verbose(self.config.verbose)

    def read(self, read_function: str, slave_id: int, address: int, count: int):
        if read_function == "holding_registers":
            return self.read_holding_registers(slave_id, address, count)
        if read_function == "coils":
            return self.read_coils(slave_id, address, count)
        raise ValueError(f"Unsupported read_function: {read_function!r}")

    def read_holding_registers(self, slave_id: int, address: int, count: int):
        return self._execute("READ_HOLDING_REGISTERS", slave_id, address, count)

    def read_coils(self, slave_id: int, address: int, count: int):
        return self._execute("READ_COILS", slave_id, address, count)

    def write_register(self, slave_id: int, address: int, value: int) -> bool:
        self._execute("WRITE_SINGLE_REGISTER", slave_id, address, output_value=value)
        return True

    def write_registers(self, slave_id: int, start_address: int, values) -> bool:
        self._execute("WRITE_MULTIPLE_REGISTERS", slave_id, start_address, output_value=values)
        return True

    def write_coil(self, slave_id: int, coil_address: int, value: bool | int) -> bool:
        self._execute("WRITE_SINGLE_COIL", slave_id, coil_address, output_value=value)
        return True

    def write_coils(self, slave_id: int, start_address: int, values) -> bool:
        self._execute("WRITE_MULTIPLE_COILS", slave_id, start_address, output_value=values)
        return True

    def close(self) -> None:
        with self._lock:
            if self.master is not None:
                close = getattr(self.master, "close", None)
                if close:
                    close()
                self.master = None
            if self._serial is not None and getattr(self._serial, "is_open", False):
                self._serial.close()
            self._serial = None

    def _execute(self, function_name: str, slave_id: int, address: int, count: int | None = None, **kwargs):
        self.connect()
        function_code = self._function_code(function_name)
        try:
            with self._lock:
                if count is None:
                    return self.master.execute(slave_id, function_code, address, **kwargs)
                return self.master.execute(slave_id, function_code, address, count, **kwargs)
        except self._modbus_error_type():
            logger.exception("Modbus operation failed: %s slave=%s address=%s", function_name, slave_id, address)
            raise

    def _function_code(self, function_name: str):
        try:
            import modbus_tk.defines as cst

            return getattr(cst, function_name)
        except ImportError:
            if self.master is not None:
                return function_name
            raise

    def _modbus_error_type(self):
        try:
            import modbus_tk.modbus as modbus

            return modbus.ModbusError
        except ImportError:
            return Exception
