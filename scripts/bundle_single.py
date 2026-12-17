#!/usr/bin/env python3
"""Bundle the built site into one HTML file you can open by double-clicking.

Not a reimplementation: it reads dist/ as built, so what you get is the same page, the
same CSS and the same JS. Everything that was a separate request is inlined:

  - style.css            -> <style>
  - app.js + scene.js + pick.js -> one inline module (imports/exports stripped, order
                           preserved), which is what lets it run from file://
  - scene.json, stories.json    -> inline <script type="application/json">
  - every image          -> data: URI
  - the paddle loop      -> data: URI, or dropped if it would bloat the file

The page loads its own data with fetch(), which file:// blocks, so the two JSON blobs are
also exposed as globals and fetch is shimmed for exactly those two paths. Nothing else
about the app changes.

  .venv-img/bin/python scripts/bundle_single.py [out.html]
"""
import base64
import json
import mimetypes
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
OUT = os.path.join(ROOT, "giua-dong-single.html")


def data_uri(path):
    full = os.path.join(DIST, path.lstrip("/"))
    mime = mimetypes.guess_type(full)[0] or "application/octet-stream"
    if full.endswith(".webp"):
        mime = "image/webp"
    with open(full, "rb") as fh:
        return "data:%s;base64,%s" % (mime, base64.b64encode(fh.read()).decode())


def strip_modules(js):
    """Drop module syntax so the three files can share one scope."""
    js = re.sub(r"^\s*import\s+[^;]+;\s*$", "", js, flags=re.M)
    js = re.sub(r"^export\s+", "", js, flags=re.M)
    return js


def inline_images(text, seen):
    """Rewrite every /assets/... reference to a data URI, once per unique file."""
    def repl(m):
        path = m.group(1)
        if path not in seen:
            try:
                seen[path] = data_uri(path)
            except FileNotFoundError:
                return m.group(0)
        return seen[path]

    return re.sub(r'"(/assets/[^"]+)"', lambda m: '"%s"' % repl(m), text)


def main():
    out_path = os.path.join(ROOT, "giua-dong-single.html")
    if len(sys.argv) > 1:
        out_path = sys.argv[1]

    html = open(os.path.join(DIST, "index.html"), encoding="utf-8").read()
    css = open(os.path.join(DIST, "style.css"), encoding="utf-8").read()

    parts = []
    for name in ("scene.js", "pick.js", "menu.js", "app.js"):
        parts.append(strip_modules(open(os.path.join(DIST, name), encoding="utf-8").read()))
    js = "\n\n".join(parts)

    scene = json.load(open(os.path.join(DIST, "scene.json"), encoding="utf-8"))
    stories = json.load(open(os.path.join(DIST, "stories.json"), encoding="utf-8"))

    used = {}
    # Images inside the scene data, then inside the CSS, then the markup itself.
    scene_txt = inline_images(json.dumps(scene, ensure_ascii=False), used)
    # The story pages carry their own plates (hero + left-column illustrations); inline them too
    # or the single file would show a story with a broken picture.
    stories_txt = inline_images(json.dumps(stories, ensure_ascii=False), used)
    css = re.sub(r'url\("?(/assets/[^")]+)"?\)',
                 lambda m: 'url("%s")' % used.setdefault(
                     m.group(1), data_uri(m.group(1)) if os.path.exists(
                         os.path.join(DIST, m.group(1).lstrip("/"))) else m.group(1)),
                 css)

    # Backdrop for the reader dialog, if the CSS names one.
    for m in re.finditer(r'url\((?:"|\')?(/assets/[^)"\']+)', css):
        p = m.group(1)
        if p not in used and os.path.exists(os.path.join(DIST, p.lstrip("/"))):
            used[p] = data_uri(p)

    shim = (
        '<script>\n'
        'window.__SCENE__ = ' + scene_txt + ';\n'
        'window.__STORIES__ = ' + stories_txt + ';\n'
        '(function(){\n'
        '  const real = window.fetch ? window.fetch.bind(window) : null;\n'
        '  const canned = {"/scene.json": window.__SCENE__, "/stories.json": window.__STORIES__};\n'
        '  window.fetch = function(input, init){\n'
        '    const url = typeof input === "string" ? input : (input && input.url) || "";\n'
        '    const key = url.split("?")[0].replace(/^.*?(\\/(scene|stories)\\.json)$/, "$1");\n'
        '    if (canned[key]) {\n'
        '      return Promise.resolve(new Response(JSON.stringify(canned[key]),\n'
        '        {status: 200, headers: {"Content-Type": "application/json"}}));\n'
        '    }\n'
        '    return real ? real(input, init) : Promise.reject(new Error("no fetch"));\n'
        '  };\n'
        '})();\n'
        '</script>'
    )

    # Audio is included when it fits: the paddle loop is part of the piece, and it only
    # starts on first interaction, so it costs nothing until the visitor moves.
    audio = ""
    for cand in ("assets/audio/paddle.opus", "assets/audio/paddle.mp3"):
        full = os.path.join(DIST, cand)
        if os.path.exists(full) and os.path.getsize(full) < 1_500_000:
            audio = '<audio id="amb" loop preload="none" src="%s"></audio>' % data_uri("/" + cand)
            break

    html = re.sub(r'<link rel="stylesheet" href="/style\.css[^"]*">',
                  lambda m: "<style>\n%s\n</style>" % css, html)
    body_html = html.split("<body>", 1)[1] if "<body>" in html else html

    # Markup images -> data URIs.
    for path, uri in list(used.items()):
        body_html = body_html.replace('"%s"' % path, '"%s"' % uri)

    # Swap the external module for the inlined one plus the data shim.
    # The replacement goes through a lambda: re.sub interprets backslashes in a plain
    # replacement string, which silently turned the JSON's escaped \n into real newlines
    # and broke every string literal in the embedded stories.
    payload = shim + '\n<script type="module">\n' + js + '\n</script>'
    body_html = re.sub(r'<script type="module" src="/app\.js[^"]*"></script>',
                       lambda m: payload, body_html)
    if audio:
        body_html = re.sub(r'<audio id="amb".*?</audio>', audio, body_html, flags=re.S)

    head_rest = html.split("<body>", 1)[0] + "<body>"
    # Drop the og:image URL, which would point at a file that no longer exists.
    head_rest = re.sub(r'<meta property="og:image"[^>]*>\n?', "", head_rest)

    final = head_rest + body_html
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(final)

    mb = os.path.getsize(out_path) / (1024 * 1024)
    print("%s  %.2f MB  (%d assets inlined)" % (out_path, mb, len(used)))


if __name__ == "__main__":
    main()
