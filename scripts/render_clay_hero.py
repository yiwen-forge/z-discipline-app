#!/usr/bin/env python3
"""Render the clay-culture hero bitmap from the current mascot SVG."""

from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
MASCOTS = (ROOT / "mascots.svg").read_text(encoding="utf-8")
OUTPUT = ROOT / "assets" / "clay-culture-hero.png"

PLACEMENTS = [
    ("ghost-cat", 82, 118, 295, -7),
    ("hat-cat", 386, 82, 286, 2),
    ("seed", 684, 152, 258, -3),
    ("rocket-fish", 958, 108, 310, 4),
    ("leather-cat", 1298, 112, 274, 8),
    ("sloth", 120, 468, 300, 4),
    ("owl", 424, 474, 270, -3),
    ("clock-robot", 704, 448, 296, 2),
    ("squirrel", 1036, 438, 304, -5),
]

PLACEMENT_HTML = "\n".join(
    f"""
    <svg class="mascot" viewBox="0 0 200 200"
         style="left:{left}px;top:{top}px;width:{size}px;height:{size}px;transform:rotate({angle}deg)">
      <use href="#mascot-{slug}"></use>
    </svg>
    """
    for slug, left, top, size, angle in PLACEMENTS
)

HTML = f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    html, body {{ margin: 0; width: 100%; height: 100%; overflow: hidden; background: #205a54; }}
    .stage {{
      position: relative;
      width: 1600px;
      height: 900px;
      overflow: hidden;
      background: #205a54;
      font-family: "Microsoft YaHei", sans-serif;
    }}
    .wall-scene {{
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
    }}
    .light-beam {{
      position: absolute;
      inset: 0;
      background: linear-gradient(118deg, transparent 0 40%, rgba(255, 225, 142, .24) 45%, transparent 72%);
      pointer-events: none;
    }}
    .mascot {{
      position: absolute;
      z-index: 4;
      overflow: visible;
      filter: drop-shadow(0 16px 18px rgba(46, 24, 17, .24));
    }}
    .foreground {{
      position: absolute;
      inset: 0;
      z-index: 6;
      width: 100%;
      height: 100%;
      pointer-events: none;
    }}
    .source-symbols {{
      position: absolute;
      width: 0;
      height: 0;
      overflow: hidden;
    }}
  </style>
</head>
<body>
  <div class="stage">
    <svg class="wall-scene" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <defs>
        <linearGradient id="hero-wall" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#2f8174"/>
          <stop offset="0.58" stop-color="#205b54"/>
          <stop offset="1" stop-color="#50382e"/>
        </linearGradient>
        <linearGradient id="hero-table" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#bf7b51"/>
          <stop offset="0.5" stop-color="#9f603f"/>
          <stop offset="1" stop-color="#70412e"/>
        </linearGradient>
        <linearGradient id="hero-kiln" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#e77842"/>
          <stop offset="1" stop-color="#9f3325"/>
        </linearGradient>
        <linearGradient id="hero-pot" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#f2c287"/>
          <stop offset="1" stop-color="#a95639"/>
        </linearGradient>
        <pattern id="hero-brick" width="78" height="44" patternUnits="userSpaceOnUse">
          <rect width="78" height="44" fill="#7b3f30"/>
          <path d="M0 0H78M0 22H78M39 0V22M12 22V44M66 22V44" stroke="#b56b4d" stroke-width="3" opacity=".46"/>
        </pattern>
      </defs>
      <rect width="1600" height="900" fill="url(#hero-wall)"/>

      <g opacity=".25">
        <path d="M0 150H1600M0 315H1600M0 480H1600" stroke="#d6aa69" stroke-width="2"/>
        <path d="M250 0V510M600 0V510M950 0V510M1300 0V510" stroke="#d6aa69" stroke-width="2"/>
      </g>

      <g transform="translate(42 168)">
        <rect x="0" y="0" width="335" height="366" rx="68" fill="url(#hero-brick)"/>
        <path d="M72 366V164C72 102 115 64 168 64C221 64 264 102 264 164V366Z" fill="#5a2f27"/>
        <path d="M111 366V182C111 136 134 108 168 108C202 108 225 136 225 182V366Z" fill="url(#hero-kiln)"/>
        <path d="M135 356C138 282 148 232 168 202C188 232 198 282 201 356Z" fill="#ffd16c" opacity=".92"/>
        <circle cx="52" cy="295" r="11" fill="#e1a35c" opacity=".65"/>
        <circle cx="286" cy="250" r="14" fill="#e1a35c" opacity=".56"/>
      </g>

      <g transform="translate(1034 112)">
        <rect x="0" y="114" width="516" height="20" rx="10" fill="#d3965c"/>
        <rect x="30" y="28" width="74" height="86" rx="28" fill="url(#hero-pot)"/>
        <rect x="142" y="0" width="82" height="114" rx="32" fill="#c75a38"/>
        <ellipse cx="183" cy="8" rx="43" ry="13" fill="#8d3426"/>
        <path d="M294 112 C300 38 342 8 377 8 C414 8 455 38 462 112Z" fill="#e4b46e"/>
        <circle cx="378" cy="47" r="19" fill="#4c7f78"/>
        <circle cx="378" cy="47" r="9" fill="#f6dd9b"/>
      </g>

      <path d="M0 506C270 490 449 522 740 505C1037 487 1308 506 1600 492V900H0Z" fill="url(#hero-table)"/>
      <path d="M0 510C278 494 461 526 740 510C1025 494 1328 508 1600 496" fill="none" stroke="#d99a5f" stroke-width="14" opacity=".72"/>
      <g opacity=".18" stroke="#f0c594" stroke-width="4">
        <path d="M0 610H1600M0 735H1600M310 506L265 900M790 506L836 900M1210 500L1262 900"/>
      </g>

      <g>
        <ellipse cx="152" cy="812" rx="128" ry="36" fill="#c17a50"/>
        <ellipse cx="152" cy="802" rx="93" ry="24" fill="#e39768"/>
        <ellipse cx="152" cy="796" rx="60" ry="14" fill="#edb388" opacity=".68"/>
        <path d="M86 762C94 718 119 696 150 699C181 702 204 728 207 765C176 781 117 780 86 762Z" fill="#b95b3c"/>
      </g>

      <g>
        <circle cx="1438" cy="734" r="54" fill="#f4e3c9"/>
        <circle cx="1438" cy="734" r="39" fill="#c84a35"/>
        <circle cx="1438" cy="734" r="24" fill="#fff1d4" opacity=".2"/>
        <circle cx="1516" cy="786" r="43" fill="#f2e0c4"/>
        <circle cx="1516" cy="786" r="30" fill="#e5a32d"/>
        <circle cx="1365" cy="812" r="39" fill="#efe2cf"/>
        <circle cx="1365" cy="812" r="27" fill="#4d8a67"/>
        <circle cx="1300" cy="762" r="34" fill="#f0e3d0"/>
        <circle cx="1300" cy="762" r="23" fill="#376ca2"/>
      </g>

      <g fill="#6c4635">
        <rect x="1268" y="560" width="188" height="15" rx="7.5" transform="rotate(-18 1362 568)"/>
        <rect x="1336" y="588" width="190" height="13" rx="6.5" transform="rotate(13 1431 594)"/>
      </g>
      <g fill="#f2dfc3">
        <path d="M1248 548L1280 558L1274 576Z"/>
        <path d="M1386 552L1413 568L1404 584Z"/>
      </g>

      <g fill="#fff1d1" opacity=".78">
        <circle cx="278" cy="694" r="8"/>
        <circle cx="316" cy="754" r="5"/>
        <circle cx="978" cy="822" r="7"/>
        <circle cx="1172" cy="826" r="5"/>
      </g>
    </svg>
    <div class="light-beam"></div>

    {PLACEMENT_HTML}

    <svg class="foreground" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <g opacity=".85">
        <circle cx="90" cy="852" r="38" fill="#d68e32"/>
        <circle cx="90" cy="852" r="24" fill="#f3c662"/>
        <circle cx="166" cy="864" r="26" fill="#8b3a2d"/>
        <circle cx="222" cy="844" r="21" fill="#3a8278"/>
      </g>
      <g fill="#4d3328">
        <rect x="362" y="834" width="210" height="12" rx="6" transform="rotate(-5 467 840)"/>
        <rect x="624" y="840" width="170" height="10" rx="5" transform="rotate(7 709 845)"/>
      </g>
    </svg>
  </div>
  <div class="source-symbols">{MASCOTS}</div>
</body>
</html>"""


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1600, "height": 900})
        page.set_content(HTML, wait_until="load")
        page.screenshot(
            path=str(OUTPUT),
            clip={"x": 0, "y": 0, "width": 1600, "height": 900},
        )
        browser.close()
    print(f"hero rendered: {OUTPUT}")


if __name__ == "__main__":
    main()
