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
      <div class="chosun-body-row">
        <div class="vertical-article-flow">
          <h3 class="article-title">{_esc(art.title_ko)}</h3>
          <p class="article-summary">{_esc(art.summary_ko)}</p>
        </div>
        <div class="implication-box">
          <div class="implication-label">포스코 · 한국철강 · 철강업 시사점</div>
          <p class="implication-text">{_esc(art.implications_ko)}</p>
        </div>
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
      {f'<div class="demand-spotlight-wrap"><div class="demand-spotlight-header">DOWNSTREAM SPOTLIGHT · 철강 수요산업 주요 동향</div>{demand_html}</div>' if demand_html else ''}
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
        if (saved === 'wsj' || saved === 'ft' || saved === 'chosun') {{
          document.documentElement.setAttribute('data-theme', saved);
        }}
      }} catch (e) {{}}
    }})();
  </script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700&family=Cormorant+Garamond:ital,wght@0,600;0,700;1,600&family=DM+Sans:wght@400;500;700&family=Gothic+A1:wght@400;600;700&family=Gowun+Batang:wght@400;700&family=Nanum+Myeongjo:wght@400;700;800&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;0,6..72,700;1,6..72,400&family=Noto+Sans+KR:wght@400;500;700&family=Noto+Serif+KR:wght@400;700;900&family=Playfair:ital,opsz,wdth,wght@0,5..1200,87.5,700;0,5..1200,87.5,900&family=Song+Myung&display=swap" rel="stylesheet" />
  <style>
    /* =========================================================================
       THEME 1: FINANCIAL TIMES (FT)
       - Salmon Pink (#FFF1E5) + Deep Claret (#990F3D)
       - Display: Cormorant Garamond + Gowun Batang (refined British serif elegance)
       - Body: Georgia + Gowun Batang (airy magazine legibility)
       - UI/Data: DM Sans + Noto Sans KR (Metric spirit)
       ========================================================================= */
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
      --font-display: 'Cormorant Garamond', 'Gowun Batang', Georgia, serif;
      --font-body: Georgia, 'Gowun Batang', 'Times New Roman', serif;
      --font-ui: 'DM Sans', 'Noto Sans KR', -apple-system, sans-serif;
      --body-line-height: 1.85;
      --card-radius: 2px;
      --grid-gap: 24px;
    }}

    /* =========================================================================
       THEME 2: WALL STREET JOURNAL (WSJ — Authentic wsj.com Digital Broadsheet)
       - Stark Pure White (#FFFFFF) + Neutral Cool Gray (#F4F4F4 / #D6D6D6)
       - Jet Black Ink (#111111) + Minimal WSJ Red (#C00000)
       - Display: Libre Baskerville (Escrow Scotch Roman) + Noto Serif KR 900 (heavy black weight)
       - Body: Newsreader (Exchange) + Noto Serif KR 400 (dense newspaper rhythm)
       - Data/UI/Rubrics: Barlow Condensed (Retina Narrow) + Gothic A1 + tabular-nums
       ========================================================================= */
    html[data-theme="wsj"] {{
      --ft-paper: #FFFFFF;
      --ft-paper-alt: #F4F4F4;
      --ft-paper-soft: #F5F5F5;
      --ft-card-bg: #FFFFFF;
      --ft-controls-bg: rgba(255, 255, 255, 0.98);
      --ft-ink: #111111;
      --ft-ink-soft: #222222;
      --ft-muted: #555555;
      --ft-claret: #C00000;
      --ft-imp-bg: #F4F4F4;
      --ft-imp-accent: #111111;
      --ft-oxford: #111111;
      --ft-teal: #111111;
      --ft-rule: #D6D6D6;
      --ft-rule-dark: #111111;
      --ft-demand-border: #111111;
      --badge-core-bg: transparent;
      --badge-core-fg: #111111;
      --badge-trade-bg: transparent;
      --badge-trade-fg: #C00000;
      --badge-green-bg: transparent;
      --badge-green-fg: #111111;
      --badge-demand-bg: #111111;
      --badge-demand-fg: #FFFFFF;
      --font-display: 'Playfair', 'Noto Serif KR', Georgia, serif;
      --font-body: 'Newsreader', 'Noto Serif KR', Georgia, serif;
      --font-ui: 'Barlow Condensed', 'Gothic A1', sans-serif;
      --body-line-height: 1.58;
      --card-radius: 0px;
      --grid-gap: 16px;
    }}

    /* =========================================================================
       THEME 3: 1970s CHOSUN ILBO (조선일보 — 1970년대 활판 윤전기 2도 인쇄)
       - Aged yellowish newsprint (#E8DEC6) + subtle paper grain
       - Warm letterpress charcoal ink (#1F1B16) + 2-color press red (#A4261E)
       - Display: Song Myung + Noto Serif KR 900 (classic metal movable type)
       - Body: Nanum Myeongjo + Noto Serif KR 400 (dense editorial rhythm)
       - Features: Double-ruled masthead w/ ear boxes, inverted lead kicker,
                   double-framed Editor's column (社說/萬物相 mood), vertical rules
       ========================================================================= */
    html[data-theme="chosun"] {{
      --ft-paper: #D6C8A8;
      --ft-paper-alt: #CFC09E;
      --ft-paper-soft: #D4C6A6;
      --ft-card-bg: #DFD3B6;
      --ft-controls-bg: rgba(214, 200, 168, 0.96);
      --ft-ink: #1D1813;
      --ft-ink-soft: #29231C;
      --ft-muted: #524738;
      --ft-claret: #9A221B;
      --ft-imp-bg: rgba(29, 24, 19, 0.055);
      --ft-imp-accent: #9A221B;
      --ft-oxford: #26343B;
      --ft-teal: #2A3D34;
      --ft-rule: #8E7F64;
      --ft-rule-dark: #1D1813;
      --ft-demand-border: #1D1813;
      --badge-core-bg: transparent;
      --badge-core-fg: #1D1813;
      --badge-trade-bg: #9A221B;
      --badge-trade-fg: #ECE3CE;
      --badge-green-bg: transparent;
      --badge-green-fg: #2A3D34;
      --badge-demand-bg: #1D1813;
      --badge-demand-fg: #E6DAC0;
      --font-display: 'Song Myung', 'Noto Serif KR', Georgia, serif;
      --font-body: 'Nanum Myeongjo', 'Noto Serif KR', Georgia, serif;
      --font-ui: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      --body-line-height: 1.68;
      --card-radius: 0px;
      --grid-gap: 0px;
    }}

    html[data-theme="chosun"] body {{
      background-color: #D6C8A8;
      background-image:
        radial-gradient(rgba(74, 56, 32, 0.085) 1px, transparent 0),
        radial-gradient(rgba(96, 74, 42, 0.055) 1px, transparent 0),
        radial-gradient(ellipse at 20% 15%, rgba(235, 224, 196, 0.28) 0%, transparent 55%),
        radial-gradient(ellipse at 85% 80%, rgba(118, 92, 54, 0.14) 0%, transparent 60%),
        linear-gradient(180deg, rgba(96, 76, 44, 0.14) 0%, rgba(255,255,255,0) 12%, rgba(255,255,255,0) 88%, rgba(96, 76, 44, 0.18) 100%);
      background-size: 22px 22px, 11px 11px, 100% 100%, 100% 100%, 100% 100%;
      background-position: 0 0, 5px 9px, 0 0, 0 0, 0 0;
      letter-spacing: -0.012em;
    }}

    html[data-theme="chosun"] .page-wrap {{
      background: rgba(226, 214, 186, 0.56);
      border-left: 1px solid #A89775;
      border-right: 1px solid #A89775;
      box-shadow: 0 0 34px rgba(56, 40, 20, 0.18);
    }}

    /* 1970s Chosun Ilbo Masthead & Ear Boxes */
    .chosun-masthead-grid {{
      display: contents;
    }}
    .chosun-ear,
    .chosun-hanja-banner,
    .chosun-section-stamp {{
      display: none;
    }}

    html[data-theme="chosun"] .masthead {{
      border-top: 4px double #1F1B16;
      border-bottom: 4px double #1F1B16;
      padding: 12px 0 10px;
      position: relative;
      background: rgba(226, 214, 186, 0.35);
    }}

    html[data-theme="chosun"] .chosun-masthead-grid {{
      display: grid;
      grid-template-columns: 150px 1fr 150px;
      align-items: center;
      gap: 14px;
      padding: 0 4px;
    }}

    html[data-theme="chosun"] .chosun-ear {{
      display: flex;
      flex-direction: column;
      justify-content: center;
      align-items: center;
      border: 1.5px solid #1D1813;
      outline: 1px solid #1D1813;
      outline-offset: 2px;
      padding: 8px 6px;
      background: #E2D7BC;
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      font-size: 11px;
      line-height: 1.45;
      color: #1D1813;
      text-align: center;
    }}

    html[data-theme="chosun"] .chosun-ear strong {{
      font-size: 12.5px;
      font-weight: 800;
      color: #A4261E;
      letter-spacing: 0.08em;
      border-bottom: 1px solid #9E9077;
      padding-bottom: 2px;
      margin-bottom: 3px;
      width: 100%;
    }}

    html[data-theme="chosun"] .chosun-hanja-banner {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-family: 'Song Myung', 'Noto Serif KR', serif;
      font-size: 15px;
      font-weight: 400;
      letter-spacing: 0.36em;
      color: #A4261E;
      border-top: 1px solid #A4261E;
      border-bottom: 1px solid #A4261E;
      padding: 2px 12px;
      margin-top: 6px;
    }}

    html[data-theme="chosun"] .masthead-kicker {{
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      font-size: 11px;
      letter-spacing: 0.28em;
      color: #1F1B16;
      margin-bottom: 4px;
    }}

    html[data-theme="chosun"] .masthead-title {{
      font-family: 'Song Myung', 'Noto Serif KR', Georgia, serif;
      font-size: clamp(32px, 4.4vw, 52px);
      font-weight: 400;
      letter-spacing: 0.06em;
      color: #1F1B16;
      text-shadow: 0.6px 0.6px 0 rgba(31, 27, 22, 0.28);
    }}

    html[data-theme="chosun"] .masthead-subtitle {{
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      font-style: normal;
      font-size: 13.5px;
      letter-spacing: 0.08em;
      color: #5A5043;
      margin-top: 6px;
    }}

    html[data-theme="chosun"] .masthead-dateline {{
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      border-top: 1px solid #1F1B16;
      margin-top: 10px;
      padding-top: 7px;
      font-size: 12px;
      letter-spacing: 0.04em;
    }}

    html[data-theme="chosun"] .utility-bar {{
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      border-bottom: 1px solid #9E9077;
      font-size: 12px;
    }}

    html[data-theme="chosun"] .controls-bar {{
      border-bottom: 2px solid #1D1813;
      background: rgba(214, 200, 168, 0.96);
    }}

    html[data-theme="chosun"] .nav-label,
    html[data-theme="chosun"] .nav-pill,
    html[data-theme="chosun"] .topic-filter-btn,
    html[data-theme="chosun"] .print-btn {{
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      border-radius: 0;
    }}

    html[data-theme="chosun"] .nav-pill {{
      background: #EFE6D0;
      border: 1px solid #8A7D66;
      font-weight: 700;
    }}

    html[data-theme="chosun"] .nav-pill:hover {{
      background: #1F1B16;
      color: #EFE6D0;
    }}

    html[data-theme="chosun"] .topic-filter-btn.active,
    html[data-theme="chosun"] .topic-filter-btn:hover {{
      background: #A4261E;
      border-color: #A4261E;
      color: #F5EFE0;
    }}

    /* 1970s Front Page & Inverted Headline Kicker */
    html[data-theme="chosun"] .front-page {{
      grid-template-columns: 1.12fr 1fr;
      gap: 20px;
      align-items: stretch;
      padding-bottom: 22px;
      border-bottom: 4px double #1F1B16;
    }}

    html[data-theme="chosun"] .lead-story-box {{
      border-right: 1.5px solid #1F1B16;
      padding-right: 20px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }}

    html[data-theme="chosun"] .lead-kicker {{
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      font-weight: 800;
      color: #1F1B16;
      letter-spacing: 0.06em;
    }}

    html[data-theme="chosun"] .lead-kicker > span:first-child {{
      background: #1F1B16;
      color: #EFE6D0;
      padding: 2px 8px;
      font-size: 11.5px;
      letter-spacing: 0.12em;
    }}

    html[data-theme="chosun"] .lead-headline {{
      font-family: 'Song Myung', 'Noto Serif KR', serif;
      font-size: clamp(28px, 3.4vw, 40px);
      font-weight: 400;
      line-height: 1.24;
      letter-spacing: -0.025em;
      padding-bottom: 10px;
      border-bottom: 2px solid #A4261E;
      text-shadow: 0.35px 0.35px 0 rgba(31, 27, 22, 0.25);
    }}

    html[data-theme="chosun"] .lead-summary {{
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      font-size: 15px;
      line-height: 1.78;
    }}

    html[data-theme="chosun"] .lead-summary::first-letter {{
      font-family: 'Song Myung', 'Noto Serif KR', serif;
      font-weight: 400;
      color: #EFE6D0;
      background: #A4261E;
      padding: 4px 7px 2px;
      margin-right: 8px;
      margin-top: 4px;
      font-size: 40px;
      line-height: 0.9;
    }}

    /* 1970s 社說 / 萬物相 + 戰略要旨 Unified Double-Framed Sidebar */
    html[data-theme="chosun"] .editor-sidebar {{
      display: flex;
      flex-direction: row-reverse;
      align-items: stretch;
      gap: 0;
      background: #E2D7BC;
      border: 2px solid #1D1813;
      box-shadow: inset 0 0 0 2px #E2D7BC, inset 0 0 0 3px #1D1813;
      padding: 12px 12px 12px 12px;
    }}

    html[data-theme="chosun"] .editor-note-card {{
      flex: 1 1 50%;
      min-width: 0;
      background: transparent;
      border: none;
      border-left: 1.5px dotted #7A6E5A;
      box-shadow: none;
      padding: 4px 4px 4px 10px;
      display: flex;
      flex-direction: column;
    }}

    html[data-theme="chosun"] .editor-note-card .sidebar-label {{
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      display: inline-block;
      align-self: flex-start;
      background: #A4261E;
      color: #F5EFE0;
      padding: 2px 7px;
      font-size: 9.5px;
      letter-spacing: 0.08em;
    }}

    html[data-theme="chosun"] .editor-note-card .sidebar-title {{
      font-family: 'Song Myung', 'Noto Serif KR', serif;
      font-size: 17px;
      font-weight: 400;
      border-bottom: 1.5px solid #1F1B16;
      padding-bottom: 5px;
      margin: 6px 0 8px;
      letter-spacing: 0.02em;
    }}

    html[data-theme="chosun"] .editor-note-text {{
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      font-size: 12.6px;
      line-height: 1.64;
    }}

    html[data-theme="chosun"] .takeaways-card {{
      flex: 1 1 50%;
      min-width: 0;
      background: rgba(215, 200, 168, 0.32);
      border: none;
      padding: 4px 10px 4px 6px;
      display: flex;
      flex-direction: column;
    }}

    html[data-theme="chosun"] .takeaways-card .sidebar-label {{
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      font-size: 9.5px;
      letter-spacing: 0.06em;
      color: #5A5043;
      padding: 2px 0;
    }}

    html[data-theme="chosun"] .takeaways-card .sidebar-title {{
      font-family: 'Song Myung', 'Noto Serif KR', serif;
      font-size: 16.5px;
      font-weight: 400;
      border-bottom: 1px dotted #5A5043;
      padding-bottom: 5px;
      margin: 6px 0 8px;
    }}

    /* 1970s Vertical Writing for Takeaways (금주 포스코·한국철강업 핵심 시사점) */
    html[data-theme="chosun"] .takeaways-list {{
      writing-mode: vertical-rl;
      text-orientation: mixed;
      text-combine-upright: digits 2;
      height: 410px;
      width: 100%;
      overflow-x: auto;
      overflow-y: hidden;
      margin: 0;
      padding: 6px 2px 6px 0;
      font-size: 12.1px;
      line-height: 1.56;
      list-style-position: inside;
      flex: 1 1 auto;
    }}

    html[data-theme="chosun"] .takeaways-list li {{
      margin: 0 0 0 5px;
    }}

    /* 1970s Regional Desk Headers & Vertical Column Print Grid */
    html[data-theme="chosun"] .country-section {{
      border-bottom: 2px solid #1F1B16;
    }}

    html[data-theme="chosun"] .section-header {{
      border-top: 3px solid #1F1B16;
      border-bottom: 1px solid #1F1B16;
      padding: 8px 6px 6px;
      background: rgba(215, 200, 168, 0.45);
    }}

    html[data-theme="chosun"] .country-code-tag {{
      background: #A4261E;
      color: #F5EFE0;
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      border-radius: 0;
    }}

    html[data-theme="chosun"] .section-title {{
      font-family: 'Song Myung', 'Noto Serif KR', serif;
      font-weight: 400;
      letter-spacing: 0.04em;
    }}

    html[data-theme="chosun"] .section-title-en {{
      font-family: 'Cormorant Garamond', Georgia, serif;
      color: #5A5043;
    }}

    html[data-theme="chosun"] .agent-meta,
    html[data-theme="chosun"] .agent-badge,
    html[data-theme="chosun"] .desk-brief {{
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
    }}

    html[data-theme="chosun"] .desk-brief {{
      background: #E2D6BC;
      border-left: 3px solid #1F1B16;
      border-bottom: 1px dashed #9E9077;
    }}

    html[data-theme="chosun"] .articles-grid {{
      gap: 0;
      border-top: 1.5px solid #1F1B16;
      border-left: 1px solid #9E9077;
    }}

    html[data-theme="chosun"] .article-card {{
      background: #DFD3B6;
      border: none;
      border-right: 1px solid #8E7F64;
      border-bottom: 1px solid #8E7F64;
      border-radius: 0;
      padding: 15px 17px;
    }}

    html[data-theme="chosun"] .article-title {{
      font-family: 'Song Myung', 'Noto Serif KR', serif;
      font-weight: 400;
      font-size: 19px;
      line-height: 1.32;
      letter-spacing: -0.02em;
      color: #1F1B16;
    }}

    html[data-theme="chosun"] .article-summary {{
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      font-size: 13.7px;
      line-height: 1.68;
      color: #2D2720;
    }}

    html[data-theme="chosun"] .card-meta,
    html[data-theme="chosun"] .topic-badge,
    html[data-theme="chosun"] .implication-label,
    html[data-theme="chosun"] .implication-text,
    html[data-theme="chosun"] .editor-pick-note,
    html[data-theme="chosun"] .article-sources {{
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
    }}

    html[data-theme="chosun"] .topic-badge {{
      border: 1px solid #1F1B16;
      border-radius: 0;
      font-weight: 800;
      font-size: 10.5px;
      letter-spacing: 0.08em;
    }}

    html[data-theme="chosun"] .badge-trade {{
      border-color: #A4261E;
    }}

    html[data-theme="chosun"] .implication-box {{
      display: flex;
      flex-direction: row-reverse;
      align-items: stretch;
      gap: 10px;
      background: rgba(164, 38, 30, 0.055);
      border-left: none;
      border-right: 4px double #A4261E;
      border-top: 1px dotted #9E9077;
      border-bottom: 1px dotted #9E9077;
      padding: 10px 10px 10px 12px;
      overflow-x: auto;
      overflow-y: hidden;
    }}

    html[data-theme="chosun"] .implication-label {{
      writing-mode: vertical-rl;
      text-orientation: mixed;
      word-break: keep-all;
      font-size: 11px;
      line-height: 1.35;
      margin: 0;
      padding-left: 8px;
      border-left: 1px solid #A4261E;
      flex-shrink: 0;
    }}

    html[data-theme="chosun"] .implication-text {{
      writing-mode: vertical-rl;
      text-orientation: mixed;
      text-combine-upright: digits 2;
      font-size: 12.6px;
      line-height: 1.75;
      text-align: justify;
      margin: 0;
      height: 155px;
      flex: 1 1 auto;
    }}

    html[data-theme="chosun"] .lead-story-box .implication-text {{
      height: 132px;
    }}

    html[data-theme="chosun"] .demand-spotlight-wrap .implication-text {{
      height: 105px;
    }}

    html[data-theme="chosun"] .demand-spotlight-header {{
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      color: #1F1B16;
      background: #DFD2B5;
      border-top: 1.5px solid #1F1B16;
      border-left: 1.5px solid #1F1B16;
      border-right: 1.5px solid #1F1B16;
      display: inline-block;
      padding: 3px 10px;
      margin-bottom: 0;
      letter-spacing: 0.1em;
    }}

    html[data-theme="chosun"] .demand-card {{
      background: #D7C9A9;
      border: 1.5px solid #1D1813;
      border-left: 4px solid #1D1813;
    }}

    html[data-theme="chosun"] .chosun-section-stamp {{
      display: inline-block;
      border: 1px solid #A4261E;
      color: #A4261E;
      font-family: 'Song Myung', 'Noto Serif KR', serif;
      font-size: 11px;
      padding: 0 5px;
      margin-left: 6px;
      letter-spacing: 0.12em;
    }}

    html[data-theme="chosun"] .ft-footer {{
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
      border-top: 4px double #1F1B16;
      color: #2D2720;
    }}

    /* Default: wrappers are transparent so FT & WSJ stay 100% unchanged */
    .chosun-body-row,
    .vertical-article-flow,
    .vertical-lead-flow {{
      display: contents;
    }}

    /* 1970s Authentic Vertical Writing (種書 / 세로쓰기, 우→좌)
       Implication/summary box sits cleanly in the remaining space to the LEFT */
    html[data-theme="chosun"] .lead-story-box {{
      min-width: 0;
    }}

    html[data-theme="chosun"] .editor-sidebar {{
      min-width: 0;
    }}

    html[data-theme="chosun"] .chosun-body-row {{
      display: flex;
      flex-direction: row-reverse;
      align-items: stretch;
      justify-content: space-between;
      gap: 12px;
      height: 425px;
      overflow-x: auto;
      overflow-y: hidden;
      padding: 10px 4px 12px;
      margin: 6px 0 12px;
      border-top: 1px dotted #9E9077;
      border-bottom: 1px dotted #9E9077;
    }}

    html[data-theme="chosun"] .chosun-lead-row {{
      height: 315px;
      border-top: 2px solid #9A221B;
      border-bottom: 1.5px solid #1D1813;
      background: rgba(214, 200, 168, 0.55);
      padding: 12px 6px 14px;
      margin: 8px 0 14px;
      gap: 14px;
    }}

    html[data-theme="chosun"] .vertical-lead-flow {{
      display: flex;
      flex-direction: row-reverse;
      align-items: stretch;
      gap: 16px;
      height: 100%;
      flex: 0 0 auto;
    }}

    html[data-theme="chosun"] .vertical-lead-flow .lead-headline {{
      writing-mode: vertical-rl;
      text-orientation: mixed;
      text-combine-upright: digits 2;
      word-break: keep-all;
      font-size: clamp(22px, 2.2vw, 27px);
      line-height: 1.44;
      letter-spacing: 0.02em;
      border-bottom: none;
      border-left: 2px solid #A4261E;
      padding: 0 0 0 12px;
      margin: 0;
      height: 100%;
      flex-shrink: 0;
    }}

    html[data-theme="chosun"] .vertical-lead-flow .lead-summary {{
      writing-mode: vertical-rl;
      text-orientation: mixed;
      text-combine-upright: digits 2;
      height: 100%;
      margin: 0;
      font-size: 14.2px;
      line-height: 1.76;
      letter-spacing: 0.01em;
      text-align: justify;
    }}

    html[data-theme="chosun"] .vertical-lead-flow .lead-summary::first-letter {{
      float: none;
      padding: 5px 4px;
      margin: 0 0 6px 0;
      font-size: 26px;
      line-height: 1;
      display: inline-block;
    }}

    html[data-theme="chosun"] .editor-note-text {{
      writing-mode: vertical-rl;
      text-orientation: mixed;
      text-combine-upright: digits 2;
      height: 410px;
      width: 100%;
      overflow-x: auto;
      overflow-y: hidden;
      font-size: 12.6px;
      line-height: 1.62;
      padding: 6px 2px 6px 0;
      text-align: justify;
      flex: 1 1 auto;
    }}

    html[data-theme="chosun"] .articles-grid {{
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 0;
      border-top: 1.5px solid #1F1B16;
      border-left: 1px solid #9E9077;
    }}

    html[data-theme="chosun"] .article-card {{
      min-width: 0;
    }}

    html[data-theme="chosun"] .vertical-article-flow {{
      display: flex;
      flex-direction: row-reverse;
      align-items: stretch;
      gap: 12px;
      height: 100%;
      flex: 0 0 auto;
    }}

    html[data-theme="chosun"] .vertical-article-flow .article-title {{
      writing-mode: vertical-rl;
      text-orientation: mixed;
      text-combine-upright: digits 2;
      word-break: keep-all;
      height: 100%;
      margin: 0;
      padding-left: 10px;
      border-left: 1.5px solid #A4261E;
      font-size: 18px;
      line-height: 1.42;
      letter-spacing: 0.01em;
      flex-shrink: 0;
    }}

    html[data-theme="chosun"] .vertical-article-flow .article-summary {{
      writing-mode: vertical-rl;
      text-orientation: mixed;
      text-combine-upright: digits 2;
      height: 100%;
      margin: 0;
      font-size: 13.4px;
      line-height: 1.66;
      letter-spacing: 0.01em;
      text-align: justify;
    }}

    /* Boxed implication summary fills the remaining LEFT space beside vertical text */
    html[data-theme="chosun"] .chosun-body-row .implication-box {{
      flex: 1 1 auto;
      min-width: 112px;
      height: 100%;
      margin: 0;
      padding: 8px 8px 8px 10px;
      display: flex;
      flex-direction: row-reverse;
      align-items: stretch;
      gap: 8px;
      background: rgba(164, 38, 30, 0.07);
      border-left: 1px solid #C2B096;
      border-right: 4px double #A4261E;
      border-top: 1px solid #C2B096;
      border-bottom: 1px solid #C2B096;
      overflow-x: auto;
      overflow-y: hidden;
    }}

    html[data-theme="chosun"] .chosun-body-row .implication-label {{
      writing-mode: vertical-rl;
      text-orientation: mixed;
      word-break: keep-all;
      font-size: 10.5px;
      line-height: 1.3;
      margin: 0;
      padding-left: 6px;
      border-left: 1px solid #A4261E;
      flex-shrink: 0;
    }}

    html[data-theme="chosun"] .chosun-body-row .implication-text {{
      writing-mode: vertical-rl;
      text-orientation: mixed;
      text-combine-upright: digits 2;
      font-size: 12.6px;
      line-height: 1.66;
      text-align: justify;
      margin: 0;
      height: 100%;
      flex: 0 0 auto;
    }}

    html[data-theme="chosun"] .demand-spotlight-wrap .chosun-body-row {{
      height: 225px;
    }}

    /* Subtle retro scrollbar for vertical reading panels */
    html[data-theme="chosun"] .chosun-body-row::-webkit-scrollbar,
    html[data-theme="chosun"] .editor-note-text::-webkit-scrollbar,
    html[data-theme="chosun"] .takeaways-list::-webkit-scrollbar,
    html[data-theme="chosun"] .implication-box::-webkit-scrollbar {{
      height: 6px;
    }}
    html[data-theme="chosun"] .chosun-body-row::-webkit-scrollbar-track,
    html[data-theme="chosun"] .editor-note-text::-webkit-scrollbar-track,
    html[data-theme="chosun"] .takeaways-list::-webkit-scrollbar-track,
    html[data-theme="chosun"] .implication-box::-webkit-scrollbar-track {{
      background: #DFD2B5;
    }}
    html[data-theme="chosun"] .chosun-body-row::-webkit-scrollbar-thumb,
    html[data-theme="chosun"] .editor-note-text::-webkit-scrollbar-thumb,
    html[data-theme="chosun"] .takeaways-list::-webkit-scrollbar-thumb,
    html[data-theme="chosun"] .implication-box::-webkit-scrollbar-thumb {{
      background: #8A7D66;
    }}

    @media (max-width: 920px) {{
      html[data-theme="chosun"] .front-page {{
        grid-template-columns: 1fr;
      }}
      html[data-theme="chosun"] .editor-sidebar {{
        flex-direction: column;
      }}
      html[data-theme="chosun"] .editor-note-card {{
        border-left: none;
        border-bottom: 1.5px dotted #7A6E5A;
        padding-bottom: 12px;
      }}
      html[data-theme="chosun"] .articles-grid {{
        grid-template-columns: 1fr;
      }}
    }}

    @media (max-width: 720px) {{
      html[data-theme="chosun"] .chosun-masthead-grid {{
        grid-template-columns: 1fr;
      }}
      html[data-theme="chosun"] .chosun-ear {{
        display: none;
      }}
    }}

    * {{ box-sizing: border-box; }}

    body {{
      margin: 0;
      padding: 0;
      background-color: var(--ft-paper);
      color: var(--ft-ink);
      font-family: var(--font-body);
      line-height: var(--body-line-height);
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

    .utility-right {{
      display: flex;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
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
      font-family: var(--font-display);
      font-size: clamp(36px, 5.2vw, 62px);
      font-weight: 700;
      letter-spacing: 0.04em;
      margin: 0;
      line-height: 1.04;
      color: var(--ft-ink);
      text-transform: uppercase;
    }}

    html[data-theme="wsj"] .masthead {{
      border-top: 2px solid var(--ft-rule-dark);
      border-bottom: 3px double var(--ft-rule-dark);
      padding: 14px 0 12px;
    }}

    html[data-theme="wsj"] .masthead-title {{
      font-family: 'Playfair', 'Noto Serif KR', Georgia, serif;
      font-weight: 900;
      font-variation-settings: 'wdth' 87.5, 'opsz' 72;
      letter-spacing: 0.05em;
      transform: scaleY(1.1);
      display: inline-block;
    }}

    html[data-theme="wsj"] .masthead-kicker {{
      font-family: var(--font-ui);
      font-size: 12px;
      letter-spacing: 2.8px;
      color: #C00000;
    }}

    .masthead-subtitle {{
      font-family: var(--font-display);
      font-style: italic;
      font-size: 17px;
      color: var(--ft-muted);
      margin: 6px 0 0;
    }}

    html[data-theme="wsj"] .utility-bar,
    html[data-theme="wsj"] .masthead-dateline,
    html[data-theme="wsj"] .agent-meta,
    html[data-theme="wsj"] .article-sources,
    html[data-theme="wsj"] .score-pill {{
      font-family: var(--font-ui);
      font-variant-numeric: tabular-nums;
      letter-spacing: 0.04em;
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

    /* FT / WSJ / 1970s Chosun Ilbo Segmented Theme Switcher */
    .theme-switch {{
      display: inline-flex;
      align-items: center;
      gap: 2px;
      background: var(--ft-paper-soft);
      border: 1px solid var(--ft-rule);
      padding: 2px;
      border-radius: 999px;
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 11.5px;
      user-select: none;
    }}

    .theme-btn {{
      appearance: none;
      border: none;
      background: transparent;
      color: var(--ft-muted);
      font-family: inherit;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.04em;
      padding: 3px 9px;
      border-radius: 999px;
      cursor: pointer;
      transition: all 0.18s ease;
    }}

    .theme-btn:hover {{
      color: var(--ft-ink);
    }}

    .theme-btn.active {{
      background: var(--ft-claret);
      color: #FFFFFF;
    }}

    html[data-theme="wsj"] .theme-switch,
    html[data-theme="wsj"] .theme-btn,
    html[data-theme="chosun"] .theme-switch,
    html[data-theme="chosun"] .theme-btn {{
      border-radius: 0;
    }}

    html[data-theme="wsj"] .theme-btn.active {{
      background: #111111;
      color: #FFFFFF;
    }}

    html[data-theme="chosun"] .theme-switch {{
      border-color: #1F1B16;
      background: #EFE6D0;
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
    }}

    html[data-theme="chosun"] .theme-btn.active {{
      background: #A4261E;
      color: #F5EFE0;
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
      font-family: var(--font-display);
      font-size: clamp(26px, 3.2vw, 38px);
      font-weight: 900;
      line-height: 1.24;
      margin: 0 0 14px;
      color: var(--ft-ink);
    }}

    html[data-theme="wsj"] .lead-headline {{
      font-family: 'Playfair', 'Noto Serif KR', Georgia, serif;
      font-variation-settings: 'wdth' 87.5, 'opsz' 48;
      font-weight: 700;
      letter-spacing: -0.03em;
      line-height: 1.22;
    }}

    /* WSJ Hedcut Stipple Portrait (visible ONLY in WSJ mode) */
    .wsj-hedcut {{
      display: none;
      float: right;
      width: 78px;
      height: 92px;
      margin: 0 0 8px 14px;
      border: 1px solid #111111;
      background: #FFFFFF;
      padding: 4px;
      text-align: center;
    }}

    .wsj-hedcut-caption {{
      font-family: var(--font-ui);
      font-size: 9px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: #555555;
      margin-top: 2px;
    }}

    html[data-theme="wsj"] .wsj-hedcut {{
      display: block;
    }}

    html[data-theme="wsj"] .editor-note-card {{
      background: #FFFFFF;
      border: 1px solid #D6D6D6;
      border-top: 2px solid #C00000;
      border-radius: 0;
      padding: 14px 16px;
    }}

    html[data-theme="wsj"] .takeaways-card {{
      background: #F4F4F4;
      border: 1px solid #D6D6D6;
      border-top: 2px solid #111111;
      border-radius: 0;
      padding: 14px 16px;
    }}

    html[data-theme="wsj"] .section-header {{
      border-top: 2px solid #C00000;
      border-bottom: 1px solid #111111;
      padding: 8px 0 6px;
    }}

    html[data-theme="wsj"] .section-title {{
      font-family: 'Playfair', 'Noto Serif KR', Georgia, serif;
      font-variation-settings: 'wdth' 87.5, 'opsz' 48;
      font-weight: 700;
      letter-spacing: -0.025em;
    }}

    html[data-theme="wsj"] .articles-grid {{
      gap: 0;
      border-top: 1px solid #D6D6D6;
    }}

    html[data-theme="wsj"] .article-card {{
      background: #FFFFFF;
      border: none;
      border-bottom: 1px solid #D6D6D6;
      border-right: 1px solid #D6D6D6;
      border-radius: 0;
      padding: 14px 16px;
    }}

    html[data-theme="wsj"] .article-title {{
      font-family: 'Playfair', 'Noto Serif KR', Georgia, serif;
      font-variation-settings: 'wdth' 87.5, 'opsz' 36;
      font-weight: 700;
      font-size: 18.5px;
      line-height: 1.28;
      letter-spacing: -0.03em;
    }}

    html[data-theme="wsj"] .article-summary {{
      font-size: 13.6px;
      line-height: 1.58;
    }}

    html[data-theme="wsj"] .topic-badge {{
      font-family: var(--font-ui);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      border: none;
      border-bottom: 1.5px solid #C00000;
      padding: 1px 0;
      border-radius: 0;
    }}

    html[data-theme="wsj"] .badge-demand {{
      border-bottom: none;
      padding: 2px 7px;
    }}

    html[data-theme="wsj"] .implication-box {{
      background: #F4F4F4;
      border-left: 2px solid #C00000;
      padding: 8px 11px;
    }}

    html[data-theme="wsj"] .demand-card {{
      background: #F4F4F4;
      border: 1px solid #D6D6D6;
      border-top: 2px solid #111111;
      border-left: 1px solid #D6D6D6;
    }}

    html[data-theme="wsj"] .nav-pill,
    html[data-theme="wsj"] .topic-filter-btn,
    html[data-theme="wsj"] .print-btn {{
      border-radius: 0;
      font-family: var(--font-ui);
      letter-spacing: 0.04em;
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

    /* Font Size Stepper (- / 100% / +) */
    .font-scale-ctrl {{
      display: inline-flex;
      align-items: center;
      gap: 2px;
      background: var(--ft-paper-soft);
      border: 1px solid var(--ft-rule);
      padding: 2px;
      border-radius: 999px;
      font-family: 'Noto Sans KR', sans-serif;
      font-size: 11px;
      user-select: none;
    }}

    .fs-btn {{
      appearance: none;
      border: none;
      background: transparent;
      color: var(--ft-ink);
      font-family: inherit;
      font-size: 13px;
      font-weight: 700;
      width: 22px;
      height: 20px;
      line-height: 1;
      border-radius: 999px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      transition: background-color 0.15s ease, color 0.15s ease;
    }}

    .fs-btn:hover:not(:disabled) {{
      background: var(--ft-claret);
      color: #FFFFFF;
    }}

    .fs-btn:disabled {{
      opacity: 0.35;
      cursor: not-allowed;
    }}

    .fs-val {{
      min-width: 36px;
      text-align: center;
      font-size: 11px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      color: var(--ft-ink-soft);
      cursor: pointer;
      padding: 0 2px;
    }}

    html[data-theme="wsj"] .font-scale-ctrl,
    html[data-theme="wsj"] .fs-btn,
    html[data-theme="chosun"] .font-scale-ctrl,
    html[data-theme="chosun"] .fs-btn {{
      border-radius: 0;
    }}

    html[data-theme="chosun"] .font-scale-ctrl {{
      border-color: #1D1813;
      background: #E2D7BC;
      font-family: 'Nanum Myeongjo', 'Noto Serif KR', serif;
    }}

    html[data-theme="chosun"] .fs-btn:hover:not(:disabled) {{
      background: #9A221B;
      color: #ECE3CE;
    }}

    @media print {{
      .controls-bar, .theme-switch, .font-scale-ctrl {{ display: none !important; }}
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
      <div class="utility-right">
        <!--ARCHIVE_LINK_SLOT-->
        <div class="font-scale-ctrl" role="group" aria-label="글자 크기 조절">
          <button type="button" class="fs-btn" id="fs-dec" title="글자 작게" aria-label="글자 작게">−</button>
          <span class="fs-val" id="fs-val" title="클릭하여 100% 기본 크기로 복원">100%</span>
          <button type="button" class="fs-btn" id="fs-inc" title="글자 크게" aria-label="글자 크게">+</button>
        </div>
        <div class="theme-switch" role="group" aria-label="디자인 테마 전환 (FT / WSJ / 1970년대 조선일보)">
          <button type="button" class="theme-btn active" data-theme-target="ft" title="Financial Times 스타일">FT</button>
          <button type="button" class="theme-btn" data-theme-target="wsj" title="Wall Street Journal 스타일">WSJ</button>
          <button type="button" class="theme-btn" data-theme-target="chosun" title="1970년대 조선일보 활판 인쇄 스타일">조선</button>
        </div>
      </div>
    </div>

    <header class="masthead">
      <div class="chosun-masthead-grid">
        <div class="chosun-ear" aria-hidden="true">
          <strong>週刊 發行</strong>
          <span>{_esc(edition.edition_number)}</span>
          <span>國際鐵鋼通信</span>
        </div>
        <div>
          <div class="masthead-kicker">Global Steel Markets · Trade · Decarbonization · Demand Intelligence</div>
          <h1 class="masthead-title">{_esc(edition.publication_name)}</h1>
          <div class="chosun-hanja-banner" aria-hidden="true">世界鐵鋼日報 · 活版復古版</div>
          <p class="masthead-subtitle">{_esc(edition.subtitle)}</p>
        </div>
        <div class="chosun-ear" aria-hidden="true">
          <strong>編輯局</strong>
          <span>12個國 特派員</span>
          <span>POSCO 戰略</span>
        </div>
      </div>
      <div class="masthead-dateline">
        <span>발행일시: {_esc(pub_date_disp)}</span>
        <span>편집: Multi-Agent Regional Steel Desks &amp; Editor-in-Chief<span class="chosun-section-stamp" aria-hidden="true">特刊</span></span>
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
        <div class="chosun-body-row chosun-lead-row">
          <div class="vertical-lead-flow">
            <h2 class="lead-headline">{_esc(lead.title_ko)}</h2>
            <p class="lead-summary">{_esc(lead.summary_ko)}</p>
          </div>
          <div class="implication-box">
            <div class="implication-label">포스코 · 한국철강 · 철강업 핵심 시사점</div>
            <p class="implication-text">{_esc(lead.implications_ko)}</p>
          </div>
        </div>
        {lead_editor_note}
        <div class="article-sources">
          <span class="source-prefix">출처:</span> {lead_sources}
        </div>
      </div>

      <aside class="editor-sidebar">
        <div class="editor-note-card">
          <div class="wsj-hedcut" aria-hidden="true">
            <svg viewBox="0 0 80 84" width="68" height="72" xmlns="http://www.w3.org/2000/svg">
              <defs>
                <pattern id="hedcutDots" width="3" height="3" patternUnits="userSpaceOnUse">
                  <circle cx="1.2" cy="1.2" r="0.65" fill="#1A1A1A"/>
                </pattern>
                <pattern id="hedcutFine" width="2.2" height="2.2" patternUnits="userSpaceOnUse">
                  <circle cx="1" cy="1" r="0.45" fill="#1A1A1A"/>
                </pattern>
              </defs>
              <!-- Classic WSJ Stipple Hedcut Editor Bust -->
              <rect width="80" height="84" fill="#FFFFFF"/>
              <path d="M12 84 C14 66 24 60 40 60 C56 60 66 66 68 84 Z" fill="url(#hedcutDots)" stroke="#1A1A1A" stroke-width="1"/>
              <path d="M33 60 L40 74 L47 60" fill="#FFFFFF" stroke="#1A1A1A" stroke-width="0.9"/>
              <path d="M38 66 L40 79 L42 66 Z" fill="#1A1A1A"/>
              <ellipse cx="40" cy="36" rx="16" ry="20" fill="#FFFFFF" stroke="#1A1A1A" stroke-width="1.1"/>
              <path d="M24 34 C24 18 32 13 40 13 C49 13 56 19 56 34 C53 26 47 22 40 22 C33 22 27 26 24 34 Z" fill="url(#hedcutDots)" stroke="#1A1A1A" stroke-width="0.8"/>
              <path d="M27 39 C29 51 34 55 40 55 C46 55 51 51 53 39" fill="url(#hedcutFine)" opacity="0.55"/>
              <circle cx="34" cy="35" r="1.4" fill="#1A1A1A"/>
              <circle cx="46" cy="35" r="1.4" fill="#1A1A1A"/>
              <path d="M31 32 Q34 30 37 32 M43 32 Q46 30 49 32" stroke="#1A1A1A" stroke-width="0.9" fill="none"/>
              <path d="M40 35 L39 42 L42 42" stroke="#1A1A1A" stroke-width="0.85" fill="none"/>
              <path d="M35 47 Q40 49.5 45 47" stroke="#1A1A1A" stroke-width="0.95" fill="none"/>
              <rect x="29" y="32.5" width="9" height="5.5" rx="1" fill="none" stroke="#1A1A1A" stroke-width="0.75"/>
              <rect x="42" y="32.5" width="9" height="5.5" rx="1" fill="none" stroke="#1A1A1A" stroke-width="0.75"/>
              <line x1="38" y1="35" x2="42" y2="35" stroke="#1A1A1A" stroke-width="0.75"/>
            </svg>
            <div class="wsj-hedcut-caption">EDITOR</div>
          </div>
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
      // 1. FT / WSJ / 1970s Chosun Ilbo Theme Switcher
      const htmlEl = document.documentElement;
      const themeButtons = document.querySelectorAll('.theme-btn[data-theme-target]');

      function fitChosunVerticalRows() {{
        const rows = document.querySelectorAll('.chosun-body-row');
        const isChosun = htmlEl.getAttribute('data-theme') === 'chosun';
        rows.forEach((row) => {{
          if (!isChosun) {{
            row.style.height = '';
            return;
          }}
          const avail = row.clientWidth;
          if (!avail || avail < 220) return;

          const isLead = row.classList.contains('chosun-lead-row');
          const isSpotlight = !!row.closest('.demand-spotlight-wrap');
          const minH = isSpotlight ? 150 : (isLead ? 220 : 280);
          const maxH = isSpotlight ? 310 : (isLead ? 460 : 540);
          const startH = isSpotlight ? 215 : (isLead ? 315 : 410);

          const measureOverflow = (h) => {{
            row.style.height = h + 'px';
            const impBox = row.querySelector('.implication-box');
            const rowOver = row.scrollWidth - row.clientWidth;
            const impOver = impBox ? (impBox.scrollWidth - impBox.clientWidth) : 0;
            return Math.max(rowOver, impOver);
          }};

          const measureSlack = () => {{
            const flow = row.querySelector('.vertical-article-flow, .vertical-lead-flow');
            const impBox = row.querySelector('.implication-box');
            const impText = impBox ? impBox.querySelector('.implication-text') : null;
            const impLabel = impBox ? impBox.querySelector('.implication-label') : null;
            if (!flow || !impBox || !impText) return 0;
            const flowW = flow.getBoundingClientRect().width;
            const impUsed = (impText.getBoundingClientRect().width || 0)
              + (impLabel ? impLabel.getBoundingClientRect().width : 0) + 34;
            return avail - (flowW + impUsed + 16);
          }};

          let h = startH;
          row.style.height = h + 'px';

          // Step down if there is excess empty space on the left (pack edge-to-edge)
          let guard = 0;
          while (guard < 16 && h > minH && measureSlack() > 38 && measureOverflow(h) <= 2) {{
            h = Math.max(minH, h - 18);
            row.style.height = h + 'px';
            guard++;
          }}

          // Step up slightly if anything overflows horizontally (prevent clipping/scrollbars)
          guard = 0;
          while (guard < 18 && h < maxH && measureOverflow(h) > 2) {{
            h = Math.min(maxH, h + 16);
            row.style.height = h + 'px';
            guard++;
          }}
        }});
      }}

      function applyTheme(theme) {{
        const mode = (theme === 'wsj' || theme === 'chosun') ? theme : 'ft';
        htmlEl.setAttribute('data-theme', mode);
        themeButtons.forEach((btn) => {{
          const active = btn.getAttribute('data-theme-target') === mode;
          btn.classList.toggle('active', active);
          btn.setAttribute('aria-pressed', active ? 'true' : 'false');
        }});
        try {{ localStorage.setItem('wst_theme', mode); }} catch (e) {{}}
        requestAnimationFrame(() => {{
          fitChosunVerticalRows();
          if (document.fonts && document.fonts.ready) {{
            document.fonts.ready.then(fitChosunVerticalRows);
          }}
        }});
      }}

      let resizeTimer = null;
      window.addEventListener('resize', () => {{
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(fitChosunVerticalRows, 120);
      }});

      applyTheme(htmlEl.getAttribute('data-theme') || 'ft');

      themeButtons.forEach((btn) => {{
        btn.addEventListener('click', () => applyTheme(btn.getAttribute('data-theme-target')));
      }});

      // 1.5. Font Size Stepper (- / 100% / +)
      const fsDec = document.getElementById('fs-dec');
      const fsInc = document.getElementById('fs-inc');
      const fsVal = document.getElementById('fs-val');
      const fsTargets = document.querySelectorAll('.masthead, .controls-bar, .front-page, main, .ft-footer');
      const FS_MIN = 80;
      const FS_MAX = 150;
      const FS_STEP = 10;
      let currentFs = 100;
      try {{
        const savedFs = parseInt(localStorage.getItem('wst_font_scale') || '100', 10);
        if (!Number.isNaN(savedFs) && savedFs >= FS_MIN && savedFs <= FS_MAX) currentFs = savedFs;
      }} catch (e) {{}}

      function applyFontScale(pct) {{
        currentFs = Math.max(FS_MIN, Math.min(FS_MAX, Math.round(pct / FS_STEP) * FS_STEP));
        const z = (currentFs / 100).toFixed(2);
        fsTargets.forEach((el) => {{ el.style.zoom = (currentFs === 100) ? '' : z; }});
        if (fsVal) fsVal.textContent = currentFs + '%';
        if (fsDec) fsDec.disabled = (currentFs <= FS_MIN);
        if (fsInc) fsInc.disabled = (currentFs >= FS_MAX);
        try {{ localStorage.setItem('wst_font_scale', String(currentFs)); }} catch (e) {{}}
        requestAnimationFrame(fitChosunVerticalRows);
      }}

      applyFontScale(currentFs);
      if (fsDec) fsDec.addEventListener('click', () => applyFontScale(currentFs - FS_STEP));
      if (fsInc) fsInc.addEventListener('click', () => applyFontScale(currentFs + FS_STEP));
      if (fsVal) fsVal.addEventListener('click', () => applyFontScale(100));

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
