"""AI-generated admin operations; only explicit, allowlisted changes."""
import asyncio
import json
from datetime import datetime, timezone
from time import monotonic
from collections.abc import Mapping
from aiohttp import ClientError, ClientTimeout
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from .inventory import local_ip, mac_key, shelly_identity

ACTIONS = {"cloud_off", "cloud_on", "proxy_passive", "firmware"}
MAX_BATCH = 30

def boolean(value):
    return value if isinstance(value, bool) else None

async def read_json(session, ip, path, payload=None):
    kwargs = dict(allow_redirects=False, timeout=ClientTimeout(total=8))
    if payload is None:
        req = session.get(f"http://{ip}{path}", **kwargs)
    else:
        req = session.post(f"http://{ip}{path}", json=payload, **kwargs)
    async with req as response:
        if response.status != 200:
            raise ValueError("HTTP "+str(response.status))
        raw = bytearray()
        async for chunk in response.content.iter_chunked(4096):
            raw.extend(chunk)
            if len(raw)>65536:
                raise ValueError("Response too large")
        data = json.loads(raw)
        if not isinstance(data,dict) or "error" in data:
            raise ValueError("Invalid API response")
        return data

def failure_reason(exc):
    """Return bounded diagnostic codes, never raw response bodies or credentials."""
    if isinstance(exc, TimeoutError):
        return "timeout"
    if isinstance(exc, ClientError):
        return "connection"
    message = str(exc)
    if message in ("Device is not eligible; refresh administration","Cloud setting not eligible","Cloud setting changed or unknown; refresh","Firmware offer changed; confirm again","Firmware audit changed; confirm again","Device cooling down; try again later"):
        return message
    if message == "HTTP 429":
        return "rate_limited"
    if message in ("HTTP 401", "HTTP 403"):
        return "authentication"
    if message in ("HTTP 404", "HTTP 405", "HTTP 501"):
        return "endpoint"
    if message.startswith("HTTP ") and message[5:].isdigit():
        return message
    if message == "Device address not verified":
        return "unverified"
    if message == "Device identity changed":
        return "identity"
    return "invalid_response"

def linked(hass, mac):
    entries = {e.entry_id:e for e in hass.config_entries.async_entries("shelly")}
    registry = dr.async_get(hass)
    entities = er.async_get(hass)
    for d in registry.devices.values():
        ids = d.config_entries & entries.keys()
        if ids and any(t=="mac" and mac_key(v)==mac for t,v in d.connections):
            entry=entries[sorted(ids)[0]]
            updates=[]
            for e in er.async_entries_for_device(entities,d.id):
                if e.platform=="shelly" and e.domain=="update" and not e.disabled_by:
                    state=hass.states.get(e.entity_id)
                    if state and state.attributes.get("device_class")=="firmware":
                        a=state.attributes
                        updates.append(dict(entity_id=e.entity_id,installed=a.get("installed_version"),latest=a.get("latest_version"),
                                            known=state.state in ("on","off"),available=state.state=="on",busy=bool(a.get("in_progress")),title=a.get("title"),supported=bool(a.get("supported_features",0)&1),specific_version=bool(a.get("supported_features",0)&2)))
            return entry,updates
    return None,[]

def proxy_mode(entry):
    if not entry or entry.data.get("sleep_period"):
        return None
    runtime=getattr(entry,"runtime_data",None)
    if not runtime or getattr(runtime,"rpc_supports_scripts",None) is not True or getattr(runtime,"rpc_zigbee_firmware",True):
        return None
    return str(entry.options.get("ble_scanner_mode","disabled"))

async def verified(session,row):
    ip=local_ip(row.get("verified_ip"))
    if not ip:
        raise ValueError("Device address not verified")
    info=shelly_identity(await read_json(session,ip,"/shelly"))
    if not info or info["mac"]!=row["mac"]:
        raise ValueError("Device identity changed")
    return ip,info

def config_flags(data, gen, firmware):
    """Only extract non-secret settings; never retain or return full config."""
    def section(obj, key):
        value = obj.get(key) if isinstance(obj, Mapping) else None
        return value if isinstance(value, Mapping) else {}
    cloud = section(data, "cloud")
    ap = section(data, "wifi_ap") if gen == 1 else section(section(data, "wifi"), "ap")
    ble = section(data, "ble")
    key = "enabled" if gen == 1 else "enable"
    flags = {"cloud": boolean(cloud.get(key)), "ap": boolean(ap.get(key)), "ble": boolean(ble.get("enable"))}
    reasons = {k:"missing_field" for k,v in flags.items() if v is None}
    if gen == 1:
        reasons["ble"] = "gen1"
    elif flags["ble"] is None and ble and str(firmware or "").split(".")[0].isdigit() and int(str(firmware).split(".")[0]) >= 2:
        reasons["ble"] = "automatic_ble"
    return flags, reasons

