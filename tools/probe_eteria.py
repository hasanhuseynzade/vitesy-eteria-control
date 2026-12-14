"""Inspect Eteria program catalogue and mode status without sending commands."""
import asyncio
import getpass
import json
from aiohttp import ClientSession
from aiovitesy.api import VitesyApi
from aiovitesy.mqtt import get_shadow

async def main():
    email = input("Vitesy email: ")
    password = getpass.getpass("Vitesy password: ")
    async with ClientSession() as session:
        api = VitesyApi(email, password, session)
        await api.login()
        devices = await api.get_all_devices()
        for device in devices.values():
            if "eteria" not in (device.device_type + " " + device.model).lower() and not device.model.upper().startswith("ET"):
                continue
            print("Model:", device.model, "Firmware:", device.firmware_version)
            print("Programs:", json.dumps([{k: p[k] for k in ("id", "name", "mode", "fan", "power") if k in p} for p in device.programs.values()], default=str))
            voc = device.readings.get("voc")
            print("VOC reading:", repr(voc))
            if voc is not None:
                for field in ("value", "unit", "units", "unit_of_measurement", "name", "type"):
                    print("VOC", field + ":", getattr(voc, field, None))
            certificate = await api.get_certificate()
            shadow = await get_shadow(certificate, device.device_id)
            state = shadow.get("state", {})
            for section in ("desired", "reported"):
                values = state.get(section, {})
                print(section, "keys:", list(values))
                print(section, "mode:", values.get("mode"))
            return
        print("No Eteria device found.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        print("Probe failed:", type(exc).__name__)
