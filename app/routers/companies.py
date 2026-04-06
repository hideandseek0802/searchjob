from fastapi import APIRouter, Request, Depends, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import Optional
import json

from ..database import get_db
from ..models import Company, UserProfile, JobCondition, GeneratedDocument
from ..services.matching_service import calculate_match_score, recalculate_all_scores

router = APIRouter(prefix="/companies", tags=["companies"])
templates = Jinja2Templates(directory="app/templates")

STATUSES = ["検討中", "応募予定", "応募済み", "書類選考中", "面接中", "内定", "不採用", "辞退"]
INDUSTRIES = [
    "IT・ソフトウェア", "インターネット・Web", "通信・キャリア", "電機・電子・半導体",
    "金融・保険", "コンサルティング", "広告・メディア", "製造・メーカー",
    "商社・流通", "医療・ヘルスケア", "教育", "不動産・建設", "その他"
]
COMPANY_SIZES = ["スタートアップ（〜30名）", "ベンチャー（30-100名）", "中小企業（100-999名）", "大企業（1000名以上）"]


@router.get("/", response_class=HTMLResponse)
async def list_companies(
    request: Request,
    status: Optional[str] = None,
    industry: Optional[str] = None,
    min_score: Optional[float] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Company)

    if status:
        query = query.filter(Company.status == status)
    if industry:
        query = query.filter(Company.industry == industry)
    if min_score is not None:
        query = query.filter(Company.match_score >= min_score)

    companies = query.order_by(Company.updated_at.desc()).all()

    return templates.TemplateResponse("companies/list.html", {
        "request": request,
        "companies": companies,
        "statuses": STATUSES,
        "industries": INDUSTRIES,
        "selected_status": status,
        "selected_industry": industry,
        "min_score": min_score,
        "page_title": "企業一覧"
    })


@router.get("/new", response_class=HTMLResponse)
async def new_company_form(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse("companies/form.html", {
        "request": request,
        "company": None,
        "statuses": STATUSES,
        "industries": INDUSTRIES,
        "company_sizes": COMPANY_SIZES,
        "page_title": "企業追加"
    })


@router.post("/new")
async def create_company(
    request: Request,
    name: str = Form(...),
    industry: str = Form(""),
    company_size: str = Form(""),
    location: str = Form(""),
    website: str = Form(""),
    job_title: str = Form(""),
    job_description: str = Form(""),
    required_skills: str = Form(""),
    preferred_skills: str = Form(""),
    salary_min: int = Form(0),
    salary_max: int = Form(0),
    remote: Optional[str] = Form(None),
    flex: Optional[str] = Form(None),
    full_remote: Optional[str] = Form(None),
    employment_type: str = Form("正社員"),
    application_deadline: str = Form(""),
    status: str = Form("検討中"),
    notes: str = Form(""),
    db: Session = Depends(get_db)
):
    req_skills = [s.strip() for s in required_skills.split(",") if s.strip()] if required_skills else []
    pref_skills = [s.strip() for s in preferred_skills.split(",") if s.strip()] if preferred_skills else []
    work_style = {
        "remote": remote == "on",
        "flex": flex == "on",
        "full_remote": full_remote == "on"
    }

    company = Company(
        name=name,
        industry=industry,
        company_size=company_size,
        location=location,
        website=website,
        job_title=job_title,
        job_description=job_description,
        required_skills=req_skills,
        preferred_skills=pref_skills,
        salary_min=salary_min,
        salary_max=salary_max,
        work_style=work_style,
        employment_type=employment_type,
        application_deadline=application_deadline,
        status=status,
        notes=notes
    )
    db.add(company)
    db.flush()

    # Calculate match score
    profile = db.query(UserProfile).first()
    condition = db.query(JobCondition).first()
    company.match_score = calculate_match_score(profile, condition, company)

    db.commit()
    db.refresh(company)

    return RedirectResponse(url=f"/companies/{company.id}", status_code=303)


@router.get("/{company_id}", response_class=HTMLResponse)
async def company_detail(request: Request, company_id: int, db: Session = Depends(get_db)):
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    documents = db.query(GeneratedDocument).filter(
        GeneratedDocument.company_id == company_id
    ).order_by(GeneratedDocument.generated_at.desc()).all()

    return templates.TemplateResponse("companies/detail.html", {
        "request": request,
        "company": company,
        "documents": documents,
        "page_title": company.name
    })


@router.get("/{company_id}/edit", response_class=HTMLResponse)
async def edit_company_form(request: Request, company_id: int, db: Session = Depends(get_db)):
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    return templates.TemplateResponse("companies/form.html", {
        "request": request,
        "company": company,
        "statuses": STATUSES,
        "industries": INDUSTRIES,
        "company_sizes": COMPANY_SIZES,
        "page_title": f"{company.name} - 編集"
    })


@router.post("/{company_id}/edit")
async def update_company(
    request: Request,
    company_id: int,
    name: str = Form(...),
    industry: str = Form(""),
    company_size: str = Form(""),
    location: str = Form(""),
    website: str = Form(""),
    job_title: str = Form(""),
    job_description: str = Form(""),
    required_skills: str = Form(""),
    preferred_skills: str = Form(""),
    salary_min: int = Form(0),
    salary_max: int = Form(0),
    remote: Optional[str] = Form(None),
    flex: Optional[str] = Form(None),
    full_remote: Optional[str] = Form(None),
    employment_type: str = Form("正社員"),
    application_deadline: str = Form(""),
    status: str = Form("検討中"),
    notes: str = Form(""),
    db: Session = Depends(get_db)
):
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    req_skills = [s.strip() for s in required_skills.split(",") if s.strip()] if required_skills else []
    pref_skills = [s.strip() for s in preferred_skills.split(",") if s.strip()] if preferred_skills else []
    work_style = {
        "remote": remote == "on",
        "flex": flex == "on",
        "full_remote": full_remote == "on"
    }

    company.name = name
    company.industry = industry
    company.company_size = company_size
    company.location = location
    company.website = website
    company.job_title = job_title
    company.job_description = job_description
    company.required_skills = req_skills
    company.preferred_skills = pref_skills
    company.salary_min = salary_min
    company.salary_max = salary_max
    company.work_style = work_style
    company.employment_type = employment_type
    company.application_deadline = application_deadline
    company.status = status
    company.notes = notes

    # Recalculate match score
    profile = db.query(UserProfile).first()
    condition = db.query(JobCondition).first()
    company.match_score = calculate_match_score(profile, condition, company)

    db.commit()

    return RedirectResponse(url=f"/companies/{company_id}", status_code=303)


@router.post("/{company_id}/delete")
async def delete_company(company_id: int, db: Session = Depends(get_db)):
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    db.delete(company)
    db.commit()

    return RedirectResponse(url="/companies", status_code=303)


@router.post("/{company_id}/recalculate")
async def recalculate_score(company_id: int, db: Session = Depends(get_db)):
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    profile = db.query(UserProfile).first()
    condition = db.query(JobCondition).first()
    company.match_score = calculate_match_score(profile, condition, company)
    db.commit()

    return RedirectResponse(url=f"/companies/{company_id}", status_code=303)
