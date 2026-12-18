"""GitHub Pages static site builder for World Steel Tribune (docs/).

Maintains:
- docs/.nojekyll
- docs/index.html (always the latest published FT newspaper edition)
- docs/editions/world_steel_tribune_YYYYMMDD.html (archived editions)
- docs/editions.json (metadata index of all published editions)
- docs/archive.html (FT-styled archive browser for all past weekly issues)
"""

from __future__ import annotations

import html
import json
import shutil
from pathlib import Path
from typing import List

from src.models import WeeklyEdition


def _esc(text: str) -> str:
    return html.escape(text or "", quote=True)


def _render_archive_html(editions_index: List[dict], archive_path: Path) -> None:
    rows = []
    for item in editions_index:
        rows.append(
            f"""
            <article class="archive-item">
              <div class="archive-meta">
                <span class="ed-num">{_esc(item['edition_number'])}</span>
                <span class="ed-date">{_esc(item['published_at_kst'][:16].replace('T', ' '))} KST</span>
                <span class="ed-count">선별 {item['total_selected_articles']}건</span>
              </div>
              <h2 class="archive-headline">
                <a href="editions/{_esc(item['filename'])}">{_esc(item['lead_title_ko'])}</a>
              </h2>
              <p class="archive-window">수집 기간: {_esc(item['window_start_kst'][:16].replace('T', ' '))} ~ {_esc(item['window_end_kst'][:16].replace('T', ' '))} KST</p>
            </article>
            """
        )

    items_html = "\n".join(rows) if rows else "<p>아직 발행된 호가 없습니다.</p>"

    doc = f"""<!DOCTYPE html>
<html lang="ko" data-theme="ft">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>World Steel Tribune — 주간 발행 아카이브</title>
  <script>
    (function () {{
      try {{
        var saved = localStorage.getItem('wst_theme');
        if (saved === 'wsj' || saved === 'ft') {{
          document.documentElement.setAttribute('data-theme', saved);
        }}
      }} catch (e) {{}}
    }})();
  </script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700&family=Cormorant+Garamond:wght@600;700&family=DM+Sans:wght@400;500;700&family=Gothic+A1:wght@400;600;700&family=Gowun+Batang:wght@400;700&family=Newsreader:wght@400;600;700&family=Noto+Sans+KR:wght@400;500;700&family=Noto+Serif+KR:wght@400;700;900&family=Playfair:ital,opsz,wdth,wght@0,5..1200,87.5,700;0,5..1200,87.5,900&display=swap" rel="stylesheet" />
  <style>
    :root,
    html[data-theme="ft"] {{
      --ft-paper: #FFF1E5;
      --ft-card-bg: #FFF6EE;
      --ft-ink: #1A1A1A;
      --ft-muted: #66605C;
      --ft-claret: #990F3D;
      --ft-oxford: #0F5499;
      --ft-rule: #CCC1B7;
      --masthead-font: 'Cormorant Garamond', 'Gowun Batang', Georgia, serif;
      --body-font: Georgia, 'Gowun Batang', serif;
      --ui-font: 'DM Sans', 'Noto Sans KR', sans-serif;
    }}
    html[data-theme="wsj"] {{
      --ft-paper: #FFFFFF;
      --ft-card-bg: #FFFFFF;
      --ft-ink: #111111;
      --ft-muted: #555555;
      --ft-claret: #C00000;
      --ft-oxford: #111111;
      --ft-rule: #D6D6D6;
      --masthead-font: 'Playfair', 'Noto Serif KR', Georgia, serif;
      --body-font: 'Newsreader', 'Noto Serif KR', Georgia, serif;
      --ui-font: 'Barlow Condensed', 'Gothic A1', sans-serif;
    }}
    body {{
      margin: 0;
      background: var(--ft-paper);
      color: var(--ft-ink);
      font-family: 'Noto Serif KR', Georgia, serif;
      line-height: 1.7;
    }}
    .wrap {{
      max-width: 920px;
      margin: 0 auto;
      padding: 28px 24px 64px;
    }}
    header {{
      text-align: center;
      border-bottom: 4px double var(--ft-ink);
      padding-bottom: 18px;
      margin-bottom: 28px;
    }}
    .kicker {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 2px;
      color: var(--ft-claret);
      text-transform: uppercase;
    }}
    h1 {{
      font-family: var(--masthead-font);
      font-size: clamp(30px, 5vw, 48px);
      margin: 6px 0 8px;
      text-transform: uppercase;
    }}
    .header-actions {{
      display: flex;
      justify-content: center;
      align-items: center;
      gap: 12px;
      margin-top: 10px;
      flex-wrap: wrap;
    }}
    .top-link {{
      display: inline-block;
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 13px;
      font-weight: 700;
      text-decoration: none;
      background: var(--ft-ink);
      color: var(--ft-paper);
      padding: 6px 14px;
      border-radius: 2px;
    }}
    .archive-top-bar {{
      display: flex;
      justify-content: flex-end;
      align-items: center;
      padding-bottom: 10px;
      margin-bottom: 14px;
      border-bottom: 1px solid var(--ft-rule);
    }}
    .theme-switch {{
      display: inline-flex;
      align-items: center;
      gap: 7px;
      background: var(--ft-card-bg);
      border: 1px solid var(--ft-rule);
      padding: 3px 10px;
      border-radius: 999px;
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 11.5px;
      user-select: none;
    }}
    .theme-label {{
      font-weight: 700;
      letter-spacing: 0.6px;
      color: var(--ft-muted);
      cursor: pointer;
      transition: color 0.2s ease;
    }}
    .theme-label.active {{
      color: var(--ft-claret);
    }}
    html[data-theme="wsj"] .theme-label.active {{
      color: #C00000;
    }}
    .switch-track {{
      position: relative;
      display: inline-block;
      width: 38px;
      height: 20px;
      cursor: pointer;
    }}
    .switch-track input {{
      opacity: 0;
      width: 0;
      height: 0;
    }}
    .switch-thumb {{
      position: absolute;
      inset: 0;
      background-color: #990F3D;
      border-radius: 999px;
      transition: background-color 0.22s ease;
    }}
    .switch-thumb::before {{
      content: "";
      position: absolute;
      width: 14px;
      height: 14px;
      left: 3px;
      top: 3px;
      background-color: #FFF1E5;
      border-radius: 50%;
      transition: transform 0.22s ease, background-color 0.22s ease;
    }}
    .switch-track input:checked + .switch-thumb {{
      background-color: #1A1A1A;
    }}
    .switch-track input:checked + .switch-thumb::before {{
      transform: translateX(18px);
      background-color: #FCFBF7;
    }}
    .archive-item {{
      background: var(--ft-card-bg);
      border: 1px solid var(--ft-rule);
      border-left: 4px solid var(--ft-claret);
      padding: 16px 20px;
      margin-bottom: 16px;
    }}
    .archive-meta {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 12px;
      color: var(--ft-muted);
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 6px;
    }}
    .ed-num {{
      font-weight: 700;
      color: var(--ft-claret);
    }}
    .archive-headline {{
      margin: 0 0 6px;
      font-size: 20px;
      line-height: 1.4;
    }}
    .archive-headline a {{
      color: var(--ft-ink);
      text-decoration: none;
    }}
    .archive-headline a:hover {{
      color: var(--ft-oxford);
      text-decoration: underline;
    }}
    .archive-window {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 12px;
      color: var(--ft-muted);
      margin: 0;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="archive-top-bar">
      <div class="theme-switch" role="group" aria-label="디자인 테마 전환 (FT / WSJ)">
        <span class="theme-label active" id="label-ft">FT</span>
        <label class="switch-track" title="Financial Times ↔ Wall Street Journal 디자인 전환">
          <input type="checkbox" id="theme-toggle" />
          <span class="switch-thumb"></span>
        </label>
        <span class="theme-label" id="label-wsj">WSJ</span>
      </div>
    </div>
    <header>
      <div class="kicker">Weekly Global Steel Intelligence · Issue Archive</div>
      <h1>World Steel Tribune</h1>
      <div class="header-actions">
        <a href="index.html" class="top-link">&larr; 최신 발행본 보기</a>
      </div>
    </header>
    <main>
      {items_html}
    </main>
  </div>
  <script>
    (function () {{
      var htmlEl = document.documentElement;
      var toggle = document.getElementById('theme-toggle');
      var labelFt = document.getElementById('label-ft');
      var labelWsj = document.getElementById('label-wsj');

      function applyTheme(theme) {{
        var mode = theme === 'wsj' ? 'wsj' : 'ft';
        htmlEl.setAttribute('data-theme', mode);
        if (toggle) toggle.checked = (mode === 'wsj');
        if (labelFt) labelFt.classList.toggle('active', mode === 'ft');
        if (labelWsj) labelWsj.classList.toggle('active', mode === 'wsj');
        try {{ localStorage.setItem('wst_theme', mode); }} catch (e) {{}}
      }}

      applyTheme(htmlEl.getAttribute('data-theme') || 'ft');
      if (toggle) {{
        toggle.addEventListener('change', function () {{ applyTheme(toggle.checked ? 'wsj' : 'ft'); }});
      }}
      if (labelFt) labelFt.addEventListener('click', function () {{ applyTheme('ft'); }});
      if (labelWsj) labelWsj.addEventListener('click', function () {{ applyTheme('wsj'); }});
    }})();
  </script>
</body>
</html>
"""
    archive_path.write_text(doc, encoding="utf-8")


