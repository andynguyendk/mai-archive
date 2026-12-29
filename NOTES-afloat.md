# AFLOAT handoff — what is built and how it is built

Updated 2026-12-04, after the Figma file became reachable. This supersedes the
earlier note that said coordinates were blocked.

## The composition comes from Figma, not from guesswork

Frame `HOME-TRANG1` (`69:64`) in file `9EoRi21SUqrCLZGhBVny7s`, 1728x985. Every
object's position, size, rotation, crop and opacity is read from that frame:

```
.venv-img/bin/python scripts/from_figma.py      # rewrite scene.json + assets
npm run build
```

The script needs a token in `~/.hermes/.env` as `FIGMA=figd_...`. It caches the
document payload in `drive_assets/figma/tree-d3.json` for an hour, because Figma
throttles repeat reads hard (429 after a handful of calls). `--fresh` forces a refetch.

Four things in the file are easy to get wrong, and each cost a debugging pass:

- **The bounding box is not the size.** `absoluteBoundingBox` is the box around the
  *rotated* shape. The script inverts it; without that, every tilted object drifts.
- **Each fill has its own `imageTransform`.** It crops and scales the plate inside the
  rectangle. Ignore it and every plate stretches edge to edge, which is what made the
  net 30% short and the door oversized.
- **`scaleMode` matters.** `STRETCH` fills the rect, `FILL` cover-crops and keeps the
  plate's aspect. The door is `FILL`; the rest are `STRETCH`.
- **Backgrounds are a stack.** Paper, then the painting at 50% opacity with a multiply
  blend. Compositing it opaquely made the whole page a shade too dark.

## A re-layout is not the same as a resize

After the 2026-12-08 edit fifteen objects moved, and Figma changed some *boxes* while
keeping the *art* the same size on canvas: it re-crops the fill as the box changes, so
`Cá`'s box went from 324x213 to 220x138 while its painted body stayed 324 px wide. The
art is what the reader sees, so treat a box change with a matching `imageTransform`
change as a move, not a resize.

The recovery was rebuilt around that. It now takes each object's painted pixels from
"recovered value below white AND the frame departs from the bare background", instead of
trusting the delivered sheet or the fill transform. Both halves are needed: without the
second test the plate absorbs the background model's error as paint, and a whole-frame
check cannot catch it, because wherever the plate is blank it writes multiply's identity
and the composite still matches. Nails, lullaby and the scarf came out blank exactly that
way. With the new rule the composite lands within 2.29/255 of the render, and the built
page within 4.2/255. The plates must then go through `bake_rest_tint.py`, which reads the
untinted originals in `assets/obj/src/` — deleting that folder before a re-run is what
applies the new geometry to the tint.

`Lời ru`, `Khăn chàng` and `Muối` have no alpha in their saved plates; the recovery
rebuilds them from scratch, so never use `assets/obj/*.webp` as a shape source.

`lucrezia-nuoc` is a deliberate exception to "follow the file". Its layer holds no
painting, only a 120x133 blue dashed placeholder rectangle; that outline is the intended
rest state, so `recover_plates.py` no longer skips it (`KEEP_PLATE` is empty) and
`scripts/nuoc_placeholder.py` owns the object end to end. It lifts the outline straight
out of the frame into the object's own plate — the neighbouring `lucrezia-luoi-danh-ca`
plate overlaps this box and had absorbed the dashes, which made them travel with the net
on hover — and builds the hover painting from `drive_assets/home/nuoc-art.jpg`, fitted
inside the box rather than stretched, because it arrives at landscape aspect against a
portrait box.

The file has since moved that rectangle to the top-right corner (1553,160). That move is
**not** applied: Andy wants Nước kept on the left at 53,57. Re-running `from_figma.py`
will overwrite `scene.json` and put it back in the top-right, so after any re-layout,
restore `"x":3.0671,"y":5.7868` for `lucrezia-nuoc` before building.

## The plates are used exactly as delivered

`assets/obj/<id>.webp` are the delivered plates with their own alpha and their fill
crop baked in. No trimming, no paper removal: Figma blends them `MULTIPLY`, so the
white paper falls away into the painting on its own. That is also why there is no
halo to chase, and why `mix-blend-mode: multiply` at rest plus `normal` on hover is
the "colour restore" the handoff asks for, with no filter invented on top.

`scripts/cutouts.py` (the old alpha pipeline) is now unused. It remains only as a
record of an approach that turned out to be wrong.

## The lift is the painting, cut out

