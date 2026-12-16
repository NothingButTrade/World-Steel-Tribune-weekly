"""Editor-in-Chief Agent for World Steel Tribune."""

from __future__ import annotations

import json
import logging
import os
from typing import List

import google.generativeai as genai

from src.models import CountryDigest, WeeklyEdition
from src.time_window import TimeWindow

logger = logging.getLogger(__name__)


class EditorInChiefAgent:
    """Consolidates all 12 country digests, evaluates strategic impact, and curates the weekly edition."""

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    def build_prompt(
        self,
        digests: List[CountryDigest],
        window: TimeWindow,
        published_at_kst: str,
        edition_number: str,
    ) -> str:
        digests_payload = [d.model_dump() for d in digests]
        return f"""당신은 글로벌 철강 전문 주간지 'World Steel Tribune'의 **편집장(Editor-in-Chief)** 에이전트입니다.
12개 국가·지역별 전담 에이전트가 제출한 주간 기사 초안을 종합 검토하고, **포스코(POSCO)·한국철강·글로벌 철강업 관점에서 시사점이 높은 기사를 평가·선별**하여 최종 발행본 JSON을 완성하세요.

[편집장 평가 및 선별 기준]
1. 각 기사에 대해 1.0~5.0점의 `importance_score`를 부여하고, 짧은 1문장 `editor_comment`를 작성하세요.
   - 평가 요소: 포스코 사업 영향도(30%), 한국 철강업·수출입 파급력(30%), 글로벌 수급·무역구제·탈탄소 구조적 변화(25%), 시의성(15%).
2. 시사점이 미미하거나 국가 간 중복되는 기사는 과감히 제외하되, 각 국가별 핵심 기사(1~3건)와 수요산업 기사(1건)의 균형을 유지하세요.
3. 전체 기사 중 가장 전략적 파급력이 큰 1건을 **1면 톱기사(`lead_story`)**로 선정하고 `lead_story_country`를 명시하세요.
4. `editor_note_ko`: Financial Times 사설/편집장 레터 톤으로 금주 글로벌 철강 시장의 거시적 흐름과 핵심 변곡점을 450~600자 내외로 작성하세요.
5. `key_takeaways_posco`: 포스코 및 한국 철강 경영진이 이번 주 반드시 주목해야 할 전략적 시사점 4개를 불릿 문자열 배열로 도출하세요.
6. 모든 기사의 `summary_ko`는 500자 내외, `implications_ko`는 포스코·한국철강·철강업 관점이 명확히 드러나도록 다듬어 유지하세요.

[발행 메타데이터]
- publication_name: "World Steel Tribune"
- subtitle: "Weekly Global Steel Intelligence & Strategic Briefing"
- edition_number: "{edition_number}"
- published_at_kst: "{published_at_kst}"
- window_start_kst: "{window.start_iso}"
- window_end_kst: "{window.end_iso}"

[출력 JSON 스키마]
WeeklyEdition 스키마와 정확히 일치하는 JSON을 출력하세요:
{{
  "publication_name": "World Steel Tribune",
  "subtitle": "Weekly Global Steel Intelligence & Strategic Briefing",
  "edition_number": "{edition_number}",
  "published_at_kst": "{published_at_kst}",
  "window_start_kst": "{window.start_iso}",
  "window_end_kst": "{window.end_iso}",
  "editor_note_ko": "...",
  "lead_story": {{ ...CuratedArticle... }},
  "lead_story_country": "국가명",
  "key_takeaways_posco": ["시사점1", "시사점2", "시사점3", "시사점4"],
  "regional_desks": [ ...선별·평가된 CountryDigest 리스트... ],
  "total_raw_articles": 0,
  "total_selected_articles": 0
}}

[12개국 에이전트 제출 원고]
{json.dumps(digests_payload, ensure_ascii=False, indent=2)}
"""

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

        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(
            model_name=self.model_name,
            generation_config={"response_mime_type": "application/json", "temperature": 0.2},
        )
        prompt = self.build_prompt(digests, window, published_at_kst, edition_number)
        response = model.generate_content(prompt)
        data = json.loads(response.text)

        edition = WeeklyEdition.model_validate(data)
        edition.total_raw_articles = sum(d.raw_count for d in digests)
        edition.total_selected_articles = sum(
            len(d.core_articles) + (1 if d.demand_article else 0)
            for d in edition.regional_desks
        )
        return edition
