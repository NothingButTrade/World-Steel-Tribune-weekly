"""Email delivery module supporting both SMTP and Windows Outlook Desktop."""

from __future__ import annotations

import logging
import mimetypes
import smtplib
import ssl
from dataclasses import dataclass, field
from email.message import EmailMessage
from pathlib import Path
from typing import List, Optional

logger = logging.getLogger(__name__)

SMTP_PRESETS = {
    "Gmail (SMTP)": {"host": "smtp.gmail.com", "port": 587, "use_tls": True, "use_ssl": False},
    "Naver (SMTP)": {"host": "smtp.naver.com", "port": 587, "use_tls": True, "use_ssl": False},
    "Microsoft 365 / Outlook.com": {"host": "smtp.office365.com", "port": 587, "use_tls": True, "use_ssl": False},
    "Daum / Kakao (SMTP)": {"host": "smtp.daum.net", "port": 465, "use_tls": False, "use_ssl": True},
    "직접 입력 (Custom SMTP)": {"host": "", "port": 587, "use_tls": True, "use_ssl": False},
}


@dataclass
class EmailPayload:
    subject: str
    to_addrs: List[str]
    html_body: str
    cc_addrs: List[str] = field(default_factory=list)
    bcc_addrs: List[str] = field(default_factory=list)
    plain_fallback: str = "World Steel Tribune 주간 철강 뉴스레터입니다. HTML을 지원하는 이메일 클라이언트에서 확인해 주세요."
    attachments: List[Path] = field(default_factory=list)


@dataclass
class SMTPConfig:
    host: str
    port: int = 587
    username: str = ""
    password: str = ""
    sender_email: str = ""
    sender_name: str = "World Steel Tribune"
    use_tls: bool = True
    use_ssl: bool = False


def parse_address_list(raw: str) -> List[str]:
    if not raw:
        return []
    normalized = raw.replace(";", ",").replace("\n", ",")
    return [addr.strip() for addr in normalized.split(",") if addr.strip()]


def send_via_smtp(payload: EmailPayload, cfg: SMTPConfig) -> None:
    """Send HTML newsletter with optional attachments via SMTP."""
    if not cfg.host:
        raise ValueError("SMTP 서버 호스트(host)를 입력해 주세요.")
    if not payload.to_addrs:
        raise ValueError("수신자 이메일 주소(To)를 1개 이상 입력해 주세요.")

    sender = cfg.sender_email or cfg.username
    if not sender:
        raise ValueError("발신자 이메일 주소 또는 로그인 계정을 입력해 주세요.")

    msg = EmailMessage()
    msg["Subject"] = payload.subject
    msg["From"] = f"{cfg.sender_name} <{sender}>" if cfg.sender_name else sender
    msg["To"] = ", ".join(payload.to_addrs)
    if payload.cc_addrs:
        msg["Cc"] = ", ".join(payload.cc_addrs)
    if payload.bcc_addrs:
        msg["Bcc"] = ", ".join(payload.bcc_addrs)

    msg.set_content(payload.plain_fallback)
    msg.add_alternative(payload.html_body, subtype="html")

    for att_path in payload.attachments:
        p = Path(att_path)
        if not p.exists():
            logger.warning("Attachment not found, skipping: %s", p)
            continue
        ctype, _ = mimetypes.guess_type(str(p))
        if ctype is None:
            ctype = "application/octet-stream"
        maintype, subtype = ctype.split("/", 1)
        msg.add_attachment(p.read_bytes(), maintype=maintype, subtype=subtype, filename=p.name)

    context = ssl.create_default_context()
    if cfg.use_ssl:
        with smtplib.SMTP_SSL(cfg.host, int(cfg.port), context=context, timeout=25) as server:
            if cfg.username and cfg.password:
                server.login(cfg.username, cfg.password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(cfg.host, int(cfg.port), timeout=25) as server:
            server.ehlo()
            if cfg.use_tls:
                server.starttls(context=context)
                server.ehlo()
            if cfg.username and cfg.password:
                server.login(cfg.username, cfg.password)
            server.send_message(msg)

    logger.info("Sent email via SMTP (%s) to %s", cfg.host, payload.to_addrs)


def send_via_outlook_desktop(payload: EmailPayload, display_only: bool = True) -> None:
    """Send or open draft in Windows Outlook Desktop via COM automation (pywin32).

    Args:
        payload: Email content, recipients, and attachments.
        display_only: If True, opens the composed email window in Outlook so the user
                      can review and click Send. If False, sends immediately.
    """
    try:
        import pythoncom
        import win32com.client as win32
    except ImportError as exc:
        raise RuntimeError(
            "Windows Outlook 연동을 위해 `pywin32` 패키지가 필요합니다."
        ) from exc

    if not payload.to_addrs and not display_only:
        raise ValueError("바로 발송 시 수신자 이메일 주소(To)를 1개 이상 입력해 주세요.")

    pythoncom.CoInitialize()
    try:
        outlook = win32.Dispatch("Outlook.Application")
        mail = outlook.CreateItem(0)  # 0 = olMailItem
        mail.Subject = payload.subject
        mail.To = "; ".join(payload.to_addrs)
        if payload.cc_addrs:
            mail.CC = "; ".join(payload.cc_addrs)
        if payload.bcc_addrs:
            mail.BCC = "; ".join(payload.bcc_addrs)
        mail.HTMLBody = payload.html_body

        for att_path in payload.attachments:
            p = Path(att_path).resolve()
            if p.exists():
                mail.Attachments.Add(str(p))

        if display_only:
            mail.Display(False)
            logger.info("Opened Outlook draft window for subject: %s", payload.subject)
        else:
            mail.Send()
            logger.info("Sent email via Outlook Desktop to %s", payload.to_addrs)
    finally:
        pythoncom.CoUninitialize()
