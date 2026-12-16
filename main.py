"""CLI entrypoint for World Steel Tribune weekly curation & publishing pipeline."""

from __future__ import annotations

import argparse
import json
import logging
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import List

from dotenv import load_dotenv

from src.agents import EditorInChiefAgent, build_country_agent
from src.crawler import crawl_all_countries, load_config
from src.email_renderer import render_ft_email_html
from src.emailer import (
    EmailPayload,
    SMTPConfig,
    parse_address_list,
    send_via_outlook_desktop,
    send_via_smtp,
)
from src.models import CountryDigest, WeeklyEdition
from src.renderer import render_ft_html
from src.site_builder import sync_github_pages
from src.time_window import KST, compute_weekly_window

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("world_steel_tribune")

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"
DOCS_DIR = ROOT / "docs"


def run_crawl_only(config: dict, test_week: bool, days: int, fetch_bodies: bool) -> Path:
    now_kst = datetime.now(KST)
    window = compute_weekly_window(now=now_kst, test_week=test_week, days=days)
    logger.info("Crawling window: %s", window.display_range_ko)

    raw_by_country = crawl_all_countries(config, window=window, fetch_bodies=fetch_bodies)
    payload = {
        "generated_at_kst": now_kst.isoformat(timespec="seconds"),
        "window_start_kst": window.start_iso,
        "window_end_kst": window.end_iso,
        "test_week": test_week,
        "countries": {
            code: [a.model_dump() for a in arts] for code, arts in raw_by_country.items()
        },
    }

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    out_file = DATA_DIR / f"raw_articles_{now_kst.strftime('%Y%m%d_%H%M')}.json"
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    latest_raw = DATA_DIR / "latest_raw.json"
    shutil.copyfile(out_file, latest_raw)
    total = sum(len(v) for v in raw_by_country.values())
    logger.info("Saved %d raw articles across %d countries -> %s", total, len(raw_by_country), out_file)
    return out_file


def _render_both(edition: WeeklyEdition, output_html: str | None = None) -> tuple[Path, Path]:
    date_tag = edition.published_at_kst[:10].replace("-", "")
    out_path = Path(output_html) if output_html else OUTPUT_DIR / f"world_steel_tribune_{date_tag}.html"
    rendered = render_ft_html(edition, out_path)
    shutil.copyfile(rendered, OUTPUT_DIR / "latest.html")

    email_path = OUTPUT_DIR / f"world_steel_tribune_email_{date_tag}.html"
    render_ft_email_html(edition, email_path)
    shutil.copyfile(email_path, OUTPUT_DIR / "latest_email.html")

    pages_index = sync_github_pages(edition, rendered, DOCS_DIR)
    logger.info(
        "Rendered web -> %s | email -> %s | GitHub Pages -> %s",
        rendered,
        email_path,
        pages_index,
    )
    return rendered, email_path


def _send_email_from_env(edition: WeeklyEdition, web_html: Path, email_html_path: Path) -> None:
    import os

    method = os.getenv("MAIL_METHOD", "smtp").strip().lower()
    to_addrs = parse_address_list(os.getenv("MAIL_TO", ""))
    cc_addrs = parse_address_list(os.getenv("MAIL_CC", ""))
    subject = f"[World Steel Tribune] 주간 글로벌 철강 브리핑 ({edition.published_at_kst[:10]})"
    payload = EmailPayload(
        subject=subject,
        to_addrs=to_addrs,
        cc_addrs=cc_addrs,
        html_body=email_html_path.read_text(encoding="utf-8"),
        attachments=[web_html],
    )
    if method == "outlook":
        display_only = os.getenv("OUTLOOK_DISPLAY_ONLY", "false").strip().lower() == "true"
        send_via_outlook_desktop(payload, display_only=display_only)
    else:
        cfg = SMTPConfig(
            host=os.getenv("SMTP_HOST", "smtp.gmail.com"),
            port=int(os.getenv("SMTP_PORT", "587")),
            username=os.getenv("SMTP_USER", ""),
            password=os.getenv("SMTP_PASSWORD", ""),
            sender_email=os.getenv("SMTP_FROM", ""),
            sender_name=os.getenv("SMTP_SENDER_NAME", "World Steel Tribune"),
            use_tls=os.getenv("SMTP_USE_TLS", "true").lower() == "true",
            use_ssl=os.getenv("SMTP_USE_SSL", "false").lower() == "true",
        )
        send_via_smtp(payload, cfg)


def run_render_only(input_json: str, output_html: str | None = None, send_email: bool = False) -> Path:
    data = json.loads(Path(input_json).read_text(encoding="utf-8"))
    edition = WeeklyEdition.model_validate(data)
    rendered, email_path = _render_both(edition, output_html)
    if send_email:
        _send_email_from_env(edition, rendered, email_path)
    return rendered


