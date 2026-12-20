"""Synchronous BESCOM consumer-portal client.

Reverse-engineered from the official BESCOM / Smart Meters Android app
(consumerapp.bsmart.bcits.BESCOMcis). All methods are blocking; call them from
Home Assistant via hass.async_add_executor_job.
"""
from __future__ import annotations

import base64
import logging

import requests
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.padding import PKCS7

from .const import AES_KEY, BASE_URL, HTTP_TIMEOUT, PLACEHOLDERS

_LOGGER = logging.getLogger(__name__)


class BescomAuthError(Exception):
    """Login failed (bad username/password, or no token returned)."""


class BescomApiError(Exception):
    """A data request failed."""


def encrypt_password(plain: str) -> str:
    """AES-128-ECB / PKCS7, base64 — matches the app's encryptPassword()."""
    padder = PKCS7(algorithms.AES.block_size).padder()
    data = padder.update(plain.encode("utf-8")) + padder.finalize()
    cipher = Cipher(algorithms.AES(AES_KEY), modes.ECB())
    enc = cipher.encryptor()
    return base64.b64encode(enc.update(data) + enc.finalize()).decode("ascii")


def is_placeholder(value) -> bool:
    """True for the dummy values BESCOM sends when a field does not apply."""
    return str(value).strip().lower() in PLACEHOLDERS


def _normalize_three_phase(data: dict) -> dict:
    """Map three-phase field names onto the ones the sensors use.

    On three-phase meters `maxkwh` is the cumulative import register (it pairs
    with `kwh_exp`); there is no plain `kwh` field. BESCOM's `power_kw` actually
    carries watts.
    """
    out = dict(data)
    if out.get("kwh") in (None, "") and out.get("maxkwh") not in (None, ""):
        out["kwh"] = out["maxkwh"]
    if out.get("power_kw") not in (None, ""):
        out["three_phase_power_w"] = out["power_kw"]
    return out


class BescomApi:
    """Blocking client for one BESCOM account."""

    def __init__(self, username: str, password: str) -> None:
        self._username = username
        self._password = password
        self.jwt: str | None = None
        self.login_payload: dict = {}
        self._session = requests.Session()
        self._session.headers.update({"Content-Type": "application/json"})

    # -- auth -------------------------------------------------------------- #
    def login(self) -> dict:
        body = {
            "username": self._username,
            "password": encrypt_password(self._password),
            "fcmtoken": "",
        }
        try:
            resp = self._session.post(
                BASE_URL + "authenticate", json=body, timeout=HTTP_TIMEOUT
            )
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as exc:
            raise BescomAuthError(f"Connection error during login: {exc}") from exc
        except ValueError as exc:
            raise BescomAuthError("Login response was not valid JSON") from exc

        token = (
            data.get("jwt")
            or data.get("jwtToken")
            or (data.get("data") or {}).get("jwt")
            or (data.get("data") or {}).get("jwtToken")
        )
        if not token:
            raise BescomAuthError(
                "Login failed - check username/password "
                f"(response keys: {list(data.keys())})"
            )
        self.jwt = token
        self.login_payload = (
            data.get("data") if isinstance(data.get("data"), dict) else data
        )
        return self.login_payload

    # -- requests ---------------------------------------------------------- #
    def _post(self, endpoint: str, body: dict):
        if not self.jwt:
            self.login()
        url = BASE_URL + "API/" + endpoint
        headers = {"Authorization": f"Bearer {self.jwt}"}
        try:
            resp = self._session.post(url, json=body, headers=headers, timeout=HTTP_TIMEOUT)
            if resp.status_code in (401, 403):
                _LOGGER.debug("Token expired, re-authenticating")
                self.login()
                headers = {"Authorization": f"Bearer {self.jwt}"}
                resp = self._session.post(url, json=body, headers=headers, timeout=HTTP_TIMEOUT)
            resp.raise_for_status()
        except requests.RequestException as exc:
            raise BescomApiError(f"{endpoint} failed: {exc}") from exc
        try:
            data = resp.json()
        except ValueError:
            return {}
        if isinstance(data, dict) and isinstance(data.get("data"), (dict, list)):
            return data["data"]
        return data

    @staticmethod
    def _first(payload):
        if isinstance(payload, list):
            return payload[-1] if payload else {}
        return payload or {}

    # -- high-level -------------------------------------------------------- #
    def resolve_knos(self, configured: str | None) -> list[str]:
        """Consumer numbers: the configured ones, else those from login."""
        if configured:
            return [
                k.strip()
                for k in configured.replace(";", ",").split(",")
                if k.strip()
            ]
        payload = self.login_payload or {}
        kno_list = payload.get("knoList") or payload.get("kno")
        if isinstance(kno_list, list):
            knos = [
                str(k.get("kno", k)) if isinstance(k, dict) else str(k)
                for k in kno_list
            ]
            if knos:
                return knos
        if payload.get("kno"):
            return [str(payload["kno"])]
        return []

    def fetch_kno(self, kno: str) -> dict:
        """Return the merged source payloads for one consumer number."""
        sources: dict = {"login": self.login_payload or {}}

        try:
            sources["dashboard"] = self._first(self._post("getDashboardDataByKno", {"kno": kno}))
        except BescomApiError as exc:
            _LOGGER.warning("dashboard fetch failed for %s: %s", kno, exc)
            sources["dashboard"] = {}

        try:
            sp = self._first(self._post("getDigitalSinglePhaseMeterData", {"kno": kno}))
        except BescomApiError as exc:
            _LOGGER.warning("single-phase fetch failed for %s: %s", kno, exc)
            sp = {}
        if not sp or sp.get("kwh") in (None, ""):
            try:
                tp = self._first(self._post("getDigital3PhaseMeterData", {"kno": kno}))
                if tp:
                    sp = {
                        **_normalize_three_phase(tp),
                        **{k: v for k, v in sp.items() if v not in (None, "")},
                    }
            except BescomApiError as exc:
                _LOGGER.debug("three-phase fetch failed for %s: %s", kno, exc)
        sources["single"] = sp

        try:
            sources["prevday"] = self._first(self._post("getPreviouDayConsumption", {"kno": kno}))
        except BescomApiError as exc:
            _LOGGER.warning("previous-day fetch failed for %s: %s", kno, exc)
            sources["prevday"] = {}

        return sources
