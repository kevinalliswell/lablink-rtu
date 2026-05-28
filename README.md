# lablink-rtu

`lablink-rtu` is a business-free Modbus RTU package for lab equipment.

Repository: <https://github.com/kevinalliswell/lablink-rtu>

It owns:

- serial connection setup
- device config loading
- Modbus RTU reads and writes
- polling for configured devices

It does not own:

- UI
- experiment workflows
- data processing
- report generation

## Install

```bash
pip install lablink-rtu
```

## Quickstart

```python
from lablink_rtu import ModbusRtuClient, PollingService, SerialConfig, load_device_configs

devices = load_device_configs("configs/modbus_slaves.json")
client = ModbusRtuClient(SerialConfig(port="COM3"))
polling = PollingService(client, devices)
polling.start()
```

## Device Config

Supported keys:

- `SLAVE_ADDRESS`
- `READ_REGISTER_ADDRESS`
- `COUNT`
- `READ_FUNCTION`

`READ_FUNCTION` defaults to `holding_registers`. Use `coils` for coil-backed devices.
