#!/usr/bin/env python3
"""Placeholder line art, one file per item: assets/obj/<id>.svg

These are stand-ins drawn in the same hand as the original demo icons
(100x100 viewBox, single ink stroke). When a real picture arrives, drop it in
as assets/obj/<id>.jpg (or .png/.webp) and the build prefers it over the SVG;
nothing else has to change.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "obj")

HEAD = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" fill="none" '
        'stroke="#1a1613" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">')

ICONS = {
# --- Lucrezia
"lucrezia-nuoc": """
  <path d="M8 34 C22 26 30 42 44 34 S66 26 78 34 S90 42 96 36"/>
  <path d="M8 50 C22 42 30 58 44 50 S66 42 78 50 S90 58 96 52"/>
  <path d="M8 66 C22 58 30 74 44 66 S66 58 78 66 S90 74 96 68"/>
""",
"lucrezia-ca": """
  <path d="M18 50 C30 32 62 30 76 50 C62 70 30 68 18 50 Z"/>
  <path d="M76 50 L92 38 L88 50 L92 62 Z"/>
  <path d="M44 60 Q50 68 56 60"/>
  <circle cx="33" cy="46" r="2.4"/>
""",
"lucrezia-cua": """
  <path d="M28 86 L28 20 L72 20 L72 86 Z"/>
  <path d="M38 30 L62 30 L62 56 L38 56 Z"/>
  <circle cx="64" cy="66" r="2.2"/>
  <path d="M20 86 L80 86"/>
""",
"lucrezia-luoi-danh-ca": """
  <path d="M20 24 L80 24 L72 78 L28 78 Z"/>
  <path d="M38 24 L41 78"/>
  <path d="M50 24 L50 78"/>
  <path d="M62 24 L59 78"/>
  <path d="M23 42 L77 42"/>
  <path d="M26 60 L74 60"/>
  <circle cx="28" cy="84" r="3"/>
  <circle cx="50" cy="84" r="3"/>
  <circle cx="72" cy="84" r="3"/>
""",
"lucrezia-giay-to": """
  <path d="M36 16 L74 16 L74 68 L36 68 Z"/>
  <path d="M26 26 L64 26 L64 78 L26 78 Z"/>
  <path d="M32 38 L58 38"/>
  <path d="M32 48 L58 48"/>
  <path d="M32 58 L48 58"/>
  <path d="M20 88 L20 76 L34 76 M34 76 L34 70 L48 70 L52 76 L80 76 L80 88 Z"/>
""",
"lucrezia-tien-dong-duong": """
  <rect x="12" y="30" width="76" height="40" rx="3"/>
  <circle cx="50" cy="50" r="11"/>
  <path d="M28 38 L28 62"/>
  <path d="M72 38 L72 62"/>
  <path d="M18 36 L22 36 M18 64 L22 64 M78 36 L82 36 M78 64 L82 64"/>
""",
"lucrezia-lu-nuoc": """
  <path d="M36 24 L64 24 L64 33 C78 41 83 56 79 72 C75 85 62 90 50 90 C38 90 25 85 21 72 C17 56 22 41 36 33 Z"/>
  <path d="M30 24 L70 24"/>
  <path d="M28 56 C36 62 64 62 72 56"/>
""",
"lucrezia-vong": """
  <path d="M14 22 L14 86"/>
  <path d="M86 22 L86 86"/>
  <path d="M14 38 C34 70 66 70 86 38"/>
  <path d="M14 38 C34 78 66 78 86 38"/>
  <path d="M30 60 L30 66 M42 66 L42 72 M58 66 L58 72 M70 60 L70 66"/>
""",
"lucrezia-bep-ca-rang": """
  <path d="M30 46 C30 36 38 30 50 30 C62 30 70 36 70 46 L66 70 C64 80 56 84 50 84 C44 84 36 80 34 70 Z"/>
  <path d="M34 30 Q50 21 66 30"/>
  <path d="M28 90 Q21 80 30 77"/>
  <path d="M72 90 Q79 80 70 77"/>
  <path d="M36 90 Q36 80 36 77 M64 90 Q64 80 64 77"/>
""",
# --- Mai
"mai-ca-go": """
  <path d="M20 56 C34 40 62 40 74 56 C62 72 34 72 20 56 Z"/>
  <path d="M74 56 L91 44 L87 56 L91 68 Z"/>
  <path d="M36 48 L36 64"/>
  <path d="M46 46 L46 66"/>
  <path d="M24 56 C22 40 28 30 30 20"/>