On hover the object is lifted as it is painted, not replaced by a second picture. Earlier
builds swapped in the artist's plate, stretched into the object's box. That failed twice
over: the plates were never cut out, so six of them shipped as a rectangle of paper with
the object printed on it (a patch where the graph paper goes missing), and the plate was
drawn upright while the painting shows the object tilted, so the lift snapped to a
different pose than the thing it replaced.

`scripts/hover_from_frame.py` builds the lift from the frame instead. The outline comes from
Figma's node render of the layer, which holds that one object and nothing else, so no
neighbour can be inside it; the pixels come from the frame itself; ECC puts the outline on
the object as painted. Then the cut is trimmed to its large connected parts, so a scrap of
a neighbour's paint cannot ride along, and objects where the outline only reaches 0.45
agreement or where the cut would cover more than 60% of the box are left as they were
rather than replaced with a rectangle. Three objects fall back that way today: `lucrezia-ca`,
`lucrezia-lu-nuoc` and `lucrezia-nuoc`, whose faint art is hard to outline.

The nodes live in `/tmp/noderenders` and are not reproducible from the repo; keep a copy
with the project if this has to be rebuilt on another machine. `posed_hover.py` and
`hover_plates.py` built the old plates and are no longer part of the build.

## Touching the painting

A phone has no hover, so the hover state alone left the cut-outs unreachable there. The
gesture is press and hold: a finger resting on an object for 280ms raises it and shows its
name, letting go drops it, and a quick tap opens the story it landed on. Sliding the finger
more than 12px is scrolling, so it cancels the raise — the browser's own `pointercancel`
does this once a pan starts, and the movement check catches a slow drag before the pan
does. `pointerleave` is ignored for touch, because a finger lifting fires it immediately
and would undo the raise.

Two things that are easy to get wrong here. Chrome delivers a `click` after a long press,
and the guard that suppresses the click after a tap is measured from the last touch, so a
hold of more than 600ms outlives it and the story opens on release; the hold branch stamps
`touchHandledAt` again on the way out. And the click handler must never run from a keyboard
activation, where `clientX`/`clientY` are both 0 and would resolve the top-left of the frame.

Because the gesture differs, the hint under the painting does too: `Rê để xem · Bấm để đọc`
with a mouse, `Giữ để xem · Bấm để đọc` on touch. The device is read from `pointer: coarse`
rather than from `hover: hover`, because a browser can report no hover while a mouse sits in
front of it (headless runs and some Linux sessions do), which would print the touch wording
to a mouse user; the first real touch corrects it either way.

## Fidelity

`scripts/verify_scene.py` composites the scene at Figma's resolution and diffs it
against a render of the same frame. On the live site the mean absolute error against
Figma is about 13/255 with 14% of pixels off by more than 25, which is resampling and
antialiasing, not layout. Fifteen of seventeen measurable objects agree on width and
height within 5%.

## About page

`content/about.{vi,en}.md` follow frame `ABOUT-TRANG3`: TEAM (Mai, Lu) in the left
column, the essay in two paragraphs in the right, both under small uppercase kickers.
The third paragraph of Lu's introduction is not in the design and is not published.

## Still open

- `20. Lời ru` has no text document in the delivery. The item is on the canvas and
  opens a short notice saying the text is being written, rather than invented copy.
  Its title and plate come from `TITLES` and the plate map in `scripts/from_figma.py`.
- The `STORIES-TRANG2` frame (1280x5500) exists in the file but nothing reads it yet.
- Translations want a native read, especially the dialect-heavy English passages.
- Site is still `noindex`, and there is no `404.html`.

## Deploy

```
CLOUDFLARE_API_TOKEN="$CLOUDFLARE_PAGES_TOKEN" npx wrangler pages deploy dist \
  --project-name mai-archive --branch main --commit-dirty=true
```

Live at `https://giuadong.com/` (and `www.`). Latest deployment `e8b1494c`.

The project serves both `giuadong.com` and `www.giuadong.com` as custom domains; both
resolve to the same Pages deployment. `mai.cuteforge.win` used to be a third domain on the
project and is now detached and its CNAME removed, so it no longer serves the site. Do not
re-add it. Verify a deploy against `giuadong.com`, not the old hostname.

## Nước lifts at twice its box

The dashed outline Nước rests in is small — 6.9% by 13.5% of the frame — so its watercolour
lift was hard to read at the size the placeholder occupies. That one object carries
`"hoverScale": 2` in `scene.json`: the lift is drawn at twice the box and, if growing about
the box centre would push it past an edge, it slides back inside the frame with a small
margin. Only the picture grows. The box stays where the layout puts it, so the pick area is
still two thirds of the object as laid out, and the resting state is unchanged.