def run_full_pipeline(
    config: dict,
    test_week: bool,
    days: int,
    fetch_bodies: bool,
    send_email: bool = False,
) -> Path:
    now_kst = datetime.now(KST)
    window = compute_weekly_window(now=now_kst, test_week=test_week, days=days)
    logger.info("Starting FULL pipeline for window: %s", window.display_range_ko)

    # 1. Crawl free steel news
    raw_by_country = crawl_all_countries(config, window=window, fetch_bodies=fetch_bodies)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    raw_file = DATA_DIR / f"raw_articles_{now_kst.strftime('%Y%m%d_%H%M')}.json"
    raw_file.write_text(
        json.dumps(
            {
                "generated_at_kst": now_kst.isoformat(timespec="seconds"),
                "window_start_kst": window.start_iso,
                "window_end_kst": window.end_iso,
                "countries": {c: [a.model_dump() for a in v] for c, v in raw_by_country.items()},
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # 2. Run 12 country agents in parallel
    digests_map = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {}
        for c_cfg in config["countries"]:
            agent = build_country_agent(c_cfg)
            articles = raw_by_country.get(c_cfg["code"], [])
            futures[pool.submit(agent.run, articles)] = c_cfg["code"]

        for fut in as_completed(futures):
            code = futures[fut]
            try:
                digests_map[code] = fut.result()
                logger.info("Country agent finished: %s", code)
            except Exception as exc:
                logger.error("Country agent %s failed permanently: %s", code, exc)
                c_cfg = next(c for c in config["countries"] if c["code"] == code)
                digests_map[code] = CountryDigest(
                    country_code=code,
                    country_name_ko=c_cfg["name_ko"],
                    country_name_en=c_cfg["name_en"],
                    agent_name=c_cfg.get("agent_name", f"{code}SteelAgent"),
                    desk_brief_ko="금주 기사 분석 중 일시적 오류가 발생하여 다음 발행 시 재수집 예정입니다.",
                    raw_count=len(raw_by_country.get(code, [])),
                    deduped_count=0,
                )

    ordered_digests: List[CountryDigest] = [
        digests_map[c["code"]] for c in config["countries"] if c["code"] in digests_map
    ]

    # 3. Editor-in-Chief consolidation & evaluation
    iso_year, iso_week, _ = now_kst.isocalendar()
    edition_number = f"Vol. {iso_year} · Issue {iso_week:02d}"
    editor = EditorInChiefAgent()
    edition = editor.run(
        digests=ordered_digests,
        window=window,
        published_at_kst=now_kst.isoformat(timespec="seconds"),
        edition_number=edition_number,
    )

    curated_file = DATA_DIR / f"curated_edition_{now_kst.strftime('%Y%m%d')}.json"
    curated_file.write_text(
        json.dumps(edition.model_dump(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 4. Render FT-style HTML newspaper (web + email)
    out_html = OUTPUT_DIR / f"world_steel_tribune_{now_kst.strftime('%Y%m%d')}.html"
    rendered, email_path = _render_both(edition, str(out_html))
    if send_email:
        _send_email_from_env(edition, rendered, email_path)
    logger.info("Published World Steel Tribune -> %s", rendered)
    return rendered


def main() -> None:
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description="World Steel Tribune Weekly Curation Pipeline")
    parser.add_argument(
        "--mode",
        choices=["full", "crawl", "render"],
        default="full",
        help="full: crawl+LLM agents+render | crawl: collect raw JSON | render: HTML from curated JSON",
    )
    parser.add_argument(
        "--config",
        default=str(ROOT / "config" / "sources.yaml"),
        help="Path to sources.yaml",
    )
    parser.add_argument(
        "--test-week",
        action="store_true",
        help="Use rolling 7-day window instead of 'since previous Saturday 09:00 KST'",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=7,
        help="Number of days for --test-week (default: 7)",
    )
    parser.add_argument(
        "--fetch-bodies",
        action="store_true",
        help="Attempt to fetch body excerpts for non-paywalled URLs",
    )
    parser.add_argument(
        "--input",
        help="Curated edition JSON path (required for --mode render)",
    )
    parser.add_argument(
        "--output",
        help="Optional output HTML path (for --mode render)",
    )
    parser.add_argument(
        "--send-email",
        action="store_true",
        help="Send the rendered FT email newsletter using .env mail settings",
    )

    args = parser.parse_args()
    config = load_config(args.config)

    if args.mode == "crawl":
        run_crawl_only(config, test_week=args.test_week, days=args.days, fetch_bodies=args.fetch_bodies)
    elif args.mode == "render":
        if not args.input:
            parser.error("--input is required when --mode render")
        run_render_only(args.input, args.output, send_email=args.send_email)
    else:
        run_full_pipeline(
            config,
            test_week=args.test_week,
            days=args.days,
            fetch_bodies=args.fetch_bodies,
            send_email=args.send_email,
        )


if __name__ == "__main__":
    main()
