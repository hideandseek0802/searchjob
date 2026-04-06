from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class UserProfileBase(BaseModel):
    name: str = ""
    name_kana: str = ""
    birth_date: str = ""
    gender: str = ""
    address: str = ""
    phone: str = ""
    email: str = ""
    education: List[Any] = []
    work_history: List[Any] = []
    skills: List[str] = []
    certifications: List[Any] = []
    self_pr: str = ""


class UserProfileCreate(UserProfileBase):
    pass


class UserProfileUpdate(UserProfileBase):
    pass


class UserProfileSchema(UserProfileBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class JobConditionBase(BaseModel):
    desired_salary_min: int = 0
    desired_salary_max: int = 0
    desired_locations: List[str] = []
    desired_industries: List[str] = []
    desired_job_types: List[str] = []
    work_style: dict = {}
    employment_type: str = "正社員"
    desired_company_size: List[str] = []
    other_conditions: str = ""


class JobConditionCreate(JobConditionBase):
    pass


class JobConditionUpdate(JobConditionBase):
    pass


class JobConditionSchema(JobConditionBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CompanyBase(BaseModel):
    name: str
    industry: str = ""
    company_size: str = ""
    location: str = ""
    website: str = ""
    job_title: str = ""
    job_description: str = ""
    required_skills: List[str] = []
    preferred_skills: List[str] = []
    salary_min: int = 0
    salary_max: int = 0
    work_style: dict = {}
    employment_type: str = "正社員"
    application_deadline: str = ""
    status: str = "検討中"
    notes: str = ""


class CompanyCreate(CompanyBase):
    pass


class CompanyUpdate(CompanyBase):
    pass


class CompanySchema(CompanyBase):
    id: int
    match_score: float = 0.0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class GeneratedDocumentSchema(BaseModel):
    id: int
    company_id: int
    document_type: str
    content: dict
    html_content: str
    generated_at: datetime
    version: int

    class Config:
        from_attributes = True
