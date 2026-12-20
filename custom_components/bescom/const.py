"""Constants and sensor definitions for the BESCOM Smart Meter integration."""
from __future__ import annotations

DOMAIN = "bescom"

CONF_KNO = "kno"
CONF_SCAN_MINUTES = "scan_minutes"

DEFAULT_SCAN_MINUTES = 5
MIN_SCAN_MINUTES = 1
MAX_SCAN_MINUTES = 1440

# Base URL of the BESCOM consumer portal (reverse-engineered from the official
# "BESCOM / Smart Meters" Android app). See README.
BASE_URL = "https://bescom-consumermobile.karnatakaoneami.com:8443/consumerportal/"
# 16-byte AES-128 key embedded in the app. ECB mode, PKCS7 padding, base64 out.
AES_KEY = b"STICBBENGALURU12"
HTTP_TIMEOUT = 30

# Dummy values BESCOM returns when a field does not apply to the account.
PLACEHOLDERS = {"", "null", "na", "none", "2147483647", "-2147483648"}

# Sensor catalogue.
#   key          : stable suffix for unique_id / entity
#   name         : friendly name
#   source       : which fetched payload the field comes from
#                  (dashboard | single | prevday | login)
#   field        : key within that payload
#   alt          : optional (source, field) fallback
#   unit         : unit_of_measurement (None for text sensors)
#   device_class : HA sensor device_class (None for text)
#   state_class  : HA sensor state_class (None for text)
#   icon         : mdi icon
SENSORS: list[dict] = [
    # --- Energy-dashboard sensors ----------------------------------------- #
    {
        "key": "energy_import", "name": "Energy Import", "source": "single",
        "field": "kwh", "alt": ("prevday", "import_reading"), "unit": "kWh",
        "device_class": "energy", "state_class": "total_increasing",
        "icon": "mdi:transmission-tower-export",
    },
    {
        "key": "energy_export", "name": "Energy Export", "source": "single",
        "field": "kwh_exp", "alt": ("prevday", "export_reading"), "unit": "kWh",
        "device_class": "energy", "state_class": "total_increasing",
        "icon": "mdi:transmission-tower-import",
    },
    {
        "key": "consumption_yesterday", "name": "Consumption Yesterday",
        "source": "prevday", "field": "import_consumption", "unit": "kWh",
        "device_class": "energy", "state_class": "total",
        "icon": "mdi:lightning-bolt",
    },
    # --- Per-poll usage (computed from the deltas between polls) ----------- #
    # source "derived": not read from a payload; filled in by the coordinator.
    {
        "key": "energy_import_interval", "name": "Import (Last Interval)",
        "source": "derived", "field": "energy_import_interval", "unit": "kWh",
        "device_class": "energy", "state_class": "measurement",
        "icon": "mdi:flash",
    },
    {
        "key": "energy_export_interval", "name": "Export (Last Interval)",
        "source": "derived", "field": "energy_export_interval", "unit": "kWh",
        "device_class": "energy", "state_class": "measurement",
        "icon": "mdi:flash-outline",
    },
    # --- Prepaid ----------------------------------------------------------- #
    {
        "key": "balance", "name": "Balance", "source": "dashboard",
        "field": "balance", "unit": "INR", "device_class": "monetary",
        "state_class": "total", "icon": "mdi:currency-inr",
    },
    {
        "key": "days_remaining", "name": "Estimated Days Remaining",
        "source": "dashboard", "field": "estdays", "unit": "d",
        "device_class": None, "state_class": "measurement",
        "icon": "mdi:calendar-clock",
    },
    # --- Electrical / diagnostics ----------------------------------------- #
    {
        "key": "voltage", "name": "Voltage", "source": "single",
        "field": "power_voltage", "unit": "V", "device_class": "voltage",
        "state_class": "measurement", "icon": "mdi:sine-wave",
    },
    {
        "key": "current", "name": "Current", "source": "single",
        "field": "phase_current", "unit": "A", "device_class": "current",
        "state_class": "measurement", "icon": "mdi:current-ac",
    },
    {
        "key": "max_demand", "name": "Max Demand", "source": "single",
        "field": "md_kw", "unit": "kW", "device_class": "power",
        "state_class": "measurement", "icon": "mdi:gauge",
    },
    {
        # Three-phase instantaneous power. BESCOM's field is named power_kw but
        # carries watts; negative means exporting.
        "key": "power", "name": "Power", "source": "single",
        "field": "three_phase_power_w", "unit": "W", "device_class": "power",
        "state_class": "measurement", "icon": "mdi:flash",
    },
    # Per-phase voltage / current (three-phase meters).
    *[
        {
            "key": f"{kind}_{p}", "name": f"{kind.title()} {p.upper()}",
            "source": "single", "field": f"{prefix}_{p}", "unit": unit,
            "device_class": kind, "state_class": "measurement", "icon": icon,
        }
        for kind, prefix, unit, icon in (
            ("voltage", "v", "V", "mdi:sine-wave"),
            ("current", "i", "A", "mdi:current-ac"),
        )
        for p in ("r", "y", "b")
    ],
    # --- Status (text) ----------------------------------------------------- #
    {
        "key": "meter_status", "name": "Meter Status", "source": "dashboard",
        "field": "meterStatus", "unit": None, "device_class": None,
        "state_class": None, "icon": "mdi:meter-electric",
    },
    {
        "key": "last_recharge", "name": "Last Recharge Date",
        "source": "dashboard", "field": "lastRechargeDate", "unit": None,
        "device_class": None, "state_class": None, "icon": "mdi:cash-refund",
    },
]
