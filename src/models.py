"""Pydantic data models for World Steel Tribune."""

from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class RawArticle(BaseModel):
    id: str
    country_code: str
    country_name_ko: str
    title: str
    url: str
    source: str
    published_kst: str  # ISO 8601 string in Asia/Seoul
    summary_raw: str = ""
    body_excerpt: str = ""
    category: str = "core"  # "core" or "demand"
    matched_topics: List[str] = Field(default_factory=list)


class CuratedArticle(BaseModel):
    title_ko: str = Field(..., description="한국어 헤드라인")
    topic_ko: str = Field(..., description="핵심 토픽 또는 '철강 수요산업'")
    is_demand_industry: bool = Field(default=False, description="철강 수요산업 기사 여부")
    summary_ko: str = Field(..., description="약 500자 내외 한국어 요약 (중복 기사 통합)")
    implications_ko: str = Field(
        ...,
        description="포스코, 한국철강, 국내외 철강업 관점의 전략적 시사점",
    )
    sources: List[dict] = Field(
        default_factory=list,
        description="출처 목록: [{'name': '...', 'url': '...', 'published_kst': '...'}]",
    )
    importance_score: float = Field(default=3.5, description="편집장 평가 점수 (1.0~5.0)")
    editor_comment: str = Field(default="", description="편집장 선별 코멘트")


class CountryDigest(BaseModel):
    country_code: str
    country_name_ko: str
    country_name_en: str
    agent_name: str
    desk_brief_ko: str = Field(default="", description="국가별 주간 핵심 동향 1~2문장 브리프")
    core_articles: List[CuratedArticle] = Field(default_factory=list)
    demand_article: Optional[CuratedArticle] = None
    raw_count: int = 0
    deduped_count: int = 0


class WeeklyEdition(BaseModel):
    publication_name: str = "World Steel Tribune"
    subtitle: str = "Weekly Global Steel Intelligence & Strategic Briefing"
    edition_number: str = "Vol. 1 · No. 1"
    published_at_kst: str
    window_start_kst: str
    window_end_kst: str
    editor_note_ko: str = Field(..., description="편집장 주간 총평 (Editor's Note)")
    lead_story: CuratedArticle = Field(..., description="1면 톱기사 (Lead Story)")
    lead_story_country: str = Field(..., description="1면 톱기사 국가명")
    key_takeaways_posco: List[str] = Field(
        default_factory=list,
        description="포스코·한국철강업 핵심 전략 시사점 3~5개",
    )
    regional_desks: List[CountryDigest] = Field(default_factory=list)
    total_raw_articles: int = 0
    total_selected_articles: int = 0
