# Privacy

AI-generated documentation by ChatGPT; project direction: @popoval.

The integration processes local IP/MAC addresses, device and room names, firmware, network metadata and Bluetooth observations from HA, Shelly and optionally UniFi. Inventory is stored locally in Home Assistant storage and remains after unloading the integration. Admin results are held in memory until restart. No built-in telemetry or external analytics is present. Native HA or device services may independently use the internet, notably firmware updates. Configuration responses are parsed locally; only selected settings are returned rather than full device configurations or passwords. HA administrators can inspect the data. Sanitize screenshots, backups, debug logs and issue reports before sharing. Removing the local inventory storage requires normal HA backup and maintenance precautions; never publish the HA config directory.
