"""Idempotent database seed script for TalentPulse AI ATS.

Creates:
- 3 Roles: super_admin, recruiter, candidate
- 2 Organizations: NovaTech AI Labs, FinScale Systems
- Demo accounts for each role:
    * Super Admin: admin@talentpulse.ai / Admin@123
    * Recruiter:   recruiter@novatech.ai / Recruiter@123
    * Candidate:   candidate@example.com / Candidate@123
- 5 Published Jobs with required & preferred skills
- 6 Candidates with realistic parsed resume profiles, skills, experience & projects
- Applications distributed across pipeline stages
- Real NLP-computed MatchingResult scores
- Scheduled interviews & feedback
- Notifications & audit logs
"""

from datetime import datetime, timedelta, timezone

from app.ai.skills_taxonomy import normalize_skill
from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models import (
    Application,
    AuditLog,
    Candidate,
    CandidateProfile,
    CandidateSkill,
    InterviewFeedback,
    InterviewSchedule,
    Interviewer,
    Job,
    JobSkill,
    Notification,
    Organization,
    ParsedResumeData,
    Recruiter,
    RecruiterNote,
    Resume,
    Role,
    User,
)
from app.services.matching_service import compute_and_save_match


def run_seed() -> None:
    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == "admin@talentpulse.ai").first():
            print("Database already seeded. Skipping.")
            return

        # 1. Roles
        roles = {}
        for rname, desc in [
            ("super_admin", "Platform-wide administrator"),
            ("recruiter", "HR Manager & Talent Acquisition"),
            ("candidate", "Job seeker / applicant"),
        ]:
            role = Role(name=rname, description=desc)
            db.add(role)
            db.flush()
            roles[rname] = role

        # 2. Organizations
        org1 = Organization(
            name="NovaTech AI Labs",
            slug="novatech-ai-labs",
            industry="Artificial Intelligence & SaaS",
            website="https://novatech-ai.example.com",
        )
        org2 = Organization(
            name="FinScale Systems",
            slug="finscale-systems",
            industry="FinTech",
            website="https://finscale.example.com",
        )
        db.add_all([org1, org2])
        db.flush()

        # 3. Core demo users
        admin_user = User(
            email="admin@talentpulse.ai",
            hashed_password=hash_password("Admin@123"),
            full_name="Aarav Mehta",
            phone="+91-98201-11001",
            role_id=roles["super_admin"].id,
            organization_id=org1.id,
        )
        recruiter_user = User(
            email="recruiter@novatech.ai",
            hashed_password=hash_password("Recruiter@123"),
            full_name="Priya Sharma",
            phone="+91-98201-22002",
            role_id=roles["recruiter"].id,
            organization_id=org1.id,
        )
        cand_user = User(
            email="candidate@example.com",
            hashed_password=hash_password("Candidate@123"),
            full_name="Rohan Kapoor",
            phone="+91-98111-33003",
            role_id=roles["candidate"].id,
            organization_id=org1.id,
        )
        db.add_all([admin_user, recruiter_user, cand_user])
        db.flush()

        recruiter_rec = Recruiter(
            user_id=recruiter_user.id,
            organization_id=org1.id,
            title="Lead AI Talent Partner",
            department="People & Talent",
        )
        db.add(recruiter_rec)
        db.flush()

        # 4. Jobs
        now = datetime.now(timezone.utc)
        job_specs = [
            {
                "title": "Senior AI / NLP Engineer",
                "department": "AI Research",
                "description": (
                    "Design, train, and deploy production NLP pipelines, semantic search, RAG systems, "
                    "and transformer-based matching engines using Python, FastAPI, PyTorch, Hugging Face, "
                    "and PostgreSQL."
                ),
                "responsibilities": "Own model evaluation, vector indexing, low-latency inference APIs, and fairness audits.",
                "min_experience_years": 3.0,
                "max_experience_years": 8.0,
                "education_requirement": "Bachelor's or Master's in Computer Science, AI, or related field",
                "employment_type": "Full-time",
                "location": "Bengaluru / Hybrid",
                "salary_range": "₹28L - ₹45L / yr",
                "required": ["Python", "NLP", "PyTorch", "FastAPI", "PostgreSQL", "Docker"],
                "preferred": ["Sentence Transformers", "spaCy", "Redis", "Kubernetes", "LangChain"],
            },
            {
                "title": "Full-Stack TypeScript & React Engineer",
                "department": "Platform Engineering",
                "description": (
                    "Build sleek enterprise SaaS dashboards and real-time collaborative workflows using "
                    "React, TypeScript, Tailwind CSS, Vite, Node.js, and FastAPI backends."
                ),
                "responsibilities": "Lead frontend architecture, reusable component systems, WebSocket state sync, and API integration.",
                "min_experience_years": 2.5,
                "max_experience_years": 6.0,
                "education_requirement": "Bachelor's in Computer Science or equivalent",
                "employment_type": "Full-time",
                "location": "Remote",
                "salary_range": "₹20L - ₹34L / yr",
                "required": ["React", "TypeScript", "Tailwind CSS", "REST API", "Git"],
                "preferred": ["Next.js", "Framer Motion", "PostgreSQL", "Docker", "Playwright"],
            },
            {
                "title": "Backend Python & Cloud Architect",
                "department": "Infrastructure",
                "description": (
                    "Architect resilient microservices using FastAPI, SQLAlchemy, PostgreSQL, Redis, Celery, "
                    "Docker, and AWS/Kubernetes with strong RBAC and observability."
                ),
                "responsibilities": "Design scalable DB schemas, async queues, CI/CD pipelines, and API security hardening.",
                "min_experience_years": 4.0,
                "max_experience_years": 10.0,
                "education_requirement": "Bachelor's in Software Engineering or CS",
                "employment_type": "Full-time",
                "location": "Hyderabad / Hybrid",
                "salary_range": "₹32L - ₹50L / yr",
                "required": ["Python", "FastAPI", "PostgreSQL", "Redis", "Docker", "AWS"],
                "preferred": ["Kubernetes", "Celery", "Terraform", "SQLAlchemy", "CI/CD"],
            },
            {
                "title": "Data Scientist — Machine Learning",
                "department": "Data Science",
                "description": (
                    "Develop ranking, recommendation, and predictive analytics models using Scikit-learn, "
                    "XGBoost, Pandas, SQL, and MLflow for enterprise SaaS products."
                ),
                "responsibilities": "Perform feature engineering, A/B testing, model monitoring, and stakeholder storytelling.",
                "min_experience_years": 2.0,
                "max_experience_years": 6.0,
                "education_requirement": "Master's or Bachelor's in Data Science, Statistics, or CS",
                "employment_type": "Full-time",
                "location": "Pune / Remote",
                "salary_range": "₹18L - ₹30L / yr",
                "required": ["Python", "Machine Learning", "Scikit-learn", "SQL", "Pandas"],
                "preferred": ["XGBoost", "MLflow", "PyTorch", "Airflow", "Docker"],
            },
            {
                "title": "DevOps & Site Reliability Engineer",
                "department": "Infrastructure",
                "description": (
                    "Automate multi-region cloud deployments, monitoring stacks, and zero-downtime releases "
                    "with Docker, Kubernetes, Terraform, GitHub Actions, and Prometheus/Grafana."
                ),
                "responsibilities": "Maintain 99.95% SLA, security patching, secret management, and incident response.",
                "min_experience_years": 3.0,
                "max_experience_years": 7.0,
                "education_requirement": "Bachelor's in Engineering or CS",
                "employment_type": "Full-time",
                "location": "Remote",
                "salary_range": "₹24L - ₹38L / yr",
                "required": ["Docker", "Kubernetes", "AWS", "Terraform", "Linux", "CI/CD"],
                "preferred": ["Prometheus", "Grafana", "GitHub Actions", "Python", "Nginx"],
            },
        ]

        jobs: list[Job] = []
        for spec in job_specs:
            j = Job(
                organization_id=org1.id,
                recruiter_id=recruiter_rec.id,
                title=spec["title"],
                department=spec["department"],
                description=spec["description"],
                responsibilities=spec["responsibilities"],
                min_experience_years=spec["min_experience_years"],
                max_experience_years=spec["max_experience_years"],
                education_requirement=spec["education_requirement"],
                employment_type=spec["employment_type"],
                location=spec["location"],
                salary_range=spec["salary_range"],
                status="active",
                is_published=True,
                application_deadline=now + timedelta(days=45),
            )
            db.add(j)
            db.flush()
            for sk in spec["required"]:
                db.add(JobSkill(job_id=j.id, skill_name=sk, is_required=True, weight=1.5))
            for sk in spec["preferred"]:
                db.add(JobSkill(job_id=j.id, skill_name=sk, is_required=False, weight=1.0))
            jobs.append(j)

        # 5. Candidates with rich parsed data
        cand_specs = [
            {
                "user_id": cand_user.id,
                "full_name": "Rohan Kapoor",
                "email": "candidate@example.com",
                "phone": "+91-98111-33003",
                "location": "Bengaluru, India",
                "headline": "Senior ML & NLP Engineer | Python, PyTorch, FastAPI",
                "exp_years": 4.5,
                "edu": "M.Tech in Computer Science, IIT Delhi",
                "company": "NeuralEdge Labs",
                "skills": ["Python", "NLP", "PyTorch", "FastAPI", "PostgreSQL", "Docker", "Sentence Transformers", "spaCy", "Redis", "Scikit-learn", "Hugging Face"],
                "summary": "NLP engineer with 4.5 years building production semantic search, RAG systems, and FastAPI inference services on PostgreSQL and Docker.",
                "projects": [
                    {"name": "Enterprise Semantic Resume Matcher", "description": "Built a Sentence Transformers + PostgreSQL matching engine with explainable skill-gap reports.", "highlights": ["Reduced screening time by 62%"]},
                    {"name": "Multilingual Document Parser", "description": "PyMuPDF + spaCy NER pipeline processing 50k PDFs/day.", "highlights": ["94% entity extraction F1"]},
                ],
                "exp": [{"title_company": "Senior NLP Engineer | NeuralEdge Labs", "duration": "2023 - Present", "highlights": ["Led RAG and semantic ranking pipelines in PyTorch & FastAPI"]}],
            },
            {
                "user_id": None,
                "full_name": "Ananya Iyer",
                "email": "ananya.iyer@example.com",
                "phone": "+91-99002-44004",
                "location": "Mumbai, India",
                "headline": "Full-Stack React & TypeScript Developer",
                "exp_years": 3.8,
                "edu": "B.Tech in Information Technology, NIT Surathkal",
                "company": "CloudCanvas Studio",
                "skills": ["React", "TypeScript", "JavaScript", "Tailwind CSS", "Next.js", "Framer Motion", "Node.js", "PostgreSQL", "Docker", "REST API", "Git"],
                "summary": "Product-focused frontend and full-stack engineer crafting high-polish React + TypeScript SaaS applications with real-time WebSockets.",
                "projects": [
                    {"name": "Realtime Kanban ATS Board", "description": "Drag-and-drop React & TypeScript pipeline with WebSocket live updates.", "highlights": ["Sub-50ms optimistic UI updates"]},
                ],
                "exp": [{"title_company": "Senior Frontend Engineer | CloudCanvas Studio", "duration": "2022 - Present", "highlights": ["Architected design system using Tailwind CSS and Framer Motion"]}],
            },
            {
                "user_id": None,
                "full_name": "Vikram Deshmukh",
                "email": "vikram.d@example.com",
                "phone": "+91-97650-55005",
                "location": "Hyderabad, India",
                "headline": "Backend & Distributed Systems Architect",
                "exp_years": 6.0,
                "edu": "B.E. in Computer Engineering, Pune University",
                "company": "ScaleGrid Technologies",
                "skills": ["Python", "FastAPI", "SQLAlchemy", "PostgreSQL", "Redis", "Celery", "Docker", "Kubernetes", "AWS", "Terraform", "CI/CD", "Microservices"],
                "summary": "Distributed systems engineer specializing in high-throughput Python/FastAPI backends, PostgreSQL tuning, Celery queues, and AWS Kubernetes.",
                "projects": [
                    {"name": "Async Event Processing Engine", "description": "Celery + Redis + PostgreSQL pipeline handling 10M jobs/day.", "highlights": ["99.98% uptime"]},
                ],
                "exp": [{"title_company": "Staff Backend Engineer | ScaleGrid Technologies", "duration": "2021 - Present", "highlights": ["Designed multi-tenant RBAC and AWS EKS clusters"]}],
            },
            {
                "user_id": None,
                "full_name": "Sneha Nair",
                "email": "sneha.nair@example.com",
                "phone": "+91-98450-66006",
                "location": "Pune, India",
                "headline": "Data Scientist | Scikit-learn, XGBoost & MLflow",
                "exp_years": 3.2,
                "edu": "M.Sc. in Data Science, Chennai Mathematical Institute",
                "company": "InsightPulse Analytics",
                "skills": ["Python", "Machine Learning", "Scikit-learn", "XGBoost", "Pandas", "NumPy", "SQL", "PostgreSQL", "MLflow", "Airflow", "NLP"],
                "summary": "Applied data scientist experienced in ranking models, feature engineering, experimentation, and end-to-end MLOps with MLflow and Airflow.",
                "projects": [
                    {"name": "Candidate Conversion Predictor", "description": "XGBoost + Scikit-learn funnel propensity model with SHAP explainability.", "highlights": ["Improved interview show-up rate by 19%"]},
                ],
                "exp": [{"title_company": "Data Scientist | InsightPulse Analytics", "duration": "2023 - Present", "highlights": ["Shipped production recommendation and ranking models"]}],
            },
            {
                "user_id": None,
                "full_name": "Karthik Reddy",
                "email": "karthik.reddy@example.com",
                "phone": "+91-99887-77007",
                "location": "Chennai, India",
                "headline": "DevOps & SRE Specialist | Kubernetes, Terraform, AWS",
                "exp_years": 5.0,
                "edu": "B.Tech in Computer Science, VIT Vellore",
                "company": "InfraPeak Cloud",
                "skills": ["Docker", "Kubernetes", "AWS", "Terraform", "Linux", "CI/CD", "GitHub Actions", "Prometheus", "Grafana", "Nginx", "Python"],
                "summary": "Site reliability engineer focused on infrastructure-as-code, automated CI/CD, observability, and cloud security.",
                "projects": [
                    {"name": "Zero-Downtime EKS Migration", "description": "Terraform + GitHub Actions blueprint for blue-green deployments.", "highlights": ["Cut deployment rollbacks by 80%"]},
                ],
                "exp": [{"title_company": "Senior SRE | InfraPeak Cloud", "duration": "2021 - Present", "highlights": ["Owned Prometheus/Grafana monitoring across 120 microservices"]}],
            },
            {
                "user_id": None,
                "full_name": "Meera Joshi",
                "email": "meera.joshi@example.com",
                "phone": "+91-91234-88008",
                "location": "Delhi NCR, India",
                "headline": "AI Application Developer | Python, React & LLMs",
                "exp_years": 2.2,
                "edu": "B.Tech in Computer Science, DTU Delhi",
                "company": "SparkAI Studio",
                "skills": ["Python", "React", "TypeScript", "FastAPI", "NLP", "LangChain", "Docker", "PostgreSQL", "Git", "REST API"],
                "summary": "Versatile AI engineer combining FastAPI LLM workflows with clean React/TypeScript user interfaces.",
                "projects": [
                    {"name": "AI Interview Copilot", "description": "FastAPI + React app generating contextual technical interview questions.", "highlights": ["Adopted by 15 hiring managers"]},
                ],
                "exp": [{"title_company": "AI Software Engineer | SparkAI Studio", "duration": "2024 - Present", "highlights": ["Built RAG chatbots and candidate screening tools"]}],
            },
        ]

        candidates: list[Candidate] = []
        for spec in cand_specs:
            c = Candidate(
                user_id=spec["user_id"],
                organization_id=org1.id,
                full_name=spec["full_name"],
                email=spec["email"],
                phone=spec["phone"],
                location=spec["location"],
                headline=spec["headline"],
            )
            db.add(c)
            db.flush()
            db.add(
                CandidateProfile(
                    candidate_id=c.id,
                    summary=spec["summary"],
                    total_experience_years=spec["exp_years"],
                    highest_education=spec["edu"],
                    current_company=spec["company"],
                    current_title=spec["headline"].split("|")[0].strip(),
                )
            )
            for sk in spec["skills"]:
                canon, cat = normalize_skill(sk)
                db.add(CandidateSkill(candidate_id=c.id, skill_name=canon, category=cat, source="resume_parser"))

            res = Resume(
                candidate_id=c.id,
                organization_id=org1.id,
                original_filename=f"{spec['full_name'].replace(' ', '_')}_Resume.pdf",
                stored_filename=f"seed_{c.id}_{spec['full_name'].lower().replace(' ', '_')}.pdf",
                file_path=f"uploads/seed_{c.id}.pdf",
                file_type="pdf",
                file_size_bytes=245000,
                raw_text=f"{spec['full_name']}\n{spec['headline']}\n{spec['summary']}\nSkills: {', '.join(spec['skills'])}",
                parsing_status="completed",
                uploaded_by_user_id=recruiter_user.id,
            )
            db.add(res)
            db.flush()
            db.add(
                ParsedResumeData(
                    resume_id=res.id,
                    candidate_name=spec["full_name"],
                    email=spec["email"],
                    phone=spec["phone"],
                    location=spec["location"],
                    summary=spec["summary"],
                    total_experience_years=spec["exp_years"],
                    education_json=[{"raw": spec["edu"], "degree": spec["edu"].split(" in ")[0], "year": "2022"}],
                    experience_json=spec["exp"],
                    technical_skills_json=spec["skills"],
                    programming_languages_json=[s for s in spec["skills"] if s in {"Python", "JavaScript", "TypeScript", "SQL"}],
                    frameworks_tools_json=[s for s in spec["skills"] if s in {"React", "FastAPI", "Docker", "Kubernetes", "PostgreSQL", "Redis", "Next.js", "Terraform", "Tailwind CSS"}],
                    projects_json=spec["projects"],
                    certifications_json=["AWS Certified Solutions Architect (Sample)"],
                    achievements_json=["Top 5% performer in engineering review cycle"],
                    links_json={"linkedin": f"https://linkedin.com/in/{spec['full_name'].lower().replace(' ', '-')}", "github": f"https://github.com/{spec['full_name'].lower().replace(' ', '')}"},
                    confidence_score=95.0,
                    is_reviewed_by_human=True,
                )
            )
            candidates.append(c)

        db.flush()

        # 6. Applications across all pipeline stages with real NLP match scores
        app_plan = [
            (jobs[0], candidates[0], "Interview Scheduled", 30),
            (jobs[0], candidates[5], "Shortlisted", 18),
            (jobs[0], candidates[3], "Resume Screening", 10),
            (jobs[1], candidates[1], "Selected", 26),
            (jobs[1], candidates[5], "Assessment", 14),
            (jobs[2], candidates[2], "Interview Completed", 22),
            (jobs[2], candidates[0], "Applied", 4),
            (jobs[3], candidates[3], "Shortlisted", 12),
            (jobs[3], candidates[0], "Applied", 3),
            (jobs[4], candidates[4], "Interview Scheduled", 15),
            (jobs[4], candidates[2], "Rejected", 20),
        ]

        created_apps: list[Application] = []
        for job, cand, stage, days_ago in app_plan:
            created_dt = now - timedelta(days=days_ago)
            app_obj = Application(
                organization_id=org1.id,
                job_id=job.id,
                candidate_id=cand.id,
                resume_id=cand.resumes[0].id if cand.resumes else None,
                stage=stage,
                cover_letter=f"Excited to contribute my experience as {cand.headline} to the {job.title} role.",
                rejection_reason="Role requires deeper hands-on SRE/Kubernetes production experience." if stage == "Rejected" else None,
                stage_history_json=[
                    {"stage": "Applied", "at": created_dt.isoformat(), "by": cand.full_name},
                    {"stage": stage, "at": (now - timedelta(days=max(1, days_ago // 2))).isoformat(), "by": recruiter_user.full_name},
                ],
                hired_at=(now - timedelta(days=2)) if stage == "Selected" else None,
                created_at=created_dt,
            )
            db.add(app_obj)
            db.flush()
            compute_and_save_match(db, job=job, candidate=cand, application=app_obj)
            created_apps.append(app_obj)

        # Notes
        db.add(
            RecruiterNote(
                application_id=created_apps[0].id,
                author_user_id=recruiter_user.id,
                author_name=recruiter_user.full_name,
                content="Strong NLP & semantic search background. Recommended for technical deep-dive with AI team lead.",
            )
        )

        # 7. Interviews & feedback
        i1 = InterviewSchedule(
            organization_id=org1.id,
            application_id=created_apps[0].id,
            title="Technical NLP Deep Dive — Rohan Kapoor",
            interview_type="Technical",
            mode="online",
            scheduled_at=now + timedelta(days=2, hours=3),
            duration_minutes=60,
            meeting_link_or_location="https://meet.google.com/abc-defg-hij",
            instructions="Discuss transformer fine-tuning, vector search trade-offs, and production FastAPI scaling.",
            status="scheduled",
            created_by_user_id=recruiter_user.id,
        )
        i2 = InterviewSchedule(
            organization_id=org1.id,
            application_id=created_apps[5].id,
            title="System Design Panel — Vikram Deshmukh",
            interview_type="System Design",
            mode="online",
            scheduled_at=now - timedelta(days=1),
            duration_minutes=60,
            meeting_link_or_location="https://meet.google.com/sys-desg-xyz",
            instructions="Design a multi-tenant event ingestion and task queue platform.",
            status="completed",
            created_by_user_id=recruiter_user.id,
        )
        i3 = InterviewSchedule(
            organization_id=org1.id,
            application_id=created_apps[9].id,
            title="Cloud Infrastructure Round — Karthik Reddy",
            interview_type="Technical",
            mode="offline",
            scheduled_at=now + timedelta(days=4, hours=5),
            duration_minutes=45,
            meeting_link_or_location="NovaTech HQ, Floor 4, Meeting Room Orion",
            instructions="Bring laptop for Terraform & Kubernetes troubleshooting scenario.",
            status="scheduled",
            created_by_user_id=recruiter_user.id,
        )
        db.add_all([i1, i2, i3])
        db.flush()

        db.add_all([
            Interviewer(interview_id=i1.id, name="Dr. Siddharth Rao", email="siddharth@novatech.ai", role_title="Principal AI Scientist"),
            Interviewer(interview_id=i2.id, name="Neha Kulkarni", email="neha@novatech.ai", role_title="VP Engineering"),
            Interviewer(interview_id=i3.id, name="Arjun Menon", email="arjun@novatech.ai", role_title="Staff SRE"),
        ])
        db.add(
            InterviewFeedback(
                interview_id=i2.id,
                submitted_by_user_id=recruiter_user.id,
                interviewer_name="Neha Kulkarni",
                technical_score=4.8,
                communication_score=4.5,
                problem_solving_score=4.7,
                culture_fit_score=4.6,
                overall_rating=4.65,
                recommendation="strong_hire",
                strengths="Exceptional clarity on PostgreSQL indexing, Celery reliability, and multi-tenant isolation.",
                concerns="None significant; verify notice period timeline.",
                comments="Ready for final compensation discussion.",
            )
        )

        # 8. Notifications
        db.add_all([
            Notification(
                user_id=recruiter_user.id,
                organization_id=org1.id,
                title="High-Match Candidate Applied",
                message="Rohan Kapoor matched strongly with Senior AI / NLP Engineer.",
                category="ai",
                link="/ranking",
            ),
            Notification(
                user_id=recruiter_user.id,
                organization_id=org1.id,
                title="Interview Feedback Submitted",
                message="Neha Kulkarni submitted feedback (4.65/5.0) for Vikram Deshmukh.",
                category="interview",
                link="/interviews",
            ),
            Notification(
                user_id=cand_user.id,
                organization_id=org1.id,
                title="Interview Scheduled",
                message="Technical NLP Deep Dive scheduled for Senior AI / NLP Engineer.",
                category="interview",
                link="/candidate",
            ),
        ])

        # 9. Audit Log
        db.add(
            AuditLog(
                organization_id=org1.id,
                actor_user_id=admin_user.id,
                actor_email=admin_user.email,
                action="system_seeded",
                resource_type="platform",
                resource_id="1",
                details_json={"jobs": len(jobs), "candidates": len(candidates), "applications": len(created_apps)},
            )
        )

        db.commit()
        print(f"Seed complete! Created {len(jobs)} jobs, {len(candidates)} candidates, {len(created_apps)} applications.")
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
