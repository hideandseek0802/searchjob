import os
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse

from .database import engine, SessionLocal, Base
from . import models
from .routers import companies, profile, conditions, documents
from .services.matching_service import recalculate_all_scores

# Create all tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="求職活動管理システム", version="1.0.0")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="app/templates")

# Include routers
app.include_router(companies.router)
app.include_router(profile.router)
app.include_router(conditions.router)
app.include_router(documents.router)


def init_sample_data():
    """Initialize the database with sample data if empty."""
    from datetime import datetime, date
    db = SessionLocal()
    try:
        # Check if data already exists
        if db.query(models.UserProfile).count() > 0:
            return

        # Sample UserProfile
        sample_profile = models.UserProfile(
            name="山田 太郎",
            name_kana="ヤマダ タロウ",
            birth_date="1990-05-15",
            gender="男性",
            address="東京都渋谷区渋谷1-2-3",
            phone="090-1234-5678",
            email="yamada.taro@example.com",
            education=[
                {
                    "school": "東京大学",
                    "department": "工学部 情報工学科",
                    "graduation_year": "2013",
                    "degree": "学士"
                },
                {
                    "school": "東京大学大学院",
                    "department": "情報理工学系研究科",
                    "graduation_year": "2015",
                    "degree": "修士"
                }
            ],
            work_history=[
                {
                    "company": "株式会社テックイノベーション",
                    "department": "システム開発部",
                    "position": "ソフトウェアエンジニア",
                    "start_date": "2015-04",
                    "end_date": "2019-03",
                    "description": "Webアプリケーションの設計・開発・保守を担当。Python/Djangoを使用したバックエンド開発、ReactによるSPA開発を経験。チームリードとして5名のメンバーをマネジメント。"
                },
                {
                    "company": "グローバルソフト株式会社",
                    "department": "プロダクト開発部",
                    "position": "シニアエンジニア",
                    "start_date": "2019-04",
                    "end_date": "",
                    "description": "クラウドネイティブアプリケーションの開発リード。AWS/GCPを活用したマイクロサービスアーキテクチャの設計・実装。CI/CDパイプラインの構築・改善。技術面接官としても活動。"
                }
            ],
            skills=["Python", "JavaScript", "TypeScript", "React", "FastAPI", "Django", "AWS", "GCP", "Docker", "Kubernetes", "PostgreSQL", "MySQL", "Redis", "Git", "Linux"],
            certifications=[
                {"name": "AWS認定ソリューションアーキテクト - プロフェッショナル", "date": "2021-06"},
                {"name": "情報処理安全確保支援士", "date": "2020-10"},
                {"name": "TOEIC 850点", "date": "2022-03"}
            ],
            self_pr="約10年のソフトウェア開発経験を持ち、バックエンドからフロントエンド、インフラまで幅広い技術スタックに対応できます。チームをリードした経験もあり、技術的課題の解決と共にチームの成長にも貢献してきました。新しい技術への適応力が高く、常に最新のトレンドをキャッチアップしています。"
        )
        db.add(sample_profile)

        # Sample JobCondition
        sample_condition = models.JobCondition(
            desired_salary_min=60,
            desired_salary_max=90,
            desired_locations=["東京都", "神奈川県"],
            desired_industries=["IT・ソフトウェア", "インターネット・Web"],
            desired_job_types=["バックエンドエンジニア", "フルスタックエンジニア", "テックリード"],
            work_style={"remote": True, "flex": True, "full_remote": False},
            employment_type="正社員",
            desired_company_size=["中小企業（100-999名）", "大企業（1000名以上）"],
            other_conditions="裁量労働制または完全フレックス希望。技術的成長が見込める環境を重視。"
        )
        db.add(sample_condition)

        # Sample Companies
        companies_data = [
            models.Company(
                name="株式会社クラウドテック",
                industry="IT・ソフトウェア",
                company_size="中小企業（100-999名）",
                location="東京都渋谷区",
                website="https://cloudtech.example.com",
                job_title="シニアバックエンドエンジニア",
                job_description="""クラウドネイティブなSaaSプラットフォームの開発をリードしていただきます。

【業務内容】
・PythonによるAPIサーバーの設計・開発
・AWSを活用したインフラ構築・運用
・マイクロサービスアーキテクチャの設計
・コードレビュー、技術的意思決定
・新メンバーのメンタリング

【技術スタック】
バックエンド: Python (FastAPI), Go
インフラ: AWS (ECS, RDS, ElastiCache)
DB: PostgreSQL, Redis
その他: Docker, Kubernetes, Terraform""",
                required_skills=["Python", "AWS", "Docker", "PostgreSQL"],
                preferred_skills=["Kubernetes", "Go", "Terraform", "FastAPI"],
                salary_min=65,
                salary_max=90,
                work_style={"remote": True, "flex": True, "full_remote": False},
                employment_type="正社員",
                application_deadline="2026-05-31",
                status="応募予定",
                notes="技術ブログが充実していて技術力が高そう。面接では設計の話をしたい。"
            ),
            models.Company(
                name="グローバルAI株式会社",
                industry="インターネット・Web",
                company_size="大企業（1000名以上）",
                location="東京都千代田区",
                website="https://globalai.example.com",
                job_title="MLOpsエンジニア",
                job_description="""AI/MLプロダクトの本番環境への展開・運用を担当するMLOpsエンジニアを募集します。

【業務内容】
・MLパイプラインの設計・構築・運用
・モデルの本番デプロイメント自動化
・監視・モニタリング基盤の整備
・データエンジニアリング基盤の改善
・ML研究者との協業

【技術スタック】
言語: Python, SQL
ML基盤: Kubeflow, MLflow, Airflow
クラウド: GCP (Vertex AI, BigQuery, GKE)
その他: Docker, Kubernetes, Terraform""",
                required_skills=["Python", "GCP", "Docker", "Kubernetes"],
                preferred_skills=["MLflow", "Airflow", "BigQuery", "Terraform"],
                salary_min=70,
                salary_max=100,
                work_style={"remote": True, "flex": True, "full_remote": True},
                employment_type="正社員",
                application_deadline="2026-06-15",
                status="検討中",
                notes="完全リモート可能。AIの最前線で働けるが、MLの専門知識が必要かもしれない。"
            ),
            models.Company(
                name="フィンテックソリューションズ株式会社",
                industry="金融・保険",
                company_size="中小企業（100-999名）",
                location="東京都港区",
                website="https://fintechsolutions.example.com",
                job_title="テックリード（バックエンド）",
                job_description="""決済・送金サービスのバックエンド開発をリードするテックリードを募集します。

【業務内容】
・決済システムのアーキテクチャ設計
・セキュリティ要件を考慮した実装
・チームメンバー（5-8名）の技術的リード
・パフォーマンス改善・スケーラビリティ向上
・外部APIとの連携実装

【技術スタック】
バックエンド: Python (Django REST Framework), Java (Spring Boot)
インフラ: AWS
DB: MySQL, Redis
セキュリティ: OAuth2, JWT""",
                required_skills=["Python", "AWS", "MySQL", "セキュリティ"],
                preferred_skills=["Django", "Java", "Redis", "OAuth2"],
                salary_min=75,
                salary_max=95,
                work_style={"remote": True, "flex": False, "full_remote": False},
                employment_type="正社員",
                application_deadline="2026-05-15",
                status="書類選考中",
                notes="金融系なのでセキュリティ知識が重要。年収レンジが良い。書類提出済み。"
            ),
        ]

        for company in companies_data:
            db.add(company)

        db.commit()

        # Recalculate match scores
        recalculate_all_scores(db)

    finally:
        db.close()


@app.on_event("startup")
async def startup_event():
    init_sample_data()


@app.get("/")
async def root(request: Request):
    db = SessionLocal()
    try:
        from .models import Company, UserProfile
        from sqlalchemy import func

        total_companies = db.query(Company).count()

        # Status breakdown
        status_counts = {}
        statuses = ["検討中", "応募予定", "応募済み", "書類選考中", "面接中", "内定", "不採用", "辞退"]
        for status in statuses:
            count = db.query(Company).filter(Company.status == status).count()
            if count > 0:
                status_counts[status] = count

        # Recent companies
        recent_companies = db.query(Company).order_by(Company.created_at.desc()).limit(5).all()

        # Top matched companies
        top_matched = db.query(Company).order_by(Company.match_score.desc()).limit(5).all()

        profile = db.query(UserProfile).first()

        return templates.TemplateResponse("index.html", {
            "request": request,
            "total_companies": total_companies,
            "status_counts": status_counts,
            "recent_companies": recent_companies,
            "top_matched": top_matched,
            "profile": profile,
            "page_title": "ダッシュボード"
        })
    finally:
        db.close()
