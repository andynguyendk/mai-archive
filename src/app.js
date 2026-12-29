import { loadScene, renderScene } from "/scene.js";
import { attachPicker } from "/pick.js";
import "/menu.js";

const $ = (s) => document.querySelector(s);
const { scene, stories } = await loadScene();

const dlg = $("#reader");
let lang = localStorage.getItem("af-afloat-lang") || "vi";
let current = null;
let openedOnce = false;

const effects = { onPick: (o) => open(o.id) };
const els = renderScene($("#stage"), scene, { onPick: effects.onPick });
const picker = attachPicker($("#stage"), scene, els, {
  onPick: (o) => effects.onPick(o),
  onHover: (o) => {
    const el = $("#pickname");
    const titleOf = (id) => pick(id)?.s.title ?? id;
    // Võng and Lời ru are one painted hammock-and-sleeper figure, so either hover
    // lifts both. Name both stories in the label so the shared shape still reads as
    // two distinct entries rather than a single story.
    const pair = o && (o.id === "lucrezia-vong" || o.id === "mai-loi-ru");
    el.textContent = !o ? "" : pair
      ? `${titleOf("lucrezia-vong")} · ${titleOf("mai-loi-ru")}`
      : titleOf(o.id);
    el.classList.toggle("on", !!o);
  },
});

const NOTICE = {
  vi: "Chưa có bản dịch tiếng Việt. Nội dung dưới đây bằng tiếng Anh.",
  en: "No English translation yet. The text below is in Vietnamese.",
};
const NAV = {
  vi: { home: "Trang chủ", about: "Về dự án" },
  en: { home: "Home", about: "About the project" },
};

function t(key) {
  return scene[key]?.[lang] ?? scene[key]?.vi ?? "";
}

function pageTitle() {
  const title = t("title") || "GIỮA DÒNG";
  const sub = t("subtitle");
  return sub ? `${title} — ${sub}` : title;
}

// An item carries whatever languages exist. When the reader's language is absent we
// show the one that does and say so, rather than an empty dialog.
function pick(id) {
  const set = stories[id];
  if (!set) return null;
  const used = set[lang] ? lang : (set.vi ? "vi" : "en");
  return {
    s: set[used], used, plates: set.plates ?? [], accent: set.accent,
    layout: set.layout ?? "rule", font: set[used]?.font ?? "bellota",
    geom: set.geom ?? null, blocks: set[used]?.blocks ?? [],
    plateRotate: set.plateRotate ?? [],
  };
}

function setLang(next) {
  lang = next;
  localStorage.setItem("af-afloat-lang", lang);
  document.documentElement.lang = lang;
  $("#lang").textContent = lang === "vi" ? "EN" : "VI";
  $("#r-lang").textContent = lang === "vi" ? "EN" : "VI";
  $("#nav-home").textContent = NAV[lang].home;
  $("#nav-about").textContent = NAV[lang].about;
  // The footnote under the painting on a portrait phone. Both languages, because the
  // visitor may have switched either way and the note is the only prose on screen.
  $("#rotate-note").textContent = lang === "vi"
    ? "Hãy xoay ngang điện thoại. Bức tranh đẹp nhất ở chế độ nằm ngang."
    : "Please rotate the phone. The gallery is best experienced in landscape mode.";
  if (!current) document.title = pageTitle();
  for (const o of scene.objects) {
    els.get(o.id)?.setAttribute("aria-label", pick(o.id)?.s.title ?? o.id);
  }
  if (current) open(current, false);
}

const frameCqw = (v, fw) => `${(v / fw * 100).toFixed(4)}cqw`;