The margin is 2% rather than 1% because a picked object is also scaled 1.09, which grows the
lift by about 8px on every side and eats a tight gap.

## Nước's outline comes from its own layer

The dashes used to be lifted out of the composited frame, where they cross the fishing net, so
the plate stored whatever colour they had at those pixels: grey-green, and barely visible. The
layer is now an image fill of its own in Figma, so `scripts/nuoc_dash.py` reads it directly —
`drive_assets/figma/nodes/nuoc-dash.png`, the render of node 274:20 — turns its white into
alpha, un-mixes the white out of the dash edges so they keep their blue, and stores the plate
as drawn. No tint bake: every plate is drawn `normal` now, so the stored colour is the colour
on screen, and tinting these dashes again only darkened them.

That layer also carries the geometry the artist wants for it: 102x100 at 99,41 in the frame,
still on the left, which supersedes the old 120x133 placeholder at 53,57. The dashes are
fainter in the old plate partly because they were thinner and lost to the paper key.

## The copy came from the two Google Docs

The About page and all twenty stories now come from the December website documents, VI and
EN, exported as plain text and kept in `drive_assets/docs/2026-12/`. `scripts/import_docs.py`
does the conversion: the About page becomes the team, credits, statement, biographies,
funding, thanks and contact block; each story's paragraphs are written out with quoted
speech as a blockquote; the docs' superscript markers become `<sup>N</sup>` and each story's
citations become a notes list at the foot. The lullabies, which the site had no text for at
all, become `mai-loi-ru`: the section's opening paragraph, then one verse block per rhyme.

Titles stay as the site had them ("Túi nhựa đựng giấy tờ", "Cây Ma Hát"), not the document's
shorter headings; that is a one-line change in the frontmatter if wanted. The two documents
do not footnote the same sections — English has a note for the currency story that Vietnamese
lacks, Vietnamese has notes for the mini garden and the anchor that English lacks — and the
import keeps each language's own set rather than inventing one. The English pot-lid note
exists in the doc with no marker in its text; the marker went on the sentence it explains.

## The story page follows the Figma STORY frames

Each object's detail dialog is now a story page: the cream graph-paper tile (the same
1440×1021 image the four STORY frames repeat on every 1280×910 band, at 85%, white rows
trimmed so it repeats without a seam), the object plate alone on the first band, then the
numbered illustrations in a left column and the text in a right column. Geometry is the
frame's own at 1280 wide, carried in viewport units: image column at x 43, width 455; text
column at x 537, width 665; Bellota Text 32 px; quotes italic in near-black. Accent is
deep red for Mai's stories and blue for Lucrezia's, as the frames draw them (Lời ru is
Mai's but drawn blue); the four unframed authors' stories follow the same rule. Phones get
one column: plate, text, then the plates.

The plates are the numbered PNGs in the delivery folders named in
`drive_assets/manifest.json` (script `scripts/story_assets.py` resizes to 1600 px WebP at
`assets/story/<id>/`; the first number is the plate that tops the page). The note list and
numbered superscript markers stay as they were. The single-file copies now inline the story
plates too (`stories.json` keeps the plate list once per story, not per language) and weigh
about 9 MB.

The story page is a popup modal again, as before: centred, min(1180px, 94vw) wide, up to
88dvh tall, over the dimmed painting, scrolling inside. Its columns and type are measured
in container-query units (cqw) against the dialog's own width, so the 1280-wide frame still
scales as one piece whatever the popup is sized to. v1.0.25.

## The owner's layout rules ("Bộ quy tắc dàn trang", Dec 2026)

The rules supersede the frame-derived template for every story except Khăn chàng, Đinh búa
and Lời ru, which keep their own Figma frames (`layout: "figma"` in `stories.json`). The
rest use `layout: "rule"`, built after the Cánh cửa sample: plate 1 centred at the top
(40% wide when portrait or near-square, 75% when landscape), the last plate as a closing
image at the foot (85% landscape / 35% portrait) when there are 3+ plates, and the plates
in between down the left column. Body grid: 7% side margins, 31% images / 6% gutter / 63%
text of the content box. The first left plate top-aligns with the first text line; gaps
between stacked left plates equal 7.5 lines of the right-hand text (5 lines before the last
plate when the column holds three).

Type: Bellota Text under 300 words, Lora over 300 (counted per language, notes included);
text #3b3228, line-height 1.5, ragged right, 45-55 characters per line (the font size is
tuned per face to keep that measure). Curly-quoted speech is wrapped in `<em>` at build
time. The standard stories have no accent colour; the three exceptions keep their deep red
/ blue.

