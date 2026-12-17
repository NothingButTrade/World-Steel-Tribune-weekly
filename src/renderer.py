"""Financial Times (FT) look-and-feel HTML renderer for World Steel Tribune."""

from __future__ import annotations

import html
from pathlib import Path
from typing import List

from src.models import CountryDigest, CuratedArticle, WeeklyEdition


def _esc(text: str) -> str:
    return html.escape(text or "", quote=True)


def _format_sources(sources: List[dict]) -> str:
    if not sources:
        return ""
    links = []
    for s in sources:
        name = _esc(s.get("name", "원문"))
        url = _esc(s.get("url", "#"))
        pub = _esc((s.get("published_kst", "") or "")[:10])
        date_str = f" ({pub})" if pub else ""
        links.append(
            f'<a href="{url}" target="_blank" rel="noopener noreferrer" class="source-link">'
            f"{name}{date_str} ↗</a>"
        )
    return " · ".join(links)


def _topic_badge_class(topic_ko: str, is_demand: bool) -> str:
    if is_demand or "수요" in topic_ko:
        return "badge-demand"
    if "탄소" in topic_ko:
        return "badge-green"
    if "무역" in topic_ko or "관세" in topic_ko:
        return "badge-trade"
    return "badge-core"


def _render_article_card(art: CuratedArticle, country_code: str) -> str:
    badge_cls = _topic_badge_class(art.topic_ko, art.is_demand_industry)
    card_cls = "article-card demand-card" if art.is_demand_industry else "article-card"
    score_str = f"{art.importance_score:.1f}"
    editor_html = (
        f'<div class="editor-pick-note"><strong>편집장 평가:</strong> {_esc(art.editor_comment)}</div>'
        if art.editor_comment
        else ""
    )
    sources_html = _format_sources(art.sources)

    return f"""
    <article class="{card_cls}" data-topic="{_esc(art.topic_ko)}" data-country="{_esc(country_code)}">
      <div class="card-meta">
        <span class="topic-badge {badge_cls}">{_esc(art.topic_ko)}</span>
        <span class="score-pill" title="편집장 시사점 평가 점수">★ {score_str} / 5.0</span>
      </div>
      <h3 class="article-title">{_esc(art.title_ko)}</h3>
      <p class="article-summary">{_esc(art.summary_ko)}</p>
      <div class="implication-box">
        <div class="implication-label">포스코 · 한국철강 · 철강업 시사점</div>
        <p class="implication-text">{_esc(art.implications_ko)}</p>
      </div>
      {editor_html}
      <div class="article-sources">
        <span class="source-prefix">출처:</span> {sources_html}
      </div>
    </article>
    """


def _render_country_desk(desk: CountryDigest) -> str:
    core_html = "\n".join(_render_article_card(a, desk.country_code) for a in desk.core_articles)
    demand_html = (
        _render_article_card(desk.demand_article, desk.country_code)
        if desk.demand_article
        else ""
    )
    article_count = len(desk.core_articles) + (1 if desk.demand_article else 0)

    return f"""
    <section id="desk-{_esc(desk.country_code)}" class="country-section" data-country="{_esc(desk.country_code)}">
      <div class="section-header">
        <div class="section-title-group">
          <span class="country-code-tag">{_esc(desk.country_code)}</span>
          <h2 class="section-title">{_esc(desk.country_name_ko)} <span class="section-title-en">{_esc(desk.country_name_en)}</span></h2>
        </div>
        <div class="agent-meta">
          <span class="agent-badge">{_esc(desk.agent_name)}</span>
          <span class="count-meta">선별 {article_count}건 (수집 {desk.raw_count}건)</span>
        </div>
      </div>
      <p class="desk-brief">{_esc(desk.desk_brief_ko)}</p>
      <div class="articles-grid">
        {core_html}
      </div>
      {f'<div class="demand-spotlight-wrap"><div class="demand-spotlight-header">DEMAND INDUSTRY SPOTLIGHT · 철강 수요산업 주요 동향</div>{demand_html}</div>' if demand_html else ''}
    </section>
    """


