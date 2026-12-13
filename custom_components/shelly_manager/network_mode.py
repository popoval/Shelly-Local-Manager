"""AI-generated read-only network configuration selection."""
def select_ip_mode(config, generation, ip, ssid=None, wired=None):
    if not isinstance(config, dict):
        return None
    if generation == 1 or wired is True:
        mode = config.get("ipv4_method" if generation == 1 else "ipv4mode")
        return mode if mode in ("dhcp", "static") else None
    profiles = [p for p in (config.get("sta"), config.get("sta1")) if isinstance(p, dict) and p.get("enable") is True]
    matching = [p for p in profiles if p.get("ip") == ip and p.get("ipv4mode") == "static"]
    if not matching and ssid:
        matching = [p for p in profiles if p.get("ssid") == ssid]
    if not matching and len(profiles) == 1:
        matching = profiles
    modes = {p.get("ipv4mode") for p in matching}
    return next(iter(modes)) if len(modes) == 1 and modes <= {"dhcp", "static"} else None