`scripts/story_assets.py` now reads the refreshed delivery folders (Đinh búa arrived as
four separate plates instead of a composite) — `drive_assets/story_raw/` was re-fetched
from the live Drive folder before rebuilding.

Trang 3: the two co-researcher names in the team list are buttons; clicking one opens the
biography from `content/about.<lang>.md` (the `.bio` blocks, already rendered but hidden
in the essay column) in a `<dialog id="bio">` card. v1.0.26.

## Hover fixes for the clay cooking pot and Lời ru (Dec 2026)

`hover_from_frame.py` builds each lift from the frame, masked by the delivered plate's
silhouette. Two objects fooled it. The pot's outlined silhouette missed the artist's pale
wash around the bowl, so its lift looked clipped. Lời ru's recovery had handed the whole
hammock and the sleeping figures to Võng (the lower layer); Lời ru's resting plate was
empty, so its lift sat on top of the same paint and the sleeper appeared twice.

- Pot: its box overlaps nothing that matters, so its lift is now simply its resting
  plate. On hover the object scales and takes the shadow without a second drawing.
- Lời ru: `scripts/replate_loiru.py` splits the ownership — the sleeper gets Lời ru's
  plate (frame pixels under the delivered silhouette, aligned to the frame ink by ECC),
  and Võng's plate is divided by that silhouette (multiply algebra) so the hammock stays
  the same colour with or without the sleeper over it. Lời ru's hover is the same cut as
  its resting plate.


## Client review round (20 December 2026, v1.0.29)

The client's note (via Andy's Google Doc) asked for the About page, the two
biographies, and the object pages to match the Figma file again, plus a list of
copy fixes.

- The About page and the biography sheet now use the same paper tile the STORY
  frames use (`about-bg.webp`, 1440x1021 from the tile at full strength, not the
  85% story blend, and no blue wash: the wash was the old `about-xanh` layer and
  is no longer in `ABOUT-TRANG3`). Team text is 27px Literata Light `#4c0414`
  with the 26px credit list separated by blank lines; essay 28px `#4c191f`; the
  headings are `#0eb0d5` / `#35bfd8`.
- The `#bio` dialog is laid out like `ABOUT-Lu`: paper sheet at aspect
  1728/1117, name `Lucrezia Canzutti` 36px in `#4251F3`, body 30px Literata
  Light `#4c0414` at 40.1px line-height, text column at x 42.01% / width 54.5%,
  indented first line; the English terms and the book title are italicised. The
  Mai biography reuses the same sheet (there is no ABOUT-Mai frame in Figma).
  The dialog gained `.bio-sheet` because cqw on the dialog's own padding
  resolves against the viewport, not the dialog.
- Story pages no longer show the page number, object title or "By ..." header;
  only the language and close buttons stay in that bar.
- Nắp xoong: the VI note removed (EN kept). Muối: the quoted passage is a
  blockquote (italic) in both languages. Vườn mini: same. Mỏ neo: "Lui dô - lui
  ra" italic, VI note removed. Nước: its source URL is now a link. Bếp đất: the
  last "Stories written by Mai" / "Các câu chuyện viết bởi Mai" line is gone.
  Đinh búa: the blockquote no longer turns near-black in `data-layout="figma"`;
  it takes the story accent like the rest of the text.
- Khăn chàng, Đinh búa and Lời ru are now laid out from their own Figma frames
  via `content/story-layouts.json` (generated by `scripts/story_layouts.py` from
  `drive_assets/figma/nodes-20261220.json`): each image sits in the frame's box
  with the frame's own `imageTransform` crop (`crop` = sx, tx, sy, ty; the
  composite Đinh búa plates use a cover fit). `app.js` renders the absolute
  boxes in cqw and measures the page height after fonts/images load. Lời ru
  lays out the first seven verses exactly as the frame does (first verse in
  Literata) and flows the remaining verses, the closing plate and the note
  below in the same text column; the page then grows past the frame's 5450 px.
  Phones fall back to a single flow column (the geometric layout scales poorly
  under ~860px). `story_layouts.py` and the nodes snapshot are kept in the repo
  so a re-layout can be regenerated without guessing coordinates.

### Follow-up after client recheck of Lời ru (v1.0.30)

