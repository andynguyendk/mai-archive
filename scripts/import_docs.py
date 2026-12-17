#!/usr/bin/env python3
"""Import the website copy from the two Google Docs (VI and EN) into content/.

The docs carry the revised site copy: the About page (statement, team, bios, funding,
thanks), the twenty object stories, and the lullabies — which the site never had. This
reads the exported plain-text documents and writes the markdown the build consumes.

  .venv-img/bin/python scripts/import_docs.py            # write files
  .venv-img/bin/python scripts/import_docs.py --check    # report only

Conventions kept from the existing stories: quoted speech becomes a blockquote, footnote
references become <sup>N</sup>, and the citations are collected into a notes list at the
foot of the story.
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "drive_assets", "docs", "2026-12")
STORIES = os.path.join(ROOT, "content", "stories")
AUTHORS = ["Lucrezia", "Mai"]

# (doc section number, object id) in document order: Lucrezia 1-9, then Mai 1-11.
IDS = ["lucrezia-nuoc", "lucrezia-ca", "lucrezia-cua", "lucrezia-luoi-danh-ca", "lucrezia-giay-to",
       "lucrezia-tien-dong-duong", "lucrezia-lu-nuoc", "lucrezia-vong", "lucrezia-bep-ca-rang",
       "mai-ca-go", "mai-khan-chang", "mai-dinh-bua", "mai-non-la", "mai-nap-xoong",
       "mai-cay-mahat", "mai-vuon-mini", "mai-muoi", "mai-mo-neo", "mai-ruot-ngua", "mai-loi-ru"]

# Markers the docs attach without a word-joiner. Each is (find, replace) and is counted, so
# a silent miss shows up as a smaller total than expected.
PLAIN_MARKERS = {
    "vi": [("ghi nhận1", "ghi nhận<sup>1</sup>"),
           ("mụ dường1", "mụ dường<sup>1</sup>"),
           ("giỏ mủ1", "giỏ mủ<sup>1</sup>"),
           ("đi biển1", "đi biển<sup>1</sup>"),
           ("sống được.”1", "sống được.”<sup>1</sup>"),
           ("thế kỉ 191.", "thế kỉ 19<sup>1</sup>.")],
    "en": [("lifeways’2", "lifeways’<sup>2</sup>"),
           ("noted1", "noted<sup>1</sup>"),
           ("Vu Lan Day1", "Vu Lan Day<sup>1</sup>"),
           ("the 19th century1", "the 19th century<sup>1</sup>"),
           ("go to sea1", "go to sea<sup>1</sup>"),
           ("Vân Tiên2", "Vân Tiên<sup>2</sup>"),
           ("politics’1", "politics’<sup>1</sup>"),
           # the footnote is there in the doc, the marker is not: put it on the sentence it
           # explains, the one where "it" eats the moon
           ("that means famine.”", "that means famine.”<sup>1</sup>")],
}


def lines_of(path):
    return [l.rstrip() for l in open(path, encoding="utf-8-sig").read().replace("\r", "").split("\n")]


def is_rule(l):
    return bool(l) and set(l) <= set("_-—– ") and len(l) >= 5


def is_quote(p):
    p = p.strip()
    return (p[:1] in "“‘\"" and p[-1:] in "”’\"") or (p[:1] == "“" and p[-1:] in "”")


SEP = "\u0000SEP"


def story_sections(L, lang):
    """Split the document at its numbered story titles, pairing each with its footnote block."""
    titles = [i for i, l in enumerate(L) if re.match(r"^\d{1,2}\.\s+\S", l)]
    out = []
    for n, st in enumerate(titles):
        end = titles[n + 1] if n + 1 < len(titles) else len(L)
        paras, notes, in_notes = [], [], False
        for l in L[st + 1:end]:
            if not l:
                continue
            if l.lower().startswith("footnote"):
                in_notes = True
                continue
            if in_notes:
                if is_rule(l):
                    continue
                m = re.match(r"^(\d)\s+(.*)", l)
                if m:
                    notes.append([m.group(1), m.group(2)])
                elif notes:
                    notes[-1][1] += " " + l
                continue
            if is_rule(l):
                paras.append(SEP)
                continue
            paras.append(l)
        out.append({"title": L[st], "paras": paras, "notes": notes})
    return out


def apply_markers(texts, lang):
    """Turn the docs' superscript markers into <sup>N</sup>."""
    wj = 0
    for i, t in enumerate(texts):
        t2, k = re.subn(r"\u2060(\d)", r"<sup>\1</sup>", t)
        wj += k
        t2 = t2.replace("\u2060", "")
        for find, repl in PLAIN_MARKERS[lang]:
            if find in t2:
                t2 = t2.replace(find, repl, 1)
        texts[i] = t2
    return texts, wj


