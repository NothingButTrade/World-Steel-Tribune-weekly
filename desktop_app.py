"""World Steel Tribune — Windows Desktop Email Sender (FT-styled GUI).

Supports:
- Windows Outlook Desktop (Display Draft or Send Immediately via COM)
- SMTP Direct Delivery (Gmail, Naver, Office365, Daum, Custom)
- Previewing the FT HTML edition in browser & attaching full interactive edition
"""

from __future__ import annotations

import json
import os
import sys
import threading
import webbrowser
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from dotenv import load_dotenv

# Resolve base directory cleanly for both script mode and PyInstaller frozen .exe
if getattr(sys, "frozen", False):
    EXE_DIR = Path(sys.executable).resolve().parent
    # If placed inside dist/, look at parent project root when output/ isn't beside exe
    BASE_DIR = EXE_DIR if (EXE_DIR / "output").exists() else EXE_DIR.parent
else:
    BASE_DIR = Path(__file__).resolve().parent

sys.path.insert(0, str(BASE_DIR))

from src.emailer import (
    SMTP_PRESETS,
    EmailPayload,
    SMTPConfig,
    parse_address_list,
    send_via_outlook_desktop,
    send_via_smtp,
)

OUTPUT_DIR = BASE_DIR / "output"
CONFIG_DIR = BASE_DIR / "config"
SETTINGS_FILE = CONFIG_DIR / "mail_settings.json"

# Financial Times Palette
FT_BG = "#FFF1E5"
FT_CARD = "#F7E9DD"
FT_INK = "#1A1A1A"
FT_MUTED = "#66605C"
FT_CLARET = "#990F3D"
FT_OXFORD = "#0F5499"
FT_RULE = "#CCC1B7"


class WorldSteelTribuneMailerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        load_dotenv(BASE_DIR / ".env")

        self.title("World Steel Tribune — 데스크탑 이메일 발송기")
        self.geometry("760x760")
        self.minsize(700, 680)
        self.configure(bg=FT_BG)

        self._init_vars()
        self._load_saved_settings()
        self._build_ui()
        self._refresh_editions()
        self._toggle_method_ui()

    def _init_vars(self) -> None:
        today_str = datetime.now().strftime("%Y-%m-%d")
        self.edition_var = tk.StringVar()
        self.attach_web_var = tk.BooleanVar(value=True)
        self.subject_var = tk.StringVar(
            value=f"[World Steel Tribune] 주간 글로벌 철강 브리핑 ({today_str})"
        )
        self.to_var = tk.StringVar(value=os.getenv("MAIL_TO", ""))
        self.cc_var = tk.StringVar(value=os.getenv("MAIL_CC", ""))

        default_method = os.getenv("MAIL_METHOD", "outlook").strip().lower()
        if default_method not in ("outlook", "smtp"):
            default_method = "outlook"
        self.method_var = tk.StringVar(value=default_method)

        self.preset_var = tk.StringVar(value="Gmail (SMTP)")
        self.smtp_host_var = tk.StringVar(value=os.getenv("SMTP_HOST", "smtp.gmail.com"))
        self.smtp_port_var = tk.StringVar(value=os.getenv("SMTP_PORT", "587"))
        self.smtp_user_var = tk.StringVar(value=os.getenv("SMTP_USER", ""))
        self.smtp_pass_var = tk.StringVar(value=os.getenv("SMTP_PASSWORD", ""))
        self.smtp_from_var = tk.StringVar(value=os.getenv("SMTP_FROM", ""))
        self.smtp_sender_name_var = tk.StringVar(
            value=os.getenv("SMTP_SENDER_NAME", "World Steel Tribune")
        )
        self.smtp_tls_var = tk.BooleanVar(
            value=os.getenv("SMTP_USE_TLS", "true").lower() == "true"
        )
        self.smtp_ssl_var = tk.BooleanVar(
            value=os.getenv("SMTP_USE_SSL", "false").lower() == "true"
        )
        self.status_var = tk.StringVar(value="준비 완료 — 발행본과 수신자를 확인한 뒤 발송해 주세요.")

    def _load_saved_settings(self) -> None:
        if not SETTINGS_FILE.exists():
            return
        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            if data.get("to"):
                self.to_var.set(data["to"])
            if data.get("cc"):
                self.cc_var.set(data["cc"])
            if data.get("method") in ("outlook", "smtp"):
                self.method_var.set(data["method"])
            if data.get("preset") in SMTP_PRESETS:
                self.preset_var.set(data["preset"])
            if data.get("smtp_host"):
                self.smtp_host_var.set(data["smtp_host"])
            if data.get("smtp_port"):
                self.smtp_port_var.set(str(data["smtp_port"]))
            if data.get("smtp_user"):
                self.smtp_user_var.set(data["smtp_user"])
            if data.get("smtp_from"):
                self.smtp_from_var.set(data["smtp_from"])
            if data.get("smtp_sender_name"):
                self.smtp_sender_name_var.set(data["smtp_sender_name"])
            if "smtp_tls" in data:
                self.smtp_tls_var.set(bool(data["smtp_tls"]))
            if "smtp_ssl" in data:
                self.smtp_ssl_var.set(bool(data["smtp_ssl"]))
        except Exception:
            pass

    def _save_settings(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        # Never persist plaintext SMTP password to JSON
        data = {
            "to": self.to_var.get().strip(),
            "cc": self.cc_var.get().strip(),
            "method": self.method_var.get(),
            "preset": self.preset_var.get(),
            "smtp_host": self.smtp_host_var.get().strip(),
            "smtp_port": self.smtp_port_var.get().strip(),
            "smtp_user": self.smtp_user_var.get().strip(),
            "smtp_from": self.smtp_from_var.get().strip(),
            "smtp_sender_name": self.smtp_sender_name_var.get().strip(),
            "smtp_tls": self.smtp_tls_var.get(),
            "smtp_ssl": self.smtp_ssl_var.get(),
        }
        SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        self.status_var.set("발송 설정이 저장되었습니다. (비밀번호는 보안상 저장되지 않습니다)")

    def _build_ui(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("FT.TCombobox", fieldbackground="#FFFFFF")

        # Masthead Header
        header = tk.Frame(self, bg=FT_BG, padx=22, pady=14)
        header.pack(fill="x")

        tk.Label(
            header,
            text="GLOBAL STEEL INTELLIGENCE · DESKTOP MAILER",
            bg=FT_BG,
            fg=FT_CLARET,
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="center")

        tk.Label(
            header,
            text="WORLD STEEL TRIBUNE",
            bg=FT_BG,
            fg=FT_INK,
            font=("Georgia", 22, "bold"),
        ).pack(anchor="center", pady=(2, 2))

        tk.Label(
            header,
            text="주간 글로벌 철강 신문 데스크탑 이메일 발송기 (Outlook · SMTP 지원)",
            bg=FT_BG,
            fg=FT_MUTED,
            font=("Malgun Gothic", 9),
        ).pack(anchor="center")

        tk.Frame(self, bg=FT_INK, height=2).pack(fill="x", padx=22)
        tk.Frame(self, bg=FT_INK, height=1).pack(fill="x", padx=22, pady=(2, 10))

        body = tk.Frame(self, bg=FT_BG, padx=22)
        body.pack(fill="both", expand=True)

        # 1. Edition Selection
        sec1 = tk.LabelFrame(
            body,
            text=" 1. 발행본 선택 ",
            bg=FT_CARD,
            fg=FT_INK,
            font=("Malgun Gothic", 9, "bold"),
            padx=12,
            pady=10,
            bd=1,
            relief="solid",
        )
        sec1.pack(fill="x", pady=(0, 10))

        row1 = tk.Frame(sec1, bg=FT_CARD)
        row1.pack(fill="x")
        self.edition_combo = ttk.Combobox(
            row1, textvariable=self.edition_var, state="readonly", style="FT.TCombobox"
        )
        self.edition_combo.pack(side="left", fill="x", expand=True, padx=(0, 8))

        tk.Button(
            row1,
            text="찾아보기",
            command=self._browse_html,
            bg="#FFFFFF",
            fg=FT_INK,
            relief="groove",
            font=("Malgun Gothic", 9),
            padx=10,
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            row1,
            text="브라우저 미리보기",
            command=self._preview_in_browser,
            bg=FT_OXFORD,
            fg="#FFFFFF",
            relief="flat",
            font=("Malgun Gothic", 9, "bold"),
            padx=12,
            pady=2,
        ).pack(side="left")

        tk.Checkbutton(
            sec1,
            text="전체 인터랙티브 웹 신문 HTML 첨부 (수신자가 브라우저에서 토픽 필터·PDF 인쇄 가능)",
            variable=self.attach_web_var,
            bg=FT_CARD,
            fg=FT_INK,
            activebackground=FT_CARD,
            font=("Malgun Gothic", 9),
        ).pack(anchor="w", pady=(8, 0))

        # 2. Recipients & Subject
        sec2 = tk.LabelFrame(
            body,
            text=" 2. 수신자 및 메일 제목 ",
            bg=FT_CARD,
            fg=FT_INK,
            font=("Malgun Gothic", 9, "bold"),
            padx=12,
            pady=10,
            bd=1,
            relief="solid",
        )
        sec2.pack(fill="x", pady=(0, 10))

        self._add_labeled_entry(sec2, "받는 사람 (To)", self.to_var, hint="쉼표(,) 또는 세미콜론(;)으로 여러 명 입력")
        self._add_labeled_entry(sec2, "참조 (CC)", self.cc_var, hint="선택 사항")
        self._add_labeled_entry(sec2, "메일 제목", self.subject_var)

        # 3. Delivery Method
        sec3 = tk.LabelFrame(
            body,
            text=" 3. 발송 방식 설정 ",
            bg=FT_CARD,
            fg=FT_INK,
            font=("Malgun Gothic", 9, "bold"),
            padx=12,
            pady=10,
            bd=1,
            relief="solid",
        )
        sec3.pack(fill="x", pady=(0, 10))

        method_row = tk.Frame(sec3, bg=FT_CARD)
        method_row.pack(fill="x", pady=(0, 8))

        tk.Radiobutton(
            method_row,
            text="Outlook 데스크탑 앱 연동 (비밀번호 불필요 · 회사 메일 추천)",
            variable=self.method_var,
            value="outlook",
            command=self._toggle_method_ui,
            bg=FT_CARD,
            fg=FT_INK,
            activebackground=FT_CARD,
            font=("Malgun Gothic", 9, "bold"),
        ).pack(side="left", padx=(0, 16))

        tk.Radiobutton(
            method_row,
            text="SMTP 직접 발송 (Gmail · Naver · Office365)",
            variable=self.method_var,
            value="smtp",
            command=self._toggle_method_ui,
            bg=FT_CARD,
            fg=FT_INK,
            activebackground=FT_CARD,
            font=("Malgun Gothic", 9, "bold"),
        ).pack(side="left")

        # Outlook Frame
        self.outlook_frame = tk.Frame(sec3, bg=FT_BG, padx=10, pady=10, bd=1, relief="groove")
        tk.Label(
            self.outlook_frame,
            text="현재 PC에 로그인된 Microsoft Outlook 데스크탑 앱을 사용해 FT 스타일 HTML 뉴스레터를 생성·발송합니다.\n"
            "• 'Outlook 작성창 열기'를 누르면 발송 전 최종 화면을 확인한 뒤 Outlook에서 직접 전송할 수 있습니다.",
            bg=FT_BG,
            fg=FT_INK,
            justify="left",
            font=("Malgun Gothic", 9),
        ).pack(anchor="w")

        # SMTP Frame
        self.smtp_frame = tk.Frame(sec3, bg=FT_BG, padx=10, pady=10, bd=1, relief="groove")

        p_row = tk.Frame(self.smtp_frame, bg=FT_BG)
        p_row.pack(fill="x", pady=3)
        tk.Label(p_row, text="메일 프리셋", width=13, anchor="w", bg=FT_BG, font=("Malgun Gothic", 9)).pack(side="left")
        preset_cb = ttk.Combobox(
            p_row,
            textvariable=self.preset_var,
            values=list(SMTP_PRESETS.keys()),
            state="readonly",
            width=26,
        )
        preset_cb.pack(side="left", padx=(0, 12))
        preset_cb.bind("<<ComboboxSelected>>", self._on_preset_change)

        tk.Checkbutton(p_row, text="STARTTLS", variable=self.smtp_tls_var, bg=FT_BG, font=("Malgun Gothic", 9)).pack(side="left", padx=4)
        tk.Checkbutton(p_row, text="SSL", variable=self.smtp_ssl_var, bg=FT_BG, font=("Malgun Gothic", 9)).pack(side="left", padx=4)

        hp_row = tk.Frame(self.smtp_frame, bg=FT_BG)
        hp_row.pack(fill="x", pady=3)
        tk.Label(hp_row, text="SMTP 서버", width=13, anchor="w", bg=FT_BG, font=("Malgun Gothic", 9)).pack(side="left")
        tk.Entry(hp_row, textvariable=self.smtp_host_var, width=28, font=("Segoe UI", 9)).pack(side="left", padx=(0, 10))
        tk.Label(hp_row, text="포트", width=5, anchor="w", bg=FT_BG, font=("Malgun Gothic", 9)).pack(side="left")
        tk.Entry(hp_row, textvariable=self.smtp_port_var, width=8, font=("Segoe UI", 9)).pack(side="left")

        up_row = tk.Frame(self.smtp_frame, bg=FT_BG)
        up_row.pack(fill="x", pady=3)
        tk.Label(up_row, text="로그인 계정", width=13, anchor="w", bg=FT_BG, font=("Malgun Gothic", 9)).pack(side="left")
        tk.Entry(up_row, textvariable=self.smtp_user_var, width=28, font=("Segoe UI", 9)).pack(side="left", padx=(0, 10))
        tk.Label(up_row, text="앱 비밀번호", width=9, anchor="w", bg=FT_BG, font=("Malgun Gothic", 9)).pack(side="left")
        tk.Entry(up_row, textvariable=self.smtp_pass_var, show="*", width=22, font=("Segoe UI", 9)).pack(side="left", fill="x", expand=True)

        fn_row = tk.Frame(self.smtp_frame, bg=FT_BG)
        fn_row.pack(fill="x", pady=3)
        tk.Label(fn_row, text="발신자 이름", width=13, anchor="w", bg=FT_BG, font=("Malgun Gothic", 9)).pack(side="left")
        tk.Entry(fn_row, textvariable=self.smtp_sender_name_var, width=28, font=("Segoe UI", 9)).pack(side="left", padx=(0, 10))
        tk.Label(fn_row, text="발신 이메일", width=9, anchor="w", bg=FT_BG, font=("Malgun Gothic", 9)).pack(side="left")
        tk.Entry(fn_row, textvariable=self.smtp_from_var, width=22, font=("Segoe UI", 9)).pack(side="left", fill="x", expand=True)

        # Action Buttons
        btn_row = tk.Frame(body, bg=FT_BG, pady=8)
        btn_row.pack(fill="x")

        tk.Button(
            btn_row,
            text="설정 저장",
            command=self._save_settings,
            bg="#FFFFFF",
            fg=FT_INK,
            relief="groove",
            font=("Malgun Gothic", 9),
            padx=12,
            pady=6,
        ).pack(side="left")

        self.send_btn = tk.Button(
            btn_row,
            text="이메일 즉시 발송",
            command=lambda: self._start_send(display_only=False),
            bg=FT_CLARET,
            fg="#FFFFFF",
            relief="flat",
            font=("Malgun Gothic", 10, "bold"),
            padx=18,
            pady=6,
        )
        self.send_btn.pack(side="right")

        self.draft_btn = tk.Button(
            btn_row,
            text="Outlook 작성창 열기 (미리보기)",
            command=lambda: self._start_send(display_only=True),
            bg=FT_INK,
            fg=FT_BG,
            relief="flat",
            font=("Malgun Gothic", 10, "bold"),
            padx=16,
            pady=6,
        )
        self.draft_btn.pack(side="right", padx=(0, 8))

        # Status Bar
        status_frame = tk.Frame(self, bg=FT_CARD, bd=1, relief="sunken", padx=12, pady=6)
        status_frame.pack(fill="x", side="bottom")
        tk.Label(
            status_frame,
            textvariable=self.status_var,
            bg=FT_CARD,
            fg=FT_INK,
            anchor="w",
            font=("Malgun Gothic", 9),
        ).pack(fill="x")

    def _add_labeled_entry(self, parent: tk.Widget, label: str, var: tk.StringVar, hint: str = "") -> None:
        row = tk.Frame(parent, bg=FT_CARD)
        row.pack(fill="x", pady=3)
        tk.Label(row, text=label, width=14, anchor="w", bg=FT_CARD, fg=FT_INK, font=("Malgun Gothic", 9)).pack(side="left")
        tk.Entry(row, textvariable=var, font=("Malgun Gothic", 9)).pack(side="left", fill="x", expand=True)
        if hint:
            tk.Label(row, text=f"  {hint}", bg=FT_CARD, fg=FT_MUTED, font=("Malgun Gothic", 8)).pack(side="left")

    def _refresh_editions(self) -> None:
        candidates = []
        if OUTPUT_DIR.exists():
            email_files = sorted(OUTPUT_DIR.glob("world_steel_tribune_email_*.html"), reverse=True)
            web_files = sorted(
                [p for p in OUTPUT_DIR.glob("world_steel_tribune_*.html") if "_email_" not in p.name],
                reverse=True,
            )
            if (OUTPUT_DIR / "latest_email.html").exists():
                candidates.append(str(OUTPUT_DIR / "latest_email.html"))
            candidates.extend(str(p) for p in email_files)
            candidates.extend(str(p) for p in web_files)

        self.edition_combo["values"] = candidates
        if candidates:
            self.edition_var.set(candidates[0])

    def _browse_html(self) -> None:
        chosen = filedialog.askopenfilename(
            title="발송할 World Steel Tribune HTML 파일 선택",
            initialdir=str(OUTPUT_DIR if OUTPUT_DIR.exists() else BASE_DIR),
            filetypes=[("HTML Newspaper", "*.html;*.htm"), ("All Files", "*.*")],
        )
        if chosen:
            self.edition_var.set(chosen)

    def _preview_in_browser(self) -> None:
        path_str = self.edition_var.get().strip()
        if not path_str or not Path(path_str).exists():
            messagebox.showwarning("파일 없음", "미리볼 HTML 발행본을 먼저 선택해 주세요.")
            return
        webbrowser.open(Path(path_str).resolve().as_uri())

    def _toggle_method_ui(self) -> None:
        if self.method_var.get() == "outlook":
            self.smtp_frame.pack_forget()
            self.outlook_frame.pack(fill="x")
            self.draft_btn.pack(side="right", padx=(0, 8))
        else:
            self.outlook_frame.pack_forget()
            self.smtp_frame.pack(fill="x")
            self.draft_btn.pack_forget()

    def _on_preset_change(self, _event=None) -> None:
        preset = SMTP_PRESETS.get(self.preset_var.get())
        if not preset:
            return
        if preset["host"]:
            self.smtp_host_var.set(preset["host"])
        self.smtp_port_var.set(str(preset["port"]))
        self.smtp_tls_var.set(preset["use_tls"])
        self.smtp_ssl_var.set(preset["use_ssl"])

    def _resolve_web_attachment(self, selected_path: Path) -> list[Path]:
        if not self.attach_web_var.get():
            return []
        if selected_path.name == "latest_email.html" and (OUTPUT_DIR / "latest.html").exists():
            return [OUTPUT_DIR / "latest.html"]
        if "_email_" in selected_path.name:
            web_pair = selected_path.with_name(selected_path.name.replace("_email_", "_"))
            if web_pair.exists():
                return [web_pair]
        return [selected_path]

    def _start_send(self, display_only: bool) -> None:
        html_path = Path(self.edition_var.get().strip())
        if not html_path.exists():
            messagebox.showerror("오류", "선택한 HTML 발행본 파일이 존재하지 않습니다.")
            return

        to_addrs = parse_address_list(self.to_var.get())
        cc_addrs = parse_address_list(self.cc_var.get())
        subject = self.subject_var.get().strip() or "[World Steel Tribune] 주간 글로벌 철강 브리핑"
        method = self.method_var.get()

        if not display_only and not to_addrs:
            messagebox.showwarning("수신자 필요", "받는 사람(To) 이메일 주소를 1개 이상 입력해 주세요.")
            return

        payload = EmailPayload(
            subject=subject,
            to_addrs=to_addrs,
            cc_addrs=cc_addrs,
            html_body=html_path.read_text(encoding="utf-8"),
            attachments=self._resolve_web_attachment(html_path),
        )

        self.send_btn.config(state="disabled")
        self.draft_btn.config(state="disabled")
        self.status_var.set("이메일 발송 처리 중입니다...")

        def worker() -> None:
            try:
                if method == "outlook":
                    send_via_outlook_desktop(payload, display_only=display_only)
                    msg = (
                        "Outlook 작성창을 열었습니다. 내용을 확인하고 보내기를 눌러주세요."
                        if display_only
                        else f"Outlook을 통해 {len(to_addrs)}명에게 성공적으로 발송했습니다."
                    )
                else:
                    cfg = SMTPConfig(
                        host=self.smtp_host_var.get().strip(),
                        port=int(self.smtp_port_var.get().strip() or "587"),
                        username=self.smtp_user_var.get().strip(),
                        password=self.smtp_pass_var.get(),
                        sender_email=self.smtp_from_var.get().strip(),
                        sender_name=self.smtp_sender_name_var.get().strip(),
                        use_tls=self.smtp_tls_var.get(),
                        use_ssl=self.smtp_ssl_var.get(),
                    )
                    send_via_smtp(payload, cfg)
                    msg = f"SMTP({cfg.host})를 통해 {len(to_addrs)}명에게 성공적으로 발송했습니다."
                self.after(0, lambda: self._on_send_done(True, msg))
            except Exception as exc:
                err_msg = str(exc)
                self.after(0, lambda: self._on_send_done(False, err_msg))

        threading.Thread(target=worker, daemon=True).start()

    def _on_send_done(self, ok: bool, message: str) -> None:
        self.send_btn.config(state="normal")
        self.draft_btn.config(state="normal")
        self.status_var.set(message)
        if ok:
            messagebox.showinfo("완료", message)
        else:
            messagebox.showerror("발송 실패", f"이메일 처리 중 오류가 발생했습니다:\n\n{message}")


def main() -> None:
    app = WorldSteelTribuneMailerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