def cached_ha_flags(entry, row):
    """Best-effort read-only access to HA's existing configuration cache."""
    try:
        runtime = entry.runtime_data
        coordinator = runtime.rpc
        if not coordinator.connected or row.get("ha_online") is not True:
            return None
        data = coordinator.device.config
        if not isinstance(data, Mapping):
            return None
        return config_flags(data, 2, row.get("firmware"))
    except Exception:
        # HA internal APIs can change; no credentials or errors are exposed.
        return None

def update_metadata(hass, out, row):
    entry, updates = linked(hass, row["mac"])
    out.update(proxy=proxy_mode(entry), updates=updates, reserved=row.get("reserved"), rssi=row.get("rssi"))
    reasons = out["reasons"]
    for field in ("proxy","updates","reserved"):
        reasons.pop(field, None)
    if out["proxy"] is None:
        reasons["proxy"]="proxy_unconfirmed" if entry else "no_ha_entry"
    if not updates or any(not u["known"] or not u["installed"] or not u["latest"] for u in updates):
        reasons["updates"]="no_update_entity" if not updates else "update_unavailable"
    if out["reserved"] is None:
        reasons["reserved"]="no_reservation_data"
    return entry

def cached_metadata(hass, rows, previous):
    by_mac = {r["mac"]:r for r in rows}
    result = []
    for old in previous:
        row = by_mac.get(old["mac"])
        if not row:
            continue
        out = {**old, "reasons":dict(old["reasons"])}
        if row.get("ip") != out.get("ip"):
            out.update(ip=row.get("ip"), cloud=None, ap=None, ble=None, reachable=False, source=None)
            out["reasons"].update({k:"unverified" for k in ("cloud","ap","ble")})
        update_metadata(hass, out, row)
        result.append(out)
    return result

async def inspect(hass, rows, cooldown):
    session=async_get_clientsession(hass)
    sem=asyncio.Semaphore(3)
    async def one(row):
        out=dict(mac=row["mac"],name=row.get("name"),ip=row.get("ip"),cloud=None,ap=None,ble=None, reachable=False,reasons={},source=None)
        entry=update_metadata(hass,out,row)
        reasons=out["reasons"]
        ip=local_ip(row.get("verified_ip"))
        async with sem:
            failure = None
            if ip and cooldown.get(ip,0)>monotonic():
                failure = "cooldown"
            else:
                try:
                    ip,info=await verified(session,row)
                    out["reachable"]=True
                    gen=info["generation"]
                    # One config request, rather than three separate requests.
                    data=await read_json(session,ip,"/settings" if gen==1 else "/rpc/Shelly.GetConfig")
                    flags, errors=config_flags(data,gen,info.get("firmware"))
                    out.update(flags,source="device")
                    reasons.update(errors)
                except (ClientError,TimeoutError,ValueError,TypeError) as exc:
                    failure=failure_reason(exc)
                    if ip and failure in ("rate_limited","timeout","authentication","connection"):
                        cooldown[ip]=monotonic()+(300 if failure in ("rate_limited","authentication") else 60)
                finally:
                    await asyncio.sleep(0.25)
            if failure:
                reasons.update({k:failure for k in ("cloud","ap","ble")})
                cached=cached_ha_flags(entry,row)
                if cached:
                    flags, errors=cached
                    out.update(flags,source="ha_cache")
                    for k,v in flags.items():
                        if v is not None:
                            reasons.pop(k,None)
                    reasons.update({k:v for k,v in errors.items() if v=="automatic_ble"})
                    out["cache_reason"]=failure
        out["checked_at"]=datetime.now(timezone.utc).isoformat()
        return out
    return await asyncio.gather(*(one(r) for r in rows))

