"""AI-generated Shelly Local Manager integration."""
import asyncio
import json
import logging
from time import monotonic
from datetime import timedelta
from datetime import datetime, timezone

from aiohttp import ClientError, ClientTimeout
from pathlib import Path
import voluptuous as vol
from homeassistant.components import frontend, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.helpers import device_registry as dr, entity_registry as er, area_registry as ar
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.event import async_track_time_interval
from .unifi import cached_clients
from .network_mode import select_ip_mode
from .inventory import mac_key, local_ip, scan_ips, shelly_identity, bounded_candidates

DOMAIN = "shelly_manager"
_LOGGER = logging.getLogger(__name__)

class Inventory:
    def __init__(self, hass, entry):
        self.hass, self.entry = hass, entry
        self.store = Store(hass, 1, DOMAIN)
        self.rows = {}
        self.lock = asyncio.Lock()
        self.last_probe = self.last_discovery = -1000000
        self.snapshot = []
        self.task = None
        self.closed = False
        self.admin_lock = asyncio.Lock()
        self.admin_results = []
        self.admin_rows = []
        self.admin_task = None
        self.admin_checked = -1000000
        self.cooldown = {}
        self.last_manual = -1000000

    async def load(self):
        self.rows = await self.store.async_load() or {}
        for row in self.rows.values():
            row.update(verified_ip=None, api_online=None, unifi=None, ha_online=None)
        self.snapshot = self.sorted_rows()

    def sorted_rows(self):
        return sorted((dict(r) for r in self.rows.values()), key=lambda r: str(r.get("name","")).lower())

    @property
    def settings(self):
        return {**self.entry.data, **self.entry.options}

    async def tick(self, now=None):
        if self.closed or self.lock.locked() or self.admin_lock.locked():
            return
        try:
            await self.refresh(probe=monotonic()-self.last_probe >= 300, discover=monotonic()-self.last_discovery >= 900)
        except Exception:
            _LOGGER.exception("Background inventory refresh failed")

    async def refresh(self, scan=False, probe=True, discover=False, manual=False):
        async with self.lock:
            if self.admin_lock.locked():
                return self.snapshot
            if manual:
                if monotonic()-self.last_manual < 60:
                    return self.snapshot
                self.last_manual=monotonic()
            hass = self.hass
            registry = dr.async_get(hass)
            entities = er.async_get(hass)
            areas = ar.async_get(hass)
            shelly_entries = {e.entry_id: e for e in hass.config_entries.async_entries("shelly")}
            for row in self.rows.values():
                row.update(in_ha=False, unifi=None, ha_online=None, ap=None, ap_name=None, ssid=None, rssi=None, vlan=None, reserved=None, fixed_ip=None)
            for device in registry.devices.values():
                entries = device.config_entries & shelly_entries.keys()
                if not entries:
                    continue
                mac = next((mac_key(v) for t,v in device.connections if t == "mac" and mac_key(v)), None)
                if not mac:
                    continue
                row = self.rows.setdefault(mac, {"mac":mac})
                area = areas.async_get_area(device.area_id) if device.area_id else None
                states = [hass.states.get(e.entity_id) for e in er.async_entries_for_device(entities, device.id) if not e.disabled_by and e.platform == "shelly"]
                row.update(name=device.name_by_user or device.name or mac, model=device.model, ha_model=device.model,
                           area=area.name if area else None, in_ha=True,
                           ha_online=any(s and s.state not in ("unavailable","unknown") for s in states) if states else None)
                for entry_id in entries:
                    ip = local_ip(shelly_entries[entry_id].data.get("host"))
                    if ip and not row.get("ip"):
                        row["ip"] = ip
            candidates = {r["ip"] for r in self.rows.values() if local_ip(r.get("ip"))}
            hinted=set()
            trackers = {}
            if self.settings.get("use_unifi"):
                for entity in entities.entities.values():
                    if entity.platform != "unifi" or entity.domain != "device_tracker" or entity.disabled_by:
                        continue
                    state = hass.states.get(entity.entity_id)
                    if not state:
                        continue
                    a = state.attributes
                    mac = mac_key(a.get("mac") or entity.unique_id)
                    ip = local_ip(a.get("ip"))
                    if not mac:
                        continue
                    trackers[mac] = (state, ip)
                    if ip and state.state == "home" and (mac in self.rows or "shelly" in str(a.get("host_name","")).lower() or "shelly" in state.name.lower() or "shelly" in str(a.get("oui", "")).lower()):
                        (candidates if mac in self.rows else hinted).add(ip)
            clients = {}
            for mac, (state, ip) in trackers.items():
                a = state.attributes
                clients[mac] = dict(ip=ip, online={"home": True, "not_home": False}.get(state.state),
                    ap=a.get("ap_mac"), ssid=a.get("essid"), rssi=a.get("rssi"), vlan=a.get("vlan"), name=state.name,
                    hint=str(a.get("oui",""))+" "+state.name)
            if self.settings.get("use_unifi"):
                clients.update(cached_clients(hass))
            for mac, client in clients.items():
                ip = client.get("ip")
                if mac in self.rows and client.get("online") is True and ip:
                    row = self.rows[mac]
                    if row.get("ip") != ip:
                        row.update(ip=ip, verified_ip=None, api_online=None)
                    if probe:
                        candidates.add(ip)
                if ip and client.get("online") is True and (scan or discover) and "shelly" in str(client.get("hint","")).lower():
                    hinted.add(ip)
            candidates=bounded_candidates(candidates, hinted if scan or discover else (), scan_ips(self.settings.get("networks","")) if scan else ())
            if not probe and not scan and not discover:
                candidates.clear()
            elif discover and not probe and not scan:
                candidates = {ip for ip in candidates if ip not in {r.get("ip") for r in self.rows.values()}}
            if probe or scan:
                self.last_probe = monotonic()
            if discover or scan:
                self.last_discovery = monotonic()
            session = async_get_clientsession(hass)
            self.cooldown = {ip:until for ip,until in self.cooldown.items() if until > monotonic()}
            candidates = {ip for ip in candidates if ip not in self.cooldown}
            semaphore = asyncio.Semaphore(6)
            for row in self.rows.values():
                if row.get("ip") in candidates:
                    row.update(api_online=None, verified_ip=None, ip_mode=None)
            async def probe(ip):
                async with semaphore:
                    try:
                        async with asyncio.timeout(4), session.get(f"http://{ip}/shelly", allow_redirects=False, timeout=ClientTimeout(total=4)) as response:
                            if response.status != 200:
                                if response.status in (401,403,429):
                                    self.cooldown[ip]=monotonic()+300
                                return
                            raw = bytearray()
                            async for chunk in response.content.iter_chunked(4096):
                                raw.extend(chunk)
                                if len(raw) > 16384:
                                    return
                            info = shelly_identity(json.loads(raw))
                            if not info:
                                return
                            for old in self.rows.values():
                                if old.get("ip") == ip and old["mac"] != info["mac"]:
                                    old.update(ip=None, verified_ip=None, api_online=None)
                            row = self.rows.setdefault(info["mac"], {"name":info["mac"],"in_ha":False})
                            row.update(info, ip=ip, api_online=True, verified_ip=ip, last_seen=datetime.now(timezone.utc).isoformat())
                            if row.get("in_ha") and row.get("ha_model"):
                                row["model"] = row["ha_model"]
                            elif info["mac"] in clients:
                                row["name"] = clients[info["mac"]].get("name") or row["name"]
                        client = clients.get(info["mac"], {})
                        generation = info.get("generation", 1)
                        wired = client.get("wired")
                        endpoint = "/settings/sta" if generation == 1 else "/rpc/Eth.GetConfig" if wired is True else "/rpc/Wifi.GetConfig"
                        async with session.get(f"http://{ip}{endpoint}", allow_redirects=False, timeout=ClientTimeout(total=4)) as conf:
                            if conf.status in (401,403,429):
                                self.cooldown[ip]=monotonic()+300
                            if conf.status == 200:
                                buf = bytearray()
                                async for chunk in conf.content.iter_chunked(4096):
                                    buf.extend(chunk)
                                    if len(buf) > 16384:
                                        return
                                row["ip_mode"] = select_ip_mode(json.loads(buf), generation, ip, client.get("ssid"), wired)
                    except (ClientError, TimeoutError):
                        self.cooldown[ip]=monotonic()+60
                        return
                    except (ValueError, UnicodeError):
                        return
            await asyncio.gather(*(probe(ip) for ip in candidates))
            for mac,row in self.rows.items():
                if mac in clients:
                    c = clients[mac]
                    row.update(unifi=c.get("online"), ap=c.get("ap"), ap_name=c.get("ap_name"),
                               ssid=c.get("ssid"), rssi=c.get("rssi"), vlan=c.get("vlan"), reserved=c.get("reserved"), fixed_ip=c.get("fixed_ip"))
            self.snapshot = self.sorted_rows()
            if probe or scan or discover:
                await self.store.async_save(self.rows)
            return self.snapshot

