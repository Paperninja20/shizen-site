"""The LeDELAY product picture for Stripe: the Echo King on the court holding the ball, the title under him.

    python3 tools/make-ledelay-card.py [path/to/LeDELAY]      (default ~/Developer/LeDELAY)

Writes assets/ledelay/stripe-card.png, 1200x1200 (Stripe shows product pictures square).

HOW
    The plugin page is loaded offscreen (tools/uiprobe.swift) with the first-page preset and
    nothing playing, so he stands at centre court with the ball in hand. The court canvas is
    its own layer under the HTML controls, so exporting it gives the scene with no UI at all;
    its backing is forced to 4x for the pixels. The square around him is cut from that, and the
    title goes on in the page's own lettering (Beaver Punch, orange on an ink stroke) by a
    small HTML card rendered through the same harness.
"""
import base64, json, os, shutil, subprocess, sys, tempfile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
OUT = os.path.join(SITE, "assets", "ledelay", "stripe-card.png")
LEDELAY = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Developer/LeDELAY"))
UI = os.path.join(LEDELAY, "ui", "index.html")
preset = json.load(open(os.path.join(LEDELAY, "presets", "03-first-page.json")))
SIZE = 1200

work = tempfile.mkdtemp(prefix="ledelay-card.")
harness = os.path.join(work, "uiprobe")
subprocess.run(["xcrun", "swiftc", "-O", "-o", harness, os.path.join(HERE, "uiprobe.swift")], check=True)

def probe(html, js, w, h, wait=1.5, png=None):
    p = os.path.join(work, "probe.js"); open(p, "w").write(js)
    r = subprocess.run([harness, html, p, png or os.path.join(work, "snap.png"), str(w), str(h), "2", str(wait)],
                       check=True, capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if line.startswith("[probe] "): return line[8:]
    raise SystemExit("no probe result:\n" + r.stdout + r.stderr)

# 1. the court, 4x, nobody dribbling
court_js = f"""
  const pj={json.dumps(preset)};
  Object.assign(P,pj.params); P.era="2020s"; Host.applyUiState(pj.ui); presetName=pj.name; updatePresetChip(); render();
  let t=performance.now(); last=t; for(let i=0;i<40;i++){{ t+=16; loop(t); }}
  document.getAnimations().forEach(a=>{{ try{{a.finish()}}catch(e){{}} }});
  viewScale=4; sizeCourt(); t+=16; loop(t);
  cv.toDataURL("image/png");
"""
data = probe(UI, court_js, 1072, 652)
court = Image.open(__import__("io").BytesIO(base64.b64decode(data.split(",", 1)[1]))).convert("RGB")
k = court.width / 1040                                   # the backing scale that came out
side = court.height                                      # the full height, square, centred on him
x0 = round(1040 / 2 * k - side / 2)
scene = court.crop((x0, 0, x0 + side, side)).resize((SIZE, SIZE), Image.LANCZOS)
scene_png = os.path.join(work, "scene.png"); scene.save(scene_png)

# 2. the title over it
# the harness only lets the page read its own folder, so the font sits next to it
shutil.copy(os.path.join(SITE, "assets", "ledelay", "fonts", "BeaverPunch.otf"), work)
card_html = os.path.join(work, "card.html")
open(card_html, "w").write(f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: "Beaver Punch"; src: url(BeaverPunch.otf) format("opentype"); }}
html, body {{ margin: 0; }}
body {{ width: {SIZE}px; height: {SIZE}px; overflow: hidden; position: relative; background: #0a0e18; }}
img {{ position: absolute; inset: 0; width: 100%; height: 100%; display: block; }}
.name {{ position: absolute; left: 0; right: 0; bottom: 64px; margin: 0; text-align: center;
         font-family: "Beaver Punch"; font-size: 190px; line-height: 1; letter-spacing: 0.02em;
         color: #ff7a1a; -webkit-text-stroke: 9px #0a0e18; paint-order: stroke fill; text-shadow: 11px 11px 0 #0a0e18; }}
</style></head><body><img src="scene.png"><h1 class="name">LeDELAY</h1></body></html>""")
out_png = os.path.join(work, "card.png")
probe(card_html, "document.fonts.status", SIZE, SIZE, wait=2, png=out_png)
card = Image.open(out_png).convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
card.save(OUT, optimize=True)
print(f"{os.path.relpath(OUT, SITE)}  {card.size[0]}x{card.size[1]}  {os.path.getsize(OUT) // 1024} KB  (court export {court.size[0]}x{court.size[1]})")