def sync_github_pages(edition: WeeklyEdition, rendered_html: Path, docs_dir: Path) -> Path:
    """Publish rendered HTML into docs/ for GitHub Pages hosting."""
    editions_dir = docs_dir / "editions"
    editions_dir.mkdir(parents=True, exist_ok=True)
    (docs_dir / ".nojekyll").write_text("", encoding="utf-8")

    date_tag = edition.published_at_kst[:10].replace("-", "")
    archived_filename = f"world_steel_tribune_{date_tag}.html"
    archived_path = editions_dir / archived_filename
    shutil.copyfile(rendered_html, archived_path)

    # Inject a subtle archive link into the latest docs/index.html utility bar (left of theme switch)
    latest_html_text = rendered_html.read_text(encoding="utf-8")
    archive_link_snippet = (
        '<a href="archive.html" style="color:var(--ft-claret);font-weight:700;text-decoration:none;">'
        '지난 호 아카이브 &rarr;</a>'
    )
    if "archive.html" not in latest_html_text:
        if "<!--ARCHIVE_LINK_SLOT-->" in latest_html_text:
            latest_html_text = latest_html_text.replace(
                "<!--ARCHIVE_LINK_SLOT-->",
                archive_link_snippet,
                1,
            )
        else:
            latest_html_text = latest_html_text.replace(
                "(12개국 데스크)</div>",
                f"(12개국 데스크) {archive_link_snippet}</div>",
                1,
            )
    index_path = docs_dir / "index.html"
    index_path.write_text(latest_html_text, encoding="utf-8")

    # Update editions.json index (newest first, deduplicated by filename)
    index_json_path = docs_dir / "editions.json"
    existing: List[dict] = []
    if index_json_path.exists():
        try:
            existing = json.loads(index_json_path.read_text(encoding="utf-8"))
        except Exception:
            existing = []

    entry = {
        "filename": archived_filename,
        "edition_number": edition.edition_number,
        "published_at_kst": edition.published_at_kst,
        "window_start_kst": edition.window_start_kst,
        "window_end_kst": edition.window_end_kst,
        "lead_title_ko": edition.lead_story.title_ko,
        "total_selected_articles": edition.total_selected_articles,
    }
    filtered = [e for e in existing if e.get("filename") != archived_filename]
    updated = sorted([entry] + filtered, key=lambda x: x["published_at_kst"], reverse=True)
    index_json_path.write_text(json.dumps(updated, ensure_ascii=False, indent=2), encoding="utf-8")

    _render_archive_html(updated, docs_dir / "archive.html")
    return index_path