def esc(t):
    return html.escape(t, quote=False)


def notes_html(notes, lang):
    if not notes:
        return ""
    head = "Ghi chú" if lang == "vi" else "Notes"
    li = "\n".join(f"<li>{esc(re.sub(r'^\\s+', '', txt))}</li>" for _, txt in notes)
    return f'\n\n<div class="notes">\n<span class="notes-head">{head}</span>\n<ol>\n{li}\n</ol>\n</div>\n'


def build_story_lullabies(paras):
    """The section opens with a paragraph of prose; everything after it is verse, each
    verse being the lines up to the next rule."""
    intro = [paras[0]] if paras and paras[0] != SEP else []
    verses, cur = [], []
    for p in paras[len(intro):]:
        if p == SEP:
            if cur:
                verses.append(cur)
                cur = []
            continue
        # a verse line can carry the rule on its right: split it off
        parts = re.split(r"(\s*[—–-]{6,}.*)$", p)
        if len(parts) > 1 and parts[0].strip():
            cur.append(parts[0].strip())
            verses.append(cur)
            cur = []
            continue
        cur.append(p)
    if cur:
        verses.append(cur)
    return intro, verses


ABOUT_LABELS = {
    "vi": {"kicker": "Về dự án", "title": "Về dự án", "team": "Đội ngũ thực hiện",
           "role": "Đồng nghiên cứu &amp; Giám tuyển", "bios": "Tiểu sử",
           "funding": "Đơn vị tài trợ", "thanks": "Chân thành cảm ơn", "contact": "Liên hệ"},
    "en": {"kicker": "About the project", "title": "About the project", "team": "Project team",
           "role": "Co-researchers &amp; Curators", "bios": "Biographies",
           "funding": "Funding", "thanks": "Special thanks", "contact": "Contact"},
}


def strip_star(t):
    return re.sub(r"^\*\s*", "", t).strip()


def write_about(lang, L, check=False):
    lab = ABOUT_LABELS[lang]
    head = [l for l in L[:36] if l]
    known = set()
    for l in head:
        known.add(re.split(r"[:*]", l)[0].strip().lower())

    # Block boundaries are the same in both documents: five paragraphs of statement, then
    # the credits, then funding, thanks and the contact line.
    p0 = 4 if lang == "vi" else 2
    paras = [L[p0 + i] for i in range(5)]
    bios = [(L[p0 + 9], L[p0 + 10]), (L[p0 + 11], L[p0 + 12])] if lang == "vi" else \
           [(L[p0 + 9], L[p0 + 10]), (L[p0 + 11], L[p0 + 12])]
    credits = [strip_star(L[p0 + 13 + i]) for i in range(7)]
    funding = strip_star(L[p0 + 21])
    thanks = [strip_star(L[p0 + 23 + i]) for i in range(3)]
    contact = L[p0 + 26].split(":", 1)[1].strip()
    for b in (bios, credits, [funding], thanks):
        for item in b:
            for v in (item if isinstance(item, tuple) else (item,)):
                assert "<sup" not in v
    team_names = [b[0].rstrip(":").strip("* ").strip() for b in bios]

    h = []
    h.append('<div class="ab-team">')
    h.append(f'<span class="kicker">{lab["team"]}</span>')
    h.append('<ul class="team">')
    for name in team_names:
        h.append(f'<li>{esc(name)}<span class="role">{lab["role"]}</span></li>')
    h.append('</ul>')
    h.append('<ul class="creds">')
    for c in credits:
        k, _, v = c.partition(": ")
        if not v:
            k, _, v = c.partition(" ")
        h.append(f'<li><span class="what">{esc(k.rstrip(":"))}</span> {esc(v.strip())}</li>')
    h.append('</ul>')
    h.append('</div>')
    h.append('')
    h.append('<div class="ab-about">')
    h.append(f'<span class="kicker">{lab["kicker"]}</span>')
    for p in paras:
        h.append(f'<p>{esc(p)}</p>')
    h.append(f'<span class="kicker">{lab["bios"]}</span>')
    for name, bio in bios:
        nm = name.split(":")[0].strip("* :")
        h.append(f'<div class="bio"><h3>{esc(nm)}</h3><p>{esc(bio)}</p></div>')
    h.append(f'<span class="kicker">{lab["funding"]}</span>')
    h.append(f'<p>{esc(funding)}</p>')
    h.append(f'<span class="kicker">{lab["thanks"]}</span>')
    h.append('<ul class="thanks">')
    for t in thanks:
        h.append(f'<li>{esc(t)}</li>')
    h.append('</ul>')
    h.append(f'<p class="contact">{lab["contact"]}: <a href="mailto:{contact}">{contact}</a></p>')
    h.append('</div>')
    # one block of HTML, no blank lines inside it: a blank line ends an HTML block in
    # markdown, and the tags after it would be wrapped in <p> by the renderer
    doc = f'---\ntitle: {lab["title"]}\nlang: {lang}\n---\n\n' + "\n".join(h) + "\n"
    if not check:
        open(os.path.join(ROOT, "content", f"about.{lang}.md"), "w", encoding="utf-8").write(doc)
    print(f"about.{lang}: {len(paras)} paras, {len(bios)} bios, {len(credits)} credits, {len(thanks)} thanks",
          "| names:", team_names)