@websocket_api.websocket_command({vol.Required("type"): "shelly_manager/inventory", vol.Optional("scan", default=False): bool, vol.Optional("refresh", default=False): bool})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_inventory(hass, connection, msg):
    inventory = hass.data.get(DOMAIN)
    if not inventory:
        connection.send_error(msg["id"], "not_loaded", "Shelly Local Manager is not loaded")
        return
    connection.send_result(msg["id"], await inventory.refresh(msg["scan"], discover=msg["scan"], manual=True) if msg["scan"] or msg["refresh"] else inventory.snapshot)

@websocket_api.websocket_command({vol.Required("type"): "shelly_manager/blu"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_blu(hass, connection, msg):
    if DOMAIN not in hass.data:
        connection.send_error(msg["id"], "not_loaded", "Shelly Local Manager is not loaded")
        return
    if "bluetooth" not in hass.config.components:
        connection.send_result(msg["id"], {"devices": [], "gateways": [], "unavailable": True})
        return
    from .blu import inventory
    connection.send_result(msg["id"], inventory(hass))

@websocket_api.websocket_command({vol.Required("type"): "shelly_manager/admin", vol.Optional("refresh", default=False): bool})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_admin(hass, connection, msg):
    inv=hass.data.get(DOMAIN)
    if not inv:
        connection.send_error(msg["id"], "not_loaded", "Shelly Local Manager is not loaded")
        return
    from .admin import inspect, cached_metadata
    if msg["refresh"] and not inv.admin_lock.locked() and monotonic()-inv.admin_checked >= 60:
        async with inv.admin_lock:
            async with inv.lock:
                inv.admin_rows=await inspect(hass,inv.snapshot,inv.cooldown)
                inv.admin_checked=monotonic()
    elif not inv.admin_lock.locked():
        inv.admin_rows=cached_metadata(hass,inv.snapshot,inv.admin_rows)
    connection.send_result(msg["id"], {"devices":inv.admin_rows,"results":inv.admin_results,"busy":inv.admin_task is not None and not inv.admin_task.done()})

@websocket_api.websocket_command({vol.Required("type"): "shelly_manager/bulk",vol.Required("action"):vol.In(["cloud_off","cloud_on","proxy_passive","firmware"]),vol.Required("macs"):vol.All([str],vol.Length(min=1,max=30)),vol.Required("confirm"):vol.In([True]),vol.Optional("versions",default=dict):{str:str}})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_bulk(hass,connection,msg):
    inv=hass.data.get(DOMAIN)
    if not inv or inv.closed or inv.admin_lock.locked() or (inv.admin_task and not inv.admin_task.done()):
        connection.send_error(msg["id"],"busy","Administration unavailable or busy")
        return
    from .admin import execute,inspect
    macs=msg["macs"]
    if len(set(macs))!=len(macs) or any(mac_key(mac)!=mac for mac in macs) or (msg["action"]=="firmware" and (set(msg["versions"])!=set(macs) or any(not 1<=len(v)<=128 for v in msg["versions"].values()))):
        connection.send_error(msg["id"],"invalid_batch","Invalid devices or missing firmware version confirmation")
        return
    async def run():
        async with inv.admin_lock:
            try:
                async with inv.lock:
                    inv.admin_results=await execute(hass,inv,msg["action"],msg["macs"],msg["versions"])
                    affected={r["mac"] for r in inv.admin_results if "mac" in r}
                    refreshed=await inspect(hass,[r for r in inv.snapshot if r["mac"] in affected],inv.cooldown)
                    by_mac={r["mac"]:r for r in inv.admin_rows}
                    by_mac.update({r["mac"]:r for r in refreshed})
                    inv.admin_rows=list(by_mac.values())
            except Exception:
                _LOGGER.exception("Bulk operation failed")
                inv.admin_results=[{"status":"failed","detail":"Bulk operation failed; see HA logs"}]
    inv.admin_results=[]
    inv.admin_task=hass.async_create_task(run())
    connection.send_result(msg["id"],{"accepted":True})

async def async_setup(hass, config):
    websocket_api.async_register_command(hass, ws_inventory)
    websocket_api.async_register_command(hass, ws_blu)
    websocket_api.async_register_command(hass, ws_admin)
    websocket_api.async_register_command(hass, ws_bulk)
    await hass.http.async_register_static_paths([StaticPathConfig("/shelly_manager_panel.js", str(Path(__file__).with_name("panel.js")), False), StaticPathConfig("/shelly_manager_logo.webp", str(Path(__file__).with_name("logo.webp")), True)])
    return True

async def async_setup_entry(hass, entry):
    inventory = Inventory(hass, entry)
    await inventory.load()
    hass.data[DOMAIN] = inventory
    from homeassistant.components import panel_custom
    await panel_custom.async_register_panel(hass, frontend_url_path=DOMAIN, webcomponent_name="shelly-manager-panel",
        sidebar_title="Shelly Local Manager", sidebar_icon="mdi:chip", module_url="/shelly_manager_panel.js?v=0.1.0-rc.1", require_admin=True)
    entry.async_on_unload(async_track_time_interval(hass, inventory.tick, timedelta(seconds=30)))
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    inventory.task = hass.async_create_task(inventory.tick())
    return True

async def async_reload_entry(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)

async def async_unload_entry(hass, entry):
    frontend.async_remove_panel(hass, DOMAIN)
    inventory = hass.data.pop(DOMAIN, None)
    if inventory:
        inventory.closed = True
        if inventory.task and not inventory.task.done():
            inventory.task.cancel()
            await asyncio.gather(inventory.task, return_exceptions=True)
        if inventory.admin_task and not inventory.admin_task.done():
            inventory.admin_task.cancel()
            await asyncio.gather(inventory.admin_task, return_exceptions=True)
        async with inventory.lock:
            pass
    return True
