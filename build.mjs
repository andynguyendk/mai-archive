import { readFileSync, writeFileSync, readdirSync, cpSync, mkdirSync, rmSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";
import { execFile as execFileCb } from "node:child_process";
import { promisify } from "node:util";
import { join, dirname } from "node:path";
import matter from "gray-matter";
import { marked } from "marked";

const execFileP = promisify(execFileCb);

const root = dirname(new URL(import.meta.url).pathname);
const r = (...p) => join(root, ...p);

const LANGS = ["vi", "en"];
// A real picture wins over the placeholder SVG; either way the file is named <id>.
const PIC_EXTS = [".jpg", ".jpeg", ".png", ".webp", ".avif", ".svg"];

// Shown on an object whose story has not been delivered yet.
const PENDING = {
  vi: "Câu chữ của đồ vật này đang được hoàn thiện.",
  en: "The text for this object is still being written.",
};

const scene = JSON.parse(readFileSync(r("content/scene.json"), "utf8"));
const errors = [];
const stories = {};
const missingLang = [];

// Trang 2 layout rules ("Bộ quy tắc dàn trang"): every story follows the standard template
// (Cánh cửa is its Figma sample) except the three objects drawn on their own frames.
const FIGMA_LAYOUT = new Set(["mai-khan-chang", "mai-dinh-bua", "mai-loi-ru"]);

// Direct speech sits in curly quotes and is set in italics; narration stays upright.
// Only quote pairs outside HTML tags are touched.
const italicQuotes = (html) => html
  .split(/(<[^>]*>)/)
  .map((part, i) => (i % 2 ? part : part.replace(/“([^”<]+)”/g, "“<em>$1</em>”")))
  .join("");

const wordCount = (html) => (html.replace(/<[^>]*>/g, " ").match(/[\p{L}\p{N}]+/gu) || []).length;

for (const f of readdirSync(r("content/stories"))) {
  const m = f.match(/^(.+)\.(vi|en)\.md$/);
  if (!m) { errors.push(`bad filename: ${f} (want <id>.vi.md / <id>.en.md)`); continue; }
  const [, id, lang] = m;
  const { data, content } = matter(readFileSync(r("content/stories", f), "utf8"));
  if (data.id && data.id !== id) errors.push(`${f}: frontmatter id "${data.id}" != filename "${id}"`);
  if (data.lang && data.lang !== lang) errors.push(`${f}: frontmatter lang "${data.lang}" != filename lang "${lang}"`);
  if (!data.title) errors.push(`${f}: missing title`);
  if (!data.author) errors.push(`${f}: missing author (rendered as the credit line)`);
  let html = marked.parse(content);
  if (!FIGMA_LAYOUT.has(id)) html = italicQuotes(html);
  const words = wordCount(html);
  (stories[id] ??= {})[lang] = {
    title: data.title ?? id,
    author: data.author ?? "",
    html,
    words,
    // Under 300 words Bellota Text, over 300 Lora (the rules give the cut at 300).
    font: words > 300 ? "lora" : "bellota",
  };
}

const seen = new Set();
for (const o of scene.objects) {
  if (seen.has(o.id)) errors.push(`duplicate object id: ${o.id}`);
  seen.add(o.id);
  for (const k of ["x", "y", "w", "rot"]) {
    if (typeof o[k] !== "number") errors.push(`${o.id}: ${k} missing or not a number`);
  }
  if (o.x < -20 || o.x > 120 || o.y < -20 || o.y > 120) errors.push(`${o.id}: x/y outside -20..120 (${o.x}, ${o.y})`);
  if (!(o.w > 0 && o.w <= 100)) errors.push(`${o.id}: w must be 0-100`);

  const pic = PIC_EXTS.map((e) => r("assets/obj", o.id + e)).find((p) => existsSync(p));
  if (!pic) errors.push(`${o.id}: no picture at assets/obj/${o.id}.{jpg,png,webp,avif,svg}`);
  else o.src = `/assets/obj/${o.id}${pic.slice(pic.lastIndexOf("."))}`;
}

// An object may ship before its text arrives. It stays on the canvas and opens a short
// notice instead of a story, so the composition is complete without inventing copy.
const pending = new Set();
for (const o of scene.objects) {
  if (LANGS.some((l) => stories[o.id]?.[l])) continue;
  if (!o.title?.vi) {
    errors.push(`${o.id}: no story in any language and no fallback title`);
    continue;
  }
  pending.add(o.id);
  stories[o.id] = {};
  for (const lang of LANGS) {
    stories[o.id][lang] = {
      title: o.title[lang] ?? o.title.vi,
      author: "",
      pending: true,
      font: "bellota",
      html: `<p class="pending">${PENDING[lang]}</p>`,
    };
  }
}
for (const id of Object.keys(stories)) if (!seen.has(id)) errors.push(`${id}: story exists but object is not in scene.json`);

// Story plates: the numbered images in the object's delivery folder (see scripts/story_assets.py).
// 1 is the object plate that tops the page, the rest are the story illustrations in order.
const storyImages = (id) => {
  const dir = r("assets/story", id);
  if (!existsSync(dir)) return [];
  return readdirSync(dir)
    .filter((f) => /^\d+\.webp$/.test(f))
    .sort((a, b) => parseInt(a) - parseInt(b))
    .map((f) => `/assets/story/${id}/${f}`);
};
// The Figma exceptions keep their framed colours: Khăn and Đinh búa deep red, Lời ru blue.
// Every other story uses the standard brown the rules give for the text (#3b3228).
const ACCENT = { "mai-khan-chang": "#830e10", "mai-dinh-bua": "#830e10", "mai-loi-ru": "#1b487b" };
const accentFor = (id) => ACCENT[id];
for (const id of Object.keys(stories)) {
  const imgs = storyImages(id);
  if (!imgs.length) errors.push(`${id}: no story images at assets/story/${id}/*.webp`);
  // Shared by both languages, so kept once at the story's root rather than inside vi/en:
  // duplicating the plate list doubles the images a single-file export has to inline.
  stories[id].plates = imgs;
  stories[id].layout = FIGMA_LAYOUT.has(id) ? "figma" : "rule";
  const accent = accentFor(id);
  for (const lang of LANGS) {
    if (stories[id][lang]) stories[id][lang].accent = accent;
  }
  if (accent) stories[id].accent = accent;
}

if (errors.length) {
  console.error("build failed:\n  " + errors.join("\n  "));
  process.exit(1);
}

for (const id of Object.keys(stories)) {
  const have = LANGS.filter((l) => stories[id][l]);
  if (have.length < LANGS.length) missingLang.push(`${id} (${have.join(",")})`);
}

rmSync(r("dist"), { recursive: true, force: true });
mkdirSync(r("dist"), { recursive: true });
cpSync(r("src"), r("dist"), { recursive: true });
cpSync(r("assets"), r("dist/assets"), { recursive: true });

// cache-bust local assets so a redeploy actually reaches browsers holding the old CSS/JS
const stamp = (f) => createHash("sha1").update(readFileSync(r("src", f))).digest("hex").slice(0, 8);
const pageFiles = ["index.html", "arrange.html", "about/index.html"];
for (const f of ["style.css", "app.js", "scene.js", "arrange.js", "about.js", "menu.js"]) {
  const v = stamp(f);
  const ref = f === "about.js" ? "/about.js" : `/${f}`;
  for (const page of pageFiles) {
    const p = r("dist", page);
    if (!existsSync(p)) continue;
    const src = readFileSync(p, "utf8");
    writeFileSync(p, src.replaceAll(`"${ref}"`, `"${ref}?v=${v}"`));
  }
}
writeFileSync(r("dist/scene.json"), JSON.stringify(scene));
writeFileSync(r("dist/stories.json"), JSON.stringify(stories));

// Inline a tiny copy of the background into every page so the blue wash is on screen
// with the HTML, before any image request has finished. Without it a slow connection
// shows the object plates scattered on bare paper: the plates are small and land first,
// while the full background is the heaviest file on the page. 64x36 is enough to carry
// the colour and composition; it is scaled up and painted over by the real image.
{
  const lqip = await execFileP("python3", ["-c", `
import base64, io, sys
from PIL import Image
im = Image.open(${JSON.stringify(r("assets", "bg.webp"))}).convert("RGB")
im = im.resize((64, 36), Image.LANCZOS)
b = io.BytesIO()
im.save(b, "WEBP", quality=55, method=6)
sys.stdout.write(base64.b64encode(b.getvalue()).decode())
`]).catch(() => null);
  const b64 = lqip && lqip.stdout.trim();
  if (b64) {
    const rule = `:root{--bg-lqip:url("data:image/webp;base64,${b64}")}`;
    for (const page of pageFiles) {
      const p = r("dist", page);
      if (!existsSync(p)) continue;
      writeFileSync(p, readFileSync(p, "utf8").replace("</head>", `<style>${rule}</style>\n</head>`));
    }
    console.log(`  inline background placeholder: ${Math.round(b64.length * 3 / 4)} bytes`);
  } else {
    console.log("  ! could not build the inline background placeholder (need python3 + Pillow)");
  }
}

// About page: one JSON per language, read at runtime so the language switch is instant.
for (const lang of LANGS) {
  const p = r("content", `about.${lang}.md`);
  if (!existsSync(p)) continue;
  const { data, content } = matter(readFileSync(p, "utf8"));
  writeFileSync(r("dist", `about.${lang}.json`),
    JSON.stringify({ title: data.title ?? "", html: marked.parse(content) }));
}

const placeholders = scene.objects.filter((o) => o.src.endsWith(".svg")).length;
console.log(`built ${scene.objects.length} objects, ${Object.keys(stories).length} stories -> dist/`);
if (placeholders) console.log(`  ${placeholders} object(s) on placeholder art (no raster picture yet)`);
if (missingLang.length) console.log(`  single-language, shown with a fallback notice: ${missingLang.join(", ")}`);
