"""Editor-in-Chief Agent for World Steel Tribune.

Architecture note:
Instead of asking the LLM to re-emit ~36 full 500-char articles inside one giant JSON
payload (which causes truncation or dropped arrays), this agent assigns each candidate
article a short ID (e.g. KR-C1, KR-D1), asks the LLM ONLY for lightweight editorial
decisions (editor's note, lead_story_id, key_takeaways_posco, per-article score/comment/
selection), and then deterministically assembles the final WeeklyEdition in Python with
strict guardrails so articles and raw_count can never be silently dropped.
"""

from __future__ import annotations

import json
import logging
import os
import time
from typing import Dict, List, Tuple

import google.generativeai as genai

from src.agents.country_agent import _parse_llm_json
from src.models import CountryDigest, CuratedArticle, WeeklyEdition
from src.time_window import TimeWindow
from src.token_tracker import record_token_usage

logger = logging.getLogger(__name__)


class EditorInChiefAgent:
    """Consolidates all 12 country digests, evaluates strategic impact, and curates the weekly edition."""

    def __init__(self, model_name: str | None = None):
        self.model_name = (
            model_name
            or os.getenv("GEMINI_EDITOR_MODEL", "").strip()
            or os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
        )

    @staticmethod
    def index_candidates(
        digests: List[CountryDigest],
    ) -> Tuple[List[dict], Dict[str, Tuple[CountryDigest, CuratedArticle]]]:
        """Assign stable IDs (e.g. KR-C1, KR-D1) to every candidate article."""
        compact_list: List[dict] = []
        id_map: Dict[str, Tuple[CountryDigest, CuratedArticle]] = {}

        for desk in digests:
            for idx, art in enumerate(desk.core_articles, start=1):
                art_id = f"{desk.country_code}-C{idx}"
                id_map[art_id] = (desk, art)
                compact_list.append(
                    {
                        "id": art_id,
                        "country": desk.country_name_ko,
                        "topic": art.topic_ko,
                        "is_demand_industry": False,
                        "title_ko": art.title_ko,
                        "summary_ko": art.summary_ko,
                        "implications_ko": art.implications_ko,
                    }
                )
            if desk.demand_article is not None:
                art_id = f"{desk.country_code}-D1"
                id_map[art_id] = (desk, desk.demand_article)
                compact_list.append(
                    {
                        "id": art_id,
                        "country": desk.country_name_ko,
                        "topic": desk.demand_article.topic_ko,
                        "is_demand_industry": True,
                        "title_ko": desk.demand_article.title_ko,
                        "summary_ko": desk.demand_article.summary_ko,
                        "implications_ko": desk.demand_article.implications_ko,
                    }
                )

        return compact_list, id_map

    def build_prompt(
        self,
        compact_candidates: List[dict],
        digests: List[CountryDigest],
        window: TimeWindow,
        published_at_kst: str,
        edition_number: str,
    ) -> str:
        desk_briefs = [
            {
                "country_code": d.country_code,
                "country_name_ko": d.country_name_ko,
                "desk_brief_ko": d.desk_brief_ko,
                "raw_count": d.raw_count,
            }
            for d in digests
        ]
        return f"""당신은 글로벌 철강 전문 주간지 'World Steel Tribune'의 **편집장(Editor-in-Chief)** 에이전트입니다.
12개 국가·지역별 전담 에이전트가 제출한 아래 후보 기사 목록을 평가하여, **가벼운 편집 결정 JSON**만 출력하세요.
(원문 요약과 출처는 시스템이 ID 기준으로 자동 결합하므로 기사 본문을 다시 복사하지 마세요.)

[편집장 평가 및 선별 기준]
1. `evaluations`: 아래 모든 후보 기사 ID에 대해 빠짐없이 평가하세요.
   - `selected`: true 또는 false (시사점이 높으면 true; 각 국가당 핵심 기사 1~3건과 수요산업 기사(`-D1`) 1건은 가급적 true로 유지하세요.)
   - `importance_score`: 1.0~5.0 (소수점 첫째 자리). 포스코 영향도(30%), 한국 철강업 파급력(30%), 글로벌 수급·무역구제·탈탄소 구조적 변화(25%), 시의성(15%).
   - `editor_comment`: 이 기사를 선별(또는 평가)한 핵심 이유를 1문장(40~80자)으로 작성.
2. `lead_story_id`: 전체 후보 기사 중 가장 전략적 파급력이 큰 1건의 ID (예: "KR-C1" 또는 "CN-C1").
3. `editor_note_ko`: Financial Times 편집장 레터 문체로 금주 글로벌 철강 시장의 거시적 흐름과 핵심 변곡점을 480~600자 내외로 작성.
4. `key_takeaways_posco`: 포스코 및 한국 철강 경영진이 이번 주 반드시 주목해야 할 전략적 시사점 4개를 문자열 배열로 도출.

[발행 정보]
- 호수: {edition_number}
- 발행일시: {published_at_kst}
- 수집 기간: {window.start_iso} ~ {window.end_iso}

[출력 JSON 스키마 — 정확히 이 구조만 출력]
{{
  "editor_note_ko": "480~600자 내외 편집장 주간 총평",
  "lead_story_id": "후보 기사 ID 중 1개",
  "key_takeaways_posco": [
    "핵심 시사점 1",
    "핵심 시사점 2",
    "핵심 시사점 3",
    "핵심 시사점 4"
  ],
  "evaluations": {{
    "KR-C1": {{
      "selected": true,
      "importance_score": 4.8,
      "editor_comment": "포스코 및 국내 철강업에 직결되는 핵심 이슈."
    }}
  }}
}}

[12개국 데스크 브리프]
{json.dumps(desk_briefs, ensure_ascii=False, indent=2)}

[후보 기사 목록 ({len(compact_candidates)}건)]
{json.dumps(compact_candidates, ensure_ascii=False, indent=2)}
"""

    @staticmethod
    def assemble_edition(
        digests: List[CountryDigest],
        id_map: Dict[str, Tuple[CountryDigest, CuratedArticle]],
        decision: dict,
        window: TimeWindow,
        published_at_kst: str,
        edition_number: str,
    ) -> WeeklyEdition:
        """Deterministically assemble WeeklyEdition from country digests + LLM editorial decisions."""
        evaluations: Dict[str, dict] = decision.get("evaluations", {}) or {}

        final_desks: List[CountryDigest] = []
        all_scored: List[Tuple[float, str, CuratedArticle]] = []

        for desk in digests:
            scored_core: List[Tuple[bool, float, CuratedArticle]] = []
            for idx, art in enumerate(desk.core_articles, start=1):
                art_id = f"{desk.country_code}-C{idx}"
                ev = evaluations.get(art_id, {})
                score = float(ev.get("importance_score", art.importance_score or 3.8))
                score = max(1.0, min(5.0, round(score, 1)))
                comment = str(ev.get("editor_comment", art.editor_comment or "")).strip()
                selected = bool(ev.get("selected", True))

                updated_art = art.model_copy(
                    update={"importance_score": score, "editor_comment": comment}
                )
                scored_core.append((selected, score, updated_art))
                all_scored.append((score, desk.country_name_ko, updated_art))

            # Guardrail: keep selected core articles (up to 4); if LLM dropped all, keep top 2
            kept_core = [a for sel, _, a in sorted(scored_core, key=lambda x: x[1], reverse=True) if sel][:4]
            if not kept_core and scored_core:
                kept_core = [a for _, _, a in sorted(scored_core, key=lambda x: x[1], reverse=True)][:2]

            # Guardrail: always retain demand_article if the country agent provided one
            final_demand = None
            if desk.demand_article is not None:
                d_id = f"{desk.country_code}-D1"
                ev = evaluations.get(d_id, {})
                d_score = float(ev.get("importance_score", desk.demand_article.importance_score or 3.7))
                d_score = max(1.0, min(5.0, round(d_score, 1)))
                d_comment = str(ev.get("editor_comment", desk.demand_article.editor_comment or "")).strip()
                final_demand = desk.demand_article.model_copy(
                    update={
                        "is_demand_industry": True,
                        "importance_score": d_score,
                        "editor_comment": d_comment,
                    }
                )
                all_scored.append((d_score, desk.country_name_ko, final_demand))

            final_desks.append(
                CountryDigest(
                    country_code=desk.country_code,
                    country_name_ko=desk.country_name_ko,
                    country_name_en=desk.country_name_en,
                    agent_name=desk.agent_name,
                    desk_brief_ko=desk.desk_brief_ko,
                    core_articles=kept_core,
                    demand_article=final_demand,
                    raw_count=desk.raw_count,
                    deduped_count=len(kept_core) + (1 if final_demand else 0),
                )
            )

        # Pick lead story by lead_story_id (with safe fallback to highest scored article)
        lead_id = str(decision.get("lead_story_id", "")).strip()
        lead_article: CuratedArticle | None = None
        lead_country = "글로벌"

        if lead_id in id_map:
            lead_desk, orig_art = id_map[lead_id]
            ev = evaluations.get(lead_id, {})
            lead_score = float(ev.get("importance_score", orig_art.importance_score or 4.8))
            lead_score = max(1.0, min(5.0, round(lead_score, 1)))
            lead_comment = str(ev.get("editor_comment", orig_art.editor_comment or "")).strip()
            lead_article = orig_art.model_copy(
                update={"importance_score": lead_score, "editor_comment": lead_comment}
            )
            lead_country = lead_desk.country_name_ko
        elif all_scored:
            _, lead_country, lead_article = max(all_scored, key=lambda x: x[0])

        if lead_article is None:
            lead_article = CuratedArticle(
                title_ko="금주 글로벌 철강 시장 주요 동향 요약",
                topic_ko="철강 생산",
                summary_ko="금주 수집 기간 내 주요 기사 선별 결과가 비어 있습니다.",
                implications_ko="포스코 및 국내 철강업계는 주요국 통상·탈탄소 동향을 지속 모니터링할 필요가 있습니다.",
            )

        total_raw = sum(d.raw_count for d in final_desks)
        total_selected = sum(
            len(d.core_articles) + (1 if d.demand_article else 0) for d in final_desks
        )

        return WeeklyEdition(
            publication_name="World Steel Tribune",
            subtitle="Weekly Global Steel Intelligence & Strategic Briefing",
            edition_number=edition_number,
            published_at_kst=published_at_kst,
            window_start_kst=window.start_iso,
            window_end_kst=window.end_iso,
            editor_note_ko=str(decision.get("editor_note_ko", "")).strip()
            or "금주 글로벌 철강 시장의 주요 생산·무역·탈탄소 동향을 종합했습니다.",
            lead_story=lead_article,
            lead_story_country=lead_country,
            key_takeaways_posco=list(decision.get("key_takeaways_posco", []))[:5],
            regional_desks=final_desks,
            total_raw_articles=total_raw,
            total_selected_articles=total_selected,
        )

    def run(
        self,
        digests: List[CountryDigest],
        window: TimeWindow,
        published_at_kst: str,
        edition_number: str = "Vol. 1 · No. 1",
    ) -> WeeklyEdition:
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY가 설정되지 않았습니다. `.env` 파일에 GEMINI_API_KEY를 설정하거나 "
                "`--mode render`를 사용하세요."
            )

        compact_candidates, id_map = self.index_candidates(digests)
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(
            model_name=self.model_name,
            generation_config={
                "response_mime_type": "application/json",
                "temperature": 0.2,
                "max_output_tokens": 8192,
            },
        )
        prompt = self.build_prompt(
            compact_candidates=compact_candidates,
            digests=digests,
            window=window,
            published_at_kst=published_at_kst,
            edition_number=edition_number,
        )

        decision: dict = {}
        last_err: Exception | None = None
        for attempt in range(1, 4):
            try:
                response = model.generate_content(prompt)
                record_token_usage(
                    project="World-Steel-Tribune-weekly",
                    stage="editor_in_chief",
                    model=self.model_name,
                    response=response,
                    input_mode="text",
                )
                decision = _parse_llm_json(response.text)
                break
            except Exception as exc:
                last_err = exc
                logger.warning("Editor-in-Chief attempt %d/3 failed (%s). Retrying...", attempt, exc)
                time.sleep(2 * attempt)
        else:
            logger.error("Editor-in-Chief failed after 3 attempts (%s); using fallback assembly.", last_err)
            decision = {}

        edition = self.assemble_edition(
            digests=digests,
            id_map=id_map,
            decision=decision,
            window=window,
            published_at_kst=published_at_kst,
            edition_number=edition_number,
        )
        logger.info(
            "Editor-in-Chief assembled edition: raw=%d, selected=%d, lead=%s (%s)",
            edition.total_raw_articles,
            edition.total_selected_articles,
            edition.lead_story.title_ko[:40],
            edition.lead_story_country,
        )
        return edition
