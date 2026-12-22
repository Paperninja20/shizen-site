"""The LeDELAY product picture for Stripe: the plugin's own frame with the Echo King on the court
holding the ball and the court title under him, every control hidden.

    python3 tools/make-ledelay-card.py [path/to/LeDELAY]      (default ~/Developer/LeDELAY)

Writes assets/ledelay/stripe-card.png, 2048 wide, and assets/ledelay/tile.jpg (the home page's channel, 16:10) (Stripe takes pictures up to 2 MB): the picture
a quarter narrower than the plugin, cut from the middle, with the title at 1.3x, no bezel.

HOW
    The plugin page is loaded offscreen (tools/uiprobe.swift) with the Init preset and nothing
    playing, so he stands at centre court with the ball in hand and, the bag being BASIC, the
    court title shows under him. Everything in the frame but the court and that title is hidden,
    the page is snapped at 2x and cut to the court canvas.
"""
import json, os, subprocess, sys, tempfile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
OUT = os.path.join(SITE, "assets", "ledelay", "stripe-card.png")
LEDELAY = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Developer/LeDELAY"))
UI = os.path.join(LEDELAY, "ui", "index.html")
preset = json.load(open(os.path.join(LEDELAY, "presets", "00-init.json")))   # BASIC: the court title shows under him
WIDTH = 2048

work = tempfile.mkdtemp(prefix="ledelay-card.")
harness = os.path.join(work, "uiprobe")
subprocess.run(["xcrun", "swiftc", "-O", "-o", harness, os.path.join(HERE, "uiprobe.swift")], check=True)

def probe(html, js, w, h, png, wait=1.5):
    p = os.path.join(work, "probe.js"); open(p, "w").write(js)
    r = subprocess.run([harness, html, p, png, str(w), str(h), "2", str(wait)], check=True, capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if line.startswith("[probe] "): return line[8:]
    raise SystemExit("no probe result:\n" + r.stdout + r.stderr)

js = f"""
  const pj={json.dumps(preset)};
  Object.assign(P,pj.params); P.era="2020s"; Host.applyUiState(pj.ui); presetName=pj.name; updatePresetChip(); render();
  let t=performance.now(); last=t; for(let i=0;i<40;i++){{ t+=16; loop(t); }}
  for(const el of document.querySelectorAll('#plugin > *')) if(!el.matches('.court, .brandb')) el.style.display='none';
  document.querySelector('.brandb').style.fontSize='73px';   /* the title 30% bigger than in the plugin */
  document.getAnimations().forEach(a=>{{ try{{a.finish()}}catch(e){{}} }});
  t+=16; loop(t);
  JSON.stringify(document.getElementById('court').getBoundingClientRect());
"""
snap = os.path.join(work, "snap.png")
rect = json.loads(probe(UI, js, 1072, 652, snap))
im = Image.open(snap).convert("RGB")
k = im.width / 1072
im = im.crop(tuple(round(v * k) for v in (rect["left"], rect["top"], rect["right"], rect["bottom"])))
# the court canvas alone (no bezel, none of the plugin's ground above or below it), a quarter narrower, from the middle
# the snapshot's rounding lets a few rows of the bezel in at the bottom: trim whatever is near-black down there
px = im.load(); x = im.width // 2; bottom = im.height
while bottom > 0 and sum(px[x, bottom - 1]) < 120: bottom -= 1
im = im.crop((0, 0, im.width, bottom))
court = im   # the whole court, kept for the tile below
cut = round(im.width * 0.125)
im = im.crop((cut, 0, im.width - cut, im.height))
im = im.resize((WIDTH, round(WIDTH * im.height / im.width)), Image.LANCZOS)
im.save(OUT, optimize=True)
print(f"{os.path.relpath(OUT, SITE)}  {im.size[0]}x{im.size[1]}  {os.path.getsize(OUT) // 1024} KB")

# the home page's channel tile: the same scene, 16:10 (the console's tile), the full height of the court
TILE = os.path.join(SITE, "assets", "ledelay", "tile.jpg")
tw = round(court.height * 16 / 10); x0 = (court.width - tw) // 2
tile = court.crop((x0, 0, x0 + tw, court.height)).resize((1100, round(1100 * 10 / 16)), Image.LANCZOS)
tile.save(TILE, quality=86, optimize=True)
print(f"{os.path.relpath(TILE, SITE)}  {tile.size[0]}x{tile.size[1]}  {os.path.getsize(TILE) // 1024} KB")
