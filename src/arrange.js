import { loadScene, renderScene, place } from "/scene.js";

// ---- config ----
const REPO = "andynguyendk/mai-archive";
const BRANCH = "main";
const PATH = "content/scene.json";
// ----------------

const $ = (s) => document.querySelector(s);
const { scene } = await loadScene();
const stage = $("#stage");
const els = renderScene(stage, scene, { edit: true });
const byId = new Map(scene.objects.map((o) => [o.id, o]));

let sel = null;

function select(o) {
  document.querySelectorAll(".obj.edit.sel").forEach((el) => el.classList.remove("sel"));
  sel = o;
  if (!o) {
    $("#panel").hidden = true;
    return;
  }
  els.get(o.id)?.classList.add("sel");
  $("#panel").hidden = false;
  $("#p-name").textContent = o.id;
  $("#p-rot").value = o.rot;
  $("#p-rot-v").textContent = Math.round(o.rot) + "°";
  $("#p-size").value = o.w;
  $("#p-size-v").textContent = o.w.toFixed(1) + "%";
}

function clamp(v, a, b) {
  return Math.min(b, Math.max(a, v));
}

function renumber() {
  [...scene.objects].sort((a, b) => a.z - b.z).forEach((o, i) => {
    o.z = i + 1;
    els.get(o.id).style.zIndex = o.z;
  });
}

// ---- drag ----
let drag = null;
stage.addEventListener("pointerdown", (e) => {
  const el = e.target.closest(".obj");
  if (!el) return;
  e.preventDefault();
  const o = byId.get(el.dataset.id);
  select(o);
  const r = stage.getBoundingClientRect();
  drag = { o, el, r, px: e.clientX, py: e.clientY, x: o.x, y: o.y };
  el.setPointerCapture(e.pointerId);
  el.style.cursor = "grabbing";
});
stage.addEventListener("pointermove", (e) => {
  if (!drag) return;
  drag.o.x = clamp(+(drag.x + ((e.clientX - drag.px) / drag.r.width) * 100).toFixed(2), -20, 120);
  drag.o.y = clamp(+(drag.y + ((e.clientY - drag.py) / drag.r.height) * 100).toFixed(2), -20, 120);
  place(drag.el, drag.o);
  dirty();
});
stage.addEventListener("pointerup", (e) => {
  if (!drag) return;
  drag.el.style.cursor = "grab";
  drag = null;
});
stage.addEventListener("pointercancel", () => (drag = null));

// click empty space clears selection
stage.addEventListener("click", (e) => {
  if (!e.target.closest(".obj")) select(null);
});

// ---- keyboard nudge ----
stage.addEventListener("keydown", (e) => {
  const el = e.target.closest(".obj");
  if (!el) return;
  const o = byId.get(el.dataset.id);
  const step = e.shiftKey ? 1 : 0.1;
  const moves = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] };
  const m = moves[e.key];
  if (!m) return;
  e.preventDefault();
  select(o);
  o.x = clamp(+(o.x + m[0]).toFixed(2), -20, 120);
  o.y = clamp(+(o.y + m[1]).toFixed(2), -20, 120);
  place(el, o);
  dirty();
});

// ---- panel ----
$("#p-rot").addEventListener("input", (e) => {
  if (!sel) return;
  sel.rot = +e.target.value;
  $("#p-rot-v").textContent = Math.round(sel.rot) + "°";
  place(els.get(sel.id), sel);
  dirty();
});
$("#p-size").addEventListener("input", (e) => {
  if (!sel) return;
  sel.w = +e.target.value;
  $("#p-size-v").textContent = sel.w.toFixed(1) + "%";
  place(els.get(sel.id), sel);
  dirty();
});
$("#p-up").addEventListener("click", () => {
  if (!sel) return;
  sel.z = Math.max(...scene.objects.map((o) => o.z)) + 1;
  renumber();
  dirty();
});
$("#p-down").addEventListener("click", () => {
  if (!sel) return;
  sel.z = Math.min(...scene.objects.map((o) => o.z)) - 1;
  renumber();
  dirty();
});
$("#p-desel").addEventListener("click", () => select(null));

// ---- save ----
function status(msg, isError) {
  $("#status").textContent = msg;
  $("#status").style.color = isError ? "#8c2f2f" : "";
}

function dirty() {
  status("chưa lưu");
}

const b64 = (str) => {
  const bytes = new TextEncoder().encode(str);
  let s = "";
  for (const b of bytes) s += String.fromCharCode(b);
  return btoa(s);
};

async function save() {
  let token = localStorage.getItem("mai-pat");
  if (!token) {
    token = prompt("Dán GitHub token (fine-grained, chỉ repo này, quyền Contents: Read & Write):")?.trim();
    if (!token) return;
    localStorage.setItem("mai-pat", token);
  }
  const btn = $("#save");
  btn.disabled = true;
  status("đang lưu…");
  try {
    const headers = { Authorization: `Bearer ${token}`, Accept: "application/vnd.github+json" };
    const meta = await fetch(`https://api.github.com/repos/${REPO}/contents/${PATH}?ref=${BRANCH}`, { headers });
    if (meta.status === 401) throw new Error("token không hợp lệ (401)");
    const sha = meta.ok ? (await meta.json()).sha : undefined;

    const body = JSON.stringify({ ...scene, objects: [...scene.objects].sort((a, b) => a.z - b.z) }, null, 2) + "\n";
    const res = await fetch(`https://api.github.com/repos/${REPO}/contents/${PATH}`, {
      method: "PUT",
      headers: { ...headers, "Content-Type": "application/json" },
      body: JSON.stringify({
        message: `arrange: ${scene.objects.length} objects (${new Date().toISOString().slice(0, 16).replace("T", " ")})`,
        content: b64(body),
        branch: BRANCH,
        ...(sha ? { sha } : {}),
      }),
    });
    if (!res.ok) throw new Error(`${res.status} ${(await res.json().catch(() => ({}))).message ?? ""}`);
    status("đã lưu · Cloudflare sẽ build lại trong ~1 phút");
  } catch (err) {
    status(String(err.message || err), true);
  } finally {
    btn.disabled = false;
  }
}

$("#save").addEventListener("click", save);

// one visible sanity check that the pending payload is what the site will read
window.__sceneCheck = () => {
  const bad = scene.objects.filter((o) => !(o.w > 0) || o.x < -20 || o.x > 120 || o.y < -20 || o.y > 120);
  console.assert(bad.length === 0, "objects outside bounds", bad);
  return bad.length === 0;
};
