"""AI-generated optional adapter for HA's existing UniFi session."""
from .inventory import mac_key, local_ip
from collections.abc import Mapping

def client_field(client, *names):
    for name in names:
        value = getattr(client, name, None)
        if value is not None and not callable(value):
            return value
        for attr in ('raw', '_raw', 'data', '_data'):
            raw = getattr(client, attr, None)
            if isinstance(raw, Mapping) and raw.get(name) is not None:
                return raw[name]
    return None

def radio_signal(client):
    for key in ('signal', 'rssi'):
        value = client_field(client, key)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and -120 <= value < 0:
            return value
    return None

def reservation(client):
    enabled = client_field(client, 'use_fixedip', 'use_fixed_ip')
    fixed = local_ip(client_field(client, 'fixed_ip'))
    return (enabled if isinstance(enabled, bool) else None, fixed if enabled is True else None)


def cached_clients(hass):
    """Read cached client objects; do not create entities or make controller calls."""
    result = {}
    for entry in hass.config_entries.async_entries("unifi"):
        hub = getattr(entry, "runtime_data", None)
        if not hub or not getattr(hub, "available", False):
            continue
        try:
            from homeassistant.components.unifi.device_tracker import async_client_is_connected_fn
            clients = hub.api.clients
            for c in clients.values():
                try:
                    key = c.mac
                    mac = mac_key(c.mac)
                    if not mac:
                        continue
                    online = async_client_is_connected_fn(hub, key)
                    ap = getattr(c, "access_point_mac", None)
                    ap_name = None
                    if ap:
                        try:
                            ap_name = hub.api.devices[ap].name
                        except (KeyError, AttributeError, TypeError):
                            pass
                    name = getattr(c,"name",None) or getattr(c,"hostname",None)
                    reserved, fixed = reservation(c)
                    result[mac] = dict(wired=getattr(c,"is_wired",None), reserved=reserved, fixed_ip=fixed, ip=local_ip(c.ip), online=online, ap=ap, ap_name=ap_name,
                        name=name, hint=" ".join(str(getattr(c,k,"") or "") for k in ("name","hostname","oui")),
                        ssid=getattr(c,"essid",None), rssi=radio_signal(c) if online else None,
                        vlan=client_field(c,"vlan"))
                except (AttributeError, KeyError, TypeError, ValueError):
                    continue
        except (ImportError, AttributeError, TypeError):
            continue
    return result
