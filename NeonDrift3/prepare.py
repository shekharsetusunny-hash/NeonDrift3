import pathlib, posixpath, re, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
ASSETS = ROOT / "app/src/main/assets"
BASE = "https://unpkg.com/three@0.160.0/"
seen = set()

def download(path):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "neon-build"})
    data = urllib.request.urlopen(req, timeout=60).read()
    out = ASSETS / "three" / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return data

def fetch(path):
    if path in seen:
        return
    seen.add(path)
    text = download(path).decode("utf-8")
    for spec in re.findall(r"""(?:from|import)\s*['"](\.{1,2}/[^'"]+)['"]""", text):
        fetch(posixpath.normpath(posixpath.join(posixpath.dirname(path), spec)))

html = (ROOT / "original/index.html").read_text(encoding="utf-8")

def patch(old, new):
    global html
    if html.count(old) != 1:
        raise SystemExit(f"Patch anchor not found exactly once: {old}")
    html = html.replace(old, new)

patch("https://unpkg.com/three@0.160.0/build/three.module.js", "./three/build/three.module.js")
patch("https://unpkg.com/three@0.160.0/examples/jsm/", "./three/examples/jsm/")
patch(" (internet required)", "")
patch("if(ac){if(ac.state==='suspended')ac.resume();return;}",
      "if(ac){if(ac.state!=='running'&&ac.state!=='closed')ac.resume().catch(()=>{});return;}")
patch("src.connect(f).connect(boostGain).connect(master); src.start();",
      "src.connect(f).connect(boostGain).connect(master); src.start(); ac.resume().catch(()=>{});")
patch("</style>", """#ui{touch-action:pan-y;overscroll-behavior:contain}
@media (max-height:500px){
 h1{font-size:38px} h2{margin:0 0 4px} p{margin:4px 0}
 button.main{display:inline-block;width:230px;margin:4px}
}
</style>""")
patch("show('main');", """window.androidPause=()=>{resetInput();pause();ac?.suspend().catch(()=>{});};
window.androidResume=()=>{ac?.resume().catch(()=>{});};
window.androidBack=()=>{
  if(state==='play'){pause();return true;}
  if(state==='pause'){resume();return true;}
  if(state==='over'){toMenu('main');return true;}
  if(screen!=='main'){show('main');return true;}
  return false;
};
addEventListener('pointerup',()=>{if(ac&&ac.state!=='running')initAudio();},true);
show('main');""")

ASSETS.mkdir(parents=True, exist_ok=True)
(ASSETS / "index.html").write_text(html, encoding="utf-8")

for module in ["build/three.module.js"] + [
        f"examples/jsm/postprocessing/{n}.js"
        for n in ("EffectComposer", "RenderPass", "UnrealBloomPass", "OutputPass")]:
    fetch(module)
download("LICENSE")
print(f"Ready: index.html and {len(seen)} Three.js modules")
