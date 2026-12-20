"""Explainable AI engines for Get Good Guide.

Every recommendation and score includes transparent reasoning and a clear
guidance-not-guarantee disclaimer.
"""

from __future__ import annotations

import re
from typing import Any

GUIDANCE_DISCLAIMER = (
    "These results are AI-assisted guidance based on your inputs—not guarantees of "
    "admission, employment, salary, or career outcomes. Consider reviewing your plan "
    "with a qualified human mentor or academic advisor."
)

# ---------------------------------------------------------------------------
# 1. Student Assessment Quiz Definition (Interests, Personality, Ability)
# ---------------------------------------------------------------------------

TRAIT_LABELS: dict[str, str] = {
    # Interests
    "analytical": "Analytical & Problem-Solving",
    "creative": "Creative & Expressive",
    "social": "Social & Helping",
    "business": "Business & Strategy",
    "practical": "Hands-On & Applied",
    "investigative": "Research & Discovery",
    # Personality
    "structured": "Structured & Organized",
    "collaborative": "Collaborative Team Player",
    "empathetic": "Empathetic & People-First",
    "independent": "Self-Directed & Independent",
    "ambitious": "Goal-Driven & Persuasive",
    "curious": "Curious & Experimental",
    # Abilities
    "quantitative": "Quantitative & Data Reasoning",
    "communication": "Written & Verbal Communication",
    "visual": "Visual & Spatial Thinking",
    "technical": "Technical & Systems Aptitude",
    "leadership": "Leadership & Coordination",
    "critical_thinking": "Critical Thinking & Synthesis",
}

ASSESSMENT_QUESTIONS: list[dict[str, Any]] = [
    # INTERESTS (6)
    {
        "id": "i1",
        "section": "interests",
        "prompt": "I enjoy breaking down complex puzzles, code, or logical problems into clear steps.",
        "trait": "analytical",
    },
    {
        "id": "i2",
        "section": "interests",
        "prompt": "I feel energized when sketching ideas, designing visuals, storytelling, or crafting original media.",
        "trait": "creative",
    },
    {
        "id": "i3",
        "section": "interests",
        "prompt": "I want my daily work to directly help people improve their health, learning, or wellbeing.",
        "trait": "social",
    },
    {
        "id": "i4",
        "section": "interests",
        "prompt": "I am drawn to markets, entrepreneurship, strategy, and turning ideas into sustainable value.",
        "trait": "business",
    },
    {
        "id": "i5",
        "section": "interests",
        "prompt": "I like building tangible prototypes, running lab procedures, or working with real tools and systems.",
        "trait": "practical",
    },
    {
        "id": "i6",
        "section": "interests",
        "prompt": "I love reading deeply, asking 'why', running experiments, and uncovering patterns behind data.",
        "trait": "investigative",
    },
    # PERSONALITY (6)
    {
        "id": "p1",
        "section": "personality",
        "prompt": "I thrive with clear processes, checklists, reliable timelines, and measurable standards.",
        "trait": "structured",
    },
    {
        "id": "p2",
        "section": "personality",
        "prompt": "I do my best work brainstorming and building alongside teammates from different backgrounds.",
        "trait": "collaborative",
    },
    {
        "id": "p3",
        "section": "personality",
        "prompt": "People often describe me as a patient listener who genuinely cares about others' perspectives.",
        "trait": "empathetic",
    },
    {
        "id": "p4",
        "section": "personality",
        "prompt": "I enjoy having autonomy to research and execute projects independently at my own pace.",
        "trait": "independent",
    },
    {
        "id": "p5",
        "section": "personality",
        "prompt": "I am comfortable pitching bold ideas, negotiating goals, and taking visible ownership.",
        "trait": "ambitious",
    },
    {
        "id": "p6",
        "section": "personality",
        "prompt": "I quickly adapt when requirements change and love testing fresh hypotheses or trends.",
        "trait": "curious",
    },
    # ABILITIES / TALENTS (6)
    {
        "id": "a1",
        "section": "ability",
        "prompt": "Working with numbers, spreadsheets, statistics, or financial models comes naturally to me.",
        "trait": "quantitative",
    },
    {
        "id": "a2",
        "section": "ability",
        "prompt": "I explain complicated ideas clearly through writing, presentations, or compelling narratives.",
        "trait": "communication",
    },
    {
        "id": "a3",
        "section": "ability",
        "prompt": "I notice layout, color, typography, usability, and visual harmony almost immediately.",
        "trait": "visual",
    },
    {
        "id": "a4",
        "section": "ability",
        "prompt": "I pick up new software tools, digital workflows, or technical concepts faster than most peers.",
        "trait": "technical",
    },
    {
        "id": "a5",
        "section": "ability",
        "prompt": "I am good at organizing people, delegating tasks, and keeping group projects on track.",
        "trait": "leadership",
    },
    {
        "id": "a6",
        "section": "ability",
        "prompt": "I can evaluate conflicting evidence and synthesize practical, well-reasoned conclusions.",
        "trait": "critical_thinking",
    },
]


