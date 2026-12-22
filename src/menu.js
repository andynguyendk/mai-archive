// The menu button that replaced the Home / About links in the top bar.
//
// Two links do not justify a permanent row across the top of a page whose subject is the
// painting, so they fold into a single button. The rules here are the ones a disclosure
// needs and no more: open on click, close on a second click, on Escape, on a click
// outside, and on focus leaving the group. Focus moves into the panel when it opens, so a
// keyboard reader is not left behind on the trigger.

const btn = document.querySelector("#menu-btn");
const menu = document.querySelector("#menu");

if (btn && menu) {
  const isOpen = () => btn.getAttribute("aria-expanded") === "true";

  function setOpen(open) {
    btn.setAttribute("aria-expanded", String(open));
    menu.hidden = !open;
    if (open) menu.querySelector(".nav-item")?.focus();
  }

  btn.addEventListener("click", (e) => {
    e.stopPropagation();
    setOpen(!isOpen());
  });

  // A click anywhere else puts the menu away, including on the painting. The handler is on
  // the document rather than the stage because the same chrome sits on both pages.
  document.addEventListener("pointerdown", (e) => {
    if (!isOpen()) return;
    if (btn.contains(e.target) || menu.contains(e.target)) return;
    setOpen(false);
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && isOpen()) {
      setOpen(false);
      btn.focus();
    }
  });

  // Tabbing out of the last item closes it, so the panel cannot sit open over the art
  // while focus is somewhere else entirely. iOS Safari does not hand focus to a link on
  // tap, so a tap on a nav item reports relatedTarget null; closing on that would hide
  // the link mid-click and cancel the navigation. Only a known outside target closes.
  menu.addEventListener("focusout", (e) => {
    if (!isOpen()) return;
    if (!e.relatedTarget) return;
    if (menu.contains(e.relatedTarget) || e.relatedTarget === btn) return;
    setOpen(false);
  });
}

export {};
