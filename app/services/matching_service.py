from ..models import UserProfile, JobCondition, Company
from sqlalchemy.orm import Session
import json


def calculate_salary_score(condition: JobCondition, company: Company) -> float:
    """Salary match: 0-25 points"""
    if not condition or condition.desired_salary_min == 0:
        return 12.5  # Neutral if no preference set

    c_min = condition.desired_salary_min
    c_max = condition.desired_salary_max if condition.desired_salary_max > 0 else c_min * 2

    co_min = company.salary_min
    co_max = company.salary_max if company.salary_max > 0 else co_min

    if co_min == 0 and co_max == 0:
        return 12.5  # Neutral if company didn't specify

    # Check if ranges overlap
    if co_max >= c_min and co_min <= c_max:
        # Full overlap: check how well it covers
        overlap_min = max(c_min, co_min)
        overlap_max = min(c_max, co_max)
        overlap = overlap_max - overlap_min

        desired_range = c_max - c_min if c_max > c_min else 1
        coverage = min(overlap / max(desired_range, 1), 1.0)
        return 12.5 + 12.5 * coverage
    elif co_max < c_min:
        # Company pays less than desired
        gap_ratio = (c_min - co_max) / c_min
        return max(0, 25 * (1 - gap_ratio * 2))
    else:
        # Company pays more than desired max - still good
        return 22.0


def calculate_location_score(condition: JobCondition, company: Company) -> float:
    """Location match: 0-20 points"""
    if not condition or not condition.desired_locations:
        return 10.0  # Neutral

    if not company.location:
        return 10.0

    # Check if any desired location matches company location
    for loc in condition.desired_locations:
        if loc in company.location or company.location in loc:
            return 20.0

    # Check for remote work
    work_style = condition.work_style or {}
    if work_style.get("full_remote"):
        company_ws = company.work_style or {}
        if company_ws.get("full_remote") or company_ws.get("remote"):
            return 18.0

    # No match, but check if it's Tokyo area
    tokyo_areas = ["東京", "神奈川", "埼玉", "千葉"]
    for area in tokyo_areas:
        if area in company.location:
            return 5.0

    return 0.0


def calculate_industry_score(condition: JobCondition, company: Company) -> float:
    """Industry match: 0-20 points"""
    if not condition or not condition.desired_industries:
        return 10.0  # Neutral

    if not company.industry:
        return 10.0

    for industry in condition.desired_industries:
        if industry in company.industry or company.industry in industry:
            return 20.0

    return 0.0


def calculate_skills_score(profile: UserProfile, company: Company) -> float:
    """Skills match: 0-25 points"""
    if not profile or not profile.skills:
        return 0.0

    required = company.required_skills or []
    preferred = company.preferred_skills or []

    if not required and not preferred:
        return 12.5  # Neutral

    user_skills_lower = [s.lower() for s in profile.skills]

    required_matched = 0
    for skill in required:
        if any(skill.lower() in us or us in skill.lower() for us in user_skills_lower):
            required_matched += 1

    preferred_matched = 0
    for skill in preferred:
        if any(skill.lower() in us or us in skill.lower() for us in user_skills_lower):
            preferred_matched += 1

    required_ratio = required_matched / len(required) if required else 1.0
    preferred_ratio = preferred_matched / len(preferred) if preferred else 0.0

    # Required skills worth 20 points, preferred 5 points
    score = required_ratio * 20 + preferred_ratio * 5
    return min(score, 25.0)


def calculate_workstyle_score(condition: JobCondition, company: Company) -> float:
    """Work style match: 0-10 points"""
    if not condition:
        return 5.0

    cond_ws = condition.work_style or {}
    comp_ws = company.work_style or {}

    if not cond_ws:
        return 5.0

    score = 0.0
    checks = 0

    if "full_remote" in cond_ws:
        checks += 1
        if cond_ws["full_remote"] and comp_ws.get("full_remote"):
            score += 1
        elif not cond_ws["full_remote"]:
            score += 0.5

    if "remote" in cond_ws:
        checks += 1
        if cond_ws["remote"] and (comp_ws.get("remote") or comp_ws.get("full_remote")):
            score += 1
        elif not cond_ws["remote"]:
            score += 0.5

    if "flex" in cond_ws:
        checks += 1
        if cond_ws["flex"] and comp_ws.get("flex"):
            score += 1
        elif not cond_ws["flex"]:
            score += 0.5

    if checks == 0:
        return 5.0

    return (score / checks) * 10


def calculate_match_score(profile: UserProfile, condition: JobCondition, company: Company) -> float:
    """Calculate overall match score 0-100"""
    salary = calculate_salary_score(condition, company)
    location = calculate_location_score(condition, company)
    industry = calculate_industry_score(condition, company)
    skills = calculate_skills_score(profile, company)
    workstyle = calculate_workstyle_score(condition, company)

    total = salary + location + industry + skills + workstyle
    return round(min(total, 100.0), 1)


def recalculate_all_scores(db: Session):
    """Recalculate match scores for all companies"""
    from ..models import UserProfile, JobCondition, Company

    profile = db.query(UserProfile).first()
    condition = db.query(JobCondition).first()
    companies = db.query(Company).all()

    for company in companies:
        score = calculate_match_score(profile, condition, company)
        company.match_score = score

    db.commit()
    return len(companies)