async def execute(hass, inventory, action, macs, versions=None):
    if action not in ACTIONS or not 1<=len(macs)<=MAX_BATCH or len(set(macs))!=len(macs):
        raise ValueError("Invalid batch")
    if any(mac_key(mac)!=mac for mac in macs):
        raise ValueError("Invalid MAC address")
    versions=versions or {}
    if action=="firmware" and (set(versions)!=set(macs) or any(not isinstance(v,str) or not 1<=len(v)<=128 for v in versions.values())):
        raise ValueError("Firmware versions must be confirmed")
    session=async_get_clientsession(hass)
    results=[]
    for mac in macs:
        row=next((r for r in inventory.snapshot if r["mac"]==mac),None)
        item={"mac":mac,"name":row.get("name",mac) if row else mac,"status":"failed"}
        try:
            if not row:
                raise ValueError("Unknown device")
            if inventory.cooldown.get(row.get("verified_ip"),0)>monotonic():
                raise ValueError("Device cooling down; try again later")
            audited=next((r for r in inventory.admin_rows if r["mac"]==mac),None)
            if not audited or not audited.get("reachable") or audited.get("ip")!=row.get("ip") or row.get("ip")!=row.get("verified_ip"):
                raise ValueError("Device is not eligible; refresh administration")
            ip,info=await verified(session,row)
            entry,updates=linked(hass,mac)
            if action in ("cloud_off","cloud_on"):
                target=action=="cloud_on"
                if audited.get("source")!="device" or audited.get("cloud") is not (not target):
                    raise ValueError("Cloud setting not eligible")
                path="/settings/cloud" if info["generation"]==1 else "/rpc/Cloud.GetConfig"
                key="enabled" if info["generation"]==1 else "enable"
                current=boolean((await read_json(session,ip,path)).get(key))
                if current is not (not target):
                    raise ValueError("Cloud setting changed or unknown; refresh")
                if info["generation"]==1:
                    await read_json(session,ip,"/settings/cloud?enabled="+str(target).lower())
                    actual=boolean((await read_json(session,ip,"/settings/cloud")).get("enabled"))
                else:
                    await read_json(session,ip,"/rpc/Cloud.SetConfig",{"config":{"enable":target}})
                    actual=boolean((await read_json(session,ip,"/rpc/Cloud.GetConfig")).get("enable"))
                if actual is not target:
                    raise ValueError("Cloud configuration not verified")
                item.update(status="verified")
            elif action=="proxy_passive":
                mode=proxy_mode(entry)
                if audited.get("proxy")!="disabled":
                    raise ValueError("Proxy not eligible; refresh administration")
                if mode is None:
                    raise ValueError("Proxy support not confirmed")
                if mode!="disabled":
                    item.update(status="skipped",detail="Proxy already configured")
                else:
                    # Existing HA integration handles scanner setup and any BLE configuration.
                    hass.config_entries.async_update_entry(entry,options={**entry.options,"ble_scanner_mode":"passive"})
                    item.update(status="requested",detail="HA option saved; verify receiver after reload")
            else:
                eligible=[u for u in updates if u["available"] and u["supported"] and not u["busy"] and u["latest"]]
                if len(eligible)!=1:
                    raise ValueError("Exactly one eligible firmware update required")
                u=eligible[0]
                if u["latest"]!=versions[mac]:
                    raise ValueError("Firmware offer changed; confirm again")
                audited_updates=[x for x in audited.get("updates",[]) if x.get("available") and x.get("supported") and not x.get("busy") and x.get("latest")]
                if len(audited_updates)!=1 or audited_updates[0]["entity_id"]!=u["entity_id"] or audited_updates[0]["latest"]!=versions[mac]:
                    raise ValueError("Firmware audit changed; confirm again")
                payload={"entity_id":u["entity_id"]}
                if u.get("specific_version"):
                    payload["version"]=versions[mac]
                await hass.services.async_call("update","install",payload,blocking=True)
                # Do not assume the service call means firmware finished.
                deadline=asyncio.get_running_loop().time()+300
                while asyncio.get_running_loop().time()<deadline:
                    state=hass.states.get(u["entity_id"])
                    if state and state.attributes.get("installed_version")==u["latest"] and not state.attributes.get("in_progress"):
                        item.update(status="verified")
                        break
                    await asyncio.sleep(5)
                else:
                    item.update(status="unconfirmed",detail="Update not verified; remaining batch stopped")
        except (ClientError,TimeoutError,ValueError,TypeError,RuntimeError) as exc:
            reason=failure_reason(exc)
            if row and reason in ("rate_limited","timeout","authentication","connection") and row.get("verified_ip"):
                inventory.cooldown[row["verified_ip"]]=monotonic()+(300 if reason in ("rate_limited","authentication") else 60)
            item.update(detail=reason if reason!="invalid_response" else "Operation could not be verified")
        except Exception:
            item.update(detail="Operation failed; see HA logs")
        results.append(item)
        if action=="firmware" and item["status"]!="verified":
            for remaining in macs[len(results):]:
                results.append({"mac":remaining,"status":"skipped","detail":"Previous firmware operation not verified"})
            break
    return results