""",
"mai-khan-chang": """
  <path d="M18 44 C28 28 72 28 82 44 C72 58 28 58 18 44 Z"/>
  <path d="M82 44 C92 50 94 62 88 72"/>
  <path d="M82 44 C90 40 96 46 93 56"/>
  <path d="M30 38 C40 33 60 33 70 38"/>
  <path d="M32 50 C42 55 58 55 68 50"/>
""",
"mai-dinh-bua": """
  <path d="M34 18 L48 18 L48 25 L34 25 Z"/>
  <path d="M41 25 L41 76"/>
  <path d="M41 76 L37 85 L45 85 Z"/>
  <path d="M58 30 L84 30 L84 45 L58 45 Z"/>
  <path d="M71 45 L71 84"/>
  <path d="M67 84 L75 84"/>
""",
"mai-non-la": """
  <path d="M50 18 L80 62 C64 68 36 68 20 62 Z"/>
  <path d="M14 66 C30 76 70 76 86 66"/>
  <path d="M50 18 L40 64"/>
  <path d="M50 18 L60 64"/>
  <path d="M32 44 L68 44"/>
  <path d="M26 55 L74 55"/>
""",
"mai-nap-xoong": """
  <path d="M18 56 C18 34 82 34 82 56"/>
  <path d="M14 58 L86 58"/>
  <path d="M44 36 L44 28 C44 24 56 24 56 28 L56 36"/>
  <path d="M20 66 C20 76 26 82 34 82 M40 66 C40 78 46 84 54 84"/>
""",
"mai-cay-mahat": """
  <path d="M42 90 L44 50 L56 50 L58 90 Z"/>
  <path d="M45 62 L30 40"/>
  <path d="M55 60 L70 38"/>
  <path d="M50 50 L50 36"/>
  <path d="M18 46 C18 26 42 16 50 26 C58 12 84 22 82 46 C92 54 80 62 68 58 C56 64 30 64 22 58 C12 56 12 52 18 46 Z"/>
""",
"mai-vuon-mini": """
  <path d="M26 68 L44 68 L41 84 L29 84 Z"/>
  <path d="M35 68 C28 58 31 46 35 42 C39 46 42 58 35 68"/>
  <path d="M47 74 L63 74 L60 88 L50 88 Z"/>
  <path d="M55 74 C50 66 52 58 55 55 C58 58 60 66 55 74"/>
  <path d="M64 64 L80 64 L77 80 L67 80 Z"/>
  <path d="M72 64 C66 54 69 44 72 40 C75 44 78 54 72 64"/>
""",
"mai-muoi": """
  <path d="M26 40 L40 33 L54 40 L54 56 L40 63 L26 56 Z"/>
  <path d="M26 40 L40 47 L54 40"/>
  <path d="M40 47 L40 63"/>
  <path d="M58 54 L70 48 L82 54 L82 68 L70 74 L58 68 Z"/>
  <path d="M58 54 L70 60 L82 54"/>
  <path d="M70 60 L70 74"/>
""",
"mai-mo-neo": """
  <circle cx="50" cy="18" r="7"/>
  <path d="M50 25 L50 74"/>
  <path d="M32 36 L68 36"/>
  <path d="M50 74 C34 74 26 64 26 52"/>
  <path d="M50 74 C66 74 74 64 74 52"/>
  <path d="M26 52 L19 58"/>
  <path d="M74 52 L81 58"/>
""",
"mai-ruot-ngua": """
  <path d="M22 40 C40 34 60 34 78 40 L78 60 C60 66 40 66 22 60 Z"/>
  <path d="M22 40 L11 33"/>
  <path d="M22 60 L11 67"/>
  <path d="M78 40 L89 33"/>
  <path d="M78 60 L89 67"/>
  <path d="M36 37 L36 63"/>
  <path d="M50 36 L50 64"/>
  <path d="M64 37 L64 63"/>
""",
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name in sorted(os.listdir(OUT)):
        if name.startswith(("cai-",)) and name.endswith(".svg"):
            os.remove(os.path.join(OUT, name))
    for id_, body in ICONS.items():
        with open(os.path.join(OUT, id_ + ".svg"), "w", encoding="utf8") as fh:
            fh.write(HEAD + body.rstrip() + "</svg>\n")
    print(f"{len(ICONS)} object plates -> assets/obj/")
    print(" ".join(sorted(ICONS)))


if __name__ == "__main__":
    main()