- Image nodes in the STORY frames are blended `MULTIPLY` with the paper in
  Figma (all except Khăn plate 4, which carries its own alpha and is
  `PASS_THROUGH`). `story_layouts.py` now records each node's `blend`, and the
  geom renderer sets `mix-blend-mode: multiply` on those images, so the white
  paper of the scans disappears into the grid paper instead of showing as
  white rectangles.
- The phone fallback was stacking every image before every text block, and the
  old `.st-cols` block (hidden only by the desktop rule) was still `display:
  flex` inside the mobile media query, so phones showed the story pictures a
  second time - the duplicated photos. Geom children are now inserted in
  frame reading order (sorted by y) and the old hero/colls/end blocks are
  hidden with `!important`. On phones each image keeps its frame aspect ratio
  and crop, ornaments render at 44% width, and the text stays a single column.

### Door orientation (v1.0.32)

- The blue door illustration on the Cửa detail page (`lucrezia-cua`, plate 1)
  was painted on its head. The story front-matter now carries an optional
  `plate_rotate: [180, 0, 0, 0]` list (degrees, plate order); the build copies
  it to `stories[id].plateRotate` and `app.js` applies it as a CSS transform to
  the hero, mid and closing plates. The home-scene object is left upright
  (`rot: 0`); the turn belongs to the detail page only.

### Double-check pass (v1.0.33)

- About / Đội Ngũ: added the blank lines the Figma text has between the
  co-research heading and the two names and between the names themselves, and
  restored the 26-space indent on the second illustrator's name (`.co-credit`),
  which had been flattened to margin 0. Re-measured: team-credit is 200 px
  (5 lines at 27px/40.1), team column 857 px; live matches the frame's line
  rhythm.

### Hover rebuild and hint removal (v1.0.34)

- Removed the "Rê để xem · Bấm để đọc" hint element and its language strings.
- Cá: the fallback artist plate (full cluster, pale, wrong size/tint over the frame)
  was replaced by a frame lift. `hover_from_frame.py` now tries an affine ECC seed
  alongside the Euclidean one and keeps the fit with the better correlation (guarded
  on a sane determinant). Node renders come back at content bounds, so Cá needed a
  0.69x affine; correlation rose to +0.55 and the cut covers 39.8% of its box,
  matching the painted cluster.
- Lời ru and Võng are one painted figure split across two boxes: hovering either now
  lifts both together (CSS `:has` on the picked/hovered companion), and both use the
  same cut for their rest and hover plates. Võng hover was the old frame cut (with
  the sleeper in the wrong colour scale) and is now its divided rest plate; Lời ru's
  hover stays identical to its rest plate, so the pair scales as one picture.

### Story scroll position (v1.0.35)

- A closed dialog keeps its last scroll offset internally, and `showModal()` restores it
  over any `scrollTop = 0` set while the dialog is closed. The open path now resets the
  scroll after `showModal()` and again on the next frame, so every object opens at the
  top even after scrolling to the foot of the previous story.

### Language switch fix (v1.0.36)

- Removing the hover hint left `setLang()` calling `paintHint()`, which no longer exists.
  That threw before the function could reopen the current story or update the remaining
  labels, so the EN/VI button in a story appeared dead (and home only half-updated).
  Removed the stale call; the story language button now re-renders in the other language.

### Võng / Lời ru pairing keyed on stable ids (v1.0.37)

- The companion lift rule added in v1.0.34 targeted `aria-label`, which still held the
  object ids only because `setLang()` was aborting at the stale `paintHint()` call.
  Fixing the language switch let `aria-label` become the localized story title, so the
  rule stopped matching. The rule now uses the stable `data-id` attribute, and the pair
  still lifts together in both languages.

### Trang 2 story paper scrolls with the content (v1.0.38)

- The story dialog painted its graph-paper tile with `background-attachment: scroll`, so
  the grid and foxing stains stayed fixed while the story scrolled past them. Added
  `background-attachment: local`, matching how the Trang 3 / About page's sheet moves
  with its content. Verified on rule (Cá) and Figma-layout (Khăn chàng) stories: a
  200px scroll now moves the background tile by 200px, and the tile still covers the
  page at the foot.

### Landscape phone stage fits instead of fills (v1.0.39)

- The phone media query forced `#stage { width: 100%; height: auto; }`. On a short
  landscape viewport (phone with browser chrome eating vertical space) that makes the
  painting taller than the screen and clips top and bottom, reading as fill/crop.
  Removed the override; the base rule (height = min(dvh, width/ratio)) already contains
  the stage in both axes, so narrow landscape screens letterbox left/right instead.
  Checked 667x375, 720x360, 740x360, 844x390, 800x350, 667x300 and portrait sizes.

