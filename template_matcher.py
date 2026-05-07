from __future__ import annotations

import difflib
import re
from dataclasses import dataclass
from typing import Any, Iterable


@dataclass(frozen=True)
class NormalizedDevice:
    device_id: str
    vendor: str
    model: str
    snmp_sysdescr: str
    redfish_manufacturer: str
    redfish_model: str


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip()).lower()


def _first_nonempty(*values: str) -> str:
    for value in values:
        value = (value or "").strip()
        if value:
            return value
    return ""


def normalize_device(device: dict[str, Any]) -> NormalizedDevice:
    redfish = device.get("redfish") or {}
    snmp = device.get("snmp") or {}

    redfish_manufacturer = str(redfish.get("manufacturer") or "").strip()
    redfish_model = str(redfish.get("model") or "").strip()
    snmp_sysdescr = str(snmp.get("sysDescr") or "").strip()

    vendor = _first_nonempty(redfish_manufacturer, device.get("vendor", ""))
    model = _first_nonempty(redfish_model, device.get("model", ""))

    if not vendor:
        if "cisco" in _norm(snmp_sysdescr):
            vendor = "Cisco"
        elif "dell" in _norm(snmp_sysdescr):
            vendor = "Dell"
        elif "raritan" in _norm(snmp_sysdescr):
            vendor = "Raritan"
        elif "apc" in _norm(snmp_sysdescr) or "schneider" in _norm(snmp_sysdescr):
            vendor = "APC"

    if not model:
        sd = snmp_sysdescr
        extracted = ""
        if "nexus" in _norm(sd):
            match = re.search(r"\bC\d{4,5}[A-Z]{0,4}[A-Z0-9-]*\b", sd)
            extracted = match.group(0) if match else ""
            if not extracted:
                match = re.search(r"\bNexus\s*9000\s+(C?[A-Za-z0-9-]+)\b", sd, flags=re.IGNORECASE)
                extracted = match.group(1) if match else ""
        elif "raritan" in _norm(sd):
            match = re.search(r"\bPX\d[-A-Za-z0-9]+\b", sd, flags=re.IGNORECASE)
            extracted = match.group(0) if match else ""
        elif "smart-ups" in _norm(sd):
            match = re.search(r"\bSmart-UPS\s*\d+\b", sd, flags=re.IGNORECASE)
            extracted = match.group(0) if match else ""
        elif "poweredge" in _norm(sd):
            match = re.search(r"\bPowerEdge\s+[A-Za-z0-9-]+\b", sd, flags=re.IGNORECASE)
            extracted = match.group(0) if match else ""

        model = extracted.strip() or device.get("hostname", "").strip() or "?"

    return NormalizedDevice(
        device_id=str(device.get("id") or device.get("hostname") or "unknown").strip(),
        vendor=vendor or "Unknown",
        model=model or "?",
        snmp_sysdescr=snmp_sysdescr,
        redfish_manufacturer=redfish_manufacturer,
        redfish_model=redfish_model,
    )


def _score_template(device: NormalizedDevice, template: dict[str, Any]) -> float:
    vendor_ok = _norm(device.vendor) == _norm(str(template.get("vendor") or ""))
    if not vendor_ok:
        return 0.0

    model_pattern = str(template.get("model_pattern") or "").strip()
    if model_pattern:
        try:
            if re.search(model_pattern, device.model, flags=re.IGNORECASE):
                return 0.92
        except re.error:
            pass

    candidates = [
        f"{device.vendor} {device.model}",
        device.snmp_sysdescr,
        device.redfish_model,
    ]
    haystack = _norm(" ".join([c for c in candidates if c]))
    needle = _norm(str(template.get("display_name") or template.get("id") or ""))
    if not haystack or not needle:
        return 0.1

    return difflib.SequenceMatcher(a=haystack, b=needle).ratio()


def _best_template(device: NormalizedDevice, templates: Iterable[dict[str, Any]]) -> tuple[str, float]:
    best_id = "unknown"
    best_score = 0.0
    for template in templates:
        score = _score_template(device, template)
        if score > best_score:
            best_score = score
            best_id = str(template.get("id") or "unknown")
    if best_score <= 0.0:
        return ("unknown", 0.22)
    return (best_id, float(min(best_score, 0.99)))


def match_templates(
    *,
    templates: list[dict[str, Any]],
    devices: list[dict[str, Any]],
    review_threshold: float = 0.70,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for device in devices:
        normalized = normalize_device(device)
        template_id, confidence = _best_template(normalized, templates)
        results.append(
            {
                "device_id": normalized.device_id,
                "vendor": normalized.vendor,
                "model": normalized.model,
                "matched_template_id": template_id,
                "confidence": confidence,
                "needs_review": confidence < review_threshold,
            }
        )
    return results
