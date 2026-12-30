"""RFC 5424 Syslog, CEF, and LEEF log parsing adapter."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
from typing import Any, Mapping

from ingestion.base_adapter import BaseAdapter
from normalization.field_mapper import FieldMappingConfig, load_mapping_config

# RFC 5424: <PRI>VERSION TIMESTAMP HOSTNAME APP-NAME PROCID MSGID STRUCTURED-DATA [MSG]
_RFC5424_RE = re.compile(
    r"^<(?P<pri>\d{1,3})>(?P<version>\d+)\s+"
    r"(?P<timestamp>\S+)\s+"
    r"(?P<hostname>\S+)\s+"
    r"(?P<app_name>\S+)\s+"
    r"(?P<procid>\S+)\s+"
    r"(?P<msgid>\S+)\s+"
    r"(?P<sd>-|\[.*?\])\s*"
    r"(?P<msg>.*)$"
)

# CEF:Version|Device Vendor|Device Product|Device Version|Signature ID|Name|Severity|Extension
_CEF_RE = re.compile(
    r"(?:^.*?)(CEF:(?P<cef_ver>\d+)\|"
    r"(?P<vendor>[^|]*)\|(?P<product>[^|]*)\|(?P<dev_ver>[^|]*)\|"
    r"(?P<sig_id>[^|]*)\|(?P<name>[^|]*)\|(?P<severity>[^|]*)\|(?P<ext>.*))$"
)

# LEEF:Version|Vendor|Product|Version|EventID|Attributes
_LEEF_RE = re.compile(
    r"(?:^.*?)(LEEF:(?P<leef_ver>[^|]+)\|"
    r"(?P<vendor>[^|]*)\|(?P<product>[^|]*)\|(?P<dev_ver>[^|]*)\|"
    r"(?P<event_id>[^|]*)\|(?P<ext>.*))$"
)

# Key=Value pairs in CEF extensions (handles spaces inside values until next key=)
_CEF_KV_RE = re.compile(r"([A-Za-z0-9_.-]+)=((?:\\=|[^=])*?)(?=\s+[A-Za-z0-9_.-]+=|$)")

# Extract optional src/dst IPs in free-form syslog messages
_SRC_IP_RE = re.compile(r"\b(?:src|src_ip|source_ip|from)[=:\s]+([0-9a-fA-F:.]{7,45})\b", re.IGNORECASE)
_DST_IP_RE = re.compile(r"\b(?:dst|dst_ip|dest_ip|destination_ip|to)[=:\s]+([0-9a-fA-F:.]{7,45})\b", re.IGNORECASE)
_ISO_PREFIX_RE = re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2}))")

# RFC 5424 severity code (PRI % 8) -> canonical severity
_SYSLOG_SEV_MAP: dict[int, str] = {
    0: "Critical",  # Emergency
    1: "Critical",  # Alert
    2: "Critical",  # Critical
    3: "High",      # Error
    4: "Medium",    # Warning
    5: "Low",       # Notice
    6: "Low",       # Informational (operational)
    7: "Info",      # Debug
}

DEFAULT_SYSLOG_MAPPING = FieldMappingConfig(
    source_name="Syslog",
    severity_scale="auto",
    field_map={
        "event_id": "event_id",
        "source": "source",
        "event_type": "event_type",
        "severity": "severity",
        "source_ip": "source_ip",
        "destination_ip": "destination_ip",
        "timestamp": "timestamp",
        "asset": "asset",
        "description": "description",
        "risk_score": "risk_score",
        "status": "status",
        "owner": "owner",
    },
)


def _parse_cef_extensions(ext: str) -> dict[str, str]:
    pairs: dict[str, str] = {}
    for match in _CEF_KV_RE.finditer(ext.strip()):
        key = match.group(1).strip()
        val = match.group(2).strip().replace(r"\=", "=")
        pairs[key] = val
    return pairs


def _parse_leef_extensions(ext: str) -> dict[str, str]:
    pairs: dict[str, str] = {}
    delimiter = "\t" if "\t" in ext else " "
    for token in ext.strip().split(delimiter):
        if "=" in token:
            key, val = token.split("=", 1)
            pairs[key.strip()] = val.strip()
    return pairs


def _stable_id(prefix: str, line: str) -> str:
    digest = hashlib.sha256(line.encode("utf-8")).hexdigest()[:10].upper()
    return f"{prefix}-{digest}"


def parse_syslog_line(line: str) -> dict[str, Any]:
    """Parse a single CEF, LEEF, or RFC 5424 syslog line into a raw event dict."""
    text = line.strip()

    # Check if prefixed by RFC 5424 header to borrow timestamp/hostname
    rfc_match = _RFC5424_RE.match(text)
    header_ts = rfc_match.group("timestamp") if rfc_match else None
    header_host = rfc_match.group("hostname") if rfc_match else None

    # 1. CEF
    cef_match = _CEF_RE.match(text)
    if cef_match:
        ext = _parse_cef_extensions(cef_match.group("ext"))
        ts = ext.get("rt") or ext.get("end") or ext.get("start") or header_ts
        if not ts:
            iso_m = _ISO_PREFIX_RE.search(text)
            ts = iso_m.group(1) if iso_m else None
        vendor = cef_match.group("vendor").strip()
        product = cef_match.group("product").strip()
        sig_id = cef_match.group("sig_id").strip() or _stable_id("CEF", text)
        name = cef_match.group("name").strip()
        return {
            "event_id": sig_id,
            "source": f"{vendor} {product}".strip() or "CEF",
            "event_type": name or "CEF Event",
            "severity": cef_match.group("severity").strip(),
            "source_ip": ext.get("src"),
            "destination_ip": ext.get("dst"),
            "timestamp": ts,
            "asset": ext.get("dhost") or ext.get("shost") or ext.get("dvchost") or header_host or "Unknown Host",
            "description": ext.get("msg") or name or text,
            "owner": ext.get("duser") or ext.get("suser"),
        }

    # 2. LEEF
    leef_match = _LEEF_RE.match(text)
    if leef_match:
        ext = _parse_leef_extensions(leef_match.group("ext"))
        ts = ext.get("devTime") or header_ts
        if not ts:
            iso_m = _ISO_PREFIX_RE.search(text)
            ts = iso_m.group(1) if iso_m else None
        vendor = leef_match.group("vendor").strip()
        product = leef_match.group("product").strip()
        ev_id = leef_match.group("event_id").strip() or _stable_id("LEEF", text)
        return {
            "event_id": ev_id,
            "source": f"{vendor} {product}".strip() or "LEEF",
            "event_type": ext.get("cat") or ev_id,
            "severity": ext.get("sev") or "Medium",
            "source_ip": ext.get("src"),
            "destination_ip": ext.get("dst"),
            "timestamp": ts,
            "asset": ext.get("identHostName") or ext.get("dstHost") or header_host or "Unknown Host",
            "description": ext.get("msg") or f"{product} {ev_id}".strip(),
            "owner": ext.get("usrName"),
        }

    # 3. RFC 5424 Syslog
    if rfc_match:
        pri = int(rfc_match.group("pri"))
        sev = _SYSLOG_SEV_MAP.get(pri % 8, "Info")
        msg = rfc_match.group("msg").strip()
        msgid = rfc_match.group("msgid").strip()
        app_name = rfc_match.group("app_name").strip()
        src_m = _SRC_IP_RE.search(msg)
        dst_m = _DST_IP_RE.search(msg)
        return {
            "event_id": _stable_id("SYS", text) if msgid == "-" else msgid,
            "source": "Syslog" if app_name == "-" else app_name,
            "event_type": "Syslog Event" if app_name == "-" else app_name,
            "severity": sev,
            "source_ip": src_m.group(1) if src_m else None,
            "destination_ip": dst_m.group(1) if dst_m else None,
            "timestamp": None if header_ts == "-" else header_ts,
            "asset": "Unknown Host" if header_host == "-" else header_host,
            "description": msg or text,
        }

    # Unparseable line -> return malformed dict so validator quarantines it
    return {"_raw_line": text, "_parse_error": "Unrecognized syslog/CEF/LEEF format"}


class SyslogAdapter(BaseAdapter):
    """Loads RFC 5424 syslog, CEF, and LEEF log files line-by-line."""

    def __init__(
        self,
        path: Path | str,
        *,
        mapping_config: FieldMappingConfig | Mapping[str, Any] | Path | str | None = None,
        source_name: str | None = None,
    ) -> None:
        self.path = Path(path)
        if mapping_config is None:
            self._config = DEFAULT_SYSLOG_MAPPING
        elif isinstance(mapping_config, FieldMappingConfig):
            self._config = mapping_config
        else:
            self._config = load_mapping_config(mapping_config)
        self.source_name = source_name or self._config.source_name

    def get_mapping_config(self) -> FieldMappingConfig:
        return self._config

    def load(self) -> list[dict[str, Any]]:
        lines = self.path.read_text(encoding="utf-8").splitlines()
        return [parse_syslog_line(line) for line in lines if line.strip()]
