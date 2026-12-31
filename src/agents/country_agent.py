"""Country-specific Steel News Curation Agents (12 regional desks)."""

from __future__ import annotations

import json
import logging
import os
import re
import time
from typing import Dict, List, Type

import google.generativeai as genai

from src.models import CountryDigest, CuratedArticle, RawArticle
from src.token_tracker import record_token_usage

logger = logging.getLogger(__name__)

CORE_TOPICS_KO = [
    "철강 생산",
    "수출입",
    "과잉설비",
    "신규투자",
    "무역구제",
    "구조조정",
    "탄소저감 공정개발",
    "탄소세",
]


class CountrySteelAgent:
    """Base agent responsible for a single country/region's weekly steel desk."""

    country_code: str = ""
    country_name_ko: str = ""
    country_name_en: str = ""
    regional_focus_note: str = ""

    def __init__(self, country_cfg: dict, model_name: str | None = None):
        self.country_cfg = country_cfg
        self.country_code = country_cfg["code"]
        self.country_name_ko = country_cfg["name_ko"]
        self.country_name_en = country_cfg["name_en"]
        self.agent_name = country_cfg.get("agent_name", self.__class__.__name__)
        self.model_name = model_name or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    def build_prompt(self, articles: List[RawArticle]) -> str:
        core_items = [a.model_dump() for a in articles if a.category == "core"]
        demand_items = [a.model_dump() for a in articles if a.category == "demand"]

        return f"""당신은 글로벌 철강 전문 주간지 'World Steel Tribune'의 [{self.country_name_ko} ({self.country_name_en})] 전담 특파원 에이전트({self.agent_name})입니다.
{self.regional_focus_note}

[임무]
아래 수집된 최근 1주일 기사 원문 목록을 분석하여 JSON 형식으로 주간 데스크 리포트를 작성하세요.

[필수 규칙]
1. 핵심 토픽 8개: {', '.join(CORE_TOPICS_KO)}
   - 위 8개 토픽에 해당하는 기사들 중 중요도가 높은 기사를 선별하되, **동일·유사 이슈를 다룬 중복 기사는 하나의 통합 기사로 병합**하세요.
   - 핵심 토픽 기사는 최대 3~4건으로 압축 선별하세요 (기사가 적으면 있는 만큼만 작성).
2. 철강 수요산업 기사 (필수 1건):
   - 자동차, 조선, 건설, 인프라, 가전, 에너지·플랜트 등 철강 수요산업의 주요 기사를 **정확히 1건** 선정하여 `demand_article`에 작성하세요 (`is_demand_industry: true`, `topic_ko: "철강 수요산업"`).
3. 분량 및 문체:
   - 각 기사의 `summary_ko`는 **반드시 공백 포함 480~550자(최소 450자 이상)**의 정제된 한국어 경제지(Financial Times) 문체로 충실히 작성하세요. (짧은 2~3문장 요약 금지)
   - 반드시 제공된 기사의 사실(수치, 기업명, 날짜, 정책명)에 근거하며, 없는 사실을 지어내지 마세요.
4. 전략적 시사점 (`implications_ko`):
   - 각 기사마다 **포스코(POSCO), 한국철강(국내 철강사), 글로벌 철강업 관점의 시사점**을 구체적으로 180~250자 내외로 작성하세요.
5. 출처 (`sources`):
   - 통합된 모든 원문 기사의 `name`, `url`, `published_kst`를 빠짐없이 배열로 포함하세요.
6. JSON 형식 엄수:
   - 반드시 유효한 JSON만 출력하고, 문자열 값 내부에는 큰따옴표(") 대신 작은따옴표(') 또는 홑낫표(‘ ’)를 사용하세요. 마지막 항목 뒤에 쉼표(trailing comma)를 넣지 마세요.

[출력 JSON 스키마]
{{
  "country_code": "{self.country_code}",
  "country_name_ko": "{self.country_name_ko}",
  "country_name_en": "{self.country_name_en}",
  "agent_name": "{self.agent_name}",
  "desk_brief_ko": "이번 주 {self.country_name_ko} 철강 시장의 핵심 흐름을 1~2문장으로 요약",
  "core_articles": [
    {{
      "title_ko": "간결하고 임팩트 있는 한국어 헤드라인",
      "topic_ko": "8개 핵심 토픽 중 하나",
      "is_demand_industry": false,
      "summary_ko": "500자 내외 한국어 기사 요약",
      "implications_ko": "포스코·한국철강·철강업 관점 시사점",
      "sources": [{{"name": "매체명", "url": "https://...", "published_kst": "2026-..."}}],
      "importance_score": 4.2,
      "editor_comment": ""
    }}
  ],
  "demand_article": {{
    "title_ko": "수요산업 기사 한국어 헤드라인",
    "topic_ko": "철강 수요산업",
    "is_demand_industry": true,
    "summary_ko": "500자 내외 한국어 기사 요약",
    "implications_ko": "포스코·한국철강·철강업 관점 시사점",
    "sources": [{{"name": "매체명", "url": "https://...", "published_kst": "2026-..."}}],
    "importance_score": 3.8,
    "editor_comment": ""
  }}
}}

[수집된 핵심 토픽 기사 ({len(core_items)}건)]
{json.dumps(core_items, ensure_ascii=False, indent=2)}

[수집된 철강 수요산업 기사 ({len(demand_items)}건)]
{json.dumps(demand_items, ensure_ascii=False, indent=2)}
"""

    def run(self, articles: List[RawArticle]) -> CountryDigest:
        """Execute LLM curation for this country using Gemini API."""
        if not articles:
            return CountryDigest(
                country_code=self.country_code,
                country_name_ko=self.country_name_ko,
                country_name_en=self.country_name_en,
                agent_name=self.agent_name,
                desk_brief_ko="금주 수집 기간 내 주요 무료 철강 전문지 신규 기사가 확인되지 않았습니다.",
                raw_count=0,
                deduped_count=0,
            )

        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY가 설정되지 않았습니다. `.env` 파일에 GEMINI_API_KEY를 설정하거나 "
                "`--mode crawl` + `--mode render` 워크플로우를 사용하세요."
            )

        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(
            model_name=self.model_name,
            generation_config={
                "response_mime_type": "application/json",
                "temperature": 0.25,
                "max_output_tokens": 8192,
            },
        )
        prompt = self.build_prompt(articles)

        last_err: Exception | None = None
        for attempt in range(1, 4):
            try:
                response = model.generate_content(prompt)
                record_token_usage(
                    project="World-Steel-Tribune-weekly",
                    stage=f"country_{self.country_code}",
                    model=self.model_name,
                    response=response,
                    input_mode="text",
                )
                data = _parse_llm_json(response.text)
                digest = CountryDigest.model_validate(data)
                digest.raw_count = len(articles)
                digest.deduped_count = len(digest.core_articles) + (1 if digest.demand_article else 0)
                return digest
            except Exception as exc:
                last_err = exc
                logger.warning(
                    "[%s] Attempt %d/3 failed (%s). Retrying...",
                    self.country_code,
                    attempt,
                    exc,
                )
                time.sleep(2 * attempt)

        raise RuntimeError(f"[{self.country_code}] Failed after 3 attempts: {last_err}") from last_err


