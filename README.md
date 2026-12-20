# BESCOM Smart Meter — Home Assistant custom integration

A native Home Assistant integration for **BESCOM** smart meters. It signs in to
the BESCOM consumer portal (the same backend the official *BESCOM / Smart
Meters* app uses), polls your meter, and exposes sensors — including an energy
reading ready for the **Energy dashboard**. No MQTT or add-on required.

> Unofficial. Uses your own BESCOM credentials to read your own meter. Not
> affiliated with or endorsed by BESCOM.

## Features

- UI setup (no YAML): username, password, optional consumer number (KNO).
- Configurable poll interval (default **5 minutes**).
- Entities created only for the fields your meter actually returns.
- Works with single-phase and three-phase / net-metered meters.

### Sensors

| Sensor | Unit | For the Energy dashboard |
| --- | --- | --- |
| Energy Import | kWh | ✅ Grid consumption (`total_increasing`) |
| Energy Export | kWh | ✅ Return to grid (net metering) |
| Consumption Yesterday | kWh | |
| Import (Last Interval) | kWh | usage since the previous poll |
| Export (Last Interval) | kWh | export since the previous poll |
| Balance | INR | prepaid |
| Estimated Days Remaining | d | prepaid |
| Voltage / Current | V / A | |
| Max Demand | kW | |
| Power | W | three-phase instantaneous |
| Voltage R/Y/B, Current R/Y/B | V / A | three-phase |
| Meter Status, Last Recharge Date | — | text |

## Installation

### HACS (recommended)
1. HACS → ⋮ → **Custom repositories** → add this repo URL, category **Integration**.
2. Install **BESCOM Smart Meter**, then restart Home Assistant.
3. **Settings → Devices & Services → Add Integration → BESCOM Smart Meter**, and
   enter your credentials.

### Manual
Copy `custom_components/bescom` into your Home Assistant `config/custom_components/`
folder and restart, then add the integration from the UI.

## Energy dashboard

**Settings → Dashboards → Energy**:
- *Grid consumption* → `sensor.bescom_meter_<kno>_energy_import`
- *Return to grid* → `sensor.bescom_meter_<kno>_energy_export`

Graphs populate over an hour or two and count from when you add them.

## Changing the poll interval

**Settings → Devices & Services → BESCOM Smart Meter → Configure.** Smart-meter
data updates slowly on BESCOM's side, so there's little benefit below a few
minutes.

## Usage over time (per-interval, daily, monthly)

- **Import/Export (Last Interval)** sensors give the usage between each poll
  (e.g. every 5 minutes), computed from the cumulative readings. Home Assistant's
  recorder logs their history automatically — view it in the entity's History,
  or chart it with the History / Statistics cards.
- For **daily / weekly / monthly** totals, add a **Utility Meter** helper
  (*Settings → Devices & Services → Helpers → Create Helper → Utility Meter*),
  source = `sensor.bescom_meter_<kno>_energy_import`, and pick the cycle. It
  resets each period and is stored across restarts.
- The **Energy dashboard** already derives per-hour/day consumption from the
  `Energy Import` total on its own — you don't need extra sensors for it.

## How it works

- Login: `POST …/consumerportal/authenticate`, password encrypted as the app
  does (AES-128-ECB, PKCS7, base64). Returns a JWT.
- Data: `POST …/consumerportal/API/<endpoint>` with `Authorization: Bearer
  <jwt>` and `{"kno": "<consumer number>"}`. The token refreshes automatically.

## Disclaimer

Provided as-is. The BESCOM portal API is undocumented and may change at any time.
