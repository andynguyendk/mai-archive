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
    el.textContent = o ? (pick(o.id)?.s.title ?? o.id) : "";
    el.classList.toggle("on", !!o);
  },
});

const CREDIT = { vi: "Bởi", en: "By" };
const NOTICE = {
  vi: "Chưa có bản dịch tiếng Việt. Nội dung dưới đây bằng tiếng Anh.",
  en: "No English translation yet. The text below is in Vietnamese.",
};
const NAV = {
  vi: { home: "Trang chủ", about: "Về dự án" },
  en: { home: "Home", about: "About the project" },
};
// The hint has to describe the gesture the device actually has. A phone cannot hover, and
// since the first tap now raises an object to show its cut-out, "hover to look, click to
// read" would be telling a phone user to do something impossible.
const HINT = {
  vi: { pointer: "Rê để xem · Bấm để đọc", touch: "Giữ để xem · Bấm để đọc" },
  en: { pointer: "Hover to look · Click to read", touch: "Hold to look · Tap to read" },
};
// Read the device from a capability that a desktop browser cannot fake wrongly. Media
// queries alone are not enough: a browser can report no hover while a mouse sits in front
// of it (headless runs and some Linux sessions do exactly that), which would print the
// touch wording to a mouse user. So trust `pointer: coarse` for the first paint, then let
// the first real touch correct it either way.
let inputKind = window.matchMedia("(pointer: coarse)").matches ? "touch" : "pointer";
const paintHint = () => { $("#hint").textContent = HINT[lang][inputKind]; };
window.addEventListener("pointerdown", (e) => {
  if (e.pointerType !== "touch" || inputKind === "touch") return;
  inputKind = "touch";
  paintHint();
}, { capture: true });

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
  paintHint();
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

function open(id, push = true) {
  const hit = pick(id);
  if (!hit) return;
  const { s, used, plates, accent, layout, font } = hit;
  current = id;
  const order = scene.objects.findIndex((o) => o.id === id) + 1;
  $("#r-id").textContent = `${String(order).padStart(2, "0")} / ${String(scene.objects.length).padStart(2, "0")}`;
  $("#r-title").textContent = s.title;
  $("#r-by").textContent = s.author ? `${CREDIT[used] ?? ""} ${s.author}`.trim() : "";
  $("#r-by").hidden = !s.author;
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
  hero.src = plates[0] ?? "";
  hero.alt = plates[0] ? `Minh hoạ · Illustration: ${s.title}` : "";
  const mid = layout === "figma" ? plates.slice(1) : (plates.length >= 3 ? plates.slice(1, -1) : plates.slice(1));
  const endSrc = layout === "rule" && plates.length >= 3 ? plates[plates.length - 1] : "";
  const col = $("#r-imgs");
  col.dataset.n = String(mid.length);
  col.replaceChildren(...mid.map((src) => {
    const img = document.createElement("img");
    img.src = src; img.alt = ""; img.decoding = "async"; img.loading = "lazy";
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
  } else {
    $("#r-end-img").removeAttribute("src");
  }
  dlg.dataset.layout = layout;
  dlg.dataset.font = font;
  dlg.style.setProperty("--f-story", font === "lora" ? '"Lora", Georgia, serif' : '"Bellota Text", "Palatino Linotype", Palatino, Georgia, serif');
  dlg.style.setProperty("--acc", accent ?? (layout === "rule" ? "#3b3228" : "#1d1a16"));
  // Trusted content: this HTML is generated at build time by marked from markdown
  // committed in content/stories/, so it cannot carry anything a repo author did not
  // write. Nothing here comes from a URL, storage or network input.
  $("#r-body").innerHTML = s.html;
  dlg.scrollTop = 0;
  if (!dlg.open) dlg.showModal();
  if (push && location.hash !== "#/" + id) location.hash = "/" + id;
  document.title = `${s.title} — ${t("title") || "GIỮA DÒNG"}`;
  duck(true);
  if (!openedOnce) {
    openedOnce = true;
    $("#hint").classList.add("gone");
  }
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

setTimeout(() => $("#hint").classList.add("gone"), 7000);