def _parse_llm_json(raw_text: str) -> dict:
    """Parse JSON from LLM output with common syntax-error cleanup."""
    text = (raw_text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Remove trailing commas before } or ] and retry
        repaired = re.sub(r",\s*([}\]])", r"\1", text)
        return json.loads(repaired)


# 12 Individual Country/Region Agent Definitions
class KoreaSteelAgent(CountrySteelAgent):
    regional_focus_note = "포스코, 현대제철, 동국제강, 세아 등 국내 철강사 동향, 중국·일본산 반덤핑, HyREX 수소환원제철, 국내 건설·조선·자동차 수요에 집중하세요."


class JapanSteelAgent(CountrySteelAgent):
    regional_focus_note = "일본제철(Nippon Steel), JFE스틸, 고베제강 등의 조강 생산, 해외 M&A(US스틸 등), 고로 구조조정 및 전기로·수소환원 전환에 집중하세요."


class ChinaSteelAgent(CountrySteelAgent):
    regional_focus_note = "중국 조강 생산 규제, 바오우(Baowu) 등 대형사 동향, 1억 톤급 저가 수출·과잉설비, 탄소배출권(ETS) 편입 및 부동산·EV 수요에 집중하세요."


class USSteelAgent(CountrySteelAgent):
    regional_focus_note = "미국 무역확장법 232조 관세, 반덤핑·상계관세, Nucor·Cleveland-Cliffs·US Steel의 전기로(EAF) 신규 투자 및 북미 자동차·인프라 수요에 집중하세요."


