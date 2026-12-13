# Beta acceptance test

**AI-generated documentation and software (ChatGPT).** Project concept and direction: @popoval. No independent review or live tests have yet been completed.

1. Back up HA. Download the private repository ZIP and copy only the shelly_manager folder from custom_components to /config/custom_components/.
2. Restart HA and check logs for setup errors. Add Shelly Local Manager under Settings > Devices & services. Leave network ranges empty initially.
3. Open the admin sidebar panel. Verify known devices, names, model, MAC, IP and local admin links. Non-admin users must not see the panel or access the inventory WebSocket command.
4. Enable official UniFi Network client tracking, including the relevant SSID. Refresh and compare statuses with UniFi. Unknown is expected when no tracker exists.
5. Add a private CIDR that you administer by removing/re-adding the integration. Scan manually and verify that discovered devices not integrated into HA are marked accordingly. A full /24 scan can take ~25 seconds.
6. Verify a device changes IP, disconnects, and returns; check that unverified old addresses do not offer admin links.
7. Restart HA; confirm inventory is retained. Remove integration and verify sidebar disappears. No device settings should change.
8. Report sanitized logs and results. Do not post MAC addresses, IPs or credentials publicly.

Release gate: steps 1–8 pass on real HA, and any blocking defects are fixed. HACS requires public GitHub repository; private test installation is manual.
