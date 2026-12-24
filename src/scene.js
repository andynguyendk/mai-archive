export async function loadScene() {
  const get = (p) => fetch(p).then((r) => {
    if (!r.ok) throw new Error(`${p}: ${r.status}`);
    return r.json();
  });
  const [scene, stories] = await Promise.all([get("/scene.json"), get("/stories.json")]);
  return { scene, stories };
}

// Draws the scene. `edit` renders non-interactive handles instead of buttons.
export function renderScene(stage, scene, { onPick, edit = false } = {}) {
  // The background arrives in the markup so it can start downloading during parse.
  // Keep it and replace everything else, instead of clearing the stage and rebuilding
  // it in JS, which put the heaviest asset last in the queue.
  let bg = stage.querySelector(":scope > img.bg");
  if (!bg) {
    bg = document.createElement("img");
    bg.className = "bg";
    bg.alt = "";
    bg.draggable = false;
    stage.prepend(bg);
  }
  if (bg.getAttribute("src") !== scene.background) {
    bg.src = scene.background;
  }
  bg.decoding = "async";
  // Everything except the background and the floating controls. The controls live in the
  // stage so they can be positioned against the painting, and clearing them here wiped the
  // language and menu buttons off the page.
  for (const child of [...stage.children]) {
    if (child === bg || child.matches(".chrome")) continue;
    child.remove();
  }
  // Hold the objects back until the background has actually painted. On a slow link the
  // plates are small and land long before the background does, which left the collage
  // floating on empty paper. CSS keeps them hidden while data-bg is "pending"; the
  // background is what the visitor should see first, so the plates simply wait for it.
  const revealObjects = () => stage.dataset.bg = "ready";
  if (bg.complete && bg.naturalWidth > 0) {
    revealObjects();
  } else {
    stage.dataset.bg = "pending";
    bg.addEventListener("load", revealObjects, { once: true });
    bg.addEventListener("error", revealObjects, { once: true });
  }
  // The composition is fixed; a press-and-move should never drag a plate out of it.
  stage.addEventListener("dragstart", (e) => e.preventDefault());
  stage.style.setProperty("--ar", (scene.aspect?.[0] ?? 16) / (scene.aspect?.[1] ?? 10));

  const els = new Map();
  for (const o of [...scene.objects].sort((a, b) => a.z - b.z)) {
    const el = document.createElement(edit ? "div" : "button");
    el.className = edit ? "obj edit" : "obj";
    el.dataset.id = o.id;
    if (edit) {
      el.tabIndex = 0;
      el.style.cursor = "grab";
    } else {
      el.type = "button";
      el.setAttribute("aria-label", o.id);
      el.addEventListener("click", () => onPick?.(o));
    }
    place(el, o);
    const img = document.createElement("img");
    img.src = o.src;
    img.alt = "";
    img.decoding = "async";
    img.draggable = false;
    el.append(img);
    // Every object also carries its own art, cut from the artist's plate. The resting
    // plate is recovered from the composited frame: it reproduces Figma exactly, but an
    // object that is not topmost only owns part of its own silhouette and borrows the
    // rest from its neighbours. Scaling that on hover dragged the neighbours' pixels
    // along, and left the borrowed part behind. So on hover the recovered plate fades
    // out and this one fades in: the lift then shows the object on its own.
    if (o.hover) {
      const hov = document.createElement("img");
      hov.className = "hover-art";
      hov.src = o.hover;
      hov.alt = "";
      hov.decoding = "async";
      hov.draggable = false;
      if (o.hoverScale && o.hoverScale !== 1) {
        // Some lifts have to be seen larger than the rectangle the object occupies. The
        // lift grows about the box's centre, then slides back inside the frame if that
        // would carry it over an edge, so it is never cropped by the canvas. Only the
        // picture grows: the box, and with it the pick area, stays where the layout put it.
        const s = o.hoverScale;
        const spanW = o.w * s;
        const spanH = o.h * s;
        // A hair of margin, so a lift that has to give way to an edge sits beside it
        // rather than kissing it.
        // The lift also grows 1.09x when it is picked, so the margin has to be a little
        // wider than the gap it leaves on screen.
        const pad = 2;
        const left = Math.min(Math.max(o.x + (o.w - spanW) / 2, pad), 100 - spanW - pad);
        const top = Math.min(Math.max(o.y + (o.h - spanH) / 2, pad), 100 - spanH - pad);
        hov.style.width = s * 100 + "%";
        hov.style.height = s * 100 + "%";
        hov.style.left = ((left - o.x) / o.w) * 100 + "%";
        hov.style.top = ((top - o.y) / o.h) * 100 + "%";
      }
      el.append(hov);
    }
    stage.append(el);
    els.set(o.id, el);
  }
  // Boxes are percentages, so an edge can land a fraction short of a pixel row and the
  // last sliver of plate is clipped: bare paper then shows as a one-pixel bright seam
  // along part of the object's edge (the wardrobe's bottom, the net's right side).
  // Snap every edge outward to the device-pixel grid, at layout and on every resize,
  // so a plate always covers the pixel rows its box owns. Overlap that this adds is
  // between copies of the same frame, so it cannot change the resting picture.
  if (!edit) {
    const snap = () => {
      const W = stage.clientWidth, H = stage.clientHeight;
      if (!W || !H) return;
      const dpr = window.devicePixelRatio || 1;
      const q = (v, upto) => (upto ? Math.ceil(v * dpr) : Math.floor(v * dpr)) / dpr;
      for (const o of scene.objects) {
        const el = els.get(o.id);
        if (!el) continue;
        const l = q(o.x / 100 * W, false), t = q(o.y / 100 * H, false);
        const r = q((o.x + o.w) / 100 * W, true), b = q((o.y + o.h) / 100 * H, true);
        el.style.left = l + "px";
        el.style.top = t + "px";
        el.style.width = (r - l) + "px";
        el.style.height = (b - t) + "px";
      }
    };
    snap();
    new ResizeObserver(snap).observe(stage);
  }
  return els;
}

export function place(el, o) {
  // x,y are the top-left corner as a percentage of the frame, w and h its size in
  // percent. Fills are STRETCH in the source file, so both dimensions are set and
  // the image is stretched to match; rotation happens about the centre.
  el.style.left = o.x + "%";
  el.style.top = o.y + "%";
  el.style.width = o.w + "%";
  el.style.height = o.h + "%";
  el.style.setProperty("--rot", (o.rot || 0) + "deg");
  el.style.zIndex = o.z;
  if (o.opacity != null && o.opacity !== 1) el.style.opacity = o.opacity;
}
