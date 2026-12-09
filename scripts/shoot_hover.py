#!/usr/bin/env python3
"""Render the live scene with one object forced into its hover state.

The wrapper has to be served from the same origin as the page, otherwise the iframe is
cross-origin and `contentDocument` is null: the injected style silently never lands and
the shot comes back looking exactly like the resting page. So the wrapper is written
into the served directory for the duration of the shot, then removed.

  .venv-img/bin/python scripts/shoot_hover.py <object-id> <out.png> [width] [--no-lift]
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
URL = "http://127.0.0.1:8910/"


def main():
    oid = sys.argv[1]
    out = sys.argv[2]
    width = int(sys.argv[3]) if len(sys.argv) > 3 else 1728
    lift = "--no-lift" not in sys.argv
    height = round(width * 985 / 1728)

    scale = "" if lift else "transform:rotate(var(--rot)) scale(1)!important;"

    html = f"""<!doctype html><meta charset="utf-8">
<style>html,body{{margin:0;padding:0;overflow:hidden;background:#f7f1e6}}
iframe{{width:{width}px;height:{height}px;border:0;display:block}}</style>
<iframe id="f" src="/index.html"></iframe>
<script>
const f=document.getElementById('f');
f.addEventListener('load',()=>{{
  const d=f.contentDocument;
  if(!d) return;                       // cross-origin: would silently do nothing
  const tick=()=>{{
    const st=d.querySelector('#stage');
    const o=d.querySelector('[data-id="{oid}"]');
    if(!st||!o||st.dataset.bg!=='ready') return setTimeout(tick,100);
    const s=d.createElement('style');
    s.textContent=`
      .__hov > img:not(.hover-art){{opacity:0!important}}
      .__hov .hover-art{{opacity:1!important;transition:none!important}}
      .__hov{{z-index:999!important;{scale}
        filter:drop-shadow(0 8px 14px rgba(60,40,20,.35))!important}}`;
    d.head.append(s);
    o.classList.add('__hov');
  }};
  tick();
}});
</script>"""

    wrapper = os.path.join(DIST, "__shoot_hover.html")
    with open(wrapper, "w") as fh:
        fh.write(html)
    try:
        subprocess.run([
            "google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox",
            "--hide-scrollbars", f"--window-size={width},{height}",
            "--virtual-time-budget=30000", f"--screenshot={out}",
            URL + "__shoot_hover.html",
        ], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        os.unlink(wrapper)
    print(f"{out} {os.path.getsize(out)//1024}KB")


if __name__ == "__main__":
    main()