def main():
    check = "--check" in sys.argv
    report = []
    for lang, path in (("vi", os.path.join(DOCS, "website-vi.txt")),
                       ("en", os.path.join(DOCS, "website-en.txt"))):
        L = lines_of(path)
        secs = story_sections(L, lang)
        assert len(secs) == len(IDS), (lang, len(secs))
        wj_total = 0
        for n, (sec, pid) in enumerate(zip(secs, IDS)):
            author = AUTHORS[0] if n < 9 else AUTHORS[1]
            paras = [esc(x) for x in sec["paras"]]
            paras, wj = apply_markers(paras, lang)
            wj_total += wj
            notes = sec["notes"]
            if pid == "mai-loi-ru":
                intro, verses = build_story_lullabies(paras)
                body = []
                for p in intro:
                    body.append(p)
                for v in verses:
                    inner = "<br>".join(v)
                    body.append(f'<p class="verse">{inner}</p>')
                text = "\n\n".join(body) + notes_html(notes, lang)
            else:
                parts = []
                for p in paras:
                    if p == SEP:
                        continue
                    if is_quote(p):
                        parts.append("> " + p)
                    else:
                        parts.append(p)
                text = "\n\n".join(parts) + notes_html(notes, lang)

            old = os.path.join(STORIES, f"{pid}.{lang}.md")
            if os.path.exists(old):
                fm = open(old, encoding="utf-8").read().split("---", 2)[1]
                title = re.search(r"^title:\s*(.+)$", fm, re.M).group(1).strip()
            else:
                scene = json.load(open(os.path.join(ROOT, "content", "scene.json")))
                o = next(x for x in scene["objects"] if x["id"] == pid)
                title = o["title"].get(lang) or o["title"]["vi"]
            sup = len(re.findall(r"<sup>\d+</sup>", text))
            report.append((pid, lang, len(paras), len(notes), sup))
            if not check:
                with open(os.path.join(STORIES, f"{pid}.{lang}.md"), "w", encoding="utf-8") as f:
                    f.write(f"---\nid: {pid}\ntitle: {title}\nauthor: {author}\nlang: {lang}\n---\n\n{text}")
        print(f"{lang}: word-joiner markers {wj_total}")
        write_about(lang, L, check=check)

    for r in report:
        flag = "" if (r[3] == 0 or r[4] >= r[3]) else "  <-- fewer markers than notes"
        print(f"{r[0]:24} {r[1]}  paras {r[2]:3d}  notes {r[3]}  markers {r[4]}{flag}")


if __name__ == "__main__":
    main()
