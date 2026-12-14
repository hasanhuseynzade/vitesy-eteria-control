# Vitesy Eteria Control

![Version](https://img.shields.io/badge/version-0.1.0-blue) ![Home Assistant](https://img.shields.io/badge/Home%20Assistant-Custom%20Integration-41BDF5) ![Status](https://img.shields.io/badge/status-experimental-orange)

Control your [Vitesy Eteria](https://vitesy.com/) air purifier directly from Home Assistant, with fan controls, operating presets and LED brightness controls.

## Features

| Feature | Status |
| --- | --- |
| Power on/off | Verified on physical device via MQTT |
| Standard mode | Verified on physical device via MQTT |
| Auto, Silence, Performance, Custom | Experimental |
| Fan speed | Experimental |
| Inner and outer LED brightness | Experimental |
| Connectivity status | Implemented |
| Cloud state refresh | Every 30 seconds |

Tested hardware: ET00AD01_C, firmware 1.1.11. Home Assistant runtime validation is in progress.

## Installation

1. Add this repository as a custom **Integration** in Home Assistant Marketplace (or HACS where applicable).
2. Download the integration and restart Home Assistant.
3. Open **Settings → Devices & services → Add integration**.
4. Search for **Vitesy Eteria Control** and enter your Vitesy account credentials.

For manual installation, copy `custom_components/vitesy_eteria_control` into your Home Assistant configuration directory's `custom_components` folder and restart.

## How it works

The integration uses aiovitesy and AWS IoT device shadows. Internet access and a Vitesy account are required. Power control updates both the operating mode and standby state.

Environmental sensors are not included in this initial version; an existing Vitesy sensor integration can be used alongside it.

## Support

Report bugs and feature requests in [GitHub Issues](https://github.com/hasanhuseynzade/vitesy-eteria-control/issues). Never include passwords, tokens or certificates in reports.

This is an independent community project, not affiliated with or endorsed by Vitesy or Home Assistant.
