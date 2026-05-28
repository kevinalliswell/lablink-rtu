from __future__ import annotations

import logging
import threading
from collections.abc import Callable

from .config import DeviceConfig
from .modbus import ModbusRtuClient

logger = logging.getLogger(__name__)

DataCallback = Callable[[str, tuple | list], None]
ErrorCallback = Callable[[str, Exception], None]


class PollingService:
    def __init__(
        self,
        client: ModbusRtuClient,
        devices: dict[str, DeviceConfig],
        interval: float = 1.0,
        per_device_delay: float = 0.05,
        max_retries: int = 3,
        retry_delay: float = 5.0,
        on_data: DataCallback | None = None,
        on_error: ErrorCallback | None = None,
    ):
        self.client = client
        self.devices = devices
        self.interval = interval
        self.per_device_delay = per_device_delay
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.on_data = on_data
        self.on_error = on_error
        self.result_data_dict: dict[str, tuple | list] = {}
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self, timeout: float | None = 2.0) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=timeout)

    def snapshot(self) -> dict[str, tuple | list]:
        with self._lock:
            return dict(self.result_data_dict)

    def _run(self) -> None:
        while not self._stop_event.is_set():
            for name, device in self.devices.items():
                if self._stop_event.is_set():
                    break
                self._poll_device(name, device)
                self._stop_event.wait(self.per_device_delay)
            self._stop_event.wait(self.interval)

    def _poll_device(self, name: str, device: DeviceConfig) -> None:
        last_error: Exception | None = None
        for _ in range(self.max_retries):
            if self._stop_event.is_set():
                return
            try:
                data = self.client.read(
                    device.read_function,
                    slave_id=device.slave_address,
                    address=device.read_register_address,
                    count=device.count,
                )
                if data is None:
                    raise ValueError(f"Device {name} returned no data")
                with self._lock:
                    self.result_data_dict[name] = data
                if self.on_data:
                    self.on_data(name, data)
                return
            except Exception as exc:
                last_error = exc
                logger.exception("Polling failed for device %s", name)
                self._stop_event.wait(self.retry_delay)
        if self.on_error and last_error:
            self.on_error(name, last_error)
