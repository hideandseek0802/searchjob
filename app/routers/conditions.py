from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import List, Optional
import json

from ..database import get_db
from ..models import JobCondition
from ..services.matching_service import recalculate_all_scores

router = APIRouter(prefix="/conditions", tags=["conditions"])
templates = Jinja2Templates(directory="app/templates")

PREFECTURES = [
    "北海道", "青森県", "岩手県", "宮城県", "秋田県", "山形県", "福島県",
    "茨城県", "栃木県", "群馬県", "埼玉県", "千葉県", "東京都", "神奈川県",
    "新潟県", "富山県", "石川県", "福井県", "山梨県", "長野県", "岐阜県",
    "静岡県", "愛知県", "三重県", "滋賀県", "京都府", "大阪府", "兵庫県",
    "奈良県", "和歌山県", "鳥取県", "島根県", "岡山県", "広島県", "山口県",
    "徳島県", "香川県", "愛媛県", "高知県", "福岡県", "佐賀県", "長崎県",
    "熊本県", "大分県", "宮崎県", "鹿児島県", "沖縄県"
]

INDUSTRIES = [
    "IT・ソフトウェア", "インターネット・Web", "通信・キャリア", "電機・電子・半導体",
    "金融・保険", "コンサルティング", "広告・メディア", "製造・メーカー",
    "商社・流通", "医療・ヘルスケア", "教育", "不動産・建設", "その他"
]

JOB_TYPES = [
    "バックエンドエンジニア", "フロントエンドエンジニア", "フルスタックエンジニア",
    "インフラエンジニア", "SREエンジニア", "データエンジニア", "機械学習エンジニア",
    "セキュリティエンジニア", "テックリード", "エンジニアリングマネージャー",
    "プロジェクトマネージャー", "プロダクトマネージャー", "デザイナー", "その他"
]

COMPANY_SIZES = ["スタートアップ（〜30名）", "ベンチャー（30-100名）", "中小企業（100-999名）", "大企業（1000名以上）"]
EMPLOYMENT_TYPES = ["正社員", "契約社員", "業務委託", "派遣", "パート・アルバイト"]


@router.get("/", response_class=HTMLResponse)
async def get_conditions(request: Request, db: Session = Depends(get_db)):
    condition = db.query(JobCondition).first()
    if not condition:
        condition = JobCondition(
            desired_salary_min=0, desired_salary_max=0,
            desired_locations=[], desired_industries=[], desired_job_types=[],
            work_style={}, employment_type="正社員",
            desired_company_size=[], other_conditions=""
        )
        db.add(condition)
        db.commit()
        db.refresh(condition)

    return templates.TemplateResponse("conditions.html", {
        "request": request,
        "condition": condition,
        "prefectures": PREFECTURES,
        "industries": INDUSTRIES,
        "job_types": JOB_TYPES,
        "company_sizes": COMPANY_SIZES,
        "employment_types": EMPLOYMENT_TYPES,
        "page_title": "希望条件"
    })


@router.post("/update")
async def update_conditions(
    request: Request,
    desired_salary_min: int = Form(0),
    desired_salary_max: int = Form(0),
    employment_type: str = Form("正社員"),
    other_conditions: str = Form(""),
    remote: Optional[str] = Form(None),
    flex: Optional[str] = Form(None),
    full_remote: Optional[str] = Form(None),
    desired_locations_json: str = Form("[]"),
    desired_industries_json: str = Form("[]"),
    desired_job_types_json: str = Form("[]"),
    desired_company_size_json: str = Form("[]"),
    db: Session = Depends(get_db)
):
    condition = db.query(JobCondition).first()
    if not condition:
        condition = JobCondition()
        db.add(condition)

    condition.desired_salary_min = desired_salary_min
    condition.desired_salary_max = desired_salary_max
    condition.employment_type = employment_type
    condition.other_conditions = other_conditions
    condition.work_style = {
        "remote": remote == "on",
        "flex": flex == "on",
        "full_remote": full_remote == "on"
    }

    try:
        condition.desired_locations = json.loads(desired_locations_json)
    except json.JSONDecodeError:
        condition.desired_locations = []

    try:
        condition.desired_industries = json.loads(desired_industries_json)
    except json.JSONDecodeError:
        condition.desired_industries = []

    try:
        condition.desired_job_types = json.loads(desired_job_types_json)
    except json.JSONDecodeError:
        condition.desired_job_types = []

    try:
        condition.desired_company_size = json.loads(desired_company_size_json)
    except json.JSONDecodeError:
        condition.desired_company_size = []

    db.commit()

    # Recalculate match scores
    recalculate_all_scores(db)

    return RedirectResponse(url="/conditions", status_code=303)
