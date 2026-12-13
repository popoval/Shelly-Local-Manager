"""AI-generated isolated tests for safety-critical admin helpers."""
import importlib.util
import pathlib
import sys
import types
import unittest
from unittest.mock import AsyncMock, patch

class AdminTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        root=pathlib.Path(__file__).parents[1]/"custom_components"/"shelly_manager"
        modules={}
        for name in ("ha_test","homeassistant","homeassistant.helpers","homeassistant.helpers.device_registry","homeassistant.helpers.entity_registry","homeassistant.helpers.aiohttp_client","aiohttp"):
            modules[name]=types.ModuleType(name)
        modules["homeassistant.helpers.aiohttp_client"].async_get_clientsession=lambda _:None
        modules["aiohttp"].ClientError=type("ClientError",(Exception,),{})
        modules["aiohttp"].ClientTimeout=lambda **kwargs:None
        self.patch=patch.dict(sys.modules,modules);self.patch.start();self.addCleanup(self.patch.stop)
        for name in ("inventory","admin"):
            spec=importlib.util.spec_from_file_location("ha_test."+name,root/(name+".py"))
            m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
        self.admin=m

    async def test_identity_mismatch_rejected(self):
        with patch.object(self.admin,"read_json",AsyncMock(return_value={"mac":"AABBCCDDEEFF","type":"SHSW-1","fw":"1"})):
            with self.assertRaises(ValueError):
                await self.admin.verified(None,{"mac":"112233445566","verified_ip":"192.168.1.10"})

    async def test_external_ip_rejected(self):
        with patch.object(self.admin,"read_json",AsyncMock()) as request:
            with self.assertRaises(ValueError):
                await self.admin.verified(None,{"mac":"112233445566","verified_ip":"8.8.8.8"})
            request.assert_not_called()

    def test_unknown_not_false(self):
        self.assertIsNone(self.admin.boolean(None))
        self.assertIsNone(self.admin.boolean("false"))
        self.assertIs(self.admin.boolean(False),False)

    async def test_invalid_batch_rejected(self):
        with self.assertRaises(ValueError):
            await self.admin.execute(None,None,"arbitrary_rpc",["a"])
        with self.assertRaises(ValueError):
            await self.admin.execute(None,None,"cloud_off",["a","a"])

    def sample_inventory(self, source="device", cloud=True):
        mac="aabbccddeeff"
        row={"mac":mac,"ip":"192.168.1.10","verified_ip":"192.168.1.10"}
        audit={"mac":mac,"ip":row["ip"],"reachable":True,"source":source,"cloud":cloud}
        return mac,types.SimpleNamespace(snapshot=[row],admin_rows=[audit],cooldown={})

    async def test_cache_only_cloud_rejected(self):
        mac,inv=self.sample_inventory("ha_cache")
        with patch.object(self.admin,"verified",AsyncMock(return_value=("192.168.1.10",{"generation":3}))), patch.object(self.admin,"linked",return_value=(None,[])), patch.object(self.admin,"read_json",AsyncMock()) as request:
            result=await self.admin.execute(None,inv,"cloud_off",[mac])
            self.assertEqual(result[0]["status"],"failed")
            request.assert_not_called()

    async def test_fresh_cloud_state_must_match(self):
        mac,inv=self.sample_inventory()
        with patch.object(self.admin,"verified",AsyncMock(return_value=("192.168.1.10",{"generation":3}))), patch.object(self.admin,"linked",return_value=(None,[])), patch.object(self.admin,"read_json",AsyncMock(return_value={"enable":False})) as request:
            result=await self.admin.execute(None,inv,"cloud_off",[mac])
            self.assertEqual(result[0]["status"],"failed")
            request.assert_awaited_once_with(None,"192.168.1.10","/rpc/Cloud.GetConfig")

    async def test_firmware_version_confirmation_required(self):
        mac,inv=self.sample_inventory()
        with self.assertRaises(ValueError):
            await self.admin.execute(None,inv,"firmware",[mac])

    async def test_changed_firmware_offer_rejected(self):
        mac,inv=self.sample_inventory()
        old={"entity_id":"update.test","available":True,"supported":True,"busy":False,"latest":"2.2.0"}
        inv.admin_rows[0]["updates"]=[old]
        hass=types.SimpleNamespace(services=types.SimpleNamespace(async_call=AsyncMock()))
        with patch.object(self.admin,"verified",AsyncMock(return_value=("192.168.1.10",{"generation":3}))), patch.object(self.admin,"linked",return_value=(None,[{**old,"latest":"2.2.1"}])):
            result=await self.admin.execute(hass,inv,"firmware",[mac],{mac:"2.2.0"})
            self.assertEqual(result[0]["status"],"failed")
            hass.services.async_call.assert_not_awaited()
