# World Steel Tribune — Weekly Global Steel News Curation Agent

12개 국가·지역별 전담 에이전트와 편집장 에이전트가 **비유료(무료) 철강 전문 인터넷 신문 및 협회 포털**의 주간 기사를 수집·중복 통합·요약(500자 내외)·시사점 분석(포스코·한국철강·철강업 관점)하여 **Financial Times 스타일의 HTML 주간 신문**으로 자동 발행하는 멀티에이전트 시스템입니다.

## 주요 구성
- **대상 국가·지역 (12개국 전담 에이전트):** 국내(한국), 일본, 중국, 미국, 유럽, 영국, 대만, 동남아, 멕시코, 브라질, 남아공, 중동
- **핵심 크롤링 토픽 (8개):** 철강 생산, 수출입, 과잉설비, 신규투자, 무역구제, 구조조정, 탄소저감 공정개발, 탄소세
- **수요산업 포커스:** 국가별 에이전트마다 철강 수요산업(자동차·조선·건설·인프라·에너지 등) 주요 기사 1건 필수 포함
- **발행 스케줄:** 한국시간(KST) **전주 토요일 오전 9시 이후** 발행 기사 집계 → **매주 토요일 오전 10시** 발행

## 프로젝트 구조
- `config/sources.yaml` — 12개국 비유료 소스, RSS·검색 쿼리, 8개 토픽 및 수요산업 키워드 설정
- `src/time_window.py` — 한국시간(`Asia/Seoul`) 기준 전주 토요일 09:00 이후 수집 윈도우 계산
- `src/crawler.py` — RSS + 사이트 기반 Google News RSS 병렬 크롤러 및 URL·제목 유사도 중복 제거기
- `src/agents/country_agent.py` — 12개 국가별 개별 에이전트 (`KoreaSteelAgent` ~ `MiddleEastSteelAgent`)
- `src/agents/editor_agent.py` — 편집장 에이전트 (`EditorInChiefAgent`, 시사점 평가·선별, 1면 톱기사 및 편집장 레터 작성)
- `src/renderer.py` — Financial Times(살몬 핑크 지면 `#FFF1E5`, 클래식 세리프, 토픽 필터, 인쇄/PDF 대응) HTML 렌더러
- `main.py` — CLI 실행기 (`--mode full | crawl | render`)
- `scripts/register_windows_task.ps1` — Windows 작업 스케줄러 등록 스크립트 (매주 토요일 10:00 KST)

## 실행 방법
```powershell
# 1. (선택) .env 파일 생성 후 GEMINI_API_KEY 입력
copy .env.example .env

# 2. 전체 자동 실행 (크롤링 → 12개국 에이전트 → 편집장 선별 → FT 신문 발행)
python main.py --mode full

# 3. 최근 1주일 테스트 크롤링만 실행
python main.py --mode crawl --test-week --days 7

# 4. 큐레이션된 JSON으로 신문 렌더링
python main.py --mode render --input data/curated_edition_20261216.json

# 5. Windows 작업 스케줄러 등록 (매주 토요일 오전 10시 KST)
.\scripts\register_windows_task.ps1
```