### Pinch zoom on the painting + Khăn chàng plate 4 proportions (v1.0.40)

- `#stage` now uses `touch-action: pan-y pinch-zoom`, so two fingers can zoom the
  gallery frame. The picker cancels its 280ms hold and the pending tap when a
  non-primary finger lands, so a pinch never raises art or opens a story. Verified
  hold raises and drops, tap opens, and a two-finger touch cancels without opening.
- Khăn chàng image 4 (node `216:5`, a portrait scarf) was stretched to the 1217x891
  Figma box. Its crop source is 537x734 (0.732), unlike every other plate whose crop
  matches its box. `story_layouts.py` now marks it `fit: natural`; `renderGeom` fits
  that crop inside the box and centres it. Holder is now 601x822 at 1440 (ratio
  0.7316, image source scales uniformly 1:1), 320x437 on a 390px phone, with the
  rest of the plates unchanged. Verified against Figma's node render and local
  desktop/mobile screenshots.

### Client round 2 (Note cho Andy 2.docx) — v1.0.41

1. About: contact line moved from the essay column to the foot of the Team column
   (`Liên hệ:` / `Contact:`, mailto link), styled under the credits.
2. Khăn chàng: story image 3 (`120:181`) turned -90° with its box centre kept; its
   blend moved to the transformed wrapper so multiply survives the stacking context.
   Citation marker changed from `<sup>1</sup>` to the design's `(*)`, and the note
   starts `(*)` with no numbered list.
3. Đinh búa: closing text + image 4 raised 105 frame px (three paper grid cells);
   `renderGeom` now keeps at least the Figma frame height so the designed bottom
   margin is no longer swallowed by the auto-height page.
4. Cửa: door no longer rotated on the story page (matches current Figma render);
   image column matched to the Figma sample: 35.55cqw wide, image 2 455x332 cover
   crop, image 3 455x320, image 2 top 2.73cqw below text and 9.53cqw between images,
   text column 52.73cqw at 537/1280, padding matching the frame.
5. Lời ru: every verse in the flow section gets the same 212x70 butterfly cut-out
   that separates the six designed verses above (28 separators, 28 flow verses);
   mobile separator uses 44% of the column like the top decor.
6-12. Story plate cleanup via `scripts/trim_story_edges.py`: crops remove full-edge
   black lines (Vườn mini image 3 right, Ma Hát image 2 top, Lưới image 2 left,
   Cá image 1 top / image 2 left / image 3 left, Nước image 2 top and image 1 right);
   inpainting removes inner paper-edge lines (Muối image 1 slanted right edge, Cá
   image 1 inner right curve, Nước image 1 top y154-159).
7. Ma Hát: the 'Đi thì được…' passage and its EN counterpart are blockquoted/italic;
   the top row gets 1.7cqw more air under the hero for Safari leading. Image 2 top
   line removed as above.
4/10/11/13. Notes: `build.mjs` linkifies bare URLs inside every `.notes` block while
   skipping existing anchors, so Cửa, Võng, Cá, Giấy tờ and all other notes are clickable.
14. Home: hovering Ma Hát no longer covers higher-z objects (tree stays z10; scarf
   z17 stays in front). The scarf also gets its own real rest plate (it previously
   only appeared because its pixels lived in the tree's rest plate, so lifting the
   tree blanked it). Hovering either Võng or Lời ru now names both stories in the
   bottom pill (`Võng · Lời ru`), so the shared hammock-and-sleeper figure still
   reads as two entries.

Verified desktop at 1440x900 and phone 390x844: About contact visible; Khăn image 3
rotated with uniform image scale; Đinh búa bottom margin; Cửa images 419x306 and
419x295 at 112px gap; Lời ru 28 separators; all cleaned plates load with expected
natural sizes; tree hover leaves scarf intact; pair label reads both names; no
horizontal overflow on phone.


### iOS About menu and Khăn layout — v1.0.42

Two live reports from an iPhone:

1. About page unreachable from the menu on iOS Safari. The disclosure panel closed on
   `focusout` even when `relatedTarget` was null, which is what an iOS tap on a link
   reports because Safari does not focus links on tap; the panel was hidden mid-tap and
   the navigation never started. `menu.js` now ignores a focusout with no relatedTarget
   and closes only for a known outside target. Playwright WebKit check: tap About in the
   menu still reaches /about/, an outside focus target still closes the panel.
