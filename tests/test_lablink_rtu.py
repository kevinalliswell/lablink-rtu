import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lablink_rtu import DeviceConfig, ModbusRtuClient, PollingService, SerialConfig


class FakeMaster:
    def __init__(self):
        self.calls = []
        self.closed = False

    def execute(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        if kwargs:
            return True
        return (100, 200)

    def close(self):
        self.closed = True


class LablinkRtuTests(unittest.TestCase):
    def test_modbus_client_uses_injected_master(self):
        master = FakeMaster()
        client = ModbusRtuClient(SerialConfig(port="COM_TEST"), master=master)

        self.assertEqual(client.read_holding_registers(1, 0, 2), (100, 200))
        self.assertEqual(client.read_coils(1, 0, 2), (100, 200))
        self.assertTrue(client.write_coil(3, 1, 1))
        client.close()

        self.assertTrue(master.closed)
        self.assertEqual(len(master.calls), 3)

    def test_polling_service_reads_configured_function(self):
        client = ModbusRtuClient(SerialConfig(port="COM_TEST"), master=FakeMaster())
        devices = {
            "switch": DeviceConfig(
                "switch",
                slave_address=1,
                read_register_address=0,
                count=2,
                read_function="coils",
            )
        }
        service = PollingService(client, devices, interval=0.01, per_device_delay=0.01, retry_delay=0.01)

        service.start()
        time.sleep(0.05)
        service.stop()

        self.assertEqual(service.snapshot()["switch"], (100, 200))


if __name__ == "__main__":
    unittest.main()
