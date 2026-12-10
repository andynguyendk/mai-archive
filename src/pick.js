// Choosing which object the pointer means when several overlap.
//
// An object's box is not its shape: a tall box can wholly contain a small one, and a
// mostly-hidden item becomes barely reachable. Reading each plate into a silhouette
// mask solved that but behaved unpredictably under the pointer, because the mask's
// small, scattered concavities turned a one-pixel move into a different answer.
//
// So the target is a plain ellipse inside each box: same centre, axes scaled down by
// TARGET_X / TARGET_Y. The pointer is inside a target when its offset from the centre,
// measured in units of that ellipse's own radii, is at most one. Where targets overlap
// the SMALLEST one under the pointer wins, so an item sitting in front of a large one
// is picked over its body while the large one is still picked over its own. One
// exception keeps a nested item from swallowing its host: when two targets share a
// centre to within a third of the small one's radius, the pointer belongs to the larger
// unless it is nearer the centre than the small target's inner half. The outcome drives
// a `.picked` class, which the styles treat exactly like `:hover`.

const TARGET_X = 2 / 3;   // width of the target ellipse as a share of the box width
const TARGET_Y = 2 / 3;   // height of the target ellipse as a share of the box height

// Per-object exceptions, as a share of the target AREA to keep. The tree's box is large
// and mostly empty air between branches, so at the common size it catches the pointer
// well outside the painted tree and stands in front of the items around it. A share of
// the area is converted to a linear factor here, because the ellipse is sized by its radii.
const PICK_AREA = { "mai-cay-mahat": 0.482 };