2. Khăn chàng images at the wrong place and turned. `content/story-layouts.json` had
   image 3 turned -90 by hand and image 4 shrunk to a "natural" portrait box, but the
   Figma frame has no turn on image 3 and turns image 4 (node 216:5, rotation -1.5697
   rad, i.e. 90 clockwise) inside an unturned box 891.2 high x 1217.4 wide. The node
   rotation is now read from the Figma dump: for a quarter turn the holder takes the
   swapped width/height at the same centre and the rotation is emitted in CSS sign
   (Figma counts counterclockwise positive, so the sign flips). `fit: natural` is gone
   for image 4 because the unturned box already matches the crop aspect (.7316 vs
   .7320). On phones the turned holder scales by `calc(85% * var(--ar))` so the turned
   plate stays 85% of the column (272 px at 390). Verified local desktop 1440 (image 4
   footprint 1122x822 at 189,1533, image 3 upright) and phone 390 (image 4 272x199
   centred, no overflow).


### Client round 2 follow-up (Dec 2026)

- About: the two Illustration names share an inline-block span (`.credit-names`) so both
  lines start at the same x under the label, instead of a hand-set `margin-left`; the
  contact label is bold like the credit labels in both languages.
- Khăn chàng: the client corrected the earlier report — image 3 (`120:181`) stays
  upright as delivered, and image 4 (`216:5`) is the one that was lying on its side.
  The upright portrait reads right with no turn (hand entering from the bottom), so
  `story_layouts.py` now drops the Figma quarter turn on image 4 and fits its portrait
  crop (652.4x891.2 in the 1280 frame, same centre) inside the landscape footprint the
  frame gave the turned plate, keeping the gaps above and below. The phone rule that
  narrows turned plates to `85% * --ar` now targets only quarter-turned plates
  (`data-rotate="90"` / `"270"` / `"-90"`), so an upright plate takes the full column.
  A further client note turned image 4 a quarter counter-clockwise (`rotate: -90`); the
  holder box stays the same and the rotation lands the plate landscape (822x601 at 1440)
  centred on the old footprint.
- English overlap: the EN first paragraph is much longer than the Vietnamese one and ran
  to frame y 1805.6, over the plate's top at 1660.4. `story_layouts.py` now also emits
  `variants.en` for mai-khan-chang with image 4 pushed down 169.2 (top 1829.6, bottom
  2482, 24 clear below the paragraph and 33 above the next at 2515); `renderGeom` reads
  `geom.variants[lang]` when present. Checked vi and en at 390, 768, 1280 and 1440: no
  text/image overlap in either language, and switching language in the open reader
  picks the variant.
- Build stamp bumped to v1.0.43; follow-up rounds no longer skip the on-page version.
- About Illustration row, v1.0.44: the inline-block names span had pushed itself onto its
  own line above the label. The row is now a two-column grid (label `max-content`, names
  `1fr`, 0.28em gap), so "Minh hoạ:" / "Illustration:" sits on the first name's line and
  the second name starts at the same x as the first. Checked vi/en at 1440 and 390: label
  top equals first name top, both names share left 195.9 (desktop) / 98.5 (phone), label
  left matches every other credit row, row height and gap to the next row unchanged.
- Home 1px seams, v1.0.45: the scene's object boxes are percentages, so box edges land
  on fractions (lucrezia-cua bottom 687.375 at 1728) and the browser clips the plate's
  last sliver; where no other plate owns those frame pixels, bare paper shows as a
  bright one-pixel line along part of the object's edge (measured: row 687 read 191 vs
  the frame's 117). `renderScene` now snaps every box edge outward to the device-pixel
  grid (floor left/top, ceil right/bottom, at devicePixelRatio) at layout and on stage
  resize; overlap is between copies of the same frame, so the resting picture can only
  move closer to the frame. 1728 vs the Figma frame: mean diff 5.07 -> 3.41, pixels
  >40 diff 1.69% -> 0.27%; the cua seam is gone and scanning object edges at 1728,
  1440, 1280, 1024, 768 and 390 leaves only the natural right-edge canvas margin and
  the clipped bottom canvas edge. Editor (`edit: true`) keeps percentage boxes.
- Lời ru text, v1.0.46: the client's revised copy of all 35 verses replaces the old
  transcription in `content/stories/mai-loi-ru.vi.md`. Line-final commas/full stops and
  the mid-verse semicolons are gone; spelling follows the client's copy exactly (including
  "Chiều chều", "gập gềnh", "Mượu li", "bứt 1 sợi mây"), confirmed with Andy to fix or
  keep. The `<sup>1</sup>` on "đi biển" and the closing note are kept, the intro paragraph
  is unchanged; EN file untouched. Count stays 35 verse blocks, layout still figma.