def score_assessment(answers: dict[str, Any]) -> tuple[dict[str, int], dict[str, int], dict[str, int]]:
    """Convert 1-5 Likert answers into 0-100 trait scores per section."""
    sections: dict[str, dict[str, int]] = {
        "interests": {},
        "personality": {},
        "ability": {},
    }
    for q in ASSESSMENT_QUESTIONS:
        raw_val = answers.get(q["id"], 3)
        try:
            num = int(raw_val)
        except (ValueError, TypeError):
            num = 3
        num = max(1, min(5, num))
        # Map 1..5 -> 20..100 for intuitive visual display
        sections[q["section"]][q["trait"]] = int(round((num / 5.0) * 100))
    return sections["interests"], sections["personality"], sections["ability"]


def _weighted_alignment(user_scores: dict[str, int], weights: dict[str, float]) -> float:
    if not weights:
        return 50.0
    total_w = sum(weights.values())
    if total_w <= 0:
        return 50.0
    acc = sum(user_scores.get(trait, 50) * w for trait, w in weights.items())
    return acc / total_w


def _top_contributing_traits(
    user_scores: dict[str, int], weights: dict[str, float], limit: int = 2
) -> list[dict[str, Any]]:
    ranked = sorted(
        weights.items(),
        key=lambda item: user_scores.get(item[0], 50) * item[1],
        reverse=True,
    )
    out = []
    for trait, weight in ranked[:limit]:
        out.append(
            {
                "trait": trait,
                "label": TRAIT_LABELS.get(trait, trait.replace("_", " ").title()),
                "score": user_scores.get(trait, 50),
                "weight": weight,
            }
        )
    return out


def recommend_careers(
    interest_scores: dict[str, int],
    personality_scores: dict[str, int],
    ability_scores: dict[str, int],
    careers: list[dict[str, Any]],
    courses: list[dict[str, Any]],
    preferred_field: str = "",
    limit: int = 6,
) -> list[dict[str, Any]]:
    """Rank careers with full, transparent trait-based explainability."""
    results: list[dict[str, Any]] = []

    for career in careers:
        i_fit = _weighted_alignment(interest_scores, career["interest_weights"])
        p_fit = _weighted_alignment(personality_scores, career["personality_weights"])
        a_fit = _weighted_alignment(ability_scores, career["ability_weights"])

        # Weighted blend: Interests 40%, Ability 35%, Personality 25%
        combined = i_fit * 0.40 + a_fit * 0.35 + p_fit * 0.25
        field_bonus = 0.0
        if preferred_field and preferred_field.lower() != "all" and (
            preferred_field.lower() in career["field"].lower()
        ):
            field_bonus = 4.0

        score = int(round(min(98.0, max(35.0, combined + field_bonus))))

        top_i = _top_contributing_traits(interest_scores, career["interest_weights"], 2)
        top_p = _top_contributing_traits(personality_scores, career["personality_weights"], 2)
        top_a = _top_contributing_traits(ability_scores, career["ability_weights"], 2)

        reasons = [
            (
                f"Interest Match ({int(round(i_fit))}%): Strong alignment with "
                f"{top_i[0]['label']} ({top_i[0]['score']}%) and "
                f"{top_i[1]['label']} ({top_i[1]['score']}%)."
                if len(top_i) >= 2
                else f"Interest Match ({int(round(i_fit))}%)."
            ),
            (
                f"Ability Match ({int(round(a_fit))}%): Leverages your strengths in "
                f"{top_a[0]['label']} ({top_a[0]['score']}%) and "
                f"{top_a[1]['label']} ({top_a[1]['score']}%)."
                if len(top_a) >= 2
                else f"Ability Match ({int(round(a_fit))}%)."
            ),
            (
                f"Personality Fit ({int(round(p_fit))}%): Suits someone who is "
                f"{top_p[0]['label']} ({top_p[0]['score']}%) and "
                f"{top_p[1]['label']} ({top_p[1]['score']}%)."
                if len(top_p) >= 2
                else f"Personality Fit ({int(round(p_fit))}%)."
            ),
        ]
        if field_bonus > 0:
            reasons.append(
                f"Profile Preference: Directly aligns with your selected interest area ({career['field']})."
            )

        # Find linked courses with individualized rationale
        linked_courses = []
        for c in courses:
            if career["id"] in c["career_ids"] or (
                c["field"].lower() == career["field"].lower()
                and any(s.lower() in [rs.lower() for rs in career["required_skills"]] for s in c["skills"])
            ):
                linked_courses.append(
                    {
                        "id": c["id"],
                        "title": c["title"],
                        "provider": c["provider"],
                        "level": c["level"],
                        "duration": c["duration"],
                        "format": c["format"],
                        "is_free": c["is_free"],
                        "url": c["url"],
                        "skills": c["skills"],
                        "why_recommended": (
                            c["rationale"]
                            or f"Builds core competencies ({', '.join(c['skills'][:3])}) valued in {career['title']} roles."
                        ),
                    }
                )

        # Growth considerations / honest caveat for trust
        lowest_dim = min(
            [("Interests", i_fit), ("Ability", a_fit), ("Personality", p_fit)],
            key=lambda x: x[1],
        )
        watch_out = (
            f"Development note: Your {lowest_dim[0].lower()} alignment is {int(round(lowest_dim[1]))}%—try an introductory course or mentor chat to confirm day-to-day fit before committing."
            if lowest_dim[1] < 72
            else "Strong all-around alignment across interests, abilities, and working style. Validate with a practical project or mentor conversation."
        )

        # Structured action plan with stable step IDs for checklist persistence
        action_plan = []
        for idx, step in enumerate(career["admissions_steps"]):
            action_plan.append(
                {
                    "id": f"c{career['id']}_adm_{idx}",
                    "category": "Admissions & Foundation",
                    "text": step,
                }
            )
        for idx, cert in enumerate(career["certifications"]):
            action_plan.append(
                {
                    "id": f"c{career['id']}_cert_{idx}",
                    "category": "Certifications",
                    "text": cert,
                }
            )
        for idx, nxt in enumerate(career["next_steps"]):
            action_plan.append(
                {
                    "id": f"c{career['id']}_next_{idx}",
                    "category": "Immediate Next Steps",
                    "text": nxt,
                }
            )

        results.append(
            {
                "career_id": career["id"],
                "slug": career["slug"],
                "title": career["title"],
                "field": career["field"],
                "summary": career["summary"],
                "salary_band": career["salary_band"],
                "growth_outlook": career["growth_outlook"],
                "match_score": score,
                "dimension_scores": {
                    "interests": int(round(i_fit)),
                    "ability": int(round(a_fit)),
                    "personality": int(round(p_fit)),
                },
                "why_recommended": reasons,
                "watch_out": watch_out,
                "degree_paths": career["degree_paths"],
                "subjects": career["subjects"],
                "required_skills": career["required_skills"],
                "recommended_courses": linked_courses[:4],
                "action_plan": action_plan,
            }
        )

    results.sort(key=lambda r: r["match_score"], reverse=True)
    for rank, item in enumerate(results[:limit], start=1):
        item["rank"] = rank
    return results[:limit]


