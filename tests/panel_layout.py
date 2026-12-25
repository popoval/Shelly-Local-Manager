"""AI-generated browser regression test with synthetic data, no Home Assistant or devices.

Install playwright and run 'python -m playwright install chromium', then
'python tests/panel_layout.py' from the repository root.
"""
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

PANEL = Path(__file__).resolve().parents[1] / "custom_components/shelly_manager/panel.js"


def check_panel(browser, width, mobile, language):
    page = browser.new_page(viewport={"width": width, "height": 800},
                            is_mobile=mobile, has_touch=mobile, offline=True)
    page.set_content('<meta name="viewport" content="width=device-width, initial-scale=1">'
                     '<style>body{margin:0;--divider-color:#ccc}</style>'
                     '<shelly-manager-panel></shelly-manager-panel>')
    page.add_script_tag(path=str(PANEL))
    page.evaluate("""language => {
        const name = 'LongDeviceName'.repeat(5);
        const device = {name, mac: 'demo', reachable: true, source: 'device', cloud: true};
        const data = {
            'shelly_manager/inventory': [device],
            'shelly_manager/blu': {devices: [{name, receivers: [{name}]}],
                                   gateways: [{name, devices: [{name}]}]},
            'shelly_manager/admin': {devices: [device, {...device, mac: 'other', cloud: false}]}
        };
        document.querySelector('shelly-manager-panel').hass = {
            language, callWS: async ({type}) => {
                if (!(type in data)) throw Error(type);
                return data[type];
            }
        };
    }""", language)

    def activate(selector):
        element = page.locator(selector)
        if mobile:
            element.tap()
        else:
            element.click()

    def check_list():
        expect(page.locator(".view")).to_have_attribute("aria-pressed", "true")
        expect(page.locator(".cards.list .meta").first).to_be_visible()
        overflow = page.locator("main, .cards, article, .pill, .meta, button, .metric").evaluate_all(
            "els => els.filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.outerHTML.slice(0, 60))"
        )
        assert not overflow, (width, language, overflow)

    activate(".view")
    check_list()
    expect(page.locator(".cards .pills .pill").first).to_be_visible()
    for tab in ("blu", "gateway", "admin"):
        activate(f'[data-tab="{tab}"]')
        check_list()
    expect(page.locator(".admin-check input").last).to_be_disabled()
    expect(page.locator(".cards .refresh")).to_be_disabled()
    activate(".admin-check input:enabled")
    expect(page.locator(".cards .refresh")).to_be_enabled()
    check_list()
    activate(".cards .refresh")
    dialog = page.locator("dialog")
    expect(dialog).to_be_visible()
    assert dialog.evaluate("d => d.scrollWidth <= d.clientWidth + 1 && d.offsetWidth <= innerWidth")
    page.keyboard.press("Escape")
    expect(page.locator("dialog")).to_have_count(0)
    activate(".view")
    expect(page.locator(".cards.list")).to_have_count(0)
    expect(page.locator(".admin-check input").first).to_be_checked()
    activate(".view")
    activate('[data-tab="ip"]')
    check_list()
    activate('[data-tab="admin"]')
    check_list()
    expect(page.locator(".admin-check input").first).to_be_checked()
    page.close()


if __name__ == "__main__":
    with sync_playwright() as playwright, playwright.chromium.launch() as browser:
        for size, touch in ((320, True), (390, True), (600, False), (1280, False)):
            for lang in ("en", "nb"):
                check_panel(browser, size, touch, lang)
                print("Passed", size, lang)