class EuropeSteelAgent(CountrySteelAgent):
    regional_focus_note = "EU CBAM(탄소국경조정제도) 본격 시행, EU 세이프가드 쿼터 개편, ArcelorMittal·Thyssenkrupp 구조조정 및 유럽 DRI·수소 그린스틸 프로젝트에 집중하세요."


class UKSteelAgent(CountrySteelAgent):
    regional_focus_note = "영국 UK CBAM 도입, Tata Steel 포트탤벗(Port Talbot) 전기로 전환, British Steel 구조조정·정부 지원, 영국 자동차·인프라 수요에 집중하세요."


class TaiwanSteelAgent(CountrySteelAgent):
    regional_focus_note = "대만 중강(CSC) 가격·생산 정책, 대만 탄소세(Carbon Fee), 중국산 열연·냉연 반덤핑 조사, 반도체 팹 건설·파스너 수출 수요에 집중하세요."


class SEASteelAgent(CountrySteelAgent):
    regional_focus_note = "베트남(호아팟·포모사), 인도네시아(크라카타우·중국계 투자), 태국·말레이시아의 신규 고로/전기로 증설, 중국산 반덤핑 및 아세안 과잉설비에 집중하세요."


class MexicoSteelAgent(CountrySteelAgent):
    regional_focus_note = "멕시코 USMCA 원산지 규정, 대미 철강 관세·우회수출 규제, Ternium 신규 투자, AHMSA 구조조정 및 니어쇼어링 자동차·건설 수요에 집중하세요."


class BrazilSteelAgent(CountrySteelAgent):
    regional_focus_note = "브라질 철강 수입 관세·쿼터(중국산 견제), Gerdau·Usiminas·CSN·ArcelorMittal Brazil 생산·투자 및 남미 자동차·인프라 수요에 집중하세요."


class SouthAfricaSteelAgent(CountrySteelAgent):
    regional_focus_note = "ArcelorMittal South Africa(AMSA) 장재·설비 구조조정, ITAC 수입 관세·무역구제, 남아공 탄소세, 전력·물류(Transnet) 이슈에 집중하세요."


class MiddleEastSteelAgent(CountrySteelAgent):
    regional_focus_note = "사우디(Hadeed), UAE(EMSTEEL), 오만의 대형 DRI·그린스틸 신규 투자, GCC 무역구제, 사우디 비전2030 메가 건설·에너지 파이프라인 수요에 집중하세요."


COUNTRY_AGENT_REGISTRY: Dict[str, Type[CountrySteelAgent]] = {
    "KR": KoreaSteelAgent,
    "JP": JapanSteelAgent,
    "CN": ChinaSteelAgent,
    "US": USSteelAgent,
    "EU": EuropeSteelAgent,
    "UK": UKSteelAgent,
    "TW": TaiwanSteelAgent,
    "SEA": SEASteelAgent,
    "MX": MexicoSteelAgent,
    "BR": BrazilSteelAgent,
    "ZA": SouthAfricaSteelAgent,
    "ME": MiddleEastSteelAgent,
}


def build_country_agent(country_cfg: dict, model_name: str | None = None) -> CountrySteelAgent:
    cls = COUNTRY_AGENT_REGISTRY.get(country_cfg["code"], CountrySteelAgent)
    return cls(country_cfg=country_cfg, model_name=model_name)