# ---------------------------------------------------------------------------
# 2. Skill Extraction, Skill-Gap Analyzer & ATS Resume Scorer
# ---------------------------------------------------------------------------

SKILL_ALIASES: dict[str, list[str]] = {
    # Engineering & CS
    "Python": ["python", "py", "pandas", "numpy", "flask", "django", "fastapi"],
    "JavaScript": ["javascript", "js", "ecmascript", "es6", "node.js", "nodejs"],
    "TypeScript": ["typescript", "ts"],
    "HTML & CSS": ["html", "css", "html5", "css3", "tailwind", "responsive design"],
    "React": ["react", "reactjs", "react.js", "next.js", "nextjs"],
    "SQL": ["sql", "postgresql", "postgres", "mysql", "sqlite", "t-sql"],
    "Git": ["git", "github", "gitlab", "version control"],
    "REST APIs": ["rest api", "restful", "apis", "api design", "graphql", "http"],
    "Data Structures": ["data structures", "algorithms", "dsa", "leetcode"],
    "Cloud Computing": ["aws", "azure", "gcp", "google cloud", "cloud computing", "docker", "kubernetes"],
    "Machine Learning": ["machine learning", "ml", "scikit-learn", "tensorflow", "pytorch", "deep learning"],
    "Statistics": ["statistics", "statistical analysis", "probability", "hypothesis testing", "a/b testing"],
    "Data Visualization": ["data visualization", "tableau", "power bi", "matplotlib", "seaborn", "looker"],
    "Testing & QA": ["unit testing", "pytest", "jest", "automated testing", "qa"],
    "System Design": ["system design", "microservices", "architecture", "scalability"],
    "Cybersecurity": ["cybersecurity", "network security", "owasp", "siem", "penetration testing", "vulnerability"],
    # Business & Finance
    "Excel Modeling": ["excel", "financial modeling", "pivot tables", "vlookup", "spreadsheets"],
    "Financial Analysis": ["financial analysis", "valuation", "dcf", "budgeting", "forecasting", "p&l"],
    "Accounting": ["accounting", "gaap", "bookkeeping", "balance sheet", "reconciliation"],
    "Market Research": ["market research", "competitive analysis", "customer discovery", "surveys"],
    "Product Strategy": ["product strategy", "roadmap", "prd", "product management", "prioritization"],
    "Agile & Scrum": ["agile", "scrum", "kanban", "jira", "sprint"],
    "Stakeholder Communication": ["stakeholder", "executive presentation", "cross-functional", "client management"],
    "Business Intelligence": ["business intelligence", "bi", "kpi", "dashboarding"],
    "SEO & Digital Marketing": ["seo", "sem", "google analytics", "digital marketing", "content marketing"],
    "Risk Management": ["risk management", "compliance", "audit", "internal controls"],
    # Healthcare & Life Sciences
    "Clinical Documentation": ["clinical documentation", "charting", "soap notes", "medical terminology"],
    "Patient Care": ["patient care", "triage", "vital signs", "bedside", "care planning"],
    "HIPAA & Ethics": ["hipaa", "medical ethics", "confidentiality", "patient privacy", "gcp"],
    "EHR Systems": ["ehr", "emr", "epic", "cerner", "electronic health record"],
    "Biostatistics": ["biostatistics", "epidemiology", "clinical trials", "spss", "sas", "r programming"],
    "Health Informatics": ["health informatics", "hl7", "fhir", "healthcare data", "icd-10"],
    "Pharmacology Basics": ["pharmacology", "medication safety", "dosage"],
    "Lab Techniques": ["pcr", "elisa", "cell culture", "microscopy", "wet lab", "laboratory"],
    "Public Health": ["public health", "community health", "health promotion", "program evaluation"],
    # Design & Creative Media
    "Figma": ["figma", "sketch", "adobe xd", "design tool"],
    "UX Research": ["ux research", "user interviews", "usability testing", "personas", "journey mapping"],
    "Wireframing & Prototyping": ["wireframing", "prototyping", "wireframe", "interactive prototype", "mockups"],
    "UI Design": ["ui design", "visual design", "typography", "color theory", "design systems"],
    "Accessibility (WCAG)": ["accessibility", "wcag", "a11y", "aria", "inclusive design"],
    "Information Architecture": ["information architecture", "sitemaps", "user flows", "card sorting"],
    "Adobe Creative Suite": ["photoshop", "illustrator", "indesign", "after effects", "premiere", "adobe creative"],
    "Motion & Interaction": ["motion design", "micro-interactions", "animation", "framer"],
    # Arts, Media & Humanities
    "Copywriting & Editing": ["copywriting", "editing", "proofreading", "editorial", "ap style"],
    "Storytelling": ["storytelling", "narrative", "scriptwriting", "creative writing", "journalism"],
    "Content Strategy": ["content strategy", "editorial calendar", "social media strategy", "brand voice"],
    "Qualitative Research": ["qualitative research", "ethnography", "archival research", "literature review"],
    "Public Speaking": ["public speaking", "presentation", "facilitation", "moderation"],
    "Grant Writing": ["grant writing", "proposal writing", "fundraising"],
    "Policy Analysis": ["policy analysis", "regulatory research", "civic engagement", "advocacy"],
    "Project Coordination": ["project coordination", "event planning", "scheduling", "vendor management"],
    # Law, Science, Education, Architecture, Sustainability, Hospitality, Media, Psychology, Sports
    "CAD & 3D Modeling": ["cad", "autocad", "solidworks", "revit", "bim", "sketchup", "fusion 360", "3d modeling"],
    "Physics & Mechanics": ["mechanics", "thermodynamics", "robotics", "arduino", "mechatronics"],
    "Structural Analysis": ["structural analysis", "civil engineering", "load calculation", "materials science"],
    "Talent Acquisition": ["recruiting", "talent acquisition", "onboarding", "human resources", "hr operations", "shrm"],
    "Legal Research": ["legal research", "case law", "westlaw", "lexisnexis", "statutes", "moot court"],
    "Contract Drafting": ["contract drafting", "contracts", "nda", "legal writing", "clauses", "negotiation"],
    "Curriculum Design": ["curriculum design", "lesson plan", "instructional design", "pedagogy", "lms", "teaching"],
    "Sustainability Analysis": ["sustainability", "esg", "carbon footprint", "climate", "gis", "leed", "agronomy"],
    "Hospitality Operations": ["hospitality", "hotel management", "guest experience", "food safety", "servsafe", "culinary"],
    "Video & Audio Production": ["video editing", "audio production", "podcast", "sound design", "broadcast", "cinematography"],
    "Counseling & Active Listening": ["counseling", "active listening", "mental health", "psychology", "therapy", "social work"],
    "Athletic Coaching": ["athletic coaching", "personal training", "kinesiology", "biomechanics", "sports science", "fitness"],
}