// The three stories drawn on their own Figma frames (Khăn chàng, Đinh búa,
// Lời ru) are laid out from content/story-layouts.json: absolute image boxes
// with Figma's own image crop, and text groups placed in the frame's text
// boxes. Positions are in frame pixels against the dialog's width, so the
// 1280-wide frame scales as one piece.
function renderGeom(geom, id, blocks, lang) {
  geom = geom.variants?.[lang] ?? geom;
  const page = $("#r-figma");
  page.hidden = false;
  page.replaceChildren();
  page.style.height = "";
  const fw = geom.frameW;
  const items = [];
  // Block 0 is the author credit (LC Notes / MN Notes). The Figma frames have no box
  // for it, so it sits just above the first text box, in that box's column and type.
  const firstText = [...geom.texts].sort((a, b) => a.y - b.y)[0];
  if (blocks[0] && firstText) {
    const fam = firstText.font === "Bellota Text"
      ? '"Bellota Text", "Palatino Linotype", Palatino, Georgia, serif'
      : `"${firstText.font}", Georgia, serif`;
    const cr = document.createElement("div");
    cr.className = "fcredit";
    cr.style.cssText = `left:${frameCqw(firstText.x, fw)};top:${frameCqw(firstText.y - 7, fw)};width:${frameCqw(firstText.w, fw)};font-family:${fam};font-weight:${firstText.weight ?? 400};font-size:${frameCqw(firstText.fs * 0.68, fw)};line-height:1.25;color:${firstText.color};`;
    cr.innerHTML = blocks[0];
    items.push({ y: firstText.y - 7, el: cr });
  }
  for (const im of geom.images) {
    const holder = document.createElement("div");
    holder.className = "fimg" + (im.src === "decor" ? " fimg--decor" : "");
    // "natural" keeps the crop's proportions instead of stretching it to the Figma
    // box (image 4 of Khăn chàng is a portrait scarf in a landscape box). Fit it inside
    // that box and centre the result; the rest of the plates already match their boxes.
    let bx = im.x, by = im.y, bw = im.w, bh = im.h;
    if (im.fit === "natural" && im.crop) {
      const srcAr = im.crop[0] / im.crop[2];
      const boxAr = bw / bh;
      if (srcAr > boxAr) {
        const nh = bw / srcAr;
        by += (bh - nh) / 2;
        bh = nh;
      } else {
        const nw = bh * srcAr;
        bx += (bw - nw) / 2;
        bw = nw;
      }
    }
    holder.style.cssText = `left:${frameCqw(bx, fw)};top:${frameCqw(by, fw)};width:${frameCqw(bw, fw)};height:${frameCqw(bh, fw)};`;
    holder.style.aspectRatio = `${bw} / ${bh}`;
    holder.style.setProperty("--ar", (bw / bh).toFixed(4));
    const img = new Image();
    img.alt = "";
    img.decoding = "async";
    img.src = `/assets/story/${id}/${im.src === "decor" ? "decor" : im.src}.webp`;
    if (im.crop) {
      const [sx, tx, sy, ty] = im.crop;
      img.style.cssText = `position:absolute;max-width:none;display:block;width:${(100 / sx).toFixed(3)}%;height:${(100 / sy).toFixed(3)}%;left:${(-(tx / sx) * 100).toFixed(3)}%;top:${(-(ty / sy) * 100).toFixed(3)}%;`;
    } else {
      img.style.cssText = `width:100%;height:100%;object-fit:cover;display:block;`;
    }
    if (im.rotate) {
      // Turning the box keeps its centre and lets the crop turn as one piece.
      holder.dataset.rotate = String(im.rotate);
      holder.style.transform = `rotate(${im.rotate}deg)`;
    }
    holder.append(img);
    items.push({ y: im.y, el: holder });
  }
  for (const t of geom.texts) {
    const idx = t.blocks[lang] ?? t.blocks.vi ?? [];
    const div = document.createElement("div");
    div.className = "ftext";
    const fam = t.font === "Bellota Text"
      ? '"Bellota Text", "Palatino Linotype", Palatino, Georgia, serif'
      : `"${t.font}", Georgia, serif`;
    div.style.cssText = `left:${frameCqw(t.x, fw)};top:${frameCqw(t.y, fw)};width:${frameCqw(t.w, fw)};font-family:${fam};font-weight:${t.weight ?? 400};font-style:${t.italic ? "italic" : "normal"};font-size:${frameCqw(t.fs, fw)};line-height:${frameCqw(t.lh, fw)};color:${t.color};`;
    div.innerHTML = idx.map((k) => blocks[k] ?? "").join("");
    items.push({ y: t.y, el: div });
  }
  if (geom.flow) {
    const f = geom.flow;
    const flow = document.createElement("div");
    flow.className = "fflow";
    flow.style.cssText = `left:${frameCqw(f.x, fw)};top:${frameCqw(f.y, fw)};width:${frameCqw(f.w, fw)};font-family:"${f.font}", Georgia, serif;font-size:${frameCqw(f.fs, fw)};line-height:${frameCqw(f.lh, fw)};color:${f.color};`;
    const idx = f.blocks[lang] ?? f.blocks.vi ?? [];
    const tail = f.thenBlocks[lang] ?? f.thenBlocks.vi ?? [];
    flow.innerHTML = idx.map((k) => blocks[k] ?? "").join("");
    // Lời ru: every verse below the designed top section gets the same butterfly
    // cut-out that separates the verses above, so the stanzas read one by one.
    const decor = geom.images.find((im) => im.src === "decor");
    const [dsx, dtx, dsy, dty] = decor?.crop ?? [1, 0, 1, 0];
    for (const v of [...flow.querySelectorAll("p.verse")]) {
      const sep = document.createElement("span");
      sep.className = "verse-sep";
      sep.setAttribute("aria-hidden", "true");
      const bimg = new Image();
      bimg.alt = "";
      bimg.decoding = "async";
      bimg.src = `/assets/story/${id}/decor.webp`;
      bimg.style.cssText = `position:absolute;display:block;max-width:none;width:${(100 / dsx).toFixed(3)}%;height:${(100 / dsy).toFixed(3)}%;left:${(-(dtx / dsx) * 100).toFixed(3)}%;top:${(-(dty / dsy) * 100).toFixed(3)}%;`;
      sep.append(bimg);
      v.parentNode.insertBefore(sep, v);
    }
    const wrap = document.createElement("div");
    wrap.className = "fflow-imgwrap";
    wrap.style.aspectRatio = `${f.thenW} / ${f.thenH}`;
    const img = new Image();
    img.alt = "";
    img.decoding = "async";
    img.src = `/assets/story/${id}/${f.thenImage}.webp`;
    if (f.thenImageCrop) {
      const [sx, tx, sy, ty] = f.thenImageCrop;
      img.style.cssText = `position:absolute;max-width:none;display:block;width:${(100 / sx).toFixed(3)}%;height:${(100 / sy).toFixed(3)}%;left:${(-(tx / sx) * 100).toFixed(3)}%;top:${(-(ty / sy) * 100).toFixed(3)}%;`;
    } else {
      img.style.cssText = `width:100%;height:100%;object-fit:cover;display:block;`;
    }
    wrap.append(img);
    flow.append(wrap);
    const tailBox = document.createElement("div");
    tailBox.innerHTML = tail.map((k) => blocks[k] ?? "").join("");
    flow.append(tailBox);
    items.push({ y: f.y, el: flow });
  }
  // DOM order follows the frame's reading order so the phone layout (which
  // stacks everything in one column) reads top to bottom instead of grouping
  // all the pictures above all the text.
  items.sort((a, b) => a.y - b.y);
  for (const it of items) page.append(it.el);
  const fit = () => {
    let bottom = 0;
    for (const c of page.children) {
      if (c.hidden) continue;
      bottom = Math.max(bottom, c.offsetTop + c.offsetHeight);
    }
    const minH = page.clientWidth * geom.frameH / geom.frameW;
    page.style.height = Math.round(Math.max(bottom + 8, minH)) + "px";
  };
  requestAnimationFrame(fit);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
  for (const img of page.querySelectorAll("img")) img.addEventListener("load", fit, { once: true });
}

