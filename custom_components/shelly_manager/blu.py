"""AI-generated read-only BLU and Bluetooth receiver inventory."""
from datetime import datetime, timezone
from time import monotonic
from homeassistant.helpers import device_registry as dr, entity_registry as er, area_registry as ar
from .inventory import mac_key

def address(value):
    key = mac_key(value)
    return ":".join(key[i:i+2] for i in range(0,12,2)).upper() if key else None

def is_shelly(*values):
    return any("shelly" in str(v or "").lower() or str(v or "").upper().startswith(("SBBT","SBDW","SBMO","SBHT","SBBT","SBRC")) for v in values)

def receiver_row(scanner, source, registry):
    device = registry.async_get(getattr(scanner,"source_device_id",None)) if getattr(scanner,"source_device_id",None) else None
    if not device and address(source):
        key = mac_key(source)
        device = next((d for d in registry.devices.values() if any(mac_key(v)==key for t,v in d.connections if t in ("mac","bluetooth"))), None)
    name = (device.name_by_user or device.name) if device else None
    return {"source":str(source), "name":name or getattr(scanner,"name",None) or str(source),
            "device_id":device.id if device else None,
            "connectable":getattr(scanner,"connectable",None)}

def inventory(hass):
    """Read existing advertisements without registering another scanner."""
    from homeassistant.components import bluetooth
    registry = dr.async_get(hass)
    entities = er.async_get(hass)
    areas = ar.async_get(hass)
    registered = {e.entry_id:e for e in hass.config_entries.async_entries("bthome")}
    rows, gateways = {}, {}
    try:
        scanners = bluetooth.async_current_scanners(hass)
        ads = list(bluetooth.async_discovered_service_info(hass,connectable=False))
    except (KeyError, AttributeError, RuntimeError):
        scanners, ads = [], []
    for scanner in scanners:
        source = getattr(scanner,"source",None)
        if source:
            gateways[source] = receiver_row(scanner,source,registry)
    observed = {address(a.address):a for a in ads if address(a.address)}
    for d in registry.devices.values():
        ids = d.config_entries & registered.keys()
        if not ids:
            continue
        addr = next((a for t,v in d.connections if t in ("bluetooth","mac") and (a:=address(v))),None)
        if not addr:
            addr = next((a for t,v in d.identifiers if t=="bthome" and (a:=address(v))),None)
        if not addr:
            addr = next((a for i in ids if (a:=address(registered[i].unique_id or registered[i].data.get("address")))),None)
        ad = observed.get(addr)
        if not addr or not is_shelly(d.manufacturer,d.model,d.name,getattr(ad,"name",None)):
            continue
        area = areas.async_get_area(d.area_id) if d.area_id else None
        battery = None
        for entity in er.async_entries_for_device(entities,d.id):
            state = hass.states.get(entity.entity_id)
            if state and state.attributes.get("device_class") == "battery":
                try:
                    n=float(state.state)
                    if 0 <= n <= 100: battery=n
                except ValueError:
                    pass
        rows[addr] = dict(address=addr,name=d.name_by_user or d.name or addr,model=d.model,area=area.name if area else None,battery=battery,in_ha=True)
    for addr, ad in observed.items():
        if not is_shelly(ad.name) or not any(str(k).lower().startswith(("0000fcd2","fcd2","0000181c","181c")) for k in ad.service_data):
            continue
        rows.setdefault(addr,dict(address=addr,name=ad.name or addr,model="Shelly BLU",in_ha=False))
    for addr,row in rows.items():
        try:
            ad=bluetooth.async_last_service_info(hass,addr,connectable=False)
            routes=bluetooth.async_scanner_devices_by_address(hass,addr,connectable=False)
        except (KeyError,AttributeError,RuntimeError):
            ad,routes=None,[]
        receivers=[]
        for route in routes:
            scanner=route.scanner
            source=getattr(scanner,"source",None)
            if not source: continue
            gateway=gateways.get(source) or receiver_row(scanner,source,registry)
            gateways[source]=gateway
            rssi=getattr(route.advertisement,"rssi",None)
            receivers.append({"source":source,"name":gateway["name"],"rssi":rssi})
        receivers.sort(key=lambda r:r["rssi"] if isinstance(r["rssi"],(int,float)) else -999,reverse=True)
        source=getattr(ad,"source",None)
        selected=gateways.get(source)
        age=None
        if ad and isinstance(getattr(ad,"time",None),(int,float)):
            age=max(0,monotonic()-ad.time)
        row.update(receivers=receivers,receiver=selected["name"] if selected else source,
                   rssi=getattr(ad,"rssi",None),age_seconds=round(age) if age is not None else None,
                   observed=ad is not None)
    for source,gateway in gateways.items():
        gateway["devices"]=[{"name":r["name"],"address":r["address"],"rssi":next((p["rssi"] for p in r["receivers"] if p["source"]==source),None)}
                            for r in rows.values() if any(p["source"]==source for p in r["receivers"])]
    return {"devices":sorted(rows.values(),key=lambda r:r["name"].lower()),
            "gateways":sorted(gateways.values(),key=lambda r:str(r["name"]).lower())}
