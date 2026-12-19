"""Local Chrome checks for Stage 1 and the original calibration tools."""
from io import BytesIO
from pathlib import Path
import re

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright


WORK = Path(__file__).resolve().parents[1]/".asset-work/floor5-calibration"


def smoke(page):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.goto((WORK/"index.html").as_uri())
    page.wait_for_selector('body[data-ready="true"]', timeout=15000)
    page.set_default_timeout(5000)
    loc = page.locator
    click = page.click
    mouse = page.mouse

    def settle():
        page.evaluate("() => new Promise(r => requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))")

    def snap(name):
        settle()
        page.screenshot(path=WORK/(name+".png"))

    def drag(x, y, dx, dy):
        mouse.move(x, y)
        mouse.down()
        mouse.move(x+dx, y+dy, steps=4)
        mouse.up()
        settle()

    def sample(x, y):
        settle()
        data = page.screenshot(clip=dict(x=x-95, y=y-95, width=190, height=190))
        return Image.open(BytesIO(data)).convert("RGB")

    def ruler():
        return float(re.search(r"([\d.]+) m", loc("#measurement").inner_text())[1])

    assert loc("#failure").is_hidden()
    assert loc("#frame").input_value()=="drawing"
    assert loc("#slab").is_checked() and not loc("#traces").is_checked()
    assert "24.7396" in loc("#slab-values").inner_text()
    assert loc("#exterior").is_checked()
    snap("exterior-top")
    assert loc("#lines path").count() == 40
    click('button[aria-label="Isolate Exterior walls"]')
    loc("#wall-alpha").focus()
    page.keyboard.press("End")
    click("#iso")
    snap("exterior-isometric")
    click("#wire")
    snap("exterior-wire")
    assert loc("#lines path").count()==108 and not loc("#slab").is_checked()
    click("#solid")
    page.select_option("#elevation","Front")
    snap("exterior-front")
    assert "22.9898" in loc("#lines").text_content()
    click("#top")
    click('button[aria-label="Isolate Exterior walls"]')
    click("#iso")
    snap("exterior-slab")
    click("#top")
    settle()
    bounds=loc("canvas").bounding_box()
    mid=loc("#lines path").nth(4).evaluate("p=>{const q=p.getPointAtLength(p.getTotalLength()/2);return [q.x,q.y]}")
    mouse.click(bounds["x"]+mid[0]+2,bounds["y"]+mid[1])
    assert "F5-EXTERIOR-001" in loc("#properties").inner_text()
    click("#dismiss")
    click("#exterior")
    settle()
    assert loc("#lines path").count() == 4
    snap("slab-top")
    bounds = loc("canvas").bounding_box()
    x, y = (round(bounds[a]+bounds[b]/2) for a, b in [("x","width"), ("y","height")])
    # Exercise the screen-to-metre inverse at the displayed top perimeter.
    # Chrome rounds mouse positions to screen pixels at this zoom.
    edges=loc("#lines path").evaluate_all("""paths=>paths.slice(0,2).map(p=>
        [0,p.getTotalLength()].map(t=>{const q=p.getPointAtLength(t);return [q.x,q.y]}))""")
    for ends, expected in zip(edges, [15.24,24.7396]):
        click("#measure")
        for u,v in ends:
            mouse.click(bounds["x"]+u,bounds["y"]+v)
        assert abs(ruler()-expected) < .04
        click("#clear")
    overlay=sample(x,y)
    click("#slab")
    paper=sample(x,y)
    assert max(ImageStat.Stat(ImageChops.difference(overlay,paper)).mean)>5
    click("#slab")
    mouse.click(x,y)
    assert "F5-SLAB-001" in loc("#properties").inner_text()
    click("#dismiss")
    click('button[aria-label="Isolate Floor slab"]')
    click("#iso")
    loc("#model-alpha").focus()
    page.keyboard.press("End")
    snap("slab-isometric")
    assert max(ImageStat.Stat(sample(x,y)).stddev)<2, "neutral untextured slab"
    click("#wire")
    snap("slab-wire")
    assert loc("#lines path").count() == 12
    wire=sample(x,y)
    click("#solid")
    assert min(ImageStat.Stat(ImageChops.difference(wire,sample(x,y))).mean)>35
    loc("#model-alpha").focus()
    page.keyboard.press("Home")
    assert max(ImageStat.Stat(ImageChops.difference(wire,sample(x,y))).mean)<1
    page.keyboard.press("End")
    page.select_option("#elevation","Front")
    snap("slab-front")
    assert "19.8882" in loc("#lines").text_content() and "19.5882" in loc("#lines").text_content()
    click('button[aria-label="Isolate Floor slab"]')
    assert loc("#blueprint").is_checked()
    click("#top")
    click("#wire")
    click("#slab-info summary")
    click("#corners button:last-child")
    snap("slab-corner")
    assert "Rear left" in loc("#measurement").inner_text()
    click("#clear")
    click("#sheet")
    page.select_option("#frame","shared")
    assert loc("#slab").is_disabled()
    click("#traces")
    settle()
    assert loc("#lines path").count() > 20
    snap("top")
    bounds = loc("canvas").bounding_box()
    x, y = (round(bounds[a]+bounds[b]/2) for a, b in [("x","width"), ("y","height")])
    # Derive the reference metres from the current fitted trace height.
    step = page.evaluate("calibration.frames.shared.centre_m_per_px")
    width, height = page.evaluate("calibration.size")
    scale = max(step[0]*width/bounds["width"], step[1]*height/bounds["height"])*1.08
    click("#measure")
    mouse.click(x-50,y)
    mouse.click(x+50,y)
    assert abs(ruler()-100*scale) < .002
    page.keyboard.press("Escape")
    assert loc("#measurement").is_hidden()
    mouse.move(x,y)
    mouse.wheel(0,-300)
    page.wait_for_timeout(300)
    click("#measure")
    mouse.click(x-50,y)
    mouse.click(x+50,y)
    assert 0 < ruler() < 100*scale
    click("#clear")
    mouse.move(x,y)
    before = loc("#position").inner_text()
    original = sample(x,y)
    assert min(ImageStat.Stat(original).stddev) > 12
    drag(x,y,48,30)
    mouse.move(x+49,y+30)
    mouse.move(x+48,y+30)
    def pixel_readout(text):
        return map(float, re.findall(r"[\d.]+",text)[-2:])
    assert all(abs(u-v) < .21 for u,v in zip(pixel_readout(before),pixel_readout(loc("#position").inner_text())))
    moved = sample(x+48,y+30)
    assert max(ImageStat.Stat(ImageChops.difference(original,moved)).mean) < 3, "paper and trace move together"

    click("#reset")
    click("#hide")
    settle()
    assert loc("#lines path").count() == 0
    assert max(ImageStat.Stat(sample(x,y)).stddev) < 1
    click("#show")
    settle()
    assert loc("#lines path").count() > 200
    click('button[aria-label="Isolate Wall footprints"]')
    settle()
    assert not loc("#blueprint").is_checked()
    assert loc("#lines path").count() == page.evaluate("calibration.records.filter(r=>r.layer==='walls').length")
    coords = loc("#lines path").first.evaluate("p=>{const q=p.getPointAtLength(3);return [q.x,q.y]}")
    mouse.click(bounds["x"]+coords[0],bounds["y"]+coords[1])
    assert "OBJ-" in loc("#properties").inner_text()
    click("#dismiss")
    click("#show")
    click('button[aria-label="Isolate Blueprint"]')
    settle()
    assert loc("#lines path").count() == 0
    click('button[aria-label="Isolate Blueprint"]')
    assert loc("#walls").is_checked()
    for name in ("editor", "trace", "sheet"):
        page.select_option("#source",name)
        assert min(ImageStat.Stat(sample(x,y)).stddev)>10
    click("#hide")
    click("#blueprint")
    for k in ["rooms","walls","openings"]:
        click("#"+k)
    for id in ["paper-alpha","trace-alpha"]:
        loc("#"+id).focus()
        page.keyboard.press("Home")
        settle()
    assert max(ImageStat.Stat(sample(x,y)).stddev) < 1
    for id in ["paper-alpha","trace-alpha"]:
        loc("#"+id).focus()
        page.keyboard.press("End")
    click("#sheet")
    snap("sheet")
    click("#sheet")
    page.select_option("#frame","drawing")
    click("#slab")
    click("#exterior")
    assert "24.742" in loc("#distances").inner_text()
    click("#axes")
    click("#grid")
    click("#iso")
    snap("isometric")
    page.select_option("#projection","Perspective")
    settle()
    before = loc("#lines path").first.get_attribute("d")
    drag(x,y,50,18)
    assert before != loc("#lines path").first.get_attribute("d")
    click("#fit")
    for side in ("Front","Rear","Left","Right"):
        page.select_option("#elevation",side)
        settle()
        assert loc("#measure").is_disabled()
        assert "19.8882" in loc("#lines").text_content()
    click("#top")
    assert loc("#projection").input_value()=="Orthographic"
    click("#grid")
    click("#axes")
    click("#distances tr:nth-child(3) button")
    assert ruler()==24.742
    snap("depth")
    click("#residuals summary")
    click("#check-list button:first-child")
    snap("check")
    assert "Check 1" in loc("#measurement").inner_text()
    page.set_viewport_size({"width":1080,"height":720})
    click("#clear")
    click("#reset")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    print("Chrome passed: exterior, slab, wireframe, opacity, pan, zoom, ruler, layers, picking, sources, projections and checks.")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True,
                                     args=["--enable-unsafe-swiftshader","--use-angle=swiftshader"])
        try:
            smoke(browser.new_page(viewport={"width":1460,"height":990}))
        finally:
            browser.close()