function open(id, push = true) {
  const hit = pick(id);
  if (!hit) return;
  const { s, used, plates, accent, layout, font, geom, blocks, plateRotate } = hit;
  current = id;
  $("#r-title").textContent = s.title;
  // The notice is phrased for the reader: their language is the one missing.
  $("#r-note").textContent = used === lang ? "" : NOTICE[lang];
  $("#r-note").hidden = used === lang;
  // Trang 2 rules: plate 1 tops the page on its own; with 3+ plates the last one closes
  // the page under the text; the plates in between run down the left column. The three
  // Figma-exception stories keep every remaining plate in the left column.
  // Portrait or near-square plates stay around 40% wide; genuinely landscape ones go to 75%.
  const shapeOf = (img) => (img.naturalWidth / img.naturalHeight >= 1.25 ? "landscape" : "portrait");
  const hero = $("#r-hero");
  hero.dataset.shape = "";
  hero.onload = () => { hero.dataset.shape = shapeOf(hero); };
  const turn = (deg) => (deg ? `rotate(${deg}deg)` : "");
  hero.src = plates[0] ?? "";
  hero.alt = plates[0] ? `Minh hoạ · Illustration: ${s.title}` : "";
  hero.style.transform = turn(plateRotate[0]);
  const midStart = 1;
  const mid = layout === "figma" ? plates.slice(1) : (plates.length >= 3 ? plates.slice(1, -1) : plates.slice(1));
  const endSrc = layout === "rule" && plates.length >= 3 ? plates[plates.length - 1] : "";
  const col = $("#r-imgs");
  col.dataset.n = String(mid.length);
  col.replaceChildren(...mid.map((src, k) => {
    const img = document.createElement("img");
    img.src = src; img.alt = ""; img.decoding = "async"; img.loading = "lazy";
    img.style.transform = turn(plateRotate[midStart + k]);
    return img;
  }));
  $("#r-cols").classList.toggle("no-imgs", !mid.length);
  const end = $("#r-end");
  end.hidden = !endSrc;
  if (endSrc) {
    const endImg = $("#r-end-img");
    endImg.dataset.shape = "";
    endImg.onload = () => { endImg.dataset.shape = shapeOf(endImg); };
    endImg.src = endSrc;
    endImg.style.transform = turn(plateRotate[plates.length - 1]);
  } else {
    $("#r-end-img").removeAttribute("src");
  }
  dlg.dataset.layout = layout;
  dlg.dataset.id = id;
  if (geom) {
    renderGeom(geom, id, blocks, used);
    dlg.dataset.mode = "geom";
  } else {
    const fp = $("#r-figma");
    fp.hidden = true;
    fp.replaceChildren();
    fp.style.height = "";
    dlg.dataset.mode = "flow";
  }
  dlg.dataset.font = font;
  dlg.style.setProperty("--f-story", font === "lora" ? '"Lora", Georgia, serif' : '"Bellota Text", "Palatino Linotype", Palatino, Georgia, serif');
  dlg.style.setProperty("--acc", accent ?? (layout === "rule" ? "#3b3228" : "#1d1a16"));
  // Trusted content: this HTML is generated at build time by marked from markdown
  // committed in content/stories/, so it cannot carry anything a repo author did not
  // write. Nothing here comes from a URL, storage or network input.
  $("#r-body").innerHTML = s.html;
  if (!dlg.open) dlg.showModal();
  // showModal() restores the scroll offset the dialog had when it was last closed, so
  // the reset has to happen after it (and once more on the next frame, after layout).
  dlg.scrollTop = 0;
  requestAnimationFrame(() => { dlg.scrollTop = 0; });
  if (push && location.hash !== "#/" + id) location.hash = "/" + id;
  document.title = `${s.title} — ${t("title") || "GIỮA DÒNG"}`;
  duck(true);
}

