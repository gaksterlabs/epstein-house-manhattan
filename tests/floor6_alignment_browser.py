"""Local Chromium checks and screenshots for the Floor 6 alignment review."""
from pathlib import Path
from playwright.sync_api import sync_playwright

WORK = Path(__file__).resolve().parents[1]/".asset-work/floor6-alignment"


def smoke(page):
    failures = []
    page.on("pageerror",lambda error:failures.append(str(error)))
    page.goto((WORK/"index.html").as_uri())
    plan = page.locator("#plan")
    page.locator("#choices button").first.wait_for()
    overview = plan.get_attribute("viewBox")
    assert page.locator(".edge.upper").count()==4
    page.screenshot(path=WORK/"overview.png")
    for feature,metric in (("stair","83%"),("lift","89%"),("terrace","2.29 m"),("court","97%")):
        page.locator(f'button[data-feature="{feature}"]').click()
        assert plan.get_attribute("viewBox")!=overview
        assert page.locator(".edge.upper").count()==1
        assert page.locator(".edge.lower").count()==1
        assert metric in page.locator("#metrics").inner_text()
        page.screenshot(path=WORK/f"{feature}.png")
    page.uncheck("#below")
    assert page.locator(".edge.lower").count()==0
    page.check("#trace")
    assert page.locator(".edge.trace").count()==1
    before = page.locator("#plan-image").get_attribute("href")
    for name in ("lower","trace","upper"):
        page.select_option("#background",name)
        after = page.locator("#plan-image").get_attribute("href")
        assert after.startswith("data:image/jpeg;base64,") and after!=before
        before = after
    page.locator('button[data-feature=""]').click()
    assert plan.get_attribute("viewBox")==overview
    page.set_viewport_size(dict(width=600,height=900))
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not failures,failures


if __name__=="__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome",headless=True)
        smoke(browser.new_page(viewport=dict(width=1440,height=980)))
        browser.close()
    print("Chrome passed: four feature views, plan switching, overlay controls and compact layout.")
