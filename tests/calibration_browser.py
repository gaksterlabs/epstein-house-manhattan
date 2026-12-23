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
    assert loc("#slab-state").input_value()=="openings"
    page.select_option("#slab-state","rectangle")
    assert loc("#slab").is_checked() and not loc("#traces").is_checked()
    assert "24.7396" in loc("#slab-values").inner_text()
    assert loc("#exterior").is_checked()
    assert loc("#interior").is_checked()
    assert loc("#derived").is_checked()
    assert loc("#wall-state").input_value()=="cut"
    assert "31" in loc("#opening-summary").inner_text()
    assert loc("#doors").is_checked() and loc("#windows").is_checked()
    for label in ["Door_11","Window_13"]:
        fitting_id=page.evaluate("label=>calibration.fittings.items.find(r=>r.label===label).id",label)
        page.select_option("#opening-choice",fitting_id)
        if label=="Door_11":
            assert "0.888 m" in loc("#opening-values").inner_text()
            assert "north jamb" in loc("#opening-note").inner_text()
            loc("#derived-alpha").fill("24")
            click("#doorVoids")
            snap("stage5-door-jamb-overlay")
            click("#doorVoids")
            loc("#derived-alpha").fill("90")
        click("#opening-focus")
        assert "Provisional" in loc("#opening-values").inner_text()
        if label=="Door_11":
            assert "OUT" in loc("#opening-values").inner_text()
            assert loc("#door-pose").input_value()=="closed"
            closed=sample(700,520)
            snap("stage5-door-closed")
            page.select_option("#door-pose","open")
            opened=sample(700,520)
            assert max(ImageStat.Stat(ImageChops.difference(closed,opened)).mean)>2
            snap("stage5-door-open")
            page.select_option("#wall-state","uncut")
            assert loc("#doors").is_disabled() and loc("#door-pose").is_disabled()
            page.select_option("#wall-state","cut")
            assert loc("#door-pose").input_value()=="open"
            page.select_option("#door-pose","closed")
        else:
            assert loc("#door-pose").is_hidden()
            pane=sample(700,520)
            snap("stage5-window")
            click("#windows")
            assert max(ImageStat.Stat(ImageChops.difference(pane,sample(700,520))).mean)>2
            click("#windows")
    page.select_option("#opening-choice","")
    click("#iso")
    snap("stage5-overview")
    door15=page.evaluate("calibration.fittings.items.find(x=>x.label==='Door_15').id")
    page.select_option("#opening-choice",door15)
    click("#opening-focus")
    page.select_option("#door-pose","open")
    assert "OUT" in loc("#opening-values").inner_text()
    snap("stage5-door15-open")
    click("#top")
    page.select_option("#opening-choice","F5-A106-S13-SHOWER-DOOR")
    assert "5thfloor-bathroom.jpg" in loc("#opening-note").inner_text()
    assert "IN · 90°" in loc("#opening-values").inner_text()
    assert "Saved mark width" not in loc("#opening-values").inner_text()
    assert loc("#door-pose").input_value()=="closed"
    snap("stage5-bathroom-door-closed")
    page.select_option("#door-pose","open")
    snap("stage5-bathroom-door-open")
    page.select_option("#opening-choice","")
    click("#doors")
    click("#windows")
    for label in ["Window_13","Door_11"]:
        opening_id=page.evaluate("label=>calibration.openings.records.find(r=>r.label===label).id",label)
        page.select_option("#opening-choice",opening_id)
        assert "provisional" in loc("#opening-values").inner_text().lower()
        click("#opening-focus")
        click("#doorVoids" if label=="Door_11" else "#windowVoids")
        before=sample(x=700,y=520)
        snap("opening-"+label.lower()+"-cut")
        page.select_option("#wall-state","uncut")
        after=sample(x=700,y=520)
        snap("opening-"+label.lower()+"-uncut")
        assert max(ImageStat.Stat(ImageChops.difference(before,after)).mean)>2
        page.select_option("#wall-state","cut")
    unresolved_id=page.evaluate("calibration.openings.records.find(r=>r.label==='Window_17').id")
    page.select_option("#opening-choice",unresolved_id)
    assert "Unresolved" in loc("#opening-values").inner_text()
    assert loc("#opening-focus").is_hidden()
    click("#windowVoids")
    page.select_option("#opening-choice","")
    click("#iso")
    snap("openings-isometric")
    page.select_option("#wall-state","uncut")
    click("#top")
    snap("interior-top")
    click('button[aria-label="Isolate A-106 interior walls"]')
    click("#iso")
    click("#wire")
    settle()
    assert loc("#lines path").count()==page.evaluate("calibration.interior.drawing.solids.reduce((n,s)=>n+s.edges.length,0)")
    click("#solid")
    snap("interior-a106-only")
    click('button[aria-label="Isolate A-106 interior walls"]')
    derived_id=page.evaluate("calibration.interior.drawing.records[0].id")
    page.select_option("#object",derived_id)
    assert derived_id in loc("#properties").inner_text()
    assert "Drawing-derived" in loc("#properties").inner_text()
    snap("interior-a106-source")
    for side,count in (("WEST",2),("EAST",1)):
        page.select_option("#object",f"F5-A106-TOP-{side}-CHIMNEY")
        assert loc("#properties .pair").filter(has_text="Flue openings").locator("b").inner_text()==str(count)
        assert "5thfloor-topv2.jpg" in loc("#properties").inner_text()
        snap(f"stage5-chimney-{side.lower()}")
    click("#dismiss")
    click("#top")
    # Pick the centre of a saved rectangle through the rendered solid.
    target=page.evaluate("""() => {
      const r=calibration.records.find(x=>x.kind==='wall' && calibration.interior.footprints_m[x.id]);
      if(!r) return null;
      const points=calibration.interior.footprints_m[r.id];
      const m=calibration.frames.drawing.trace_to_xy;
      const [w,h]=calibration.size; const corners=[[0,0],[w,0],[0,h],calibration.size].map(p=>project(m,p));
      const box=document.querySelector('canvas').getBoundingClientRect();
      const answer=[r.id];
      const bounds=[0,1].map(i=>corners.map(p=>p[i]));
      const scale=Math.max(...bounds.map((ns,i)=>(Math.max(...ns)-Math.min(...ns))/(i?box.height:box.width)))*1.08;
      for(const [i,ns] of bounds.entries()){
        const delta=points.reduce((s,p)=>s+p[i],0)/points.length-(Math.min(...ns)+Math.max(...ns))/2;
        answer.push(i?box.y+box.height/2-delta/scale:box.x+box.width/2+delta/scale);
      }
      return answer;
    }""")
    if target:
        mouse.click(*target[1:])
        assert target[0] in loc("#properties").inner_text()
        click("#dismiss")
    click("#iso")
    snap("interior-isometric")
    click('button[aria-label="Isolate Authored interior walls"]')
    click("#fit")
    snap("interior-only")
    click("#wire")
    settle()
    assert loc("#lines path").count()==page.evaluate("calibration.interior.solids.reduce((n,s)=>n+s.edges.length,0)")
    click("#solid")
    click('button[aria-label="Isolate Authored interior walls"]')
    assert "Overlapping pairs merged" in loc("#wall-summary").inner_text()
    assert not page.evaluate("calibration.interior.issues.some(f=>f.kind==='overlap')")
    for kind in ["gap","coverage","uncertain"]:
        index=page.evaluate("kind=>calibration.interior.issues.findIndex(f=>f.kind===kind)",kind)
        if index<0:
            continue
        page.select_option("#issue",str(index))
        snap("interior-"+kind)
        assert loc("#issue-reset").is_visible()
        if kind=="gap":
            assert "OBJ-" in loc("#properties").inner_text()
        click("#issue-reset")
    click("#top")
    click("#interior")
    click("#derived")
    settle()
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
    click("#interior")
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
    click("#clear")
    click("#hide")
    page.select_option("#source","sheet")
    click("#slab")
    loc("#model-alpha").fill("25")
    click("#solid")
    assert "Stage 6" in loc("#stage-title").inner_text()
    page.select_option("#circulation-choice","F5-SERVICE-ROUTE")
    assert "Opening fitted to wall faces" in loc("#circulation-values").inner_text()
    assert "Fitted opening" in loc("#circulation-legend").inner_text()
    before=sample(700,520)
    assert loc('#lines [data-slab] path').count()==4
    page.select_option("#slab-state","openings")
    assert max(ImageStat.Stat(ImageChops.difference(before,sample(700,520))).mean)>2
    settle()
    assert loc('#lines [data-slab] path').count()>4
    assert loc('#lines [data-circulation] path').count()>0
    snap("stage6-service-opening")
    click("#circulation-compare")
    assert "Existing stair estimate" in loc("#circulation-legend").inner_text()
    snap("stage6-service-compare")
    page.select_option("#circulation-choice","F5-LIFT-THRESHOLD")
    assert "2.346 m" in loc("#circulation-values").inner_text()
    assert "Door_03" in loc("#circulation-legend").inner_text()
    snap("stage6-lift-threshold")
    page.select_option("#circulation-choice","F5-LIFT-SHAFT")
    assert "6.121 m²" in loc("#circulation-values").inner_text()
    snap("stage6-lift-shaft")
    page.select_option("#circulation-choice","F5-COURT-ROOF")
    assert "Roof identified" in loc("#circulation-values").inner_text()
    snap("stage6-court-roof")
    page.select_option("#circulation-choice","F5-A106-TOP-WEST-CHIMNEY")
    assert "Slab alignment unresolved" in loc("#circulation-values").inner_text()
    page.select_option("#circulation-choice","")
    settle()
    assert loc('#lines [data-circulation]').count()==0
    page.set_viewport_size({"width":1080,"height":720})
    click("#reset")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    print("Chrome passed: circulation overlays, opening review, door poses, and earlier stage checks.")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True,
                                     args=["--enable-unsafe-swiftshader","--use-angle=swiftshader"])
        try:
            smoke(browser.new_page(viewport={"width":1460,"height":990}))
        finally:
            browser.close()