function close() {
  if (dlg.open) dlg.close();
}

// ---------- ambient sound ----------
// The paddle loop fades in on arrival, loops, and drops away while a story is open.
// Browsers refuse audio before a gesture, so it starts on the first interaction of
// any kind; there is no on/off button because the client asked for none and said
// visitors can mute the tab instead.
const amb = $("#amb");
let ambOn = false;
let fade = null;

const AMB_LEVEL = 0.5;
// Only the first pass fades in slowly; returning from a story should not make the
// visitor wait five seconds to hear the music again.
const FADE_IN_MS = 5000;

function fadeTo(to, ms) {
  clearInterval(fade);
  const from = amb.volume;
  const steps = Math.max(1, Math.round(ms / 50));
  let i = 0;
  fade = setInterval(() => {
    i += 1;
    const t = Math.min(1, i / steps);
    const e = t * t * (3 - 2 * t); // smoothstep: no audible corner at either end
    amb.volume = Math.max(0, Math.min(1, from + (to - from) * e));
    if (i >= steps) {
      amb.volume = to;
      clearInterval(fade);
      if (to === 0) amb.pause();
    }
  }, 50);
}

function duck(gone) {
  if (!ambOn) return;
  if (gone) fadeTo(0, 500);
  else {
    if (amb.paused) amb.play().catch(() => {});
    fadeTo(AMB_LEVEL, 900);
  }
}

function startAmbient() {
  if (ambOn) return;
  ambOn = true;
  amb.volume = 0;
  amb.play().then(() => {
    if (current) fadeTo(0, 500);
    else fadeTo(AMB_LEVEL, FADE_IN_MS);
  }).catch(() => { ambOn = false; });
  removeEventListener("pointerdown", startAmbient);
  removeEventListener("keydown", startAmbient);
  removeEventListener("wheel", startAmbient);
}
addEventListener("pointerdown", startAmbient);
addEventListener("keydown", startAmbient);
addEventListener("wheel", startAmbient, { passive: true });

$("#r-close").addEventListener("click", close);
// Close on the backdrop, but only for a press that both started and ended on it.
// A tap on the painting opens this dialog from `pointerup`, and the browser follows that
// with a synthetic click hit-tested against the dialog that now covers the screen. Where
// the tap point falls outside the panel, that click lands on the backdrop and shut the
// story again in the same gesture — the reader saw a flash. Requiring the press to have
// begun on the backdrop separates a real dismiss from that leftover click.
let backdropDown = false;
dlg.addEventListener("pointerdown", (e) => { backdropDown = (e.target === dlg); });
dlg.addEventListener("pointercancel", () => { backdropDown = false; });
dlg.addEventListener("click", (e) => {
  const wasBackdrop = backdropDown;
  backdropDown = false;
  if (e.target === dlg && wasBackdrop) close();
});
dlg.addEventListener("close", () => {
  current = null;
  document.title = pageTitle();
  duck(false);
  if (location.hash) history.replaceState(null, "", location.pathname + location.search);
});

$("#lang").addEventListener("click", () => setLang(lang === "vi" ? "en" : "vi"));
$("#r-lang").addEventListener("click", () => setLang(lang === "vi" ? "en" : "vi"));

addEventListener("hashchange", () => {
  const id = location.hash.replace(/^#\//, "");
  if (id && id !== current) open(id, false);
  else if (!id) close();
});

addEventListener("keydown", (e) => {
  if (e.key === "Escape" && dlg.open) close();
});

setLang(lang);
const initial = location.hash.replace(/^#\//, "");
if (initial) open(initial, false);

