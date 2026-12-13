"""AI-generated inventory helpers."""
import ipaddress
import re

def mac_key(value):
    if not isinstance(value, str):
        return None
    value = re.sub(r"[:.\-]", "", value).lower()
    return value if re.fullmatch(r"[0-9a-f]{12}", value) else None

def local_ip(value):
    try:
        ip = ipaddress.IPv4Address(value)
        return str(ip) if any(ip in ipaddress.IPv4Network(n) for n in
            ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")) else None
    except (ValueError, TypeError):
        return None

def scan_ips(raw):
    networks = [ipaddress.IPv4Network(n.strip(), strict=True) for n in raw.split(",") if n.strip()]
    if sum(n.num_addresses for n in networks) > 1024:
        raise ValueError("Too many addresses")
    if any(not local_ip(str(n.network_address)) or not local_ip(str(n.broadcast_address)) for n in networks):
        raise ValueError("Only RFC1918 networks are allowed")
    return sorted({str(ip) for n in networks for ip in n.hosts()})

def shelly_identity(data):
    if not isinstance(data, dict):
        return None
    mac = mac_key(data.get("mac"))
    model = data.get("model") or data.get("type")
    if not mac or not isinstance(model, str):
        return None
    if not ((isinstance(data.get("id"), str) and data["id"].lower().startswith("shelly")) or
            (isinstance(data.get("type"), str) and data["type"].startswith("SH") and "fw" in data)):
        return None
    return {"mac": mac, "model": model, "firmware": data.get("ver") or data.get("fw"), "generation": data.get("gen", 1)}
