from fastapi import APIRouter, Request, Depends, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import Optional
import json

from ..database import get_db
from ..models import UserProfile, JobCondition
from ..services.matching_service import recalculate_all_scores

router = APIRouter(prefix="/profile", tags=["profile"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def get_profile(request: Request, db: Session = Depends(get_db)):
    profile = db.query(UserProfile).first()
    if not profile:
        profile = UserProfile(
            name="", name_kana="", birth_date="", gender="", address="",
            phone="", email="", education=[], work_history=[], skills=[],
            certifications=[], self_pr=""
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)

    return templates.TemplateResponse("profile.html", {
        "request": request,
        "profile": profile,
        "page_title": "プロフィール"
    })


@router.post("/update")
async def update_profile(
    request: Request,
    name: str = Form(""),
    name_kana: str = Form(""),
    birth_date: str = Form(""),
    gender: str = Form(""),
    address: str = Form(""),
    phone: str = Form(""),
    email: str = Form(""),
    self_pr: str = Form(""),
    skills_json: str = Form("[]"),
    education_json: str = Form("[]"),
    work_history_json: str = Form("[]"),
    certifications_json: str = Form("[]"),
    db: Session = Depends(get_db)
):
    profile = db.query(UserProfile).first()
    if not profile:
        profile = UserProfile()
        db.add(profile)

    profile.name = name
    profile.name_kana = name_kana
    profile.birth_date = birth_date
    profile.gender = gender
    profile.address = address
    profile.phone = phone
    profile.email = email
    profile.self_pr = self_pr

    try:
        profile.skills = json.loads(skills_json) if skills_json else []
    except json.JSONDecodeError:
        profile.skills = []

    try:
        profile.education = json.loads(education_json) if education_json else []
    except json.JSONDecodeError:
        profile.education = []

    try:
        profile.work_history = json.loads(work_history_json) if work_history_json else []
    except json.JSONDecodeError:
        profile.work_history = []

    try:
        profile.certifications = json.loads(certifications_json) if certifications_json else []
    except json.JSONDecodeError:
        profile.certifications = []

    db.commit()

    # Recalculate match scores
    recalculate_all_scores(db)

    return RedirectResponse(url="/profile", status_code=303)
