"""Email-client-compatible (Outlook / Gmail / Apple Mail) Financial Times HTML renderer.

Uses table-based layout and inline CSS so the newsletter renders cleanly in desktop
email clients without external stylesheets or JavaScript.
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import List

from src.models import CountryDigest, CuratedArticle, WeeklyEdition


def _esc(text: str) -> str:
    return html.escape(text or "", quote=True)


def _format_sources_inline(sources: List[dict]) -> str:
    if not sources:
        return ""
    parts = []
    for s in sources:
        name = _esc(s.get("name", "원문"))
        url = _esc(s.get("url", "#"))
        pub = _esc((s.get("published_kst", "") or "")[:10])
        date_str = f" ({pub})" if pub else ""
        parts.append(
            f'<a href="{url}" target="_blank" style="color:#0F5499;text-decoration:underline;">'
            f"{name}{date_str}</a>"
        )
    return " &middot; ".join(parts)


def _badge_colors(topic_ko: str, is_demand: bool) -> tuple[str, str]:
    if is_demand or "수요" in topic_ko:
        return "#D6E4F2", "#0F5499"
    if "탄소" in topic_ko:
        return "#D2E8E9", "#0D7680"
    if "무역" in topic_ko or "관세" in topic_ko:
        return "#F5D5DE", "#990F3D"
    return "#EAD6C5", "#1A1A1A"


def _render_email_article(art: CuratedArticle) -> str:
    bg, fg = _badge_colors(art.topic_ko, art.is_demand_industry)
    card_bg = "#F2DFCE" if art.is_demand_industry else "#FFF6EE"
    left_border = "4px solid #0F5499" if art.is_demand_industry else "1px solid #CCC1B7"
    sources_html = _format_sources_inline(art.sources)
    editor_row = (
        f'<div style="font-family:\'Malgun Gothic\',Arial,sans-serif;font-size:12px;color:#66605C;'
        f'margin-top:8px;padding-top:6px;border-top:1px dashed #CCC1B7;">'
        f'<strong>편집장 평가:</strong> {_esc(art.editor_comment)}</div>'
        if art.editor_comment
        else ""
    )

    return f"""
    <table width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:{card_bg};border:1px solid #CCC1B7;border-left:{left_border};margin-bottom:14px;">
      <tr>
        <td style="padding:16px 18px;">
          <table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-bottom:8px;">
            <tr>
              <td align="left">
                <span style="display:inline-block;background-color:{bg};color:{fg};font-family:'Malgun Gothic',Arial,sans-serif;font-size:11px;font-weight:bold;padding:3px 8px;">{_esc(art.topic_ko)}</span>
              </td>
              <td align="right" style="font-family:'Malgun Gothic',Arial,sans-serif;font-size:12px;font-weight:bold;color:#990F3D;">
                &#9733; {art.importance_score:.1f} / 5.0
              </td>
            </tr>
          </table>
          <div style="font-family:Georgia,'Batang','Malgun Gothic',serif;font-size:17px;font-weight:bold;line-height:1.4;color:#1A1A1A;margin-bottom:8px;">
            {_esc(art.title_ko)}
          </div>
          <div style="font-family:'Malgun Gothic',Georgia,sans-serif;font-size:13.5px;line-height:1.72;color:#33302E;margin-bottom:12px;">
            {_esc(art.summary_ko)}
          </div>
          <table width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#F7E4E1;border-left:3px solid #990F3D;">
            <tr>
              <td style="padding:10px 12px;font-family:'Malgun Gothic',Arial,sans-serif;font-size:12.5px;line-height:1.65;color:#33302E;">
                <div style="font-weight:bold;color:#990F3D;font-size:11.5px;margin-bottom:4px;">포스코 &middot; 한국철강 &middot; 철강업 시사점</div>
                {_esc(art.implications_ko)}
              </td>
            </tr>
          </table>
          {editor_row}
          <div style="font-family:'Malgun Gothic',Arial,sans-serif;font-size:11.5px;color:#66605C;margin-top:8px;padding-top:6px;border-top:1px solid #E0D4C8;">
            <strong>출처:</strong> {sources_html}
          </div>
        </td>
      </tr>
    </table>
    """


def _render_email_desk(desk: CountryDigest) -> str:
    core_html = "\n".join(_render_email_article(a) for a in desk.core_articles)
    demand_html = ""
    if desk.demand_article:
        demand_html = (
            '<div style="font-family:\'Malgun Gothic\',Arial,sans-serif;font-size:11px;font-weight:bold;'
            'letter-spacing:1px;color:#0F5499;margin:12px 0 6px;">DEMAND INDUSTRY SPOTLIGHT &middot; 철강 수요산업 주요 동향</div>'
            + _render_email_article(desk.demand_article)
        )
    art_count = len(desk.core_articles) + (1 if desk.demand_article else 0)

    return f"""
    <table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-top:26px;margin-bottom:10px;">
      <tr>
        <td style="border-top:3px solid #1A1A1A;padding-top:10px;padding-bottom:6px;">
          <table width="100%" cellpadding="0" cellspacing="0" border="0">
            <tr>
              <td align="left">
                <span style="display:inline-block;background-color:#1A1A1A;color:#FFF1E5;font-family:Arial,sans-serif;font-size:11px;font-weight:bold;padding:2px 7px;margin-right:8px;">{_esc(desk.country_code)}</span>
                <span style="font-family:Georgia,'Batang','Malgun Gothic',serif;font-size:20px;font-weight:bold;color:#1A1A1A;">{_esc(desk.country_name_ko)}</span>
                <span style="font-family:Georgia,serif;font-size:14px;color:#66605C;margin-left:6px;">{_esc(desk.country_name_en)}</span>
              </td>
              <td align="right" style="font-family:'Malgun Gothic',Arial,sans-serif;font-size:11.5px;color:#66605C;">
                {_esc(desk.agent_name)} &middot; 선별 {art_count}건
              </td>
            </tr>
          </table>
          <div style="font-family:'Malgun Gothic',Arial,sans-serif;font-size:13px;color:#33302E;background-color:#F7E9DD;border-left:3px solid #66605C;padding:8px 12px;margin-top:8px;">
            {_esc(desk.desk_brief_ko)}
          </div>
        </td>
      </tr>
    </table>
    {core_html}
    {demand_html}
    """


def render_ft_email_html(edition: WeeklyEdition, output_path: str | Path | None = None) -> str:
    """Render an email-safe Financial Times HTML string (and optionally save to disk)."""
    pub_disp = edition.published_at_kst[:16].replace("T", " ") + " KST"
    win_start = edition.window_start_kst[:16].replace("T", " ")
    win_end = edition.window_end_kst[:16].replace("T", " ")

    takeaways_rows = "\n".join(
        f'<tr><td valign="top" style="padding:4px 8px 6px 0;color:#990F3D;font-weight:bold;">&bull;</td>'
        f'<td style="padding:4px 0 6px;font-family:\'Malgun Gothic\',Arial,sans-serif;font-size:13px;line-height:1.6;color:#33302E;">{_esc(t)}</td></tr>'
        for t in edition.key_takeaways_posco
    )

    lead_html = _render_email_article(edition.lead_story)
    desks_html = "\n".join(_render_email_desk(d) for d in edition.regional_desks)

    email_html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <title>{_esc(edition.publication_name)} — {_esc(pub_disp)}</title>
</head>
<body style="margin:0;padding:0;background-color:#FFF1E5;color:#1A1A1A;">
  <table width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#FFF1E5;">
    <tr>
      <td align="center" style="padding:20px 12px 48px;">
        <table width="780" cellpadding="0" cellspacing="0" border="0" style="max-width:780px;width:100%;background-color:#FFF1E5;">
          <!-- Utility Bar -->
          <tr>
            <td style="font-family:'Malgun Gothic',Arial,sans-serif;font-size:11.5px;color:#66605C;border-bottom:1px solid #CCC1B7;padding-bottom:8px;">
              <table width="100%" cellpadding="0" cellspacing="0" border="0">
                <tr>
                  <td align="left"><strong>{_esc(edition.edition_number)}</strong> &middot; 매주 토요일 오전 10:00 KST 발행</td>
                  <td align="right">수집: {_esc(win_start)} ~ {_esc(win_end)} KST</td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Masthead -->
          <tr>
            <td align="center" style="padding:18px 0 16px;border-bottom:4px double #1A1A1A;">
              <div style="font-family:Arial,sans-serif;font-size:10.5px;font-weight:bold;letter-spacing:2px;color:#990F3D;text-transform:uppercase;margin-bottom:6px;">
                GLOBAL STEEL MARKETS &middot; TRADE &middot; DECARBONIZATION &middot; DEMAND INTELLIGENCE
              </div>
              <div style="font-family:Georgia,'Times New Roman',serif;font-size:38px;font-weight:bold;letter-spacing:1.5px;color:#1A1A1A;line-height:1.1;text-transform:uppercase;">
                {_esc(edition.publication_name)}
              </div>
              <div style="font-family:Georgia,'Times New Roman',serif;font-style:italic;font-size:14px;color:#66605C;margin-top:6px;">
                {_esc(edition.subtitle)}
              </div>
              <div style="font-family:'Malgun Gothic',Arial,sans-serif;font-size:12px;color:#33302E;margin-top:12px;padding-top:8px;border-top:1px solid #CCC1B7;">
                발행일시: {_esc(pub_disp)} &nbsp;|&nbsp; 스크리닝 {edition.total_raw_articles}건 &rarr; 최종 선별 {edition.total_selected_articles}건 (12개국 데스크)
              </div>
            </td>
          </tr>

          <!-- Editor's Note -->
          <tr>
            <td style="padding-top:20px;">
              <table width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#F2DFCE;border-top:4px solid #990F3D;">
                <tr>
                  <td style="padding:16px 20px;">
                    <div style="font-family:Arial,sans-serif;font-size:10.5px;font-weight:bold;letter-spacing:1.5px;color:#990F3D;text-transform:uppercase;margin-bottom:4px;">
                      EDITOR-IN-CHIEF'S WEEKLY COLUMN
                    </div>
                    <div style="font-family:Georgia,'Batang','Malgun Gothic',serif;font-size:18px;font-weight:bold;color:#1A1A1A;margin-bottom:8px;">
                      편집장 주간 총평
                    </div>
                    <div style="font-family:'Malgun Gothic',Georgia,sans-serif;font-size:13.5px;line-height:1.75;color:#33302E;">
                      {_esc(edition.editor_note_ko)}
                    </div>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- POSCO Strategic Takeaways -->
          <tr>
            <td style="padding-top:16px;">
              <table width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#F7E9DD;border:1px solid #CCC1B7;border-top:3px solid #1A1A1A;">
                <tr>
                  <td style="padding:14px 18px;">
                    <div style="font-family:Arial,sans-serif;font-size:10.5px;font-weight:bold;letter-spacing:1.5px;color:#990F3D;text-transform:uppercase;margin-bottom:4px;">
                      STRATEGIC BRIEFING FOR POSCO &amp; K-STEEL
                    </div>
                    <div style="font-family:Georgia,'Batang','Malgun Gothic',serif;font-size:17px;font-weight:bold;color:#1A1A1A;margin-bottom:8px;">
                      금주 포스코 &middot; 한국철강업 핵심 시사점
                    </div>
                    <table width="100%" cellpadding="0" cellspacing="0" border="0">
                      {takeaways_rows}
                    </table>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Front Page Lead Story -->
          <tr>
            <td style="padding-top:22px;">
              <div style="font-family:'Malgun Gothic',Arial,sans-serif;font-size:11.5px;font-weight:bold;letter-spacing:1.2px;color:#990F3D;margin-bottom:8px;">
                FRONT PAGE LEAD STORY &middot; {_esc(edition.lead_story_country)}
              </div>
              {lead_html}
            </td>
          </tr>

          <!-- 12 Regional Desks -->
          <tr>
            <td>
              {desks_html}
            </td>
          </tr>

          <!-- Footer -->
          <tr>
            <td style="padding-top:24px;border-top:4px double #1A1A1A;font-family:'Malgun Gothic',Arial,sans-serif;font-size:11.5px;color:#66605C;text-align:center;">
              <strong>{_esc(edition.publication_name)}</strong> &middot; Automated Weekly Steel Intelligence System<br/>
              첨부된 HTML 파일을 브라우저에서 열면 토픽 필터 및 인쇄(PDF) 기능을 함께 이용하실 수 있습니다.
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>
"""
    if output_path:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(email_html, encoding="utf-8")
    return email_html
