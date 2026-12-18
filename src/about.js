import "/menu.js";

const $ = (s) => document.querySelector(s);
let lang = localStorage.getItem("af-afloat-lang") || "vi";

const NAV = {
  vi: { home: "Trang chủ", about: "Về dự án" },
  en: { home: "Home", about: "About the project" },
};
const TITLE = {
  vi: "Về dự án — GIỮA DÒNG",
  en: "About the project — AFLOAT",
};

const mount = $("#about");

// Text comes from content/about.<lang>.md via the build; it is authored in the repo,
// never from a URL or user input, so rendering it as HTML is safe here.
async function show(next) {
  const r = await fetch(`/about.${next}.json`);
  if (!r.ok) throw new Error(`about.${next}: ${r.status}`);
  const data = await r.json();
  const template = document.createElement("template");
  template.innerHTML = data.html;
  const team = template.content.querySelector(".ab-team");
  const project = template.content.querySelector(".ab-about");
  const teamCopy = team?.innerHTML ?? "";
  if (team) team.remove();
  if (project) project.remove();
  $(".team-copy").innerHTML = teamCopy;
  $(".about-project-col").innerHTML = project?.innerHTML ?? "";
  if ($("#bio").open) $("#bio").close();
  mount.lang = next;
  document.documentElement.lang = next;
  document.title = TITLE[next];
  $("#lang").textContent = next === "vi" ? "EN" : "VI";
  $("#nav-home").textContent = NAV[next].home;
  $("#nav-about").textContent = NAV[next].about;
}

function setLang(next) {
  lang = next;
  localStorage.setItem("af-afloat-lang", lang);
  show(lang).catch(() => {
    // fall back to the other language rather than an empty page
    const other = lang === "vi" ? "en" : "vi";
    if (other !== lang) { lang = other; show(other).catch(() => {}); }
  });
}

$("#lang").addEventListener("click", () => setLang(lang === "vi" ? "en" : "vi"));

// Trang 3: the two co-researcher names open their biographies in a popup. The biography
// paragraphs are the same content/about.<lang>.md blocks the build already renders (hidden
// in the essay column), so both languages come along with the normal language switch.
const bioDlg = $("#bio");
$(".team-copy").addEventListener("click", (e) => {
  const btn = e.target.closest(".bio-link");
  if (!btn) return;
  const bios = [...document.querySelectorAll(".about-project-col .bio")];
  const bio = bios[Number(btn.dataset.bio)];
  if (!bio) return;
  const h3 = bio.querySelector("h3");
  $("#bio-title").textContent = h3?.textContent ?? btn.textContent;
  const copy = bio.cloneNode(true);
  copy.querySelector("h3")?.remove();
  $("#bio-body").innerHTML = copy.innerHTML;   // build-time markdown from the repo, same trust boundary as the essay
  bioDlg.showModal();
});
$("#bio-close").addEventListener("click", () => bioDlg.close());
bioDlg.addEventListener("click", (e) => { if (e.target === bioDlg) bioDlg.close(); });

setLang(lang);
