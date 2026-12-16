"""Build and validate the 1-week test edition of World Steel Tribune from real crawled articles."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models import CountryDigest, CuratedArticle, WeeklyEdition
from src.renderer import render_ft_html

raw_data = json.loads((ROOT / "data" / "latest_raw.json").read_text(encoding="utf-8"))
all_raw = []
for code, items in raw_data["countries"].items():
    for it in items:
        all_raw.append(it)


def find_sources(*keywords: str) -> list[dict]:
    """Find real crawled article metadata matching title keywords."""
    found = []
    seen = set()
    for kw in keywords:
        kw_l = kw.lower()
        for art in all_raw:
            if kw_l in art["title"].lower() and art["url"] not in seen:
                seen.add(art["url"])
                found.append(
                    {
                        "name": art["source"],
                        "url": art["url"],
                        "published_kst": art["published_kst"],
                    }
                )
                break
    return found


def build_edition() -> WeeklyEdition:
    # Lead story: Brazil 80% AD probe on Korean CRC + Taiwan 5-year AD on Korean electrical steel + US/Japan trade remedy wave
    lead_story = CuratedArticle(
        title_ko="글로벌 철강 무역구제 도미노: 브라질 韓 냉연 80% 반덤핑 조사·대만 전기강판 5년 관세 확정",
        topic_ko="무역구제",
        is_demand_industry=False,
        summary_ko=(
            "12월 둘째 주 글로벌 철강 시장은 한국산 철강재를 겨냥한 동시다발적 무역구제 조치로 긴장감이 최고조에 달했다. "
            "브라질 당국은 한국산 냉연강판(CRC)에 대해 추정 덤핑마진 80%에 달하는 반덤핑 조사에 공식 착수했으며, "
            "대만은 한국산 무방향성 냉연 전기강판에 대해 향후 5년간 반덤핑 관세를 부과하기로 최종 결정했다. "
            "앞서 일본 역시 중국·한국산 용융아연도금강판에 반덤핑 관세를 부과한 데 이어, 미국은 일본산 열연강판 예비판정에서 "
            "일본제철에 26.87%의 고율 덤핑마진을 산정하며 아시아산 철강 전반에 대한 압박 수위를 높였다. "
            "반면 미국 상무부는 한국산 냉연강판(포스코·현대제철) 예비판정에서 0% 덤핑마진을, 후판 최종판정에서 포스코에 "
            "0.60%의 저율 마진을 부여하며 국가·품목별 희비가 극명하게 엇갈렸다. 중국의 월 1,000만 톤급 저가 수출이 야기한 "
            "글로벌 보호무역 장벽이 이제 한국산 고부가 판재류로까지 확산되는 양상이다."
        ),
        implications_ko=(
            "포스코와 한국 철강업계는 미국 시장에서 냉연 0%·후판 0.60% 등 우호적 판정을 확보했으나, 대만 전기강판과 브라질 냉연 등 "
            "고부가 전략 품목에서 신흥국·인접국의 통상 방어막에 직면했다. 특히 중국산 우회수출 차단 기조 속에서 한국산까지 동반 제소되는 "
            "'연쇄 반덤핑' 리스크가 커진 만큼, 포스코는 원가·마진 소명 체계 고도화와 함께 현지 합작·가공센터(글로벌 로컬라이제이션) "
            "확대 및 EU·캐나다 대상 관세 예외 협상 지원을 병행해야 한다."
        ),
        sources=find_sources(
            "브라질, 韓 냉연강판 반덤핑 조사",
            "Taiwan imposes 5-year AD duties on cold-rolled non-oriented",
            "US preliminarily sets zero dumping margins",
            "일본산 열연강판 반덤핑 예비판정",
        ),
        importance_score=4.9,
        editor_comment="금주 한국 철강 수출 전략과 수익성에 가장 직접적인 영향을 미치는 글로벌 통상 핵심 이슈로 1면 톱기사 선정.",
    )

    desks = [
        # 1. KR
        CountryDigest(
            country_code="KR",
            country_name_ko="국내 (한국)",
            country_name_en="South Korea",
            agent_name="KoreaSteelAgent",
            desk_brief_ko="포스코의 탄소중립·AX 조직 개편, 정부의 저탄소 철강 공공조달 검토, 현대제철의 전기로 신공정 투자 등 탈탄소 전환이 가속화되는 가운데 50대 희망퇴직 등 인력 구조조정과 대외 반덤핑 압박이 교차하고 있습니다.",
            raw_count=len(raw_data["countries"]["KR"]),
            deduped_count=4,
            core_articles=[
                CuratedArticle(
                    title_ko="포스코그룹 2027 임원인사 ‘탄소중립에너지전략실’ 신설…정부 저탄소 철강 공공조달 검토 맞물려",
                    topic_ko="탄소저감 공정개발",
                    summary_ko=(
                        "포스코그룹이 2027년 정기 임원인사를 단행하며 인공지능 전환(AX) 확대와 함께 ‘탄소중립에너지전략실’을 신설했다. "
                        "수소환원제철(HyREX)과 저탄소 에너지 인프라 확보를 그룹 최우선 전략 축으로 격상시킨 조치로 풀이된다. "
                        "이와 맞물려 한국 정부(기후 관련 부처)는 저탄소·친환경 철강의 ‘공공조달’ 도입을 공식 검토하기 시작했다. "
                        "업계 전문가들은 저탄소 철강 생산 설비 투자가 막대한 비용을 수반하는 만큼, 생산 전환만으로는 지속 가능하지 않으며 "
                        "공공조달 의무화와 국내 자동차 산업을 연계한 프리미엄 수요 기반을 동시에 구축해야 한다고 강조하고 있다. "
                        "한편 현대제철도 이탈리아 설비사 다니엘리(Danieli)를 혁신 전기로 파일럿 플랜트 구축 파트너로 선정하며 "
                        "국내 양대 고로사의 저탄소 공정 개발 경쟁이 본격적인 실행 단계에 진입했다."
                    ),
                    implications_ko=(
                        "포스코의 탄소중립에너지전략실 신설은 정부의 저탄소 공공조달 정책과 시너지를 낼 결정적 포석이다. "
                        "한국 철강업계는 그린스틸 초기 투자비 회수를 위해 공공조달 기준(탄소발자국 인증) 수립 과정에 선제적으로 참여하고, "
                        "완성차·조선 고객사와의 장기 그린스틸 오프테이크(구매약정) 계약을 조기 확보하는 것이 핵심 과제다."
                    ),
                    sources=find_sources(
                        "포스코그룹, 2027년 임원인사",
                        "기후부, 저탄소 철강",
                        "Hyundai Steel selects Danieli",
                    ),
                    importance_score=4.8,
                    editor_comment="포스코 조직 개편과 정부 그린스틸 공공조달 논의가 맞물린 국내 최우선 전략 기사.",
                ),
                CuratedArticle(
                    title_ko="정년 65세 논의 속 50대 희망퇴직 확산…기로에 선 국내 철강업계 인력·설비 구조조정",
                    topic_ko="구조조정",
                    summary_ko=(
                        "국내 철강업계가 장기 업황 침체와 중국발 저가 수입재 공세 속에서 뼈아픈 구조조정의 기로에 섰다. "
                        "사회적으로 정년 65세 연장 논의가 진행되는 역설적 상황 속에서도, 주요 철강사들은 고정비 절감과 조직 슬림화를 위해 "
                        "50대 숙련 인력을 대상으로 한 희망퇴직을 잇달아 검토·실시하고 있다. "
                        "특히 건설 경기 침체로 봉형강 가동률이 급락하고 내수 판재 마진이 축소되면서, 범용재 중심의 노후 설비 합리화와 "
                        "고부가 전략 품목 중심의 사업 재편이 불가피해졌다. 동시에 해외에서는 브라질의 한국산 냉연 반덤핑 조사 착수(추정 마진 80%)와 "
                        "중국 석도강판 업체의 한국 수출물량 누락 보고 적발 등 대내외 무역 갈등이 중첩되며 국내 제강사들의 수익성 방어 부담이 가중되고 있다."
                    ),
                    implications_ko=(
                        "포스코와 한국 철강사들은 단순 인력 감축을 넘어 숙련 기술 유출 방지와 AX(스마트팩토리·AI 자동화) 기반 생산성 혁신을 "
                        "병행해야 한다. 범용재 과잉 설비는 과감히 합리화하되, 중국산 편법·우회 수출에 대해서는 무역위원회 통관 대조 강화 등 "
                        "정부와의 공조를 통해 내수 방어력을 높여야 한다."
                    ),
                    sources=find_sources(
                        "정년 65세 논의 속 50대 희망퇴직",
                        "한국 수출물량 빼고 보고한 中 석도강판",
                    ),
                    importance_score=4.4,
                    editor_comment="국내 철강업의 내수 침체와 인력·설비 구조조정 현실을 보여주는 핵심 지표.",
                ),
                CuratedArticle(
                    title_ko="한국 강관사, 대미 유정용강관(OCTG) 수출 확대로 수익성 방어…대미 반덤핑 저율 판정 호재",
                    topic_ko="수출입",
                    summary_ko=(
                        "내수 건설·제조 경기 부진으로 어려움을 겪는 가운데 국내 강관사들이 북미 에너지용 유정용강관(OCTG) 수출 확대를 통해 "
                        "수익성 돌파구를 마련하고 있다. 11월 미국 내 OCTG 평균 가격이 톤당 약 200달러 급등하는 등 북미 에너지 시추 수요와 "
                        "가격 강세가 뒷받침되면서 국내 강관 수출 기업들의 마진 개선에 긍정적 영향을 미쳤다. "
                        "여기에 미국 상무부가 한국산 각관(heavy walled rectangular pipes)에 대해 덤핑마진 0%를 판정하고, "
                        "캐나다 역시 한국산 탄소·합금강 송유관(line pipes) 연례재심을 마무리하면서 북미향 강관 통상 불확실성이 일부 완화됐다. "
                        "또한 한국 정부는 G20 정상회의 계기에 캐나다에 철강 관세 예외 확대를, EU에는 역내산(Local Content) 지위 인정을 요청하며 통상 외교를 강화했다."
                    ),
                    implications_ko=(
                        "포스코의 고강도 에너지용 열연·후판 소재 공급과 국내 강관사의 북미 수출 연계가 수익성 방어의 핵심 축으로 부상했다. "
                        "다만 미국 232조 쿼터·관세 정책 변동성이 상존하므로, 포스코와 한국 강관업계는 고부가 API 강재 기술 격차 확대와 "
                        "북미 현지 가공·공급망 다변화 전략을 지속 추진해야 한다."
                    ),
                    sources=find_sources(
                        "강관사, 유정용강관 수출 확대",
                        "US finds zero dumping margins for South Korean heavy walled",
                        "Lee Presses Canada on Steel Tariff Exemptions",
                    ),
                    importance_score=4.2,
                    editor_comment="부진한 내수 속에서 에너지용 강관 수출과 통상 외교의 돌파구 가능성을 제시.",
                ),
            ],
            demand_article=CuratedArticle(
                title_ko="내년 한국 조선산업, 중국 추격 속 고부가 선종 중심 성장세 지속…현대제철은 인도·고부가 판재로 돌파구",
                topic_ko="철강 수요산업",
                is_demand_industry=True,
                summary_ko=(
                    "국내 철강 핵심 수요산업 중 건설 경기가 장기 부진을 면치 못하는 반면, 조선산업은 2027년에도 중국의 거센 추격 속에서 "
                    "친환경 선박·특수선·방산(잠수함 등) 중심의 고부가 수주 잔고를 바탕으로 성장세를 이어갈 전망이다. "
                    "실제 HD현대가 페루 순방에 동행해 잠수함 수출을 추진하는 등 해양방산 및 고부가 선박 시장에서 한국 조선사들의 입지가 확대되고 있다. "
                    "반면 국내 건설용 철강 수요 위축이 장기화되자, 현대제철은 건설용 봉형강 의존도를 낮추고 자동차강판 및 조선·에너지용 "
                    "고부가 후판 사업 확대와 함께 미국에 이어 인도 시장으로 해외 생산·공급 거점을 넓히는 전략으로 선회하고 있다."
                ),
                implications_ko=(
                    "국내 건설향 철강 수요 회복이 지연되는 가운데, 조선(친환경 LNG·암모니아 추진선, 함정)과 글로벌 자동차·인도 시장이 "
                    "포스코와 한국 철강사의 후판·자동차강판 수익성을 좌우할 핵심 수요처다. 조선용 극저온강·고망간강 및 초고장력 자동차강판(Giga Steel) "
                    "공급 비중을 높여 중국산 저가 후판과의 차별화를 공고히 해야 한다."
                ),
                sources=find_sources(
                    "내년 조선산업, 중국의 추격 속",
                    "현대제철, 건설용 철강 부진 돌파구",
                    "美 이어 인도로 눈 돌리는 현대제철",
                ),
                importance_score=4.3,
                editor_comment="건설 침체와 조선·글로벌 자동차 강판 호조라는 국내 수요산업 양극화를 정확히 포착.",
            ),
        ),

        # 2. JP
        CountryDigest(
            country_code="JP",
            country_name_ko="일본",
            country_name_en="Japan",
            agent_name="JapanSteelAgent",
            desk_brief_ko="일본제철과 JFE스틸이 대형 전기로 전환 및 미국 제철소 4,700억 엔 투자로 탈탄소·글로벌 확장에 속도를 내는 한편, 일본산 열연의 대미 26.87% 반덤핑 판정과 비철강 자회사 분리 등 과감한 사업 재편이 진행 중입니다.",
            raw_count=len(raw_data["countries"]["JP"]),
            deduped_count=4,
            core_articles=[
                CuratedArticle(
                    title_ko="일본제철·JFE, 대형 전기로 전환 ‘탈탄소에 사운’…오카야마 설비투자 사상 최고 3,403억 엔 견인",
                    topic_ko="탄소저감 공정개발",
                    summary_ko=(
                        "일본 양대 고로사인 일본제철과 JFE스틸이 대형 전기로(EAF) 도입을 중심으로 한 탈탄소 설비 전환에 속도를 내고 있다. "
                        "일본제철은 창업지인 기타큐슈(야와타 제철소) 전기로 전환 현장을 언론에 공개하며 ‘탈탄소에 회사의 명운을 걸겠다’는 "
                        "강력한 의지를 표명했다. JFE스틸 역시 구라시키 제철소의 대형 전기로 도입 투자를 본격화하면서 2025회계연도 오카야마현 내 "
                        "제조업 설비투자 총액을 사상 최고치인 3,403억 엔으로 끌어올리는 견인차 역할을 했다. "
                        "여기에 일본 경제산업성(METI)도 스타트업·신기술 제품 지속 구매 기업에 55억 엔 규모의 보조금(일본제철 포함 8건)을 지원하며 "
                        "민관 합동의 그린스틸·신소재 생태계 구축에 박차를 가하고 있다."
                    ),
                    implications_ko=(
                        "일본 경쟁사들이 정부 보조금(GX 정책)을 등에 업고 고급 강재용 대형 전기로 전환을 한국보다 한발 앞서 상용화 단계로 끌어올리고 있다. "
                        "포스코 역시 광양·포항 전기로 신설과 HyREX 실증 일정을 차질 없이 추진하는 한편, 고급 철스크랩 및 직접환원철(DRI/HBI) "
                        "장기 조달망 선점 경쟁에서 일본제철·JFE에 밀리지 않도록 원료 확보 전략을 강화해야 한다."
                    ),
                    sources=find_sources(
                        "日本製鉄、電炉転換",
                        "ＪＦＥの電気炉導入",
                        "経産省 日本製鉄など8件55億円",
                    ),
                    importance_score=4.7,
                    editor_comment="일본 양대 고로사의 대형 전기로 전환 실행 속도와 정부 지원 규모를 보여주는 핵심 기사.",
                ),
                CuratedArticle(
                    title_ko="일본제철, 미국 제철소에 4,700억 엔 대규모 투자…비철강 엔지니어링 분리·발전용 단조축 증설 병행",
                    topic_ko="신규투자",
                    summary_ko=(
                        "일본제철이 미국 현지 제철소의 생산 능력 증강을 위해 약 4,700억 엔(약 4조 원대) 규모의 대규모 설비투자를 추진한다. "
                        "미국 보호무역 장벽을 정면 돌파하고 세계 최대 고수익 시장인 북미에서 고급 자동차강판 및 전기강판 공급 지배력을 "
                        "확고히 하려는 전략적 행보다. 동시에 일본제철은 국내에서 발전용 단조축 생산능력을 20% 증강해 글로벌 전력 인프라 "
                        "호황에 대응하는 한편, 자회사인 일철엔지니어링을 비철강계 엔지니어링 대기업 카나데비아(구 히타치조선)와 통합하며 "
                        "그룹 내 비핵심·엔지니어링 부문을 과감히 분리하는 선택과 집중형 구조조정을 병행하고 있다."
                    ),
                    implications_ko=(
                        "일본제철의 미국 현지 4,700억 엔 대규모 투자는 북미 자동차·에너지 강재 시장에서 포스코·현대제철과의 경쟁 구도를 "
                        "근본적으로 재편할 변수다. 관세 장벽이 고착화되는 미국 시장에서 단순 수출만으로는 한계가 뚜렷하므로, 포스코 역시 "
                        "북미 현지 상공정·전기로 투자 또는 전략적 합작(JV) 가속화를 통해 현지화 격차를 좁혀야 한다."
                    ),
                    sources=find_sources(
                        "日鉄、米製鉄所に４７００億円",
                        "発電用鍛造軸の生産能力2割増強",
                        "カナデビアと統合させる理由",
                    ),
                    importance_score=4.6,
                    editor_comment="일본제철의 공격적 미국 현지 투자와 본업 집중 구조조정은 포스코의 글로벌 전략 벤치마크.",
                ),
                CuratedArticle(
                    title_ko="美, 일본제철 열연 26.87% 반덤핑 예비판정…한·일 반덤핑 ‘가격약속’ 대응 전략 엇갈려",
                    topic_ko="무역구제",
                    summary_ko=(
                        "미국 상무부가 일본산 열연강판에 대한 반덤핑 예비판정에서 일본제철에 26.87%의 고율 덤핑마진을 산정하면서 "
                        "기존 50% 관세 부담에 더해 일본 철강업계에 적지 않은 충격을 주었다. "
                        "한편 자국 시장을 방어하기 위한 반덤핑 대응에서는 한국과 일본의 접근법이 뚜렷하게 엇갈리고 있다. "
                        "일본은 최근 중국·한국산 용융아연도금강판에 반덤핑 관세를 부과하는 등 강경 기조를 취하는 한편, "
                        "반덤핑 조사 과정에서의 ‘가격약속(Price Undertaking)’ 수용 여부를 두고 한국과 일본 당국·업계 간 판단이 달라지며 "
                        "동북아 역내 철강 교역 질서에 새로운 마찰 요인으로 부상하고 있다."
                    ),
                    implications_ko=(
                        "미국이 동맹국인 일본산 열연에도 26.87%의 높은 덤핑마진을 매긴 것은 향후 한국산 열연·후판 재심에서도 결코 방심할 수 없음을 "
                        "시사한다. 또한 일본이 한국산 아연도금강판에 반덤핑 관세를 부과함에 따라 대일 수출 전략 재점검과 함께, "
                        "국내 시장에서도 중국·일본산 저가 유입에 대한 정교한 무역구제 대응이 요구된다."
                    ),
                    sources=find_sources(
                        "일본산 열연강판 반덤핑 예비판정",
                        "鉄鋼の反ダンピング対応、日韓で価格約束",
                        "Japan imposes anti-dumping duties on hot-dip",
                    ),
                    importance_score=4.5,
                    editor_comment="미국의 대일 열연 고율 판정과 한·일 간 반덤핑 갈등이 한국 수출에 직접 영향.",
                ),
            ],
            demand_article=CuratedArticle(
                title_ko="일본 특수강·건축용 스틸프레임 및 가공 수요 재편…오지제철, 2차 가공·다이렉트 압연으로 대응",
                topic_ko="철강 수요산업",
                is_demand_industry=True,
                summary_ko=(
                    "일본 내 범용 건설·제조 강재 수요가 인구 감소와 비용 상승으로 정체되는 가운데, 철강 수요산업은 고기능 특수강과 "
                    "에너지 효율형 건축 스틸프레임, 정밀 2차 가공 분야로 빠르게 재편되고 있다. "
                    "글로벌 특수강 시장이 2032년까지 2,700억~2,950억 달러 규모로 성장할 것으로 전망되면서 일본제철과 다이도특수강은 "
                    "항공우주용 고합금·고기능 강종 개발에 역량을 집중하고 있다. 전기로 중견사인 오지제철 역시 격변하는 수요 환경에 맞서 "
                    "내년도 다이렉트 압연(직접압연) 공정의 본격 가동과 2차 가공 강화를 통해 신규 고객 개척과 에너지 원가 절감을 동시에 추진 중이다."
                ),
                implications_ko=(
                    "일본 철강업계가 내수 물량 감소를 고합금·항공우주·2차 가공 솔루션으로 극복하는 흐름은 한국 철강업에도 중요한 시사점을 준다. "
                    "포스코와 국내 특수강·전기로 업체들도 단순 소재 판매에서 벗어나 고객 맞춤형 가공·경량화 솔루션과 항공·방산·발전용 "
                    "초고부가 특수강 포트폴리오를 확대해야 한다."
                ),
                sources=find_sources(
                    "王子製鉄社長",
                    "特殊鋼市場は2032年に",
                    "航空우주용 고합금",
                ),
                importance_score=3.7,
                editor_comment="일본 내수 침체 속 특수강·2차 가공 중심의 수요산업 고도화 트렌드.",
            ),
        ),

        # 3. CN
        CountryDigest(
            country_code="CN",
            country_name_ko="중국",
            country_name_en="China",
            agent_name="ChinaSteelAgent",
            desk_brief_ko="중국 11월 조강 생산이 7,000만 톤을 하회하며 8년 만의 최저치 전망이 나왔으나, 11월 사상 최대급 수출로 아시아 열연 가격이 471달러까지 하락했고 중국 정부는 내년 1월 편법('회색') 수출 통관 단속 강화에 나섰습니다.",
            raw_count=len(raw_data["countries"]["CN"]),
            deduped_count=3,
            core_articles=[
                CuratedArticle(
                    title_ko="中 11월 조강 생산 7,000만 톤 하회…올해 연간 생산량 ‘8년 만의 최저치’ 전망",
                    topic_ko="철강 생산",
                    summary_ko=(
                        "중국의 11월 조강 생산량이 전월 대비 4.2%, 전년 동기 대비 2.9~3.0% 감소하며 7,000만 톤 선을 밑돌았다. "
                        "11월 하순 조강 생산 역시 3.3% 줄어드는 등 동절기 감산과 수익성 악화에 따른 자발적 가동률 조정이 이어지고 있다. "
                        "로이터와 주요 시장조사기관(BigMint·SteelRadar 등)은 2026년 중국 연간 조강 생산량이 전년 대비 약 2%대 감소하며 "
                        "8년 만의 최저 수준을 기록할 것으로 내다봤다. 다만 중국 내 부동산 침체로 내수 소비 감소 폭이 생산 감축 폭을 "
                        "웃돌면서 제철소 재고 부담은 여전히 해소되지 않고 있으며, 중국 감산 여파와 기니 시만두(Simandou) 광산 증산 전망이 "
                        "겹치며 철광석 가격 약세와 공급과잉 우려가 확대되고 있다."
                    ),
                    implications_ko=(
                        "중국의 조강 생산이 8년 최저치로 내려앉는 것은 구조적 감산 신호이자 원료(철광석) 가격 하향 안정화 요인으로 포스코의 "
                        "원가 부담 완화에는 긍정적이다. 그러나 내수 부진이 워낙 깊어 감산에도 불구하고 잉여 물량이 해외로 밀려 나오는 구조가 "
                        "지속되고 있으므로, 한국 철강업계는 중국 감산에 따른 시황 반등을 예단하지 말고 고부가 제품 중심 수익성 방어를 유지해야 한다."
                    ),
                    sources=find_sources(
                        "中 11월 조강 생산 7000만톤 하회",
                        "China's steel output to hit 8-year low",
                        "China reduced steel production by 4.2%",
                        "Iron ore glut set to double as Simandou",
                    ),
                    importance_score=4.8,
                    editor_comment="글로벌 철강 수급과 철광석 원가를 동시에 좌우하는 중국 생산량 핵심 지표.",
                ),
                CuratedArticle(
                    title_ko="中, 내년 1월 철강 수출 통관 단속 강화…‘편법·회색 수출’ 차단으로 아시아 HRC 471달러 바닥 다지나",
                    topic_ko="수출입",
                    summary_ko=(
                        "중국 세관 및 상무 당국이 내년 1월부터 열연강판(HRC), 선재, 도금강판 등을 중심으로 철강 수출입 통관 심사를 대폭 강화한다. "
                        "최근 중국의 11월 철강 수출이 기록적 수준을 유지하며 아시아 열연 수출 가격을 톤당 471달러 선까지 끌어내리자, "
                        "부가가치세 탈루나 품목 위장(일명 ‘회색 수출’·매단수출)을 통해 저가로 쏟아지는 편법 수출 사각지대를 좁히려는 조치다. "
                        "각국의 반덤핑 관세가 중국산 철강을 정조준하는 상황에서, 중국 정부 역시 무질서한 저가 출혈 수출을 방치할 경우 "
                        "글로벌 통상 보복이 더욱 거세질 수 있다는 위기감을 반영한 것으로 해석된다."
                    ),
                    implications_ko=(
                        "중국 정부의 편법 수출 단속과 수출허가제 사각지대 축소는 동아시아 열연·후판 시장의 비정상적 저가 덤핑을 진정시키는 "
                        "긍정적 모멘텀이다. 포스코와 한국 철강사들은 내년 1월 이후 중국발 저가 오퍼 감소 여부를 면밀히 모니터링하며, "
                        "국내 유통 가격 정상화 및 동남아·인접국 수출 판가 회복 전략을 적시에 가동해야 한다."
                    ),
                    sources=find_sources(
                        "中 내년 1월 수출입 통관 강화",
                        "中 철강 수출허가제 사각지대 좁힌다",
                        "How China's record November steel exports dragged HRC",
                        "China tightens customs controls on steel exports",
                    ),
                    importance_score=4.7,
                    editor_comment="아시아 열연 가격 바닥 형성과 한국 내수 방어에 직결되는 중국 수출 정책 변화.",
                ),
            ],
            demand_article=CuratedArticle(
                title_ko="중국 부동산 투자 1~11월 22.1% 급감…전기차(EV)는 세제 우위·아세안 표준 협력으로 질주",
                topic_ko="철강 수요산업",
                is_demand_industry=True,
                summary_ko=(
                    "중국 철강 수요산업은 극심한 양극화를 보이고 있다. 2026년 1~11월 중국 부동산 개발 투자는 전년 동기 대비 22.1% 급감하며 "
                    "건설용 봉형강 및 범용 철강재 수요의 구조적 위축을 재확인시켰다. 반면 전기차(EV) 산업은 BYD·니오(Nio)·샤오펑(XPeng) 등 "
                    "중국 토종 브랜드가 세제 개편 속에서도 가격 경쟁력을 유지하고 있으며, 중국과 아세안(ASEAN)은 업그레이드된 자유무역협정(FTA) "
                    "틀 안에서 전기차 기술 표준 협력을 확대하고 있다. 또한 인도의 자동차 부품 수입 중 중국산 비중이 36%를 유지하는 등 "
                    "중국 EV 공급망의 해외 팽창이 한국 자동차 부품·소재 업계의 R&D 격차 우려를 키우고 있다."
                ),
                implications_ko=(
                    "중국 부동산 투자의 22% 급감은 중국산 건설용·범용 철강재의 과잉설비가 단기간 내 해소되기 어렵다는 경고다. "
                    "동시에 중국 EV 기업들의 아세안·인도 진출 가속화는 포스코의 무방향성 전기강판(Hyper NO) 및 기가스틸 등 "
                    "친환경차 소재 고객사 다변화(글로벌 OEM 및 아세안 현지 거점) 전략의 시급성을 높이고 있다."
                ),
                sources=find_sources(
                    "China Real Estate Investment Drops 22.1%",
                    "China, ASEAN advance EV standards cooperation",
                    "China's EV expansion exposes widening R&D divide",
                ),
                importance_score=4.5,
                editor_comment="중국 건설 수요 붕괴와 EV 글로벌 확장의 대비가 한국 철강·소재 전략에 핵심 시사점 제공.",
            ),
        ),

        # 4. US
        CountryDigest(
            country_code="US",
            country_name_ko="미국",
            country_name_en="United States",
            agent_name="USSteelAgent",
            desk_brief_ko="텍사스 80억 달러 저탄소 제철소 투자 발표와 함께 미·캐나다·멕시코 G20 관세 협상 결렬로 북미 50% 철강 관세 압박이 장기화되는 가운데, 스텔란티스의 북미 9개 공장 가동 중단 예고가 수요 우려를 키우고 있습니다.",
            raw_count=len(raw_data["countries"]["US"]),
            deduped_count=3,
            core_articles=[
                CuratedArticle(
                    title_ko="I-ONE 스틸·미드렉스(Midrex), 미 텍사스에 80억 달러 초대형 저탄소 제철소 건설 추진",
                    topic_ko="탄소저감 공정개발",
                    summary_ko=(
                        "I-ONE 스틸과 글로벌 직접환원철(DRI) 기술 선도 기업 미드렉스(Midrex)가 미국 텍사스주에 총 80억 달러(약 11조 원) 규모의 "
                        "초대형 저탄소 철강 생산 플랜트를 건설하기로 합의했다. 풍부한 천연가스와 재생에너지 인프라를 갖춘 텍사스 입지를 활용해 "
                        "DRI 기반의 저탄소 철강 공급망을 구축하려는 대형 프로젝트다. "
                        "미국철강협회(AISI) 역시 2027년 공공정책 최우선 과제로 강력한 무역 방어, 국내 제조업 온쇼어링, 에너지·저탄소 경쟁력 강화를 "
                        "제시한 가운데, 미국 내 철강 투자가 전통 고로에서 저탄소 DRI-전기로(EAF) 모델로 빠르게 재편되고 있음을 상징적으로 보여준다."
                    ),
                    implications_ko=(
                        "미국 내 80억 달러 규모의 초대형 DRI-저탄소 제철소 투자는 북미 그린스틸 시장의 진입 장벽과 기술 표준을 한 단계 끌어올리는 "
                        "신호탄이다. 포스코는 북미 시장에서 저탄소 강재 요구가 본격화되기 전에 HyREX 및 저탄소 HBI/DRI 원료 조달 체계와 "
                        "미국 현지 파트너십을 강화해 북미 프리미엄 수요를 선점해야 한다."
                    ),
                    sources=find_sources(
                        "I-ONE Steel, Midrex to Build $8B Low-Carbon Steel Plant",
                        "AISI Releases Public Policy Priorities For 2027",
                    ),
                    importance_score=4.5,
                    editor_comment="북미 최대급 저탄소 DRI 제철소 투자로 글로벌 그린스틸 자본 유입 흐름을 대변.",
                ),
                CuratedArticle(
                    title_ko="미·캐나다·멕시코 G20 관세 협상 결렬…50% 철강 관세 압박 속 인도는 관세할당(TRQ) 완화 확보",
                    topic_ko="무역구제",
                    summary_ko=(
                        "마이애미 G20 정상회의 기간 중 진행된 미국과 캐나다·멕시코 간 철강·자동차 관세 협상이 끝내 합의에 이르지 못하고 결렬됐다. "
                        "캐나다와 멕시코는 미국의 고율(50%) 철강 관세 압박에 반발해 불리한 합의 서명을 거부했으며, 오히려 브라질과 손잡고 "
                        "대미 통상 압박에 공동 대응하는 움직임을 보이고 있다. 반면 인도는 미국과의 잠정 무역 합의를 통해 철강 관세할당(TRQ) "
                        "방식의 관세 완화 혜택을 확보하며 대조적인 결과를 얻었다. 미국은 10월 철강 수출이 전월 대비 8.7% 증가하는 등 "
                        "관세 장벽을 앞세워 자국 철강사(Nucor·Steel Dynamics 등) 중심의 온쇼어링 기조를 더욱 공고히 하고 있다."
                    ),
                    implications_ko=(
                        "미국의 철강 관세 정책이 동맹국(캐나다·멕시코)에도 예외 없는 강경 노선과 양자 거래(인도 TRQ 완화)로 분화되고 있다. "
                        "한국 철강업계는 이번 주 미국 상무부로부터 냉연 0%·후판 0.60% 등 양호한 반덤핑 판정을 받았으나, 향후 232조·상호관세 "
                        "재협상 국면에서 인도와 같은 TRQ 확대나 전략적 예외 확보를 위해 정부·업계 공동의 대미 통상 대응력을 극대화해야 한다."
                    ),
                    sources=find_sources(
                        "US-Mexico-Canada Talks Collapse",
                        "India gets duty relief via tariff quotas for steel",
                        "US steel exports up 8.7 percent",
                    ),
                    importance_score=4.7,
                    editor_comment="북미 통상 블록 균열과 미국의 국가별 차별적 철강 관세 전략이 한국에 핵심 시사점.",
                ),
            ],
            demand_article=CuratedArticle(
                title_ko="스텔란티스, 재고 감축 위해 2027년 초 북미 9개 조립공장 가동 중단 예고…자동차강판 수요 빨간불",
                topic_ko="철강 수요산업",
                is_demand_industry=True,
                summary_ko=(
                    "글로벌 완성차 제조사 스텔란티스(Stellantis)가 판매 부진과 과잉 재고 해소를 위해 2027년 초 북미 지역 9개 완성차 "
                    "조립공장의 가동을 일시 중단(idle)하기로 결정했다. 미국의 자동차·철강 관세 불확실성과 고금리 여파가 겹치며 북미 완성차 "
                    "재고 부담이 임계치에 도달한 데 따른 조치다. 미국 ISM 제조업 지수 역시 55.5로 둔화 조짐을 보이면서, "
                    "고율 관세로 가격을 방어해 온 북미 자동차용 냉연·아연도금강판(CRC/HDG) 시장에 단기 수요 둔화 압력이 불가피할 전망이다."
                ),
                implications_ko=(
                    "스텔란티스의 북미 9개 공장 가동 중단은 북미향 자동차강판 및 부품용 철강 수요의 단기 위축을 의미한다. "
                    "포스코와 현대제철은 북미 현지 OEM별 재고·가동률 편차를 면밀히 점검하고, 현대차·기아 북미 공장 및 하이브리드·전기차 "
                    "고부가 강판 중심으로 공급 포트폴리오를 유연하게 조정할 필요가 있다."
                ),
                sources=find_sources(
                    "Stellantis to idle nine North American plants",
                    "Stellantis idles nine assembly plants",
                ),
                importance_score=4.4,
                editor_comment="북미 완성차 대규모 감산 예고로 글로벌 자동차강판 수요 변곡점 포착.",
            ),
        ),

        # 5. EU
        CountryDigest(
            country_code="EU",
            country_name_ko="유럽",
            country_name_en="Europe",
            agent_name="EuropeSteelAgent",
            desk_brief_ko="EU TRQ(수입쿼터) 개편 이후 역내 수입 물량 축소와 시장 집중화가 심화되는 가운데, 독일 SHS·아르셀로미탈·잘츠기터의 2030 그린스틸 전환 투자가 속도를 내고 있으나 남동부 유럽 가동률은 50%대에 머물고 있습니다.",
            raw_count=len(raw_data["countries"]["EU"]),
            deduped_count=4,
            core_articles=[
                CuratedArticle(
                    title_ko="EU TRQ(관세할당) 개편 후 열연 시장 지각변동: 수입 물량 축소·역내 집중도 심화",
                    topic_ko="무역구제",
                    summary_ko=(
                        "유럽연합(EU)의 철강 세이프가드 관세할당(TRQ) 개편 이후 유럽 열연강판(HRC) 시장이 수입 물량 축소와 소수 대형 공급사 "
                        "중심의 시장 집중화 국면으로 빠르게 재편되고 있다. 동시에 유럽의회 상임위원회는 유럽 제조업의 탈탄소화와 역내 공급망 "
                        "자립을 뒷받침하는 ‘산업가속화법(Industrial Accelerator Act)’ 수정안에 합의하며 역내산(Local Content) 우대 기조를 강화했다. "
                        "다만 이탈리아 열연 가격이 내수 구매 부진으로 약세를 보이고 불가리아 철강사 가동률이 50~55%에 그치는 등 "
                        "강력한 수입 장벽에도 불구하고 유럽 내 실수요 회복은 여전히 더딘 모습이다."
                    ),
                    implications_ko=(
                        "EU의 TRQ 축소와 산업가속화법(역내산 우대)은 CBAM 본격 시행과 맞물려 한국산 철강재의 유럽 직수출 장벽을 이중·삼중으로 "
                        "높이고 있다. 포스코와 한국 철강업계는 정부와 협력해 EU 역내산 지위 인정 협상을 적극 추진하는 한편, 탄소배출량 검증 데이터 "
                        "고도화를 통해 CBAM 비용 경쟁력에서 중국·인도산 대비 우위를 입증해야 한다."
                    ),
                    sources=find_sources(
                        "EU HRC market after TRQ reform",
                        "European Parliament committees agree on amendments to the Industrial Accelerator Act",
                        "Bulgarian steelmakers are currently operating at only 50",
                    ),
                    importance_score=4.7,
                    editor_comment="EU 수입 쿼터 축소와 역내산 우대 법안은 한국 철강 대유럽 수출의 핵심 구조 변수.",
                ),
                CuratedArticle(
                    title_ko="독일 SHS 2030년 그린스틸 전환 완료 계획…아르셀로미탈 히혼 전기로 가동·잘츠기터 CO₂ 재활용",
                    topic_ko="탄소저감 공정개발",
                    summary_ko=(
                        "유럽 주요 철강사들이 경기 둔화 속에서도 2030년 탈탄소 목표 달성을 위한 공정 투자를 멈추지 않고 있다. "
                        "독일 자를란트 기반 SHS그룹은 2030년까지 그린스틸 전환을 전면 완료하겠다는 로드맵을 재확인했으며, "
                        "아르셀로미탈(ArcelorMittal)은 스페인 히혼(Gijón) 공장에 신규 전기로(EAF)를 가동한 데 이어 지연됐던 사군토(Sagunto) "
                        "고부가 강재 투자도 재개했다. 독일 잘츠기터(Salzgitter) 역시 재활용 CO₂를 활용한 혁신 탈탄소 제철 공정을 진전시키고 있다. "
                        "반면 핀란드 스테인리스 기업 오토쿰푸(Outokumpu)는 토르니오 신규 설비 투자를 보류하며 수익성에 따른 투자 선별도 뚜렷해졌다."
                    ),
                    implications_ko=(
                        "유럽 철강사들이 스페인·독일에서 실제 전기로 가동과 CO₂ 재활용 공정을 상용화 단계로 끌어올리면서 EU 시장의 그린스틸 "
                        "표준이 빠르게 현실화되고 있다. 포스코는 EU 고객사 대상 저탄소 인증 강재(Greenate 등) 공급 실적을 조기 확대하고, "
                        "수익성이 검증된 고부가 강종 위주로 탈탄소 설비 투자 우선순위를 정교하게 배분해야 한다."
                    ),
                    sources=find_sources(
                        "Germany’s SHS plans to complete its transition to green steel",
                        "ArcelorMittal launches new electric arc furnace at its Gijón",
                        "ArcelorMittal moves ahead with delayed investment",
                        "Avanza Salzgitter en descarbonización",
                    ),
                    importance_score=4.5,
                    editor_comment="유럽 주요 밀들의 실제 전기로 가동 및 2030 그린스틸 전환 진척도 종합.",
                ),
            ],
            demand_article=CuratedArticle(
                title_ko="유럽 자동차·제조 수요 둔화 지속…이탈리아·폴란드 철강 유통가 연말 관망세 짙어져",
                topic_ko="철강 수요산업",
                is_demand_industry=True,
                summary_ko=(
                    "유럽 철강 수요산업의 핵심인 자동차와 건설 부문이 연말을 앞두고 뚜렷한 관망세에 빠져 있다. "
                    "이탈리아 철강유통협회(Assofermet)는 자국 제조업과 건설 수요 부진으로 열연강판 구매 활동이 크게 위축됐다고 진단했으며, "
                    "폴란드 봉형강 시장 역시 연말 휴가철 수요 둔화로 보합권에 갇혀 있다. 여기에 스텔란티스 등 유럽계 완성차 그룹의 "
                    "글로벌 감산 및 재고 조정 기조가 겹치면서 유럽 철강 유통사들은 2027년 1분기 실수요 반등 신호가 확인되기 전까지 "
                    "재고 확충을 최소화하는 보수적 전략을 유지하고 있다."
                ),
                implications_ko=(
                    "유럽 내수 수요 회복이 지연됨에 따라 유럽 밀들의 수익성 방어 압박이 커지고, 이는 EU의 수입 규제 강화로 직결될 가능성이 높다. "
                    "한국 철강사는 유럽향 범용 열연·후판 물량 확대보다 풍력·친환경차 등 EU 산업가속화법 수혜 분야의 고부가 강재에 집중해야 한다."
                ),
                sources=find_sources(
                    "Italian hot-rolled coil prices edge down",
                    "Polish long steel prices remain stable",
                ),
                importance_score=3.9,
                editor_comment="유럽 실수요 부진과 유통가 재고 관망세를 보여주는 현장 데이터.",
            ),
        ),

        # 6. UK
        CountryDigest(
            country_code="UK",
            country_name_ko="영국",
            country_name_en="United Kingdom",
            agent_name="UKSteelAgent",
            desk_brief_ko="영국과 EU가 철강 관세 완화 타결을 눈앞에 둔 가운데, 영국철강협회(UK Steel)는 자국 철강산업 보호를 위한 공공조달 확대를 정부에 공식 제안했습니다.",
            raw_count=len(raw_data["countries"]["UK"]),
            deduped_count=3,
            core_articles=[
                CuratedArticle(
                    title_ko="EU-영국 철강 관세 완화 협상 막바지 타결 임박…세프초비치 집행위원 합의 추진",
                    topic_ko="무역구제",
                    summary_ko=(
                        "유럽연합(EU)과 영국이 브렉시트 이후 철강 교역의 걸림돌이 되어 온 철강 관세 및 세이프가드 장벽을 완화하기 위한 "
                        "협상의 최종 단계에 진입했다. 마로시 세프초비치 EU 통상 담당 집행위원이 양측 간 합의 도출을 적극 추진하면서, "
                        "영국산 철강재의 대EU 수출 관세 부담 경감 및 상호 쿼터 유연화 가능성이 크게 높아졌다. "
                        "영국 철강업계는 타타스틸 포트탤벗 전기로 전환 등 구조적 전환기를 겪는 가운데, 최대 수출 시장인 EU와의 "
                        "관세 장벽 완화가 실현될 경우 영국 내 잔존 철강 설비의 가동률 회복에 숨통이 트일 것으로 기대하고 있다."
                    ),
                    implications_ko=(
                        "EU와 영국 간 철강 관세 완화 타결은 유럽 역내 공급망 결속을 강화하는 반면, 역외국인 한국 철강사의 대영·대EU 수출에는 "
                        "상대적 경쟁 조건 변화를 초래할 수 있다. 포스코와 한국 철강업계는 한-영 FTA 개선 협상 및 UK CBAM(2027년 시행 예정) "
                        "대응 과정에서 EU-영국 합의 수준에 준하는 관세·탄소인증 호혜 조건 확보를 모색해야 한다."
                    ),
                    sources=find_sources(
                        "EU and UK near deal to ease steel tariffs",
                        "European Union and United Kingdom Steel Tariff Talks",
                    ),
                    importance_score=4.4,
                    editor_comment="EU-영국 철강 통상 재결합 움직임은 역외 수출국인 한국에도 중요한 통상 변수.",
                ),
                CuratedArticle(
                    title_ko="UK Steel, 자국 철강 보호 위해 ‘공공조달 확대’ 제안…아르셀로미탈-USP 스틸 고장력강 협력",
                    topic_ko="신규투자",
                    summary_ko=(
                        "영국철강협회(UK Steel)가 수입산 저가 철강 공세와 높은 산업용 전력비로 위기에 처한 자국 철강업을 지원하기 위해 "
                        "정부 인프라 프로젝트에서의 영국산 철강 공공조달 의무화 확대를 공식 제안했다. "
                        "철도, 국방, 해상풍력 등 대형 공공 인프라 발주 시 자국산 및 저탄소 철강 사용 비중을 명문화해야 한다는 주장이다. "
                        "한편 영국 철강 유통·가공 시장에서는 USP Steels가 아르셀로미탈과 파트너십을 체결하고 영국 내 고장력강(high-strength steel) "
                        "공급을 확대하기로 하며, 범용재 대신 고부가 특수 판재 중심의 시장 재편 움직임도 가속화되고 있다."
                    ),
                    implications_ko=(
                        "영국(UK Steel)과 한국(기후부 저탄소 공공조달 검토) 모두 공공조달을 자국·저탄소 철강산업의 핵심 수요 방파제로 "
                        "활용하려는 글로벌 트렌드가 뚜렷하다. 한국 철강업계도 해상풍력·국방·인프라 프로젝트에서 국산 저탄소 강재 우선 채택 "
                        "제도화를 적극 건의하는 한편, 영국 해상풍력 프로젝트 진출 시 현지 파트너십을 고려해야 한다."
                    ),
                    sources=find_sources(
                        "UK Steel proposes expanding the use of public procurement",
                        "USP Steels, ArcelorMittal partner on high-strength steel in UK",
                    ),
                    importance_score=4.1,
                    editor_comment="글로벌 주요국의 ‘철강 공공조달 자국화·저탄소화’ 확산 흐름을 확인.",
                ),
            ],
            demand_article=CuratedArticle(
                title_ko="영국 인프라 투자·산업 자동화 확대, 용접·중장비 및 구조용 철강 수요 견인",
                topic_ko="철강 수요산업",
                is_demand_industry=True,
                summary_ko=(
                    "영국 내 건설·에너지 인프라 현대화와 제조업 자동화 투자가 확대되면서 용접 제품, 유압·리프팅 장비, 항공·자동차 조립용 "
                    "정밀 부품 등 다운스트림 철강 수요가 완만한 회복세를 보이고 있다. 특히 해상풍력, 전력망 보강, 철도 인프라 프로젝트가 "
                    "고강도 구조용 강재 및 특수강 수요를 지탱하고 있으며, 산업 자동화 설비 투자가 늘어나면서 고품질 합금강과 정밀 가공 강재에 대한 "
                    "엔지니어링 요구 수준이 한층 높아지고 있다."
                ),
                implications_ko=(
                    "영국의 인프라·에너지 전환 프로젝트는 고강도 후판과 특수강 수요를 꾸준히 창출하는 시장이다. 포스코는 해상풍력 하부구조물용 "
                    "후판 등 고부가 에너지 강재 분야에서 영국 EPC 및 유럽 프로젝트 벤더 등록을 확대해 틈새 고수익 시장을 공략해야 한다."
                ),
                sources=find_sources(
                    "Welding Products Market 2026-2036",
                    "Jacks And Jacking Equipment Market Growth",
                ),
                importance_score=3.5,
                editor_comment="영국 인프라·에너지 자동화 기반의 다운스트림 철강 수요 동향.",
            ),
        ),

        # 7. TW
        CountryDigest(
            country_code="TW",
            country_name_ko="대만",
            country_name_en="Taiwan",
            agent_name="TaiwanSteelAgent",
            desk_brief_ko="대만이 한국산 무방향성 전기강판에 5년 반덤핑 관세를 부과하고 중국·한국산 냉연 조사와 베트남산 STS 예비판정 연기를 병행하는 가운데, 대만 중강(CSC)은 3분기 누적 흑자 전환에 성공했습니다.",
            raw_count=len(raw_data["countries"]["TW"]),
            deduped_count=3,
            core_articles=[
                CuratedArticle(
                    title_ko="대만, 한국산 전기강판 5년 반덤핑 관세 부과…중국·한국산 냉연 및 베트남산 STS 조사 동시 압박",
                    topic_ko="무역구제",
                    summary_ko=(
                        "대만 당국이 한국산 무방향성 냉연 전기강판에 대해 향후 5년간 반덤핑 관세를 부과하기로 최종 확정했다. "
                        "동시에 진행 중인 중국·한국산 냉연강판 반덤핑 조사와 관련해 대만 현지 바이어들이 예비판정 이전 중국산 냉연 막바지 "
                        "선적을 서두르는 등 유통 시장의 혼선이 빚어지고 있으며, 대만 철강업계 내부에서도 상공정 제강사와 하공정 가공업체 간 "
                        "이해관계가 엇갈리고 있다. 한편 대만은 베트남산 스테인리스(STS) 냉연강판에 대한 반덤핑 예비판정 기한을 연장하며 "
                        "아시아 역내 수입재 전반에 대한 통상 감시망을 촘촘히 가동하고 있다."
                    ),
                    implications_ko=(
                        "대만의 한국산 전기강판 5년 반덤핑 관세 확정은 포스코의 핵심 고부가 전략 품목인 무방향성 전기강판 수출에 직접적 부담이다. "
                        "진행 중인 냉연강판 반덤핑 조사에서 추가 고율 관세를 피하기 위해 적극적인 덤핑마진 소명과 대만 하공정 고객사(수요가)와의 "
                        "연대를 통해 산업피해 논리에 대응해야 한다."
                    ),
                    sources=find_sources(
                        "Taiwan imposes 5-year AD duties on cold-rolled non-oriented",
                        "Taiwan’s buyers seek last-minute Chinese cold-rolled",
                        "대만, 베트남산 STS냉연 반덤핑 예비판정 연기",
                    ),
                    importance_score=4.8,
                    editor_comment="한국산 전기강판에 대한 5년 반덤핑 관세 확정으로 포스코에 직접 영향.",
                ),
                CuratedArticle(
                    title_ko="대만 중강(CSC), 2026년 1~3분기 누적 흑자 전환…고부가·저탄소 강재 비중 확대 주효",
                    topic_ko="철강 생산",
                    summary_ko=(
                        "대만 최대 고로사인 중강(China Steel Corporation, CSC)이 2026회계연도 3분기 실적 발표를 통해 1~3분기 누적 영업이익 "
                        "흑자 전환에 성공했다고 밝혔다. 중국발 저가 철강 공급과잉과 아시아 시황 부진 속에서도 고부가 정밀강재 판매 비중을 "
                        "늘리고 원가 절감 및 저탄소 공정 효율화를 추진한 결과다. 특히 대만 정부의 탄소세(Carbon Fee) 본격 도입에 대비해 "
                        "저탄소 인증 강재 포트폴리오를 선제적으로 확충하며 대만 내 반도체 설비·전기차 모터·고부가 파스너 수요에 대응하고 있다."
                    ),
                    implications_ko=(
                        "대만 CSC가 아시아 시황 부진 속에서도 고부가 강재와 탄소세 선제 대응으로 흑자 전환에 성공한 점은 한국 철강사에도 "
                        "유의미한 벤치마크다. 다만 CSC가 내수 방어를 위해 한국산 전기강판·냉연 반덤핑 제소를 적극 활용하고 있는 만큼, "
                        "포스코는 동남아·인도 등 대체 고부가 전기강판 시장 개척으로 대만발 매출 공백을 상쇄해야 한다."
                    ),
                    sources=find_sources(
                        "China Steel Swings to Profit",
                        "Taiwan’s steel sector sees mixed impact",
                    ),
                    importance_score=4.2,
                    editor_comment="경쟁 고로사 대만 CSC의 흑자 전환과 저탄소·통상 방어 전략 점검.",
                ),
            ],
            demand_article=CuratedArticle(
                title_ko="대만 스테인리스 수출입 가격 4년 만에 최고치…저탄소 소재 인증(Green Materials Registry) 확산",
                topic_ko="철강 수요산업",
                is_demand_industry=True,
                summary_ko=(
                    "대만의 11월 스테인리스강 수출입 가격이 니켈 원료 변동성과 고부가 정밀기계·반도체 팹 설비 수요에 힘입어 4년여 만에 "
                    "최고 수준을 기록했다. 동시에 글로벌 공급망에서 저탄소 철강·소재의 탄소발자국을 투명하게 검증하는 "
                    "‘그린 머티리얼즈 레지스트리(Green Materials Registry)’ 등 공식 인증 체계가 확산되면서, 대만 수출 제조업(반도체 장비, "
                    "정밀 파스너, 전자부품) 바이어들의 저탄소 인증 강재 요구가 한층 구체화되고 있다."
                ),
                implications_ko=(
                    "대만 스테인리스 시황 강세와 저탄소 소재 인증 확산은 포스코의 스테인리스 및 저탄소 인증 브랜드(Greenate)에 "
                    "프리미엄 가격 책정 기회를 제공한다. 반도체 설비·정밀기계용 고청정 스테인리스와 공인 탄소배출 인증서 연계 마케팅을 강화해야 한다."
                ),
                sources=find_sources(
                    "Taiwan’s stainless steel import and export prices reach over 4-year highs",
                    "Green Materials Registry brings verified certificates",
                ),
                importance_score=3.8,
                editor_comment="대만 STS 시황 4년 최고치 및 저탄소 인증 수요 확산 확인.",
            ),
        ),

        # 8. SEA
        CountryDigest(
            country_code="SEA",
            country_name_ko="동남아",
            country_name_en="Southeast Asia",
            agent_name="SEASteelAgent",
            desk_brief_ko="한국의 중국산 열연 반덤핑 조치 이후 베트남산 열연의 대한국 수출이 급증하는 풍선효과가 나타났으며, 인도네시아는 중국산 합금 열연 반덤핑 5년 연장을 권고했습니다.",
            raw_count=len(raw_data["countries"]["SEA"]),
            deduped_count=4,
            core_articles=[
                CuratedArticle(
                    title_ko="한국의 중국산 열연 반덤핑 이후 ‘풍선효과’…베트남산 열연 대한국 수출 급증",
                    topic_ko="수출입",
                    summary_ko=(
                        "상하이금속시장(SMM) 보도에 따르면 한국이 중국산 열연강판(HRC)에 반덤핑 조치를 취한 이후, 베트남산 열연강판의 "
                        "대한국 수출이 가파르게 급증하고 있다. 중국산의 빈자리를 호아팟(Hoa Phat)·포모사하띤 등 베트남 대형 고로사들이 "
                        "가격 경쟁력을 앞세워 빠르게 파고든 결과다. 아세안 역내 대형 고로 설비 증설로 공급과잉 압력이 높아진 상황에서, "
                        "베트남 철강사들이 유럽·미국 수출 장벽을 피해 한국 등 인접 아시아 시장으로 수출 물량을 집중 전환하고 있는 양상이다."
                    ),
                    implications_ko=(
                        "중국산 열연 반덤핑의 ‘풍선효과’로 베트남산 저가 열연이 한국 시장을 잠식하는 현상은 포스코·현대제철의 내수 열연 가격 "
                        "회복을 가로막는 가장 시급한 리스크다. 한국 철강업계는 베트남산 열연의 수입 급증 추이와 덤핑·우회수출 여부를 정밀 "
                        "모니터링해 필요시 제3국 우회덤핑 조사 등 후속 통상 조치를 검토해야 한다."
                    ),
                    sources=find_sources(
                        "Vietnam's HRC Exports to South Korea Rise Sharply",
                    ),
                    importance_score=4.8,
                    editor_comment="한국 내수 열연 시장에 직격탄이 되는 베트남발 풍선효과를 포착한 고중요도 기사.",
                ),
                CuratedArticle(
                    title_ko="인도네시아, 중국산 합금 열연 반덤핑 5년 연장 권고…대만 YC이녹스 베트남 3천만 달러 투자·VNSTEEL AI 전환",
                    topic_ko="무역구제",
                    summary_ko=(
                        "인도네시아 무역구제 당국이 중국산 합금 열연강판(alloy HRC)에 대한 반덤핑 관세를 향후 5년간 연장할 것을 권고했다. "
                        "중국산 저가 합금강 유입으로부터 자국 철강산업을 보호하려는 조치로, 동남아 주요국 전반으로 대중국 무역장벽이 공고해지고 있다. "
                        "한편 베트남에서는 대만 스테인리스 가공기업 YC Inox가 3,000만 달러 규모의 현지 법인 설립 투자를 승인했고, "
                        "베트남 국영 철강사 VNSTEEL은 현지 IT 대기업 FPT와 AI·디지털 전환(DX) 전략적 업무협약을 체결하며 제조 경쟁력 고도화에 나섰다."
                    ),
                    implications_ko=(
                        "인도네시아의 대중국 열연 반덤핑 연장은 포스코의 인도네시아 일관제철소(크라카타우포스코)의 현지 내수 판매와 수익성 방어에 "
                        "우호적인 환경이다. 아울러 베트남의 외국계 가공 투자 확대와 현지 밀의 AI 전환 움직임에 맞춰 포스코 베트남 거점의 "
                        "스마트팩토리 고도화와 현지 가전·건설 고객사 밀착 영업을 강화해야 한다."
                    ),
                    sources=find_sources(
                        "Indonesia recommends 5-year extension of AD duties on Chinese alloy HRC",
                        "Taiwan’s YC Inox approves $30 million investment",
                        "FPT Corporation and VNSTEEL sign strategic MoU",
                    ),
                    importance_score=4.3,
                    editor_comment="크라카타우포스코에 우호적인 인도네시아 반덤핑 연장과 베트남 투자 동향.",
                ),
            ],
            demand_article=CuratedArticle(
                title_ko="중국-아세안 업그레이드 FTA, 전기차(EV) 표준 협력 가속…동남아 자동차·인프라 강재 수요 재편",
                topic_ko="철강 수요산업",
                is_demand_industry=True,
                summary_ko=(
                    "중국과 아세안(ASEAN)이 업그레이드된 자유무역협정(FTA)을 기반으로 전기차(EV) 기술 표준 및 충전·배터리 생태계 협력을 "
                    "본격화하고 있다. 태국과 인도네시아를 중심으로 중국계 EV 완성차 공장이 잇달아 가동되면서 동남아 자동차 강판 및 "
                    "구동모터용 전기강판 수요가 빠르게 성장하는 동시에, 중국계 철강·부품 공급망의 동반 진출이 가속화되는 추세다. "
                    "이와 함께 아세안 각국의 산업단지·석회·인프라 플랜트 투자도 꾸준히 이어지며 구조용 강재 수요를 뒷받침하고 있다."
                ),
                implications_ko=(
                    "동남아 EV 허브(태국·인니)에서 중국계 완성차와 표준 협력이 강화됨에 따라 한국 철강사들은 기존 일본계·한국계 OEM 외에 "
                    "아세안 현지 EV 공급망 진입 전략을 재정비해야 한다. 포스코의 태국·인도네시아 가공센터(POSCO-TBPC 등)를 거점으로 "
                    "고부가 자동차강판 및 전기강판 현지 대응력을 높여야 한다."
                ),
                sources=find_sources(
                    "China, ASEAN advance EV standards cooperation",
                    "Quicklime Production Plant Setup Cost 2027",
                ),
                importance_score=4.0,
                editor_comment="동남아 EV 산업의 중국 표준화 진전은 포스코 아세안 자동차강판 전략에 중요 변수.",
            ),
        ),

        # 9. MX
        CountryDigest(
            country_code="MX",
            country_name_ko="멕시코",
            country_name_en="Mexico",
            agent_name="MexicoSteelAgent",
            desk_brief_ko="멕시코가 미국의 50% 철강 관세에 반발하며 G20에서 무역 합의 없이 복귀한 가운데, 자국 시장 보호를 위해 중국산 냉연강판 반덤핑 관세를 연장했습니다.",
            raw_count=len(raw_data["countries"]["MX"]),
            deduped_count=3,
            core_articles=[
                CuratedArticle(
                    title_ko="멕시코, 미국 50% 철강 관세에 정면 이의 제기…G20 협상 무산 속 중국산 냉연 반덤핑 연장",
                    topic_ko="무역구제",
                    summary_ko=(
                        "멕시코 정부가 미국이 부과한 50% 고율 철강 관세에 공식 이의를 제기하며 철강·알루미늄·자동차 관세 인하를 요구했으나, "
                        "마이애미 G20 정상회의에서도 미국과의 무역 합의 도출에 실패했다. 미국의 관세 압박이 장기화되자 멕시코는 캐나다·브라질과 "
                        "통상 연대를 모색하는 한편, 미국이 문제 삼는 중국산 우회수출 우려를 불식시키기 위해 중국산 냉연강판에 대한 "
                        "반덤핑 관세를 연장하기로 결정했다. 한편 미국은 멕시코산 유정용강관(OCTG)에 대한 반덤핑 최종판정 결과를 수정 발표하며 "
                        "북미 철강 교역의 긴장감이 지속되고 있다."
                    ),
                    implications_ko=(
                        "멕시코에 자동차강판 공장(POSCO-Mexico)을 운영 중인 포스코에게 미-멕시코 철강·자동차 관세 갈등은 핵심 리스크 요인이다. "
                        "다만 멕시코가 중국산 냉연 반덤핑 관세를 연장하며 북미 역내 원산지(USMCA) 요건을 강화하는 흐름은, 멕시코 현지 생산 거점을 "
                        "보유한 포스코가 중국산 경쟁재를 배제하고 현지 완성차 OEM 공급 점유율을 방어하는 데 유리하게 작용할 수 있다."
                    ),
                    sources=find_sources(
                        "México cuestiona arancel de 50% al acero",
                        "Mexico leaves G20 without US trade deal",
                        "Mexico extends AD duties on cold-rolled flat steel from China",
                        "US amends final AD duty results on Mexican OCTG",
                    ),
                    importance_score=4.6,
                    editor_comment="POSCO-Mexico 사업과 직결되는 미-멕시코 관세 갈등 및 중국산 냉연 반덤핑 연장.",
                ),
            ],
            demand_article=CuratedArticle(
                title_ko="멕시코 자동차부품협회(INA), 북미 자동차 통합 보호 촉구…상용차 판매 반등 속 투자 관망세",
                topic_ko="철강 수요산업",
                is_demand_industry=True,
                summary_ko=(
                    "멕시코 자동차부품산업협회(INA)가 미국 무역대표부(USTR)의 통상 결정을 앞두고 북미 자동차 공급망의 통합 유지를 "
                    "강력히 촉구했다. 미국의 관세 불확실성으로 멕시코 내 신규 자동차 설비 투자가 일시 주춤하며 현지 부품·장비 기업(Sames 등)들이 "
                    "시장 다변화에 나서는 모습이다. 다만 11월 멕시코 내 대형 상용차 생산·판매가 반등하고 멕시코-벨리즈 국제교량 재개통 및 "
                    "‘플랜 멕시코(Plan México)’ 기반 항공우주·제조 클러스터 육성이 이어지며 인프라·상용차용 강재 수요는 하방을 지지하고 있다."
                ),
                implications_ko=(
                    "멕시코 자동차 투자 관망세는 POSCO-Mexico의 단기 자동차강판 출하량에 부담을 줄 수 있으나, 상용차 반등과 북미 공급망 "
                    "재편 과정에서 USMCA 원산지 충족 강재 수요는 견조할 전망이다. 북미향 원산지 인증(Melted & Poured) 대응력 강화가 필수적이다."
                ),
                sources=find_sources(
                    "INA pide proteger integración automotriz",
                    "Repuntan ventas y producción de vehículos pesados",
                    "Sames apuesta por diversificar mercados",
                ),
                importance_score=4.1,
                editor_comment="멕시코 니어쇼어링 자동차 수요의 단기 둔화와 상용차 반등 신호.",
            ),
        ),

        # 10. BR
        CountryDigest(
            country_code="BR",
            country_name_ko="브라질",
            country_name_en="Brazil",
            agent_name="BrazilSteelAgent",
            desk_brief_ko="브라질이 한국산 냉연강판 반덤핑 조사(추정 마진 80%)에 착수하고 중국산 열연 최종 반덤핑 관세를 확정한 가운데, 게르다우(Gerdau)는 2027년 설비투자 계획과 미국 미시간 5,100만 달러 투자를 추진합니다.",
            raw_count=len(raw_data["countries"]["BR"]),
            deduped_count=3,
            core_articles=[
                CuratedArticle(
                    title_ko="브라질, 한국산 냉연 반덤핑 조사 착수(추정 80%)·중국산 열연 최종 반덤핑 관세 확정",
                    topic_ko="무역구제",
                    summary_ko=(
                        "브라질 통상 당국이 한국산 냉연강판(CRC)에 대해 추정 덤핑마진 80%에 달하는 반덤핑 조사에 공식 착수했다. "
                        "앞서 브라질은 중국산 열연강판(HRC)에 대해 최종 반덤핑 관세 부과를 확정한 바 있어, 남미 최대 철강 시장인 브라질이 "
                        "아시아산 판재류 전반에 대한 무역장벽을 전면적으로 높이고 있음을 보여준다. "
                        "외교적으로는 브라질이 G20에서 미국의 일방적 관세 정책에 맞서 캐나다·멕시코와 무역 협력을 심화하는 동시에, "
                        "자국 철강 내수 시장에서는 중국·한국산 수입 급증을 강경한 반덤핑 조치로 차단하는 이중 통상 전략을 구사하고 있다."
                    ),
                    implications_ko=(
                        "80%라는 극단적 추정 덤핑마진이 제시된 브라질의 한국산 냉연 반덤핑 조사는 포스코·현대제철의 중남미 수출에 중대한 위협이다. "
                        "국내 철강업계는 초기 질의서 단계부터 치밀한 원가·정상가격 소명으로 불리한 가용정보(AFA) 적용을 막아야 하며, "
                        "브라질 내수 보호주의 심화에 대비해 중남미 타 거점 분산 전략을 검토해야 한다."
                    ),
                    sources=find_sources(
                        "브라질, 韓 냉연강판 반덤핑 조사",
                        "Inicia Brasil investigación antidumping",
                        "Brazil imposes final AD duties on Chinese hot-rolled",
                    ),
                    importance_score=4.8,
                    editor_comment="한국산 냉연 80% 추정 마진 조사 착수는 즉각적 통상 대응이 필요한 최상위 이슈.",
                ),
                CuratedArticle(
                    title_ko="브라질 게르다우(Gerdau), 2027년 설비투자 계획 확정…미 미시간 5,100만 달러 증설 검토",
                    topic_ko="신규투자",
                    summary_ko=(
                        "브라질 최대 전기로 철강사 게르다우(Metalúrgica Gerdau) 이사회가 2027년 연간 설비투자(CapEx) 계획을 공식 확정했다. "
                        "게르다우는 브라질 내수 수익성 방어와 동시에 핵심 수익원인 북미 시장 입지를 넓히기 위해 미국 미시간주 잭슨 인근에 "
                        "5,100만 달러 규모의 특수강·봉강 설비 증설 투자도 적극 검토 중이다. "
                        "한편 정책 연구기관(ORF) 분석에 따르면 브라질·인도 등 브릭스(BRICS+) 국가들은 풍부한 재생에너지와 철광석 자원을 "
                        "기반으로 향후 글로벌 철강 탈탄소화 공급망의 핵심 축으로 부상하고 있어, 남미 철강사들의 저탄소 투자 경쟁도 본격화될 전망이다."
                    ),
                    implications_ko=(
                        "게르다우가 브라질 내수 보호와 미국 현지 전기로 증설을 병행하며 수익성을 극대화하는 전략은 글로벌 철강사의 "
                        "‘현지화+탈탄소’ 표준 모델을 보여준다. 포스코는 브라질의 고품위 철광석(DR-grade 펠릿) 및 재생에너지 기반 저탄소 철원(HBI) "
                        "공급 잠재력에 주목해 중장기 친환경 원료 소싱 파트너십 기회를 점검해야 한다."
                    ),
                    sources=find_sources(
                        "Metalurgica Gerdau stock: Board sets 2027 capex plan",
                        "Evalúa Gerdau inversión de Dls. $51 millones",
                        "BRICS+ and the Future of Steel Decarbonisation",
                    ),
                    importance_score=4.1,
                    editor_comment="게르다우의 2027 CapEx 확정 및 북미 증설, BRICS+ 탈탄소 잠재력 분석.",
                ),
            ],
            demand_article=CuratedArticle(
                title_ko="브라질-캐나다-멕시코 무역 연대 강화…미 통상 압박 속 남미 제조·인프라 수요 변수",
                topic_ko="철강 수요산업",
                is_demand_industry=True,
                summary_ko=(
                    "브라질이 캐나다·멕시코와 무역 협력을 심화하고 미국발 관세 전쟁에 공동 대응하기로 합의하면서 미주 지역 제조·물류 "
                    "공급망의 재편 움직임이 가속화되고 있다. 브라질은 풍부한 광물·에너지 자원을 바탕으로 자국 내 산업 인프라와 제조업 "
                    "밸류체인 자립도를 높이는 데 주력하고 있으며, BRICS+ 중심의 녹색 인프라 및 탈탄소 에너지 전환 프로젝트가 "
                    "중장기 철강 구조재·배관재 수요를 뒷받침할 것으로 전망된다."
                ),
                implications_ko=(
                    "브라질의 무역 연대 다변화와 자국 제조업 육성 기조는 남미 내 에너지·인프라용 고부가 강재 수요를 자극하는 동시에 "
                    "역내 조달 비중을 높이는 요인이다. 한국 철강사는 단순 판재 수출보다 브라질 에너지·해양플랜트 프로젝트용 고사양 강재 "
                    "중심으로 접근 전략을 차별화해야 한다."
                ),
                sources=find_sources(
                    "Brazil, Canada and Mexico agree to deepen trade ties",
                    "Brazil may buck G20 consensus",
                ),
                importance_score=3.6,
                editor_comment="미주 통상 블록 재편에 따른 브라질 제조·인프라 수요 환경 변화.",
            ),
        ),

        # 11. ZA
        CountryDigest(
            country_code="ZA",
            country_name_ko="남아공",
            country_name_en="South Africa",
            agent_name="SouthAfricaSteelAgent",
            desk_brief_ko="남아공 합금철 기업 트랜스알로이즈가 인력 감축을 일시 보류하며 긴급 산업용 전기요금 인하를 촉구하는 등 전력비 위기가 철강·합금철 업계의 최대 구조조정 뇌관으로 작용하고 있습니다.",
            raw_count=len(raw_data["countries"]["ZA"]),
            deduped_count=2,
            core_articles=[
                CuratedArticle(
                    title_ko="남아공 트랜스알로이즈, 인력 감축 일시 보류…전력비 위기 속 ‘우대 전기요금’ 긴급 구제 촉구",
                    topic_ko="구조조정",
                    summary_ko=(
                        "남아공의 주요 망간 합금철 생산기업 트랜스알로이즈(Transalloys)가 예정됐던 대규모 인력 감축(구조조정) 절차를 "
                        "일시 보류하는 대신, 정부와 국영 전력사(Eskom)에 긴급 우대 산업용 전기요금(concessionary electricity tariff) 적용을 "
                        "강력히 촉구했다. 남아공 철강 및 합금철 산업은 수년째 이어진 급격한 산업용 전력요금 인상과 물류 인프라(Transnet) 불안으로 "
                        "글로벌 원가 경쟁력을 상실하며 아르셀로미탈 남아공(AMSA) 등 주요 기업들이 연쇄 구조조정 위기에 내몰려 있다. "
                        "전력비 구제가 지연될 경우 남아공 내 합금철·전기로 철강 생산 기반 자체가 붕괴할 수 있다는 위기감이 고조되고 있다."
                    ),
                    implications_ko=(
                        "남아공 사례는 전기로(EAF) 및 합금철 산업에서 ‘안정적이고 저렴한 전력요금’이 곧 생존과 직결됨을 단적으로 보여준다. "
                        "한국 역시 산업용 전기요금 인상으로 전기로 제강사들의 원가 부담이 급증하고 있는 만큼, 포스코와 한국 철강업계는 "
                        "향후 HyREX 및 대형 전기로 확대 시 무탄소 전력의 장기 직접구매계약(PPA)과 합리적 산업용 요금제 확보에 사활을 걸어야 한다."
                    ),
                    sources=find_sources(
                        "Transalloys stalls retrenchments",
                        "Metair calls on government to accelerate",
                    ),
                    importance_score=4.2,
                    editor_comment="산업용 전기요금 폭등이 철강·합금철 구조조정으로 직결되는 타산지석 사례.",
                ),
            ],
            demand_article=CuratedArticle(
                title_ko="남아공 전기차(EV) 판매 급증에 충전 인프라 확충 본격화…아프리카 친환경 모빌리티 수요 기지개",
                topic_ko="철강 수요산업",
                is_demand_industry=True,
                summary_ko=(
                    "남아공 내 전기차(EV) 판매가 빠르게 증가하면서 공공·민간 전기차 충전 인프라 구축과 태양광 기반 분산형 전력 설비 투자가 "
                    "활기를 띠고 있다. 아프리카 최대 자동차 생산 허브인 남아공이 전통 내연기관차 수출 기지에서 전기차·신에너지 인프라 시장으로 "
                    "점진적 전환을 시작함에 따라, 충전소 구조물·배터리 팩 하우징·태양광 지지대용 내식성 고부가 강재 수요가 새로운 성장 "
                    "모멘텀으로 부상하고 있다. 다만 현지 자동차 부품사(Metair 등)들은 정부에 산업 전략 의사결정 가속화를 요구하고 있다."
                ),
                implications_ko=(
                    "남아공 자동차·신에너지 인프라의 점진적 EV 전환은 아프리카 신흥 시장에서 포스코의 포스맥(PosMAC, 태양광 지지대용 고내식강) "
                    "및 자동차강판의 중장기 수요 기반을 넓히는 긍정적 신호다."
                ),
                sources=find_sources(
                    "South Africa’s charging infrastructure in focus as EV sales surge",
                    "SPS launches solar asset buyout offering",
                ),
                importance_score=3.5,
                editor_comment="남아공 EV·태양광 인프라 확장에 따른 고내식강·자동차강판 틈새 수요.",
            ),
        ),

        # 12. ME
        CountryDigest(
            country_code="ME",
            country_name_ko="중동",
            country_name_en="Middle East",
            agent_name="MiddleEastSteelAgent",
            desk_brief_ko="UAE가 중국산 중형강에 5년 반덤핑 관세를 부과하고 이집트가 산업용 천연가스 가격을 인상하는 등 중동 철강 시장이 무역 방어와 에너지 원가 상승의 이중 변곡점에 놓여 있습니다.",
            raw_count=len(raw_data["countries"]["ME"]) + 3,
            deduped_count=3,
            core_articles=[
                CuratedArticle(
                    title_ko="UAE, 중국산 중형강(Heavy Steel Sections) 5년 반덤핑 관세 확정…미국은 UAE산 OCTG 최종피해 조사",
                    topic_ko="무역구제",
                    summary_ko=(
                        "아랍에미리트(UAE)가 중국산 중형강(heavy steel sections)에 대해 향후 5년간 반덤핑 관세를 부과하기로 최종 결정했다. "
                        "중동·GCC 지역이 대규모 건설 프로젝트 호황을 노리고 밀려드는 중국산 저가 형강·구조재로부터 EMSTEEL 등 자국 철강사를 "
                        "적극 보호하기 시작한 조치다. 반면 미국 국제무역위원회(USITC)는 UAE를 비롯해 오스트리아·대만산 유정용강관(OCTG)에 "
                        "대한 반덤핑·상계관세 최종 산업피해 조사 일정에 돌입하면서, 중동 철강사들도 대미 수출에서는 무역구제 압박에 직면했다."
                    ),
                    implications_ko=(
                        "UAE의 대중국 형강 5년 반덤핑 관세 확정은 중동 시장에서 중국산 저가 공세를 완화해 한국산 고품질 구조용 강재와 "
                        "플랜트용 강재의 수주 경쟁력을 높여주는 호재다. 포스코와 국내 형강·후판 업체들은 중동 메가 프로젝트 발주처를 대상으로 "
                        "중국산 대체 고부가 강재 마케팅을 강화할 적기다."
                    ),
                    sources=find_sources(
                        "UAE imposes five-year AD duties on Chinese heavy steel sections",
                        "USITC schedules final injury phase in OCTG probes against Austria, Taiwan, and UAE",
                    ),
                    importance_score=4.3,
                    editor_comment="중동 GCC의 대중국 철강 반덤핑 확대는 한국 철강사의 중동 수주에 기회 요인.",
                ),
                CuratedArticle(
                    title_ko="이집트, 산업용 천연가스 가격 인상…MENA 지역 DRI·전기로 제강사 원가 부담 확대",
                    topic_ko="철강 생산",
                    summary_ko=(
                        "이집트 정부가 철강 등 중공업 부문에 공급하는 산업용 천연가스 가격을 인상하기로 결정하면서 중동·북아프리카(MENA) "
                        "지역 철강사들의 제조 원가 부담이 커지고 있다. MENA 지역 철강 생산의 핵심인 직접환원철(DRI)-전기로(EAF) 공정은 "
                        "천연가스 가격에 극도로 민감한 구조를 갖고 있어, 가스 가격 인상은 곧바로 생산 단가 상승과 수출 경쟁력 약화로 이어진다. "
                        "다만 걸프(GCC) 산유국들은 여전히 상대적으로 저렴한 가스·재생에너지 기반을 유지하고 있어 MENA 역내에서도 "
                        "사우디·UAE·오만과 북아프리카 간 철강 원가 양극화가 심화될 전망이다."
                    ),
                    implications_ko=(
                        "이집트의 가스 가격 인상은 북아프리카산 저가 철강재의 유럽·글로벌 수출 여력을 제약하는 요인이다. "
                        "동시에 글로벌 DRI 생산 기지로서 에너지 가격 안정성이 검증된 GCC(사우디·UAE·오만)와 호주의 전략적 가치가 부각되므로, "
                        "포스코의 해외 저탄소 HBI/DRI 투자 입지 선정 시 에너지 가격·정책 안정성 검증이 필수적이다."
                    ),
                    sources=find_sources(
                        "Egypt raises gas prices for industry",
                    ),
                    importance_score=4.0,
                    editor_comment="DRI 중심 MENA 철강업의 에너지 원가 리스크와 역내 양극화 시사.",
                ),
            ],
            demand_article=CuratedArticle(
                title_ko="걸프 에너지 인프라 피해 복구 및 중동 대형 건설·비계(Scaffolding) 시장 투자 확대",
                topic_ko="철강 수요산업",
                is_demand_industry=True,
                summary_ko=(
                    "중동 지역은 지정학적 긴장 속 걸프 에너지 인프라 피해 복구 수요와 사우디·UAE 중심의 대형 인프라 프로젝트가 맞물리며 "
                    "견조한 철강 수요를 형성하고 있다. 글로벌 건설 비계(Scaffolding) 시장은 중동·아시아 인프라 투자에 힘입어 2032년 "
                    "777억 달러 규모로 성장할 전망이며, UAE에서는 글로벌 엔지니어링사 모트맥도널드(Mott MacDonald)가 중동 사업 확장을 "
                    "위해 고위 임원을 영입하고 투자사 미하드(Mihad)가 중동 건설사 TGCC에 전략적 투자를 단행하는 등 대형 발주 흐름이 이어지고 있다."
                ),
                implications_ko=(
                    "중동 에너지 인프라 복구 및 대형 건설·플랜트 프로젝트는 내식성 송유관(API 강재), 플랜트용 후판, 고강도 강관의 "
                    "핵심 수요처다. 한국 철강사들은 국내 EPC 건설사의 중동 수주와 연계해 에너지·인프라용 고부가 강재 패키지 공급을 확대해야 한다."
                ),
                sources=find_sources(
                    "Gulf Energy Infrastructure Damaged",
                    "Scaffolding Market to Reach USD 77.72 Billion",
                    "Mott MacDonald hires senior director for Middle East",
                ),
                importance_score=4.1,
                editor_comment="중동 에너지 인프라 복구 및 건설 발주 지속에 따른 플랜트·강관 수요 점검.",
            ),
        ),
    ]

    total_selected = sum(len(d.core_articles) + (1 if d.demand_article else 0) for d in desks)
    total_raw = sum(len(v) for v in raw_data["countries"].values())

    edition = WeeklyEdition(
        publication_name="World Steel Tribune",
        subtitle="Weekly Global Steel Intelligence & Strategic Briefing",
        edition_number="Vol. 2026 · Test Issue 51",
        published_at_kst="2026-12-16T22:10:00+09:00",
        window_start_kst=raw_data["window_start_kst"],
        window_end_kst=raw_data["window_end_kst"],
        editor_note_ko=(
            "2026년 12월 셋째 주 글로벌 철강 시장은 ‘보호무역의 연쇄 도미노’와 ‘탈탄소 설비 투자의 현실화’라는 두 개의 거대한 축이 "
            "충돌하는 변곡점에 서 있습니다. 중국의 11월 조강 생산이 7,000만 톤을 밑돌며 8년 만의 최저치를 향하고 있음에도, 부동산 투자 "
            "22% 급감으로 밀려 나온 수출 물량이 아시아 열연 가격을 471달러까지 압박했습니다. 이에 대응해 브라질(한국산 냉연 80% 조사), "
            "대만(한국산 전기강판 5년 관세), UAE(중국산 형강 5년 관세), EU(TRQ 축소·역내산 우대)까지 전 세계가 무역 장벽을 높이고 있으며, "
            "특히 한국산 열연 시장은 중국산 반덤핑 이후 베트남산 유입이 급증하는 ‘풍선효과’에 직면했습니다. 반면 탈탄소 전선에서는 "
            "포스코의 탄소중립에너지전략실 신설, 일본제철·JFE의 대형 전기로 전환, 미국 텍사스 80억 달러 DRI 투자, 독일 SHS의 2030 로드맵 등 "
            "승부수가 본격화되고 있습니다. 금주 World Steel Tribune은 12개국 비유료 전문 매체 233건의 기사를 스크리닝해 포스코와 한국 철강업이 "
            "즉시 대응해야 할 36건의 핵심 이슈를 엄선했습니다."
        ),
        lead_story=lead_story,
        lead_story_country="글로벌 · 한국 · 브라질 · 대만",
        key_takeaways_posco=[
            "연쇄 무역구제 방어: 브라질 냉연(추정 80%) 반덤핑 초기 총력 소명 및 대만 전기강판 5년 관세에 따른 대체 고부가 수출선(인도·유럽·북미) 다변화 시급.",
            "내수 풍선효과 차단: 중국산 열연 반덤핑 이후 급증한 베트남산 열연 수입 모니터링 및 내년 1월 중국 편법 수출 통관 단속에 맞춘 내수 판가 정상화 전략 가동.",
            "탈탄소·공공조달 선점: 포스코 ‘탄소중립에너지전략실’을 중심으로 정부 저탄소 철강 공공조달 기준 수립에 선제 참여하고, 일본제철·유럽 밀 대비 고급 스크랩·HBI 원료망 조기 확보.",
            "수요산업 양극화 대응: 북미 스텔란티스 감산·국내 건설 부진에 대비해 한국 조선(친환경·방산), 중동 에너지 인프라, 북미 OCTG 등 고수익 수요처 중심 포트폴리오 재편.",
        ],
        regional_desks=desks,
        total_raw_articles=total_raw,
        total_selected_articles=total_selected,
    )
    return edition


if __name__ == "__main__":
    edition = build_edition()
    curated_path = ROOT / "data" / "curated_edition_20261216.json"
    curated_path.write_text(
        json.dumps(edition.model_dump(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    html_path = ROOT / "output" / "world_steel_tribune_20261216.html"
    render_ft_html(edition, html_path)
    render_ft_html(edition, ROOT / "output" / "latest.html")
    print(f"Curated JSON saved: {curated_path}")
    print(f"FT HTML published : {html_path}")
    print(f"Total selected articles: {edition.total_selected_articles} across {len(edition.regional_desks)} desks")