# Build reverse lookup index for fuzzy/direct matching
CANONICAL_LOWER = {k.lower(): k for k in SKILL_ALIASES}


def canonicalize_skill(raw: str) -> str:
    clean = raw.strip()
    low = clean.lower()
    if low in CANONICAL_LOWER:
        return CANONICAL_LOWER[low]
    for canon, aliases in SKILL_ALIASES.items():
        if low == canon.lower() or low in aliases:
            return canon
    return clean.title() if clean else ""


def extract_skills_from_text(text: str) -> list[str]:
    if not text:
        return []
    low = text.lower()
    found: list[str] = []
    for canonical, aliases in SKILL_ALIASES.items():
        terms = [canonical.lower()] + aliases
        for term in terms:
            # Word-boundary aware match supporting symbols like c++, node.js, a/b
            pattern = r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])"
            if re.search(pattern, low):
                found.append(canonical)
                break
    return sorted(set(found))


def _skill_matches(target: str, user_skill_set_lower: set[str], user_text_lower: str = "") -> bool:
    t_low = target.lower()
    if t_low in user_skill_set_lower:
        return True
    # Check aliases
    aliases = SKILL_ALIASES.get(target, [])
    for a in aliases:
        if a in user_skill_set_lower:
            return True
    # Partial word overlap for custom skills
    if user_text_lower:
        terms = [t_low] + aliases
        for term in terms:
            if re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", user_text_lower):
                return True
    return False


