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
setLang(lang);
