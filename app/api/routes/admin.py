from datetime import datetime
from html import escape
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.otp import OTPToken
from app.models.user import User

router = APIRouter()


def format_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return escape(value.isoformat(sep=" ", timespec="seconds"))
    return escape(str(value))


def status_badge(value: bool) -> str:
    label = "Yes" if value else "No"
    class_name = "badge badge-yes" if value else "badge badge-no"
    return f'<span class="{class_name}">{label}</span>'


def render_rows(headers: list[str], rows: list[list[Any]]) -> str:
    if not rows:
        colspan = len(headers)
        return f'<tr><td class="empty" colspan="{colspan}">No rows yet</td></tr>'

    body = []
    for row in rows:
        cells = "".join(f"<td>{value}</td>" for value in row)
        body.append(f"<tr>{cells}</tr>")
    return "".join(body)


@router.get("/db", response_class=HTMLResponse)
def database_view(db: Annotated[Session, Depends(get_db)]) -> HTMLResponse:
    users = db.scalars(select(User).order_by(User.created_at.desc()).limit(50)).all()
    otp_tokens = db.scalars(select(OTPToken).order_by(OTPToken.created_at.desc()).limit(50)).all()
    user_count = db.scalar(select(func.count()).select_from(User)) or 0
    otp_count = db.scalar(select(func.count()).select_from(OTPToken)) or 0

    user_headers = ["ID", "Email", "Phone", "Active", "Verified", "Created", "Updated"]
    user_rows = [
        [
            format_value(user.id),
            format_value(user.email),
            format_value(user.phone),
            status_badge(user.is_active),
            status_badge(user.is_verified),
            format_value(user.created_at),
            format_value(user.updated_at),
        ]
        for user in users
    ]

    otp_headers = ["ID", "User ID", "Code", "Purpose", "Used", "Expires", "Created"]
    otp_rows = [
        [
            format_value(token.id),
            format_value(token.user_id),
            '<span class="muted">hidden</span>',
            format_value(getattr(token.purpose, "value", token.purpose)),
            status_badge(token.is_used),
            format_value(token.expires_at),
            format_value(token.created_at),
        ]
        for token in otp_tokens
    ]

    html = f"""
    <!doctype html>
    <html lang="en">
      <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Database View</title>
        <style>
          :root {{
            color-scheme: light;
            font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            background: #f4f6f8;
            color: #1d2630;
          }}
          * {{ box-sizing: border-box; }}
          body {{ margin: 0; min-height: 100vh; }}
          main {{ max-width: 1180px; margin: 0 auto; padding: 32px 20px 48px; }}
          header {{ display: flex; justify-content: space-between; gap: 16px; align-items: flex-end; margin-bottom: 24px; }}
          h1 {{ margin: 0; font-size: 30px; line-height: 1.2; font-weight: 750; letter-spacing: 0; }}
          h2 {{ margin: 0; font-size: 18px; line-height: 1.3; font-weight: 700; letter-spacing: 0; }}
          p {{ margin: 6px 0 0; color: #5a6673; }}
          .stats {{ display: grid; grid-template-columns: repeat(2, minmax(0, 160px)); gap: 12px; }}
          .stat {{ background: #ffffff; border: 1px solid #d9e0e7; border-radius: 8px; padding: 14px 16px; }}
          .stat strong {{ display: block; font-size: 26px; line-height: 1; }}
          .stat span {{ display: block; margin-top: 6px; color: #607080; font-size: 13px; }}
          section {{ background: #ffffff; border: 1px solid #d9e0e7; border-radius: 8px; margin-top: 16px; overflow: hidden; }}
          .section-head {{ display: flex; align-items: baseline; justify-content: space-between; gap: 16px; padding: 16px 18px; border-bottom: 1px solid #e4e9ee; }}
          .section-head span {{ color: #647484; font-size: 13px; white-space: nowrap; }}
          .table-wrap {{ overflow-x: auto; }}
          table {{ width: 100%; border-collapse: collapse; min-width: 860px; }}
          th, td {{ padding: 12px 14px; border-bottom: 1px solid #edf1f4; text-align: left; vertical-align: middle; font-size: 14px; }}
          th {{ background: #f8fafb; color: #516171; font-size: 12px; text-transform: uppercase; font-weight: 700; }}
          tr:last-child td {{ border-bottom: 0; }}
          td {{ color: #24313e; }}
          .badge {{ display: inline-flex; min-width: 44px; justify-content: center; border-radius: 999px; padding: 3px 8px; font-size: 12px; font-weight: 700; }}
          .badge-yes {{ background: #ddf5e7; color: #146c3d; }}
          .badge-no {{ background: #ffe5e0; color: #9f2f1f; }}
          .muted, .empty {{ color: #748291; }}
          @media (max-width: 720px) {{
            main {{ padding: 24px 12px 36px; }}
            header {{ display: block; }}
            .stats {{ grid-template-columns: repeat(2, minmax(0, 1fr)); margin-top: 16px; }}
            h1 {{ font-size: 24px; }}
          }}
        </style>
      </head>
      <body>
        <main>
          <header>
            <div>
              <h1>Database View</h1>
              <p>Recent records from your local authentication database.</p>
            </div>
            <div class="stats" aria-label="Database counts">
              <div class="stat"><strong>{user_count}</strong><span>Users</span></div>
              <div class="stat"><strong>{otp_count}</strong><span>OTP Tokens</span></div>
            </div>
          </header>

          <section>
            <div class="section-head">
              <h2>Users</h2>
              <span>Showing latest 50</span>
            </div>
            <div class="table-wrap">
              <table>
                <thead><tr>{"".join(f"<th>{header}</th>" for header in user_headers)}</tr></thead>
                <tbody>{render_rows(user_headers, user_rows)}</tbody>
              </table>
            </div>
          </section>

          <section>
            <div class="section-head">
              <h2>OTP Tokens</h2>
              <span>Showing latest 50</span>
            </div>
            <div class="table-wrap">
              <table>
                <thead><tr>{"".join(f"<th>{header}</th>" for header in otp_headers)}</tr></thead>
                <tbody>{render_rows(otp_headers, otp_rows)}</tbody>
              </table>
            </div>
          </section>
        </main>
      </body>
    </html>
    """
    return HTMLResponse(html)