def render_ft_html(edition: WeeklyEdition, output_path: str | Path) -> Path:
    """Render a WeeklyEdition into a Financial Times-styled standalone HTML newspaper."""
    nav_pills = "\n".join(
        f'<a href="#desk-{_esc(d.country_code)}" class="nav-pill">{_esc(d.country_name_ko)}</a>'
        for d in edition.regional_desks
    )
    desks_html = "\n".join(_render_country_desk(d) for d in edition.regional_desks)
    takeaways_html = "\n".join(
        f"<li>{_esc(item)}</li>" for item in edition.key_takeaways_posco
    )

    lead = edition.lead_story
    lead_sources = _format_sources(lead.sources)
    lead_editor_note = (
        f'<div class="editor-pick-note"><strong>편집장 선별 사유:</strong> {_esc(lead.editor_comment)}</div>'
        if lead.editor_comment
        else ""
    )

    topics = [
        "전체",
        "철강 생산",
        "수출입",
        "과잉설비",
        "신규투자",
        "무역구제",
        "구조조정",
        "탄소저감 공정개발",
        "탄소세",
        "철강 수요산업",
    ]
    topic_buttons = "\n".join(
        f'<button class="topic-filter-btn{" active" if i == 0 else ""}" data-filter="{_esc(t)}">{_esc(t)}</button>'
        for i, t in enumerate(topics)
    )

    pub_date_disp = edition.published_at_kst[:16].replace("T", " ") + " KST"
    win_start_disp = edition.window_start_kst[:16].replace("T", " ")
    win_end_disp = edition.window_end_kst[:16].replace("T", " ")

    html_doc = f"""<!DOCTYPE html>
<html lang="ko" data-theme="ft">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{_esc(edition.publication_name)} — {_esc(pub_date_disp)}</title>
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
  <link href="https://fonts.googleapis.com/css2?family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=Noto+Sans+KR:wght@400;500;700&family=Noto+Serif+KR:wght@500;700;900&family=Playfair+Display:ital,wght@0,700;0,900;1,600&display=swap" rel="stylesheet" />
  <style>
    :root,
    html[data-theme="ft"] {{
      --ft-paper: #FFF1E5;
      --ft-paper-alt: #F2DFCE;
      --ft-paper-soft: #F7E9DD;
      --ft-card-bg: #FFF6EE;
      --ft-controls-bg: rgba(255, 241, 229, 0.96);
      --ft-ink: #1A1A1A;
      --ft-ink-soft: #33302E;
      --ft-muted: #66605C;
      --ft-claret: #990F3D;
      --ft-imp-bg: rgba(153, 15, 61, 0.055);
      --ft-imp-accent: #990F3D;
      --ft-oxford: #0F5499;
      --ft-teal: #0D7680;
      --ft-rule: #CCC1B7;
      --ft-rule-dark: #1A1A1A;
      --ft-demand-border: #C9B5A3;
      --badge-core-bg: #EAD6C5;
      --badge-core-fg: #1A1A1A;
      --badge-trade-bg: #F5D5DE;
      --badge-trade-fg: #990F3D;
      --badge-green-bg: #D2E8E9;
      --badge-green-fg: #0D7680;
      --badge-demand-bg: #D6E4F2;
      --badge-demand-fg: #0F5499;
      --masthead-font: 'Playfair Display', Georgia, serif;
    }}

    html[data-theme="wsj"] {{
      --ft-paper: #FFFFFF;
      --ft-paper-alt: #F4F4F4;
      --ft-paper-soft: #F8F8F8;
      --ft-card-bg: #FFFFFF;
      --ft-controls-bg: rgba(255, 255, 255, 0.97);
      --ft-ink: #111111;
      --ft-ink-soft: #222222;
      --ft-muted: #555555;
      --ft-claret: #111111;
      --ft-imp-bg: #F4F7FA;
      --ft-imp-accent: #0274B6;
      --ft-oxford: #0274B6;
      --ft-teal: #1E6B52;
      --ft-rule: #D9D9D9;
      --ft-rule-dark: #111111;
      --ft-demand-border: #CCCCCC;
      --badge-core-bg: #FFFFFF;
      --badge-core-fg: #111111;
      --badge-trade-bg: #111111;
      --badge-trade-fg: #FFFFFF;
      --badge-green-bg: #EDF5F2;
      --badge-green-fg: #1E6B52;
      --badge-demand-bg: #EAF3FA;
      --badge-demand-fg: #0274B6;
      --masthead-font: 'Libre Baskerville', Georgia, 'Times New Roman', serif;
    }}

    * {{ box-sizing: border-box; }}

    body {{
      margin: 0;
      padding: 0;
      background-color: var(--ft-paper);
      color: var(--ft-ink);
      font-family: 'Noto Serif KR', Georgia, 'Times New Roman', serif;
      line-height: 1.72;
      -webkit-font-smoothing: antialiased;
      transition: background-color 0.25s ease, color 0.25s ease;
    }}

    .page-wrap {{
      max-width: 1240px;
      margin: 0 auto;
      padding: 20px 28px 64px;
    }}

    /* Top Utility Bar */
    .utility-bar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 12px;
      color: var(--ft-muted);
      border-bottom: 1px solid var(--ft-rule);
      padding-bottom: 8px;
      margin-bottom: 14px;
    }}

    .utility-bar strong {{
      color: var(--ft-ink);
    }}

    /* FT Masthead */
    .masthead {{
      text-align: center;
      padding: 10px 0 18px;
      border-bottom: 4px double var(--ft-rule-dark);
      margin-bottom: 16px;
    }}

    .masthead-kicker {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 2.4px;
      text-transform: uppercase;
      color: var(--ft-claret);
      margin-bottom: 6px;
    }}

    .masthead-title {{
      font-family: var(--masthead-font);
      font-size: clamp(34px, 5vw, 58px);
      font-weight: 900;
      letter-spacing: 1.5px;
      margin: 0;
      line-height: 1.05;
      color: var(--ft-ink);
      text-transform: uppercase;
    }}

    html[data-theme="wsj"] .masthead {{
      border-top: 2px solid var(--ft-rule-dark);
      padding-top: 16px;
    }}

    html[data-theme="wsj"] .masthead-title {{
      font-weight: 700;
      letter-spacing: 2.5px;
    }}

    .masthead-subtitle {{
      font-family: var(--masthead-font);
      font-style: italic;
      font-size: 16px;
      color: var(--ft-muted);
      margin: 8px 0 0;
    }}

    .masthead-dateline {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 14px;
      padding-top: 10px;
      border-top: 1px solid var(--ft-rule);
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 12.5px;
      color: var(--ft-ink-soft);
    }}

    /* Sticky Navigation & Filter Bar */
    .controls-bar {{
      position: sticky;
      top: 0;
      z-index: 50;
      background: var(--ft-controls-bg);
      backdrop-filter: blur(4px);
      border-bottom: 1px solid var(--ft-rule);
      padding: 10px 0;
      margin-bottom: 26px;
      transition: background-color 0.25s ease;
    }}

    .nav-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      align-items: center;
      margin-bottom: 8px;
    }}

    .nav-label {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      color: var(--ft-muted);
      margin-right: 4px;
    }}

    .nav-pill {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 12px;
      text-decoration: none;
      color: var(--ft-ink);
      background: var(--ft-paper-soft);
      border: 1px solid var(--ft-rule);
      padding: 3px 9px;
      border-radius: 2px;
      transition: all 0.15s ease;
    }}

    .nav-pill:hover {{
      background: var(--ft-ink);
      color: var(--ft-paper);
      border-color: var(--ft-ink);
    }}

    .filter-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      align-items: center;
      justify-content: space-between;
    }}

    .filter-buttons {{
      display: flex;
      flex-wrap: wrap;
      gap: 5px;
      align-items: center;
    }}

    .topic-filter-btn {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 11.5px;
      background: transparent;
      border: 1px solid var(--ft-rule);
      color: var(--ft-ink-soft);
      padding: 3px 9px;
      cursor: pointer;
      border-radius: 2px;
    }}

    .topic-filter-btn.active,
    .topic-filter-btn:hover {{
      background: var(--ft-claret);
      border-color: var(--ft-claret);
      color: #fff;
    }}

    .right-tools {{
      display: flex;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }}

    /* FT <-> WSJ Theme Toggle Switch */
    .theme-switch {{
      display: inline-flex;
      align-items: center;
      gap: 7px;
      background: var(--ft-paper-soft);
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
      color: #0274B6;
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
      background-color: #111111;
    }}

    .switch-track input:checked + .switch-thumb::before {{
      transform: translateX(18px);
      background-color: #FFFFFF;
    }}

    .print-btn {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 12px;
      font-weight: 700;
      background: var(--ft-ink);
      color: var(--ft-paper);
      border: none;
      padding: 5px 12px;
      cursor: pointer;
      border-radius: 2px;
    }}

    /* Front Page Layout */
    .front-page {{
      display: grid;
      grid-template-columns: 1.75fr 1fr;
      gap: 28px;
      padding-bottom: 30px;
      border-bottom: 3px double var(--ft-rule-dark);
      margin-bottom: 34px;
    }}

    .lead-story-box {{
      padding-right: 24px;
      border-right: 1px solid var(--ft-rule);
    }}

    .lead-kicker {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 1px;
      color: var(--ft-claret);
      text-transform: uppercase;
      margin-bottom: 8px;
      display: flex;
      align-items: center;
      gap: 10px;
    }}

    .lead-headline {{
      font-size: clamp(24px, 3vw, 34px);
      font-weight: 900;
      line-height: 1.3;
      margin: 0 0 14px;
      color: var(--ft-ink);
    }}

    .lead-summary {{
      font-size: 16px;
      line-height: 1.85;
      color: var(--ft-ink-soft);
      margin: 0 0 18px;
      text-align: justify;
    }}

    .lead-summary::first-letter {{
      float: left;
      font-size: 46px;
      line-height: 0.9;
      padding-right: 8px;
      padding-top: 4px;
      font-weight: 900;
      color: var(--ft-claret);
    }}

    /* Sidebar: Editor's Note + Takeaways */
    .editor-sidebar {{
      display: flex;
      flex-direction: column;
      gap: 20px;
    }}

    .editor-note-card {{
      background: var(--ft-paper-alt);
      border-top: 4px solid var(--ft-claret);
      padding: 18px 20px;
    }}

    .sidebar-label {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 1.5px;
      text-transform: uppercase;
      color: var(--ft-claret);
      margin-bottom: 6px;
    }}

    .sidebar-title {{
      font-size: 19px;
      font-weight: 700;
      margin: 0 0 10px;
    }}

    .editor-note-text {{
      font-size: 14.2px;
      line-height: 1.78;
      color: var(--ft-ink-soft);
      margin: 0;
      text-align: justify;
    }}

    .takeaways-card {{
      background: var(--ft-paper-soft);
      border: 1px solid var(--ft-rule);
      border-top: 3px solid var(--ft-ink);
      padding: 16px 18px;
    }}

    .takeaways-list {{
      margin: 8px 0 0;
      padding-left: 18px;
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 13.5px;
      line-height: 1.65;
      color: var(--ft-ink-soft);
    }}

    .takeaways-list li {{
      margin-bottom: 8px;
    }}

    /* Regional Desks */
    .country-section {{
      margin-bottom: 42px;
      padding-bottom: 28px;
      border-bottom: 1px solid var(--ft-rule);
      scroll-margin-top: 95px;
    }}

    .section-header {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      flex-wrap: wrap;
      gap: 10px;
      border-top: 3px solid var(--ft-ink);
      padding-top: 10px;
      margin-bottom: 8px;
    }}

    .section-title-group {{
      display: flex;
      align-items: center;
      gap: 10px;
    }}

    .country-code-tag {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 11px;
      font-weight: 700;
      background: var(--ft-ink);
      color: var(--ft-paper);
      padding: 2px 7px;
      letter-spacing: 0.8px;
    }}

    .section-title {{
      font-size: 23px;
      font-weight: 900;
      margin: 0;
    }}

    .section-title-en {{
      font-family: 'Playfair Display', Georgia, serif;
      font-size: 16px;
      font-weight: 600;
      color: var(--ft-muted);
      margin-left: 6px;
    }}

    .agent-meta {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 12px;
      color: var(--ft-muted);
      display: flex;
      gap: 8px;
      align-items: center;
    }}

    .agent-badge {{
      background: var(--ft-paper-alt);
      border: 1px solid var(--ft-rule);
      padding: 2px 8px;
      font-weight: 500;
      color: var(--ft-ink-soft);
    }}

    .desk-brief {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 14px;
      color: var(--ft-ink-soft);
      background: var(--ft-paper-soft);
      border-left: 3px solid var(--ft-muted);
      padding: 8px 14px;
      margin: 8px 0 18px;
    }}

    .articles-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
      gap: 22px;
    }}

    .article-card {{
      background: var(--ft-card-bg);
      border: 1px solid var(--ft-rule);
      padding: 18px 20px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      transition: background-color 0.25s ease, border-color 0.25s ease;
    }}

    html[data-theme="wsj"] .article-card {{
      border-top: 2px solid var(--ft-ink);
    }}

    .demand-spotlight-wrap {{
      margin-top: 18px;
    }}

    .demand-spotlight-header {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 1.5px;
      color: var(--ft-oxford);
      margin-bottom: 8px;
    }}

    .demand-card {{
      background: var(--ft-paper-alt);
      border: 1px solid var(--ft-demand-border);
      border-left: 4px solid var(--ft-oxford);
    }}

    .card-meta {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 10px;
      font-family: 'Noto Sans KR', sans-serif;
    }}

    .topic-badge {{
      font-size: 11px;
      font-weight: 700;
      padding: 2px 8px;
      letter-spacing: 0.4px;
      border-radius: 2px;
    }}

    html[data-theme="wsj"] .topic-badge {{
      border: 1px solid #CFCFCF;
      border-radius: 0;
    }}

    .badge-core {{ background: var(--badge-core-bg); color: var(--badge-core-fg); }}
    .badge-trade {{ background: var(--badge-trade-bg); color: var(--badge-trade-fg); }}
    .badge-green {{ background: var(--badge-green-bg); color: var(--badge-green-fg); }}
    .badge-demand {{ background: var(--badge-demand-bg); color: var(--badge-demand-fg); }}

    .score-pill {{
      font-size: 11.5px;
      font-weight: 700;
      color: var(--ft-imp-accent);
    }}

    .article-title {{
      font-size: 18px;
      font-weight: 700;
      line-height: 1.42;
      margin: 0 0 10px;
      color: var(--ft-ink);
    }}

    .article-summary {{
      font-size: 14.3px;
      line-height: 1.78;
      color: var(--ft-ink-soft);
      margin: 0 0 14px;
      text-align: justify;
    }}

    .implication-box {{
      background: var(--ft-imp-bg);
      border-left: 3px solid var(--ft-imp-accent);
      padding: 10px 13px;
      margin-bottom: 10px;
    }}

    .implication-label {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 11.5px;
      font-weight: 700;
      color: var(--ft-imp-accent);
      margin-bottom: 4px;
    }}

    .implication-text {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 13px;
      line-height: 1.65;
      color: var(--ft-ink-soft);
      margin: 0;
    }}

    .editor-pick-note {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 12px;
      color: var(--ft-muted);
      margin-bottom: 10px;
      padding-top: 6px;
      border-top: 1px dashed var(--ft-rule);
    }}

    .article-sources {{
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 11.5px;
      color: var(--ft-muted);
      padding-top: 8px;
      border-top: 1px solid var(--ft-rule);
    }}

    .source-prefix {{
      font-weight: 700;
      color: var(--ft-ink-soft);
    }}

    .source-link {{
      color: var(--ft-oxford);
      text-decoration: none;
    }}

    .source-link:hover {{
      text-decoration: underline;
    }}

    .hidden-by-filter {{
      display: none !important;
    }}

    /* Footer */
    .ft-footer {{
      margin-top: 40px;
      padding-top: 18px;
      border-top: 4px double var(--ft-rule-dark);
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 12px;
      color: var(--ft-muted);
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 12px;
    }}

    @media (max-width: 920px) {{
      .front-page {{
        grid-template-columns: 1fr;
      }}
      .lead-story-box {{
        padding-right: 0;
        border-right: none;
        border-bottom: 1px solid var(--ft-rule);
        padding-bottom: 22px;
      }}
    }}

    @media print {{
      .controls-bar {{ display: none !important; }}
      body {{ background: var(--ft-paper); -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
      .country-section {{ break-inside: avoid-page; }}
      .article-card {{ break-inside: avoid; }}
    }}
  </style>
</head>
<body>
  <div class="page-wrap">
    <div class="utility-bar">
      <div><strong>{_esc(edition.edition_number)}</strong> · 매주 토요일 오전 10:00 KST 발행</div>
      <div>수집 기간: <strong>{_esc(win_start_disp)} ~ {_esc(win_end_disp)} KST</strong></div>
      <div>스크리닝 <strong>{edition.total_raw_articles}건</strong> → 최종 선별 <strong>{edition.total_selected_articles}건</strong> (12개국 데스크)</div>
    </div>

    <header class="masthead">
      <div class="masthead-kicker">Global Steel Markets · Trade · Decarbonization · Demand Intelligence</div>
      <h1 class="masthead-title">{_esc(edition.publication_name)}</h1>
      <p class="masthead-subtitle">{_esc(edition.subtitle)}</p>
      <div class="masthead-dateline">
        <span>발행일시: {_esc(pub_date_disp)}</span>
        <span>편집: Multi-Agent Regional Steel Desks &amp; Editor-in-Chief</span>
        <span>관점: POSCO · 한국철강 · 글로벌 철강업</span>
      </div>
    </header>

    <nav class="controls-bar" aria-label="Section navigation and topic filters">
      <div class="nav-row">
        <span class="nav-label">국가별 데스크</span>
        {nav_pills}
      </div>
      <div class="filter-row">
        <div class="filter-buttons">
          <span class="nav-label">토픽 필터</span>
          {topic_buttons}
        </div>
        <div class="right-tools">
          <div class="theme-switch" role="group" aria-label="디자인 테마 전환 (FT / WSJ)">
            <span class="theme-label active" id="label-ft">FT</span>
            <label class="switch-track" title="Financial Times ↔ Wall Street Journal 디자인 전환">
              <input type="checkbox" id="theme-toggle" />
              <span class="switch-thumb"></span>
            </label>
            <span class="theme-label" id="label-wsj">WSJ</span>
          </div>
          <button class="print-btn" onclick="window.print()">인쇄 / PDF 저장</button>
        </div>
      </div>
    </nav>

    <section class="front-page">
      <div class="lead-story-box">
        <div class="lead-kicker">
          <span>FRONT PAGE LEAD STORY · {_esc(edition.lead_story_country)}</span>
          <span class="topic-badge {_topic_badge_class(lead.topic_ko, lead.is_demand_industry)}">{_esc(lead.topic_ko)}</span>
          <span class="score-pill">★ {lead.importance_score:.1f} / 5.0</span>
        </div>
        <h2 class="lead-headline">{_esc(lead.title_ko)}</h2>
        <p class="lead-summary">{_esc(lead.summary_ko)}</p>
        <div class="implication-box">
          <div class="implication-label">포스코 · 한국철강 · 철강업 핵심 시사점</div>
          <p class="implication-text">{_esc(lead.implications_ko)}</p>
        </div>
        {lead_editor_note}
        <div class="article-sources">
          <span class="source-prefix">출처:</span> {lead_sources}
        </div>
      </div>

      <aside class="editor-sidebar">
        <div class="editor-note-card">
          <div class="sidebar-label">Editor-in-Chief's Weekly Column</div>
          <h3 class="sidebar-title">편집장 주간 총평</h3>
          <p class="editor-note-text">{_esc(edition.editor_note_ko)}</p>
        </div>

        <div class="takeaways-card">
          <div class="sidebar-label">Strategic Briefing for POSCO &amp; K-Steel</div>
          <h3 class="sidebar-title">금주 포스코·한국철강업 핵심 시사점</h3>
          <ul class="takeaways-list">
            {takeaways_html}
          </ul>
        </div>
      </aside>
    </section>

    <main>
      {desks_html}
    </main>

    <footer class="ft-footer">
      <div><strong>{_esc(edition.publication_name)}</strong> · Automated Weekly Steel Intelligence System</div>
      <div>정기 발행 스케줄: 매주 토요일 10:00 KST (전주 토요일 09:00 KST 이후 비유료 철강 전문지 기사 집계)</div>
    </footer>
  </div>

  <script>
    (function () {{
      // 1. FT <-> WSJ Theme Toggle Switch
      const htmlEl = document.documentElement;
      const toggle = document.getElementById('theme-toggle');
      const labelFt = document.getElementById('label-ft');
      const labelWsj = document.getElementById('label-wsj');

      function applyTheme(theme) {{
        const mode = theme === 'wsj' ? 'wsj' : 'ft';
        htmlEl.setAttribute('data-theme', mode);
        if (toggle) toggle.checked = (mode === 'wsj');
        if (labelFt) labelFt.classList.toggle('active', mode === 'ft');
        if (labelWsj) labelWsj.classList.toggle('active', mode === 'wsj');
        try {{ localStorage.setItem('wst_theme', mode); }} catch (e) {{}}
      }}

      applyTheme(htmlEl.getAttribute('data-theme') || 'ft');

      if (toggle) {{
        toggle.addEventListener('change', () => applyTheme(toggle.checked ? 'wsj' : 'ft'));
      }}
      if (labelFt) labelFt.addEventListener('click', () => applyTheme('ft'));
      if (labelWsj) labelWsj.addEventListener('click', () => applyTheme('wsj'));

      // 2. Topic Filter Buttons
      const buttons = document.querySelectorAll('.topic-filter-btn');
      const cards = document.querySelectorAll('.country-section .article-card');
      const sections = document.querySelectorAll('.country-section');

      buttons.forEach((btn) => {{
        btn.addEventListener('click', () => {{
          buttons.forEach((b) => b.classList.remove('active'));
          btn.classList.add('active');
          const filter = btn.getAttribute('data-filter');

          cards.forEach((card) => {{
            const topic = card.getAttribute('data-topic') || '';
            if (filter === '전체' || topic === filter) {{
              card.classList.remove('hidden-by-filter');
            }} else {{
              card.classList.add('hidden-by-filter');
            }}
          }});

          sections.forEach((sec) => {{
            const visibleCards = sec.querySelectorAll('.article-card:not(.hidden-by-filter)');
            if (visibleCards.length === 0) {{
              sec.classList.add('hidden-by-filter');
            }} else {{
              sec.classList.remove('hidden-by-filter');
            }}
          }});
        }});
      }});
    }})();
  </script>
</body>
</html>
"""

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_doc, encoding="utf-8")
    return out