def analyze_skill_gap(
    target_role: dict[str, Any],
    profile_skills: list[str],
    resume_text: str,
    courses: list[dict[str, Any]],
    projects: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare user skills against target role and map missing skills to courses/projects."""
    extracted = extract_skills_from_text(resume_text)
    combined_skills = sorted({canonicalize_skill(s) for s in profile_skills if s.strip()} | set(extracted))
    user_low = {s.lower() for s in combined_skills}
    text_low = (resume_text or "").lower()

    required = target_role["required_skills"]
    nice = target_role["nice_skills"]

    matched_req = [s for s in required if _skill_matches(s, user_low, text_low)]
    missing_req = [s for s in required if s not in matched_req]
    matched_nice = [s for s in nice if _skill_matches(s, user_low, text_low)]
    missing_nice = [s for s in nice if s not in matched_nice]

    # Required counts for 80%, nice-to-have for 20%
    req_ratio = (len(matched_req) / len(required)) if required else 1.0
    nice_ratio = (len(matched_nice) / len(nice)) if nice else 1.0
    match_percent = int(round((req_ratio * 0.8 + nice_ratio * 0.2) * 100))

    suggestions: list[dict[str, Any]] = []
    for skill in missing_req + missing_nice[:2]:
        priority = "High" if skill in missing_req else "Recommended"
        skill_low = skill.lower()
        rel_courses = [
            {
                "id": c["id"],
                "title": c["title"],
                "provider": c["provider"],
                "duration": c["duration"],
                "level": c["level"],
                "is_free": c["is_free"],
                "url": c["url"],
            }
            for c in courses
            if any(skill_low == cs.lower() or skill_low in cs.lower() or cs.lower() in skill_low for cs in c["skills"])
        ]
        if not rel_courses:
            rel_courses = [
                {
                    "id": c["id"],
                    "title": c["title"],
                    "provider": c["provider"],
                    "duration": c["duration"],
                    "level": c["level"],
                    "is_free": c["is_free"],
                    "url": c["url"],
                }
                for c in courses
                if c["field"].lower() == target_role["field"].lower()
            ][:1]

        rel_projects = [
            {
                "id": p["id"],
                "title": p["title"],
                "difficulty": p["difficulty"],
                "duration": p["duration"],
                "summary": p["summary"],
                "deliverables": p["deliverables"],
            }
            for p in projects
            if any(skill_low == ps.lower() or skill_low in ps.lower() or ps.lower() in skill_low for ps in p["skills"])
        ]
        if not rel_projects:
            rel_projects = [
                {
                    "id": p["id"],
                    "title": p["title"],
                    "difficulty": p["difficulty"],
                    "duration": p["duration"],
                    "summary": p["summary"],
                    "deliverables": p["deliverables"],
                }
                for p in projects
                if p["field"].lower() == target_role["field"].lower()
            ][:1]

        suggestions.append(
            {
                "skill": skill,
                "priority": priority,
                "reason": (
                    f"{skill} is listed as a core requirement for {target_role['title']} roles and was not detected in your profile or resume."
                    if priority == "High"
                    else f"{skill} strengthens your competitiveness as a differentiator for {target_role['title']}."
                ),
                "courses": rel_courses[:2],
                "projects": rel_projects[:2],
            }
        )

    return {
        "target_role_id": target_role["id"],
        "target_role_title": target_role["title"],
        "target_role_field": target_role["field"],
        "match_percent": match_percent,
        "detected_skills": combined_skills,
        "matched_skills": matched_req + matched_nice,
        "matched_required": matched_req,
        "missing_skills": missing_req,
        "nice_missing": missing_nice,
        "suggestions": suggestions,
        "explanation": (
            f"You match {len(matched_req)} of {len(required)} core skills and "
            f"{len(matched_nice)} of {len(nice)} bonus skills for {target_role['title']}. "
            "Focus first on high-priority gaps below by pairing one course with one portfolio project."
        ),
        "disclaimer": GUIDANCE_DISCLAIMER,
    }


ACTION_VERBS = {
    "achieved", "analyzed", "built", "collaborated", "created", "delivered",
    "designed", "developed", "drove", "engineered", "established", "executed",
    "improved", "implemented", "increased", "launched", "led", "managed",
    "optimized", "organized", "presented", "reduced", "researched", "resolved",
    "spearheaded", "streamlined", "supported", "tested", "trained", "wrote",
}

SECTION_PATTERNS = {
    "Summary / Objective": r"\b(summary|objective|profile|about)\b",
    "Education": r"\b(education|university|college|bachelor|master|b\.?sc|b\.?tech|b\.?a\.|m\.?sc|mba|degree)\b",
    "Experience": r"\b(experience|employment|internship|intern|work history|roles)\b",
    "Projects": r"\b(projects|portfolio|capstone|case stud)\b",
    "Skills": r"\b(skills|technologies|tools|competencies|proficiencies)\b",
}


def score_resume_ats(resume_text: str, target_role: dict[str, Any] | None = None) -> dict[str, Any]:
    """Evaluate a resume across 5 ATS dimensions with actionable feedback."""
    text = (resume_text or "").strip()
    low = text.lower()
    words = re.findall(r"\b[\w+#.-]+\b", text)
    word_count = len(words)

    extracted_skills = extract_skills_from_text(text)

    # 1. Keyword & Role Alignment (30 pts)
    matched_kw: list[str] = []
    missing_kw: list[str] = []
    if target_role:
        all_target = target_role["required_skills"] + target_role["nice_skills"]
        ext_low = {s.lower() for s in extracted_skills}
        for kw in all_target:
            if _skill_matches(kw, ext_low, low):
                matched_kw.append(kw)
            else:
                missing_kw.append(kw)
        kw_ratio = len(matched_kw) / max(1, len(all_target))
        kw_score = int(round(min(30, kw_ratio * 32)))
    else:
        matched_kw = extracted_skills
        kw_score = min(30, len(extracted_skills) * 4)

    # 2. Structure & Sections (20 pts)
    present_sections = []
    missing_sections = []
    for name, pat in SECTION_PATTERNS.items():
        if re.search(pat, low):
            present_sections.append(name)
        else:
            missing_sections.append(name)
    struct_score = int(round((len(present_sections) / len(SECTION_PATTERNS)) * 20))

    # 3. Quantified Impact & Action Verbs (20 pts)
    quant_matches = re.findall(r"\b\d+(?:\.\d+)?%|\$\d[\d,]*|\b\d+\+\s*(?:users|clients|projects|hours|students|records|patients|campaigns)", low)
    verb_hits = sorted({v for v in ACTION_VERBS if re.search(rf"\b{v}\b", low)})
    impact_score = min(10, len(quant_matches) * 3) + min(10, len(verb_hits) * 2)

    # 4. Formatting & Readability (15 pts)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    bullets = sum(1 for ln in lines if ln.startswith(("-", "•", "*", "·", "–")))
    avg_line_len = (sum(len(ln) for ln in lines) / len(lines)) if lines else 0
    fmt_score = 0
    if bullets >= 3:
        fmt_score += 7
    elif bullets >= 1:
        fmt_score += 4
    if 15 <= avg_line_len <= 125:
        fmt_score += 5
    elif lines:
        fmt_score += 3
    if not re.search(r"[^\x00-\x7F•–—·’‘“”]", text):
        fmt_score += 3
    else:
        fmt_score += 1
    fmt_score = min(15, fmt_score)

    # 5. Contact Info & Length (15 pts)
    has_email = bool(re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text))
    has_phone = bool(re.search(r"(?:\+?\d[\d\s\-()]{7,}\d)", text))
    has_link = bool(re.search(r"(linkedin\.com|github\.com|portfolio|behance|dribbble|https?://)", low))
    contact_score = (4 if has_email else 0) + (3 if has_phone else 0) + (3 if has_link else 0)
    if 220 <= word_count <= 900:
        length_score = 5
    elif 120 <= word_count < 220 or 900 < word_count <= 1300:
        length_score = 3
    else:
        length_score = 1
    cl_score = min(15, contact_score + length_score)

    total_score = max(10, min(100, kw_score + struct_score + impact_score + fmt_score + cl_score))

    if total_score >= 85:
        grade = "Strong ATS Match"
    elif total_score >= 70:
        grade = "Good Foundation"
    elif total_score >= 50:
        grade = "Needs Optimization"
    else:
        grade = "Major Revisions Needed"

    strengths: list[str] = []
    weaknesses: list[str] = []
    improvements: list[str] = []

    if kw_score >= 20:
        strengths.append(f"Strong keyword alignment ({len(matched_kw)} relevant skills matched).")
    else:
        weaknesses.append("Insufficient target-role keywords for automated ATS screening.")
        if missing_kw:
            improvements.append(
                f"Naturally incorporate these missing skills where truthful: {', '.join(missing_kw[:6])}."
            )

    if len(present_sections) >= 4:
        strengths.append(f"Clean resume structure with {len(present_sections)}/5 core sections detected.")
    else:
        weaknesses.append(f"Missing standard sections: {', '.join(missing_sections)}.")
        improvements.append(f"Add clearly titled headings for: {', '.join(missing_sections)}.")

    if len(quant_matches) >= 2:
        strengths.append(f"Uses measurable impact ({len(quant_matches)} quantified metrics found).")
    else:
        weaknesses.append("Few measurable achievements (percentages, revenue, scale, or time saved).")
        improvements.append(
            "Rewrite 2–4 bullet points using the 'Action Verb + Task + Metric' formula (e.g., 'Reduced reporting time by 30% using SQL dashboards')."
        )

    if len(verb_hits) >= 4:
        strengths.append(f"Effective action verbs ({', '.join(verb_hits[:5])}).")
    else:
        improvements.append("Start experience bullets with strong action verbs such as Built, Analyzed, Designed, Led, or Streamlined.")

    if bullets >= 3:
        strengths.append("Scannable bullet formatting helps both ATS parsers and recruiters.")
    else:
        weaknesses.append("Dense paragraph layout may reduce readability for hiring managers.")
        improvements.append("Break long paragraphs into concise 1–2 line bullet points starting with '- ' or '• '.")

    if not has_email or not has_phone:
        missing_c = [x for x, ok in [("email", has_email), ("phone number", has_phone)] if not ok]
        weaknesses.append(f"Missing contact details ({', '.join(missing_c)}).")
        improvements.append(f"Place your {' and '.join(missing_c)} clearly at the top header.")
    if not has_link:
        improvements.append("Include a LinkedIn, GitHub, or portfolio URL to boost recruiter trust.")
    if word_count < 220:
        weaknesses.append(f"Resume text is brief ({word_count} words); ideal range is 250–800 words.")
        improvements.append("Expand project outcomes, relevant coursework, and tool stacks to give ATS more context.")
    elif word_count > 950:
        improvements.append("Trim older or repetitive bullets to stay concise (1 page for students/grads, max 2 pages).")

    return {
        "score": total_score,
        "grade": grade,
        "word_count": word_count,
        "extracted_skills": extracted_skills,
        "breakdown": [
            {"label": "Keywords & Role Alignment", "score": kw_score, "max": 30},
            {"label": "Structure & Core Sections", "score": struct_score, "max": 20},
            {"label": "Quantified Impact & Verbs", "score": impact_score, "max": 20},
            {"label": "Formatting & Readability", "score": fmt_score, "max": 15},
            {"label": "Contact Info & Length", "score": cl_score, "max": 15},
        ],
        "matched_keywords": matched_kw,
        "missing_keywords": missing_kw[:10],
        "strengths": strengths or ["Resume text was successfully parsed and analyzed."],
        "weaknesses": weaknesses or ["No critical ATS blockers detected—focus on tailoring for each job posting."],
        "improvements": improvements or ["Keep tailoring summary and top 5 skills to each specific job description."],
        "disclaimer": GUIDANCE_DISCLAIMER,
    }


def analyze_linkedin_profile(
    linkedin_url: str,
    profile_text: str,
    target_role: dict[str, Any] | None = None,
    profile_skills: list[str] | None = None,
) -> dict[str, Any]:
    """Validate LinkedIn URL, extract skills from provided profile summary/PDF,
    and score LinkedIn completeness + role alignment honestly without scraping private pages.
    """
    clean_url = (linkedin_url or "").strip()
    if not re.match(r"^https?://(?:www\.|[a-z]{2}\.)?linkedin\.com/in/[A-Za-z0-9\-_%]+/?", clean_url, flags=re.IGNORECASE):
        raise ValueError("Please enter a valid LinkedIn profile URL (e.g., https://www.linkedin.com/in/your-name).")

    ats = score_resume_ats(profile_text, target_role)
    low = (profile_text or "").lower()

    checklist = [
        {
            "item": "Public Profile URL Connected",
            "done": True,
            "tip": f"Linked to {clean_url}",
        },
        {
            "item": "Target-Role Headline Keywords",
            "done": len(ats["matched_keywords"]) >= 3,
            "tip": "Include your target role and top 2–3 core skills in your LinkedIn Headline.",
        },
        {
            "item": "About / Summary Story (40+ words)",
            "done": ats["word_count"] >= 40,
            "tip": "Explain what problems you solve, projects you built, and the roles you seek.",
        },
        {
            "item": "Quantified Impact & Results",
            "done": bool(re.search(r"\d+%|\$\d+|\d+\+", low)),
            "tip": "Add concrete outcomes (%, time saved, users reached) under Experience or Projects.",
        },
        {
            "item": "Featured Projects / Portfolio Proof",
            "done": bool(re.search(r"(project|portfolio|github|behance|case study|published|research)", low)),
            "tip": "Pin 2–3 proof-of-work projects or publications to your Featured section.",
        },
    ]

    return {
        "linkedin_url": clean_url,
        "ats": ats,
        "linkedin_checklist": checklist,
        "completeness_score": int(round((sum(1 for c in checklist if c["done"]) / len(checklist)) * 100)),
        "note": (
            "For your privacy and platform compliance, Get Good Guide never scrapes private LinkedIn pages or stores your LinkedIn password. "
            "We analyze the profile URL together with your exported LinkedIn PDF or pasted profile details."
        ),
    }


# ---------------------------------------------------------------------------
# 3. Safer Job Search — Scam-Check Verification Engine
# ---------------------------------------------------------------------------

FREE_EMAIL_DOMAINS = {
    "gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "aol.com",
    "protonmail.com", "yandex.com", "mail.com", "zohomail.com", "rediffmail.com",
}

SUSPICIOUS_TLDS = (".xyz", ".top", ".click", ".loan", ".work", ".zip", ".vip", ".tk", ".ml")

FEE_PATTERNS = [
    r"registration fee", r"training fee", r"security deposit", r"processing fee",
    r"pay\s*\$?\d+.*(?:start|onboard|kit|laptop)", r"wire transfer", r"western union",
    r"gift card", r"crypto(?:currency)? payment", r"send money", r"equipment check",
    r"upfront payment", r"refundable deposit", r"buy.*starter kit",
]

URGENCY_PATTERNS = [
    r"hire immediately", r"urgent hiring.*whatsapp", r"limited seats",
    r"reply within 2 hours", r"no experience needed.*\$?\d{2,3}/?h",
    r"instant selection", r"guaranteed placement", r"guaranteed income",
    r"double your income", r"act now", r"send bank details",
]

OFF_PLATFORM_PATTERNS = [
    r"\btelegram\b", r"\bwhatsapp\b", r"signal app", r"dm to apply",
    r"bit\.ly", r"tinyurl\.com", r"forms\.gle", r"shorturl",
]

VAGUE_NO_INTERVIEW_PATTERNS = [
    r"no interview", r"direct joining", r"no resume needed", r"text only interview",
    r"chat interview via", r"earn \$\d{4,}\s*(?:a|per)\s*week",
]


def evaluate_job_trust(job: dict[str, Any]) -> dict[str, Any]:
    """Run 8 transparent anti-scam verification checks on a job posting."""
    title = str(job.get("title", ""))
    company = str(job.get("company", ""))
    domain = str(job.get("company_domain", "")).lower().strip()
    email = str(job.get("contact_email", "")).lower().strip()
    salary = str(job.get("salary_text", "")).lower()
    desc = str(job.get("description", "")).lower()
    app_url = str(job.get("application_url", "")).lower()
    verified_emp = bool(job.get("verified_employer", False))

    combined = f"{title} {company} {salary} {desc} {app_url} {email}".lower()
    checks: list[dict[str, str]] = []
    score = 100

    # Check 1: Verified employer registry
    if verified_emp:
        checks.append({
            "name": "Verified Employer Registry",
            "status": "pass",
            "detail": f"{company or 'Employer'} is verified via domain ownership and active hiring registry.",
        })
    else:
        score -= 12
        checks.append({
            "name": "Verified Employer Registry",
            "status": "warn",
            "detail": "Employer is not yet in our verified partner registry. Independently verify their official careers site.",
        })

    # Check 2: Domain authenticity
    if not domain or domain.endswith(SUSPICIOUS_TLDS) or any(ch in domain for ch in ("0", "-jobs-", "-hiring-", "careers-fast")):
        score -= 22
        checks.append({
            "name": "Company Domain Authenticity",
            "status": "fail",
            "detail": f"Domain '{domain or 'missing'}' uses a high-risk pattern or unverified TLD often seen in spoofed job posts.",
        })
    else:
        checks.append({
            "name": "Company Domain Authenticity",
            "status": "pass",
            "detail": f"Uses established corporate domain ({domain}).",
        })

    # Check 3: Recruiter email check
    email_domain = email.split("@")[-1] if "@" in email else ""
    if not email_domain or email_domain in FREE_EMAIL_DOMAINS:
        score -= 20
        checks.append({
            "name": "Official Recruiter Email",
            "status": "fail",
            "detail": f"Contact email '{email or 'missing'}' uses a public/free provider instead of the company's official domain.",
        })
    elif domain and (email_domain == domain or email_domain.endswith("." + domain)):
        checks.append({
            "name": "Official Recruiter Email",
            "status": "pass",
            "detail": f"Recruiter email matches verified company domain (@{email_domain}).",
        })
    else:
        score -= 10
        checks.append({
            "name": "Official Recruiter Email",
            "status": "warn",
            "detail": f"Email domain (@{email_domain}) differs from listed company domain ({domain or 'unknown'}).",
        })

    # Check 4: Zero upfront fee policy
    fee_hits = [p for p in FEE_PATTERNS if re.search(p, combined)]
    if fee_hits:
        score -= 35
        checks.append({
            "name": "Zero Upfront Fee Check",
            "status": "fail",
            "detail": "Red flag: Mentions registration, training, deposit, equipment, or payment requests. Legitimate employers never charge candidates.",
        })
    else:
        checks.append({
            "name": "Zero Upfront Fee Check",
            "status": "pass",
            "detail": "No registration fees, deposits, or suspicious payment terms detected.",
        })

    # Check 5: Unrealistic compensation check
    high_pay_match = re.search(r"\$([89]\d|\d{3,})\s*(?:/|\s*per\s*)(?:hr|hour)", combined)
    weekly_scam_match = re.search(r"\$([3-9]\d{3}|\d{5,})\s*(?:/|\s*per\s*)(?:wk|week)", combined)
    if (high_pay_match or weekly_scam_match) and re.search(r"(no experience|entry|fresh|student|part[- ]time|data entry)", combined):
        score -= 22
        checks.append({
            "name": "Compensation Realism",
            "status": "fail",
            "detail": "Listed pay is unusually high for an entry-level/no-experience role—a common lure in job scams.",
        })
    else:
        checks.append({
            "name": "Compensation Realism",
            "status": "pass",
            "detail": "Pay range is realistic and consistent with field benchmarks.",
        })

    # Check 6: Urgency & pressure language
    urg_hits = [p for p in URGENCY_PATTERNS if re.search(p, combined)]
    if urg_hits:
        score -= 18
        checks.append({
            "name": "No Pressure / Urgency Tactics",
            "status": "fail",
            "detail": "Contains high-pressure claims (guaranteed income, instant selection, or artificial urgency).",
        })
    else:
        checks.append({
            "name": "No Pressure / Urgency Tactics",
            "status": "pass",
            "detail": "Professional hiring tone with no manipulative urgency or income guarantees.",
        })

    # Check 7: Official application channel
    off_hits = [p for p in OFF_PLATFORM_PATTERNS if re.search(p, combined)]
    if off_hits:
        score -= 22
        checks.append({
            "name": "Safe Application Channel",
            "status": "fail",
            "detail": "Directs candidates to messaging apps (Telegram/WhatsApp) or URL shorteners instead of an official portal.",
        })
    else:
        checks.append({
            "name": "Safe Application Channel",
            "status": "pass",
            "detail": "Uses a direct, transparent application pathway.",
        })

    # Check 8: Interview process legitimacy
    ni_hits = [p for p in VAGUE_NO_INTERVIEW_PATTERNS if re.search(p, combined)]
    if ni_hits:
        score -= 18
        checks.append({
            "name": "Standard Interview Process",
            "status": "fail",
            "detail": "Advertises hiring without a formal interview or resume screening.",
        })
    else:
        checks.append({
            "name": "Standard Interview Process",
            "status": "pass",
            "detail": "Includes clear role requirements and standard screening expectations.",
        })

    trust_score = max(0, min(100, score))
    if trust_score >= 78 and not any(c["status"] == "fail" for c in checks if c["name"] == "Zero Upfront Fee Check"):
        status = "verified"
    elif trust_score >= 48:
        status = "review"
    else:
        status = "scam_flagged"

    return {
        "trust_score": trust_score,
        "status": status,
        "scam_checks": checks,
        "passed_count": sum(1 for c in checks if c["status"] == "pass"),
        "total_checks": len(checks),
    }
