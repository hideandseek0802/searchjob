from fastapi import APIRouter, Request, Depends, Form, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import Optional
import json

from ..database import get_db
from ..models import Company, UserProfile, GeneratedDocument
from ..services.resume_generator import generate_rirekisho, generate_career_history

router = APIRouter(prefix="/documents", tags=["documents"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def list_documents(request: Request, db: Session = Depends(get_db)):
    documents = db.query(GeneratedDocument).order_by(
        GeneratedDocument.generated_at.desc()
    ).all()

    # Load company names
    companies_map = {}
    for doc in documents:
        if doc.company_id not in companies_map:
            company = db.query(Company).filter(Company.id == doc.company_id).first()
            if company:
                companies_map[doc.company_id] = company.name

    return templates.TemplateResponse("documents/list.html", {
        "request": request,
        "documents": documents,
        "companies_map": companies_map,
        "page_title": "書類一覧"
    })


@router.get("/generate/{company_id}", response_class=HTMLResponse)
async def generate_document_page(request: Request, company_id: int, db: Session = Depends(get_db)):
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    return templates.TemplateResponse("documents/generate.html", {
        "request": request,
        "company": company,
        "page_title": f"{company.name} - 書類作成"
    })


@router.post("/generate/{company_id}")
async def generate_document(
    request: Request,
    company_id: int,
    document_type: str = Form(...),
    db: Session = Depends(get_db)
):
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    profile = db.query(UserProfile).first()
    if not profile:
        raise HTTPException(status_code=400, detail="Profile not found. Please set up your profile first.")

    # Get version number
    existing_count = db.query(GeneratedDocument).filter(
        GeneratedDocument.company_id == company_id,
        GeneratedDocument.document_type == document_type
    ).count()
    version = existing_count + 1

    error_message = None
    content = {}
    html_content = ""

    try:
        if document_type == "履歴書":
            content, html_content = generate_rirekisho(profile, company)
        elif document_type == "職務経歴書":
            content, html_content = generate_career_history(profile, company)
        else:
            raise HTTPException(status_code=400, detail="Invalid document type")
    except Exception as e:
        error_message = str(e)
        content = {"error": error_message}
        html_content = f"<p>エラーが発生しました: {error_message}</p>"

    doc = GeneratedDocument(
        company_id=company_id,
        document_type=document_type,
        content=content,
        html_content=html_content,
        version=version
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    return RedirectResponse(url=f"/documents/{doc.id}", status_code=303)


@router.get("/{document_id}", response_class=HTMLResponse)
async def view_document(request: Request, document_id: int, db: Session = Depends(get_db)):
    doc = db.query(GeneratedDocument).filter(GeneratedDocument.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    company = db.query(Company).filter(Company.id == doc.company_id).first()

    template_name = "documents/resume.html" if doc.document_type == "履歴書" else "documents/career_history.html"

    return templates.TemplateResponse(template_name, {
        "request": request,
        "document": doc,
        "company": company,
        "content": doc.content,
        "page_title": f"{company.name if company else ''} - {doc.document_type}"
    })


@router.post("/{document_id}/delete")
async def delete_document(document_id: int, db: Session = Depends(get_db)):
    doc = db.query(GeneratedDocument).filter(GeneratedDocument.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    company_id = doc.company_id
    db.delete(doc)
    db.commit()

    return RedirectResponse(url=f"/companies/{company_id}", status_code=303)
