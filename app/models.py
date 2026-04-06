from sqlalchemy import Column, Integer, String, Text, Float, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, default="")
    name_kana = Column(String(100), default="")
    birth_date = Column(String(20), default="")
    gender = Column(String(10), default="")
    address = Column(String(200), default="")
    phone = Column(String(20), default="")
    email = Column(String(100), default="")
    education = Column(JSON, default=list)
    work_history = Column(JSON, default=list)
    skills = Column(JSON, default=list)
    certifications = Column(JSON, default=list)
    self_pr = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class JobCondition(Base):
    __tablename__ = "job_conditions"

    id = Column(Integer, primary_key=True, index=True)
    desired_salary_min = Column(Integer, default=0)
    desired_salary_max = Column(Integer, default=0)
    desired_locations = Column(JSON, default=list)
    desired_industries = Column(JSON, default=list)
    desired_job_types = Column(JSON, default=list)
    work_style = Column(JSON, default=dict)
    employment_type = Column(String(50), default="正社員")
    desired_company_size = Column(JSON, default=list)
    other_conditions = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    industry = Column(String(100), default="")
    company_size = Column(String(50), default="")
    location = Column(String(100), default="")
    website = Column(String(200), default="")
    job_title = Column(String(200), default="")
    job_description = Column(Text, default="")
    required_skills = Column(JSON, default=list)
    preferred_skills = Column(JSON, default=list)
    salary_min = Column(Integer, default=0)
    salary_max = Column(Integer, default=0)
    work_style = Column(JSON, default=dict)
    employment_type = Column(String(50), default="正社員")
    application_deadline = Column(String(20), default="")
    status = Column(String(50), default="検討中")
    notes = Column(Text, default="")
    match_score = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    documents = relationship("GeneratedDocument", back_populates="company", cascade="all, delete-orphan")


class GeneratedDocument(Base):
    __tablename__ = "generated_documents"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    document_type = Column(String(50), nullable=False)  # 履歴書 / 職務経歴書
    content = Column(JSON, default=dict)
    html_content = Column(Text, default="")
    generated_at = Column(DateTime, default=datetime.utcnow)
    version = Column(Integer, default=1)

    company = relationship("Company", back_populates="documents")
