import os
import json
import anthropic
from datetime import datetime
from typing import Tuple, Dict, Any

from ..models import UserProfile, Company


def get_client():
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY environment variable is not set")
    return anthropic.Anthropic(api_key=api_key)


def format_profile_for_prompt(profile: UserProfile) -> str:
    """Format user profile data for Claude prompt."""
    lines = []
    lines.append(f"氏名: {profile.name} ({profile.name_kana})")
    lines.append(f"生年月日: {profile.birth_date}")
    lines.append(f"性別: {profile.gender}")
    lines.append(f"住所: {profile.address}")
    lines.append(f"電話: {profile.phone}")
    lines.append(f"メール: {profile.email}")

    if profile.education:
        lines.append("\n【学歴】")
        for edu in profile.education:
            lines.append(f"- {edu.get('school', '')} {edu.get('department', '')} {edu.get('graduation_year', '')}年卒 ({edu.get('degree', '')})")

    if profile.work_history:
        lines.append("\n【職歴】")
        for job in profile.work_history:
            end = job.get('end_date', '') or '現在'
            lines.append(f"- {job.get('company', '')} / {job.get('department', '')} / {job.get('position', '')}")
            lines.append(f"  期間: {job.get('start_date', '')} 〜 {end}")
            lines.append(f"  業務: {job.get('description', '')}")

    if profile.skills:
        lines.append(f"\n【スキル】{', '.join(profile.skills)}")

    if profile.certifications:
        lines.append("\n【資格・認定】")
        for cert in profile.certifications:
            lines.append(f"- {cert.get('name', '')} ({cert.get('date', '')})")

    if profile.self_pr:
        lines.append(f"\n【自己PR】\n{profile.self_pr}")

    return "\n".join(lines)


def format_company_for_prompt(company: Company) -> str:
    """Format company data for Claude prompt."""
    lines = []
    lines.append(f"企業名: {company.name}")
    lines.append(f"業界: {company.industry}")
    lines.append(f"企業規模: {company.company_size}")
    lines.append(f"所在地: {company.location}")
    lines.append(f"募集職種: {company.job_title}")
    lines.append(f"\n【仕事内容】\n{company.job_description}")

    if company.required_skills:
        lines.append(f"\n【必須スキル】{', '.join(company.required_skills)}")

    if company.preferred_skills:
        lines.append(f"【歓迎スキル】{', '.join(company.preferred_skills)}")

    if company.salary_min > 0:
        lines.append(f"給与: {company.salary_min}万円〜{company.salary_max}万円/月")

    ws = company.work_style or {}
    ws_items = []
    if ws.get("full_remote"):
        ws_items.append("フルリモート")
    elif ws.get("remote"):
        ws_items.append("リモートワーク可")
    if ws.get("flex"):
        ws_items.append("フレックスタイム")
    if ws_items:
        lines.append(f"勤務形態: {', '.join(ws_items)}")

    lines.append(f"雇用形態: {company.employment_type}")

    return "\n".join(lines)


def generate_career_history(profile: UserProfile, company: Company) -> Tuple[Dict[str, Any], str]:
    """Generate 職務経歴書 using Claude API."""
    client = get_client()

    profile_text = format_profile_for_prompt(profile)
    company_text = format_company_for_prompt(company)

    prompt = f"""以下のユーザープロフィールと企業情報を基に、この企業に最適化された職務経歴書を作成してください。

# ユーザープロフィール
{profile_text}

# 企業情報
{company_text}

# 指示
- 企業の求める人物像・スキルに合わせて内容を最適化してください
- 具体的な数字や成果を含めてください
- 日本語のビジネス文書として適切な文体で記述してください
- 志望動機はこの企業に特化した内容にしてください

# 出力形式
以下のJSON形式のみで出力してください（他のテキストは不要）：
{{
  "summary": "職務要約（3-4文、この企業向けに最適化）",
  "work_history": [
    {{
      "company": "会社名",
      "period": "期間（例: 2015年4月〜2019年3月）",
      "position": "役職",
      "description": "業務内容の詳細説明",
      "achievements": ["具体的な実績1", "具体的な実績2"]
    }}
  ],
  "skills": [
    {{
      "category": "カテゴリ名（例: プログラミング言語）",
      "items": ["スキル1（経験年数・レベル）", "スキル2"]
    }}
  ],
  "certifications": ["資格1 取得年月", "資格2 取得年月"],
  "motivation": "志望動機（この企業に特化した内容、200-300字）",
  "self_pr": "自己PR（この企業の求める人物像に合わせた内容、200-300字）"
}}"""

    message = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}]
    )

    response_text = message.content[0].text.strip()

    # Parse JSON from response
    try:
        # Try to extract JSON if wrapped in markdown code blocks
        if "```json" in response_text:
            start = response_text.find("```json") + 7
            end = response_text.rfind("```")
            response_text = response_text[start:end].strip()
        elif "```" in response_text:
            start = response_text.find("```") + 3
            end = response_text.rfind("```")
            response_text = response_text[start:end].strip()

        content = json.loads(response_text)
    except json.JSONDecodeError:
        content = {
            "summary": "職務要約の生成中にエラーが発生しました",
            "work_history": [],
            "skills": [],
            "certifications": [],
            "motivation": response_text,
            "self_pr": ""
        }

    # Generate HTML
    html_content = render_career_history_html(content, profile, company)

    return content, html_content


