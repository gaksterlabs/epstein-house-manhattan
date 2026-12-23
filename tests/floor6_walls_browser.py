"""Inspect the draft Floor 6 wall solids in the current whole-building viewer."""
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

WORK = Path(__file__).resolve().parents[1]/".asset-work"


def smoke(page):
    errors = []
    page.on("pageerror",lambda error:errors.append(str(error)))
    page.goto((WORK/"building-reconstruction/index.html").as_uri()+"#floor=floor6&walls=f6")
    canvas = page.locator("#viewport canvas")
    canvas.wait_for(timeout=30000)
    assert page.locator("#webgl-error").is_hidden()
    toggle = page.locator("#f6-interior-walls")
    assert toggle.is_checked()
    assert "A-107 wall runs" in page.locator(".legend").inner_text()
    page.uncheck("#objects")

    def render():
        page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(true))))")
        return canvas.screenshot()

    capture = render()
    (WORK/"floor6-alignment/floor6-wall-review.png").write_bytes(capture)
    toggle.uncheck()
    assert "walls=f6" not in page.url
    assert "A-107 wall runs" not in page.locator(".legend").inner_text()
    pair = [Image.open(BytesIO(image)).convert("RGB") for image in (capture,render())]
    assert max(ImageStat.Stat(ImageChops.difference(*pair)).mean)>.5
    toggle.check()
    page.click("#view-plan")
    pier = page.locator("#plan-view path").filter(has=page.locator("title",has_text="HH court wall west pier"))
    assert pier.count()==1
    pier.focus()
    page.keyboard.press("Enter")
    assert "A-107 wall footprint" in page.locator("#feature-status").inner_text()
    page.locator("#plan-view").screenshot(path=WORK/"floor6-alignment/floor6-wall-plan.png")
    assert not errors,errors


if __name__=="__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome",headless=True,
                                     args=["--enable-unsafe-swiftshader","--use-angle=swiftshader"])
        smoke(browser.new_page(viewport={"width":1560,"height":1000}))
        browser.close()
    print("Chrome passed: the Floor 6 wall solids render, switch back to the furnished shell, and expose their plan outlines.")
