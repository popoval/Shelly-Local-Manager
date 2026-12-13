"""AI-generated configuration flow."""
import voluptuous as vol
from homeassistant import config_entries
from .inventory import scan_ips

class ShellyManagerConfigFlow(config_entries.ConfigFlow, domain="shelly_manager"):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        errors = {}
        if user_input is not None:
            try:
                scan_ips(user_input["networks"])
            except ValueError:
                errors["networks"] = "invalid_networks"
            else:
                return self.async_create_entry(title="Shelly Local Manager", data=user_input)
        return self.async_show_form(step_id="user", data_schema=vol.Schema({
            vol.Optional("networks", default=""): str,
            vol.Optional("use_unifi", default=True): bool,
        }), errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry):
        return ShellyManagerOptionsFlow()

class ShellyManagerOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                scan_ips(user_input["networks"])
            except ValueError:
                errors["networks"] = "invalid_networks"
            else:
                return self.async_create_entry(title="", data=user_input)
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="init", data_schema=vol.Schema({
            vol.Optional("networks", default=current.get("networks", "")): str,
            vol.Optional("use_unifi", default=current.get("use_unifi", True)): bool,
        }), errors=errors)