def render_career_history_html(content: dict, profile: UserProfile, company: Company) -> str:
    """Render career history as HTML."""
    now = datetime.now()
    date_str = now.strftime("%Y年%m月%d日")

    work_history_html = ""
    for job in content.get("work_history", []):
        achievements = job.get("achievements", [])
        ach_html = "".join(f"<li>{a}</li>" for a in achievements)
        work_history_html += f"""
        <div class="work-entry">
            <div class="work-header">
                <span class="work-company">{job.get('company', '')}</span>
                <span class="work-period">{job.get('period', '')}</span>
            </div>
            <div class="work-position">{job.get('position', '')}</div>
            <div class="work-description">{job.get('description', '').replace(chr(10), '<br>')}</div>
            {'<ul class="achievements">' + ach_html + '</ul>' if achievements else ''}
        </div>"""

    skills_html = ""
    for skill_group in content.get("skills", []):
        items = skill_group.get("items", [])
        items_html = "".join(f"<span class='skill-tag'>{item}</span>" for item in items)
        skills_html += f"""
        <div class="skill-group">
            <div class="skill-category">{skill_group.get('category', '')}</div>
            <div class="skill-items">{items_html}</div>
        </div>"""

    certs = content.get("certifications", [])
    certs_html = "".join(f"<li>{c}</li>" for c in certs)

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<title>職務経歴書 - {profile.name}</title>
<style>
  @page {{ size: A4; margin: 20mm; }}
  body {{ font-family: 'Noto Sans JP', 'Hiragino Sans', sans-serif; font-size: 10pt; color: #333; line-height: 1.6; }}
  .doc-title {{ text-align: center; font-size: 18pt; font-weight: bold; margin-bottom: 5mm; letter-spacing: 0.1em; }}
  .doc-date {{ text-align: right; margin-bottom: 8mm; }}
  .section {{ margin-bottom: 8mm; }}
  .section-title {{ font-size: 12pt; font-weight: bold; border-bottom: 2px solid #2563eb; padding-bottom: 2mm; margin-bottom: 4mm; color: #1e40af; }}
  .summary {{ background: #f0f4ff; padding: 4mm; border-radius: 3mm; line-height: 1.8; }}
  .work-entry {{ margin-bottom: 5mm; padding-bottom: 5mm; border-bottom: 1px solid #e5e7eb; }}
  .work-entry:last-child {{ border-bottom: none; }}
  .work-header {{ display: flex; justify-content: space-between; margin-bottom: 1mm; }}
  .work-company {{ font-weight: bold; font-size: 11pt; }}
  .work-period {{ color: #6b7280; }}
  .work-position {{ color: #4b5563; margin-bottom: 2mm; }}
  .work-description {{ margin-bottom: 2mm; }}
  .achievements {{ margin: 2mm 0 0 4mm; padding-left: 4mm; }}
  .achievements li {{ margin-bottom: 1mm; }}
  .skill-group {{ margin-bottom: 3mm; display: flex; align-items: flex-start; gap: 3mm; }}
  .skill-category {{ font-weight: bold; min-width: 35mm; color: #374151; }}
  .skill-items {{ display: flex; flex-wrap: wrap; gap: 2mm; }}
  .skill-tag {{ background: #dbeafe; color: #1e40af; padding: 0.5mm 3mm; border-radius: 3mm; font-size: 9pt; }}
  .motivation-text, .selfpr-text {{ line-height: 1.9; }}
  @media print {{ body {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }} }}
</style>
</head>
<body>
<div class="doc-title">職務経歴書</div>
<div class="doc-date">{date_str}現在</div>

<div class="section">
  <div class="section-title">職務要約</div>
  <div class="summary">{content.get('summary', '').replace(chr(10), '<br>')}</div>
</div>

<div class="section">
  <div class="section-title">職務経歴</div>
  {work_history_html}
</div>

<div class="section">
  <div class="section-title">保有スキル</div>
  {skills_html}
</div>

{'<div class="section"><div class="section-title">資格・認定</div><ul>' + certs_html + '</ul></div>' if certs else ''}

<div class="section">
  <div class="section-title">志望動機</div>
  <div class="motivation-text">{content.get('motivation', '').replace(chr(10), '<br>')}</div>
</div>

<div class="section">
  <div class="section-title">自己PR</div>
  <div class="selfpr-text">{content.get('self_pr', '').replace(chr(10), '<br>')}</div>
</div>

<div style="text-align: right; margin-top: 10mm;">氏名: {profile.name} &nbsp;&nbsp;&nbsp; 印</div>
</body>
</html>"""


def generate_rirekisho(profile: UserProfile, company: Company) -> Tuple[Dict[str, Any], str]:
    """Generate 履歴書 using Claude API."""
    client = get_client()

    profile_text = format_profile_for_prompt(profile)
    company_text = format_company_for_prompt(company)

    prompt = f"""以下のユーザープロフィールと企業情報を基に、この企業への応募に最適化された履歴書の内容を作成してください。

# ユーザープロフィール
{profile_text}

# 企業情報
{company_text}

# 指示
- 日本の標準的な履歴書フォーマットに従ってください
- 志望動機と自己PRはこの企業に特化した内容にしてください
- 簡潔かつ的確な文章にしてください

# 出力形式
以下のJSON形式のみで出力してください：
{{
  "personal_info": {{
    "name": "氏名",
    "name_kana": "ふりがな",
    "birth_date": "生年月日",
    "gender": "性別",
    "address": "住所",
    "phone": "電話番号",
    "email": "メールアドレス"
  }},
  "education": [
    {{"year_month": "年月", "description": "学校名・学部・学科 入学/卒業"}}
  ],
  "work_history": [
    {{"year_month": "年月", "description": "会社名・職種 入社/退社"}}
  ],
  "licenses": [
    {{"year_month": "年月", "description": "資格名 取得"}}
  ],
  "motivation": "志望動機（150-200字）",
  "self_pr": "自己PR（150-200字）",
  "commute_time": "通勤時間（目安）",
  "dependents": "扶養家族数",
  "health": "健康状態"
}}"""

    message = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}]
    )

    response_text = message.content[0].text.strip()

    try:
        if "```json" in response_text:
            start = response_text.find("```json") + 7
            end = response_text.rfind("```")
            response_text = response_text[start:end].strip()
        elif "```" in response_text:
            start = response_text.find("```") + 3
            end = response_text.rfind("```")
            response_text = response_text[start:end].strip()

        content = json.loads(response_text)
    except json.JSONDecodeError:
        # Fallback: build content from profile data directly
        content = build_rirekisho_from_profile(profile)
        content["motivation"] = response_text[:300] if len(response_text) > 300 else response_text

    html_content = render_rirekisho_html(content, profile, company)
    return content, html_content


def build_rirekisho_from_profile(profile: UserProfile) -> dict:
    """Build rirekisho content directly from profile when API fails."""
    education_entries = []
    for edu in (profile.education or []):
        year = edu.get("graduation_year", "")
        education_entries.append({
            "year_month": f"{year}年3月",
            "description": f"{edu.get('school', '')} {edu.get('department', '')} 卒業"
        })

    work_entries = []
    for job in (profile.work_history or []):
        start = job.get("start_date", "").replace("-", "年", 1).replace("-", "月")
        work_entries.append({
            "year_month": start,
            "description": f"{job.get('company', '')} 入社"
        })
        end = job.get("end_date", "")
        if end:
            end_fmt = end.replace("-", "年", 1).replace("-", "月")
            work_entries.append({
                "year_month": end_fmt,
                "description": "退社"
            })

    licenses = []
    for cert in (profile.certifications or []):
        date = cert.get("date", "").replace("-", "年", 1) + "月"
        licenses.append({
            "year_month": date,
            "description": f"{cert.get('name', '')} 取得"
        })

    return {
        "personal_info": {
            "name": profile.name,
            "name_kana": profile.name_kana,
            "birth_date": profile.birth_date,
            "gender": profile.gender,
            "address": profile.address,
            "phone": profile.phone,
            "email": profile.email
        },
        "education": education_entries,
        "work_history": work_entries,
        "licenses": licenses,
        "motivation": "",
        "self_pr": profile.self_pr or "",
        "commute_time": "調査中",
        "dependents": "0名",
        "health": "良好"
    }


def render_rirekisho_html(content: dict, profile: UserProfile, company: Company) -> str:
    """Render rirekisho as HTML."""
    now = datetime.now()
    date_str = now.strftime("%Y年%m月%d日")
    pi = content.get("personal_info", {})

    def make_rows(entries, label):
        rows = ""
        for i, entry in enumerate(entries):
            rows += f"""<tr>
                <td class="year-col">{entry.get('year_month', '')}</td>
                <td>{entry.get('description', '')}</td>
            </tr>"""
        return rows

    edu_rows = make_rows(content.get("education", []), "学歴")
    work_rows = make_rows(content.get("work_history", []), "職歴")
    license_rows = make_rows(content.get("licenses", []), "免許・資格")

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<title>履歴書 - {pi.get('name', '')}</title>
<style>
  @page {{ size: A4; margin: 10mm; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Noto Sans JP', 'Hiragino Sans', sans-serif; font-size: 9pt; color: #000; }}
  .rirekisho {{ width: 100%; max-width: 190mm; margin: 0 auto; border: 1px solid #000; }}
  .doc-header {{ text-align: center; padding: 3mm; border-bottom: 1px solid #000; }}
  .doc-title {{ font-size: 16pt; font-weight: bold; letter-spacing: 0.3em; }}
  .doc-date {{ font-size: 9pt; text-align: right; padding: 2mm 3mm; }}
  table {{ width: 100%; border-collapse: collapse; }}
  td, th {{ border: 1px solid #000; padding: 1.5mm 2mm; vertical-align: top; }}
  .section-label {{ background: #e8eaf6; font-weight: bold; text-align: center; width: 12mm; writing-mode: vertical-rl; text-orientation: mixed; }}
  .label {{ background: #f5f5f5; font-weight: bold; width: 25mm; font-size: 8pt; }}
  .year-col {{ width: 20mm; font-size: 8pt; }}
  .personal-table td {{ padding: 2mm; }}
  .photo-cell {{ width: 30mm; height: 40mm; text-align: center; vertical-align: middle; border: 1px solid #000; color: #999; font-size: 8pt; }}
  .history-table td {{ font-size: 8pt; }}
  .section-header {{ background: #c8d8e8; font-weight: bold; font-size: 9pt; padding: 1.5mm; }}
  @media print {{
    body {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
    .no-print {{ display: none; }}
  }}
</style>
</head>
<body>
<div class="rirekisho">
  <div class="doc-header">
    <div class="doc-title">履　歴　書</div>
  </div>
  <div class="doc-date">{date_str}現在</div>

  <table class="personal-table">
    <tr>
      <td class="label">ふりがな</td>
      <td>{pi.get('name_kana', '')}</td>
      <td rowspan="3" class="photo-cell">写真<br>（3×4cm）</td>
    </tr>
    <tr>
      <td class="label">氏名</td>
      <td style="font-size:12pt; font-weight:bold;">{pi.get('name', '')}</td>
    </tr>
    <tr>
      <td class="label">生年月日</td>
      <td>{pi.get('birth_date', '')}　性別: {pi.get('gender', '')}</td>
    </tr>
    <tr>
      <td class="label">住所</td>
      <td colspan="2">{pi.get('address', '')}</td>
    </tr>
    <tr>
      <td class="label">電話</td>
      <td>{pi.get('phone', '')}</td>
      <td>{pi.get('email', '')}</td>
    </tr>
  </table>

  <table class="history-table">
    <tr><td colspan="2" class="section-header">学歴・職歴</td></tr>
    <tr><td colspan="2" class="section-header" style="background:#f0f0f0; font-size:8pt; font-weight:normal;">学歴</td></tr>
    {edu_rows}
    <tr><td colspan="2" class="section-header" style="background:#f0f0f0; font-size:8pt; font-weight:normal;">職歴</td></tr>
    {work_rows}
    <tr>
      <td colspan="2" style="text-align:right; font-size:8pt;">以上</td>
    </tr>
  </table>

  <table class="history-table">
    <tr><td colspan="2" class="section-header">免許・資格</td></tr>
    {license_rows if license_rows else '<tr><td class="year-col"></td><td></td></tr>'}
  </table>

  <table>
    <tr>
      <td style="width:50%; vertical-align:top;">
        <div class="section-header">志望動機</div>
        <div style="padding:2mm; min-height:25mm; line-height:1.7; font-size:8.5pt;">{content.get('motivation', '').replace(chr(10), '<br>')}</div>
      </td>
      <td style="width:50%; vertical-align:top;">
        <div class="section-header">自己PR</div>
        <div style="padding:2mm; min-height:25mm; line-height:1.7; font-size:8.5pt;">{content.get('self_pr', '').replace(chr(10), '<br>')}</div>
      </td>
    </tr>
  </table>

  <table>
    <tr>
      <td class="label">通勤時間</td>
      <td>{content.get('commute_time', '')}</td>
      <td class="label">扶養家族</td>
      <td>{content.get('dependents', '0名')}</td>
      <td class="label">健康状態</td>
      <td>{content.get('health', '良好')}</td>
    </tr>
  </table>
</div>
</body>
</html>"""