- Touch pan while zoomed, v1.0.47: `#stage` had `touch-action: pan-y pinch-zoom`, which
  blocked horizontal panning and made a two-finger drag a no-op after a pinch zoom
  (measured with CDP touch events at 390x844: pinch to 1.12x, two-finger drag left the
  visual viewport at offsetLeft 21 / offsetTop 32; one-finger drag moved only y). Changed
  to `pan-x pan-y pinch-zoom` (computed as `manipulation`). Re-measured: pinch to 3.92x,
  two-finger drags move the viewport in all directions (offsetLeft 62 -> 3, offsetTop
  94 -> 182) and one-finger drags pan both axes; tap still opens the story. The page is
  exactly viewport height on a phone, so nothing scrolled before or after.
- Giấy tờ attribution, v1.0.48: the opening credit in `lucrezia-giay-to` is now initials
  only, "LC Notes, June 2016" (en) and "Ghi chép của LC, tháng 6 năm 2016" (vi), replacing
  "Lucrezia Canzutti Notes" / "Ghi chép của Lucrezia Canzutti". The About page still
  carries the full name, as it should.
- Deploy moved to Cloudflare Pages' GitHub integration: the project builds `npm run build`
  from `main` on every push with output `dist` (no local wrangler uploads). The git-connected
  project has the same name `mai-archive` so the Porkbun CNAME for giuadong.com /
  www.giuadong.com keeps pointing at `mai-archive.pages.dev`. Cutover done: the old
  direct-upload project was deleted (after removing its custom domains), a new
  `mai-archive` project was created through the API with the GitHub source, the two
  custom domains were re-attached, and the next push built on Cloudflare's builder
  (`github:push`, stages queued/initialize/clone_repo/build/deploy all success). Do not
  run `wrangler pages deploy` against this project any more; pushes to main deploy it.
- About + bylines, v1.0.50: About team credit reads Co-founders / Đồng sáng lập and the
  illustration credit reads Graphic storytellers / Kể chuyện bằng hình ảnh. Every story now
  opens with a `<p class="credit">` byline: LC Notes (Ghi chép của LC) for Lucrezia's pieces,
  MN Notes (Ghi chép của MN) for Mai's, both languages; the older "Mai Notes"/"Ghi chép của
  Mai" lines were normalised to MN, and giấy tờ keeps its June 2016 date. Rule layouts show
  the byline as the first line of body text; the three Figma layouts get it as `.fcredit`
  above the first text box (block 0), so the frame block indices in story_layouts.py shift
  by one and the frame text boxes keep their Figma positions.
- Story header title + top layer, v1.0.51: the story popup puts the object name back in its
  sticky top bar (`.dlg-head` -> `.dlg-titles` h2#r-title, set in `open()` from `s.title`, so
  it follows a language switch; page number and "By" stay out, the byline now lives at the
  top of each story). The hover name pill `.pickname` moves from z-index 6 to 2000 so no
  lifted object (1000) or chrome (1200) can draw over it.
- Bylines cut down, v1.0.52: only four stories keep a byline (giấy tờ: "LC Notes, Summer 2016" /
  "Ghi chép của LC, mùa hè năm 2016"; nón lá: "MN Notes, Summer 2024" / "Ghi chép của MN, mùa hè năm 2024";
  nắp xoong: "MN Notes, Summer 2018" / "Ghi chép của MN, mùa hè năm 2018"; mờ neo: "MN Notes, no date" /
  "Ghi chép của MN"). The other sixteen stories lost their [p class="credit"]. Since no Figma
  story carries a byline now, the +1 block shift in scripts/story_layouts.py and the .fcredit
  block in app.js / style.css are gone and story-layouts.json is back to Figma block indices.
- Scarf footnote wording, v1.0.53: Khăn chàng EN footnote (line 18) reads "We could not find any official record of this event" (was "could yet find").
- Traffic beacon, v1.0.54: giuadong.com points at Pages from Porkbun DNS, so Cloudflare has no zone and injects nothing; added a Cloudflare Web Analytics site for the host (site_tag 4c7e3ad326824ae7a720775f2a0d2b11, auto_install false) and put the beacon snippet in src/index.html and src/about/index.html. Account Settings:Write token for site creation is CF_RUM_TOKEN in ~/.hermes/.env; reading the data still uses CF_PAGES_ANALYTICS.