export function attachPicker(stage, scene, els, onChoose = {}) {
  const items = scene.objects.map((o) => ({ o, el: els.get(o.id) || null }));

  // Turn each box into the ellipse that decides it. Percentages are of the stage, so
  // the arithmetic is in stage-relative units; the stage's aspect is already baked
  // into those units because they are percentages of width and of height separately.
  function target(o) {
    const k = Math.sqrt(PICK_AREA[o.id] ?? 1);   // area share -> radius factor
    const cx = (o.x + o.w / 2) / 100;
    const cy = (o.y + o.h / 2) / 100;
    const rx = (o.w / 100) * TARGET_X * k / 2;
    const ry = (o.h / 100) * TARGET_Y * k / 2;
    return { cx, cy, rx, ry };
  }
  for (const it of items) it.t = target(it.o);

  // Between two candidates under the pointer, the smaller target usually wins. When the
  // two are concentric, though, the small one covers the large one's whole middle and the
  // larger becomes untouchable; there the pointer goes to the larger unless it is within
  // half the small target's radius, i.e. clearly aiming at the small item itself.
  function better(best, it, d, area) {
    if (!best) return { it, d, area };
    const small = area < best.area ? { it, d, area } : best;
    const big = area < best.area ? best : { it, d, area };
    if (Math.abs(small.area - big.area) <= 1e-12) {
      return (it.o.z || 0) > (best.it.o.z || 0) ? { it, d, area } : best;
    }
    const sc = small.it.t, bc = big.it.t;
    const concentric = Math.hypot(sc.cx - bc.cx, sc.cy - bc.cy) < Math.min(sc.rx, sc.ry) / 3;
    if (concentric && small.d > 0.25) return big;
    return small;
  }

  // The object the pointer means, or null. Distance is measured in units of each
  // ellipse's own radii, so the test is exactly "inside this ellipse". When several
  // contain the pointer the smallest wins, which keeps a nested item reachable and
  // makes the answer stable under the pointer.
  function chooseAt(clientX, clientY) {
    const r = stage.getBoundingClientRect();
    if (!r.width || !r.height) return null;
    const fx = (clientX - r.left) / r.width;
    const fy = (clientY - r.top) / r.height;
    let best = null;
    for (const it of items) {
      const { cx, cy, rx, ry } = it.t;
      if (rx <= 0 || ry <= 0) continue;
      const dx = (fx - cx) / rx;
      const dy = (fy - cy) / ry;
      const d = dx * dx + dy * dy;
      if (d > 1) continue;                        // outside this ellipse
      best = better(best, it, d, rx * ry);
    }
    return best ? best.it : null;
  }

  let active = null;
  function setPicked(it) {
    if (active === it) return;
    active?.el?.classList.remove("picked");
    active = it;
    active?.el?.classList.add("picked");
    // The objects no longer take pointer events (their boxes are layout only), so the
    // stage has to supply the pointer cursor, and only while something is really under it.
    stage.classList.toggle("over-obj", !!it);
    onChoose.onHover?.(it ? it.o : null);
  }

  stage.addEventListener("pointermove", (e) => {
    if (e.pointerType === "touch") return;
    // The controls float on the painting, so the stage's own pointermove also fires over
    // them. Without this, hovering the language button picks an object underneath it and
    // the click opens a story instead of switching language.
    if (e.target.closest(".chrome")) { setPicked(null); return; }
    setPicked(chooseAt(e.clientX, e.clientY));
  });
  // A finger leaving the surface fires pointerleave straight after the tap that raised the
  // object; dropping the raise there would undo the tap before the cut-out could be seen.
  stage.addEventListener("pointerleave", (e) => {
    if (e.pointerType === "touch") return;
    setPicked(null);
  });

  // The decision made on move is applied to the click as well, so the object the
  // visitor saw lift is the one that opens. Keyboard activation still uses the
  // button's own handler.
  // Set when a tap has already opened a story, so the click that follows it stands down.
  let touchHandledAt = 0;

  stage.addEventListener("click", (e) => {
    if (e.target.closest(".chrome")) return;               // controls are not the painting
    // A keyboard activation (Enter/Space on a focused object) is a synthetic click with
    // no coordinates: clientX/clientY are 0, so re-running the picker on it would resolve
    // whatever sits in the top-left of the frame and open the wrong story. The button's
    // own listener is already the right target, so let it through untouched.
    if (e.detail === 0) return;
    if (Date.now() - touchHandledAt < 600) return;          // tap already opened it
    if (e.target.closest(".obj") === active?.el) return;   // already the right button
    const it = active || chooseAt(e.clientX, e.clientY);
    if (!it) return;
    e.preventDefault();
    e.stopPropagation();
    onChoose.onPick?.(it.o);
  }, true);

  // Touch has no hover, so a first tap raises the object and a second tap on the same
  // object opens it. Going straight to the reader, as this did, made the cut-out
  // unreachable on phones and tablets: the whole hover state simply never appeared there.
  let touchPick = null;
  let touchDownAt = null;

  stage.addEventListener("pointerdown", (e) => {
    touchDownAt = e.pointerType === "touch" ? { x: e.clientX, y: e.clientY } : null;
  });

  stage.addEventListener("pointerup", (e) => {
    if (e.pointerType !== "touch") return;
    if (e.target.closest(".chrome")) return;
    const from = touchDownAt;
    touchDownAt = null;
    // A drag is not a tap: scrolling the page must neither raise nor open anything.
    if (!from || Math.hypot(e.clientX - from.x, e.clientY - from.y) > 12) return;
    const it = chooseAt(e.clientX, e.clientY);
    touchHandledAt = Date.now();      // the synthetic click that follows must stand down
    if (!it) {
      touchPick = null;
      setPicked(null);
      return;
    }
    if (touchPick === it) {           // second tap on the raised object: read it
      touchPick = null;
      setPicked(null);                // the reader dims the stage; a lift left under it reads as a stuck state
      onChoose.onPick?.(it.o);
    } else {                          // first tap: raise this object, drop any other
      touchPick = it;
      setPicked(it);
    }
  });

  return {
    ready: Promise.resolve(),
    items,
    chooseAt,
  };
}
