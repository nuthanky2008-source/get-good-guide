"""Pilot-ready demo seed data across 5+ fields for Get Good Guide."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .ai_engine import (
    analyze_skill_gap,
    evaluate_job_trust,
    recommend_careers,
    score_assessment,
    score_resume_ats,
)
from .auth import hash_password, utc_now_iso
from .catalog_extra import EXTRA_CAREERS, EXTRA_COURSES, EXTRA_JOBS, EXTRA_MENTORS, EXTRA_PROJECTS
from .db import get_connection, init_db, jdump


def _days_ago(days: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).replace(microsecond=0).isoformat()


CAREERS_SEED = [
    # ENGINEERING / CS
    {
        "slug": "software-engineer",
        "title": "Software Engineer (Full-Stack)",
        "field": "Engineering & CS",
        "summary": "Design, build, and maintain web applications, APIs, and scalable digital systems that power everyday products.",
        "salary_band": "$65,000 – $125,000 / yr",
        "growth_outlook": "+17% projected growth (High Demand)",
        "degree_paths": ["B.S. Computer Science", "B.Tech Software Engineering", "Bootcamp + CS Foundations"],
        "subjects": ["Data Structures", "Web Development", "Databases & SQL", "Operating Systems", "Discrete Math"],
        "admissions_steps": [
            "Complete high-school Algebra/Calculus and an introductory programming course (Python or JS).",
            "Shortlist accredited CS/Software Engineering programs or structured applied diplomas.",
            "Build a 2-project GitHub portfolio before applying to show hands-on curiosity.",
        ],
        "certifications": [
            "AWS Certified Cloud Practitioner",
            "Meta Front-End / Back-End Developer Certificate",
            "GitHub Foundations Certification",
        ],
        "next_steps": [
            "Solve 2–3 beginner algorithmic problems weekly and document your thought process.",
            "Deploy one full-stack web app with authentication and a database.",
            "Join a campus hackathon or open-source issue tracker for team collaboration experience.",
        ],
        "interest_weights": {"analytical": 0.45, "practical": 0.30, "investigative": 0.15, "creative": 0.10},
        "personality_weights": {"structured": 0.35, "independent": 0.25, "curious": 0.25, "collaborative": 0.15},
        "ability_weights": {"technical": 0.45, "critical_thinking": 0.30, "quantitative": 0.25},
        "required_skills": ["Python", "JavaScript", "HTML & CSS", "SQL", "Git", "REST APIs"],
        "nice_skills": ["React", "TypeScript", "Cloud Computing", "Testing & QA", "System Design"],
    },
    {
        "slug": "data-analyst",
        "title": "Data Analyst & BI Specialist",
        "field": "Engineering & CS",
        "summary": "Turn raw organizational datasets into clear insights, KPI dashboards, and evidence-based recommendations for leaders.",
        "salary_band": "$58,000 – $102,000 / yr",
        "growth_outlook": "+23% projected growth (Very High)",
        "degree_paths": ["B.S. Data Science / Statistics", "B.Com Business Analytics", "Applied Analytics Certificate"],
        "subjects": ["Probability & Statistics", "SQL & Databases", "Spreadsheet Modeling", "Data Visualization"],
        "admissions_steps": [
            "Strengthen foundations in statistics, graphs, and quantitative problem solving.",
            "Compare interdisciplinary degrees pairing analytics with economics, business, or CS.",
            "Prepare a short data-storytelling case study using a public dataset.",
        ],
        "certifications": [
            "Google Data Analytics Professional Certificate",
            "Microsoft Power BI Data Analyst Associate (PL-300)",
        ],
        "next_steps": [
            "Clean and analyze a real public dataset (health, transit, or retail) using SQL and Python.",
            "Publish one interactive dashboard with 3 crisp executive takeaways.",
            "Practice presenting technical findings to non-technical peers in under 3 minutes.",
        ],
        "interest_weights": {"analytical": 0.45, "investigative": 0.35, "business": 0.20},
        "personality_weights": {"structured": 0.40, "curious": 0.30, "collaborative": 0.15, "independent": 0.15},
        "ability_weights": {"quantitative": 0.45, "critical_thinking": 0.30, "communication": 0.25},
        "required_skills": ["SQL", "Excel Modeling", "Statistics", "Data Visualization", "Python"],
        "nice_skills": ["Business Intelligence", "Machine Learning", "Stakeholder Communication"],
    },
    {
        "slug": "cybersecurity-analyst",
        "title": "Cybersecurity Analyst",
        "field": "Engineering & CS",
        "summary": "Protect networks, applications, and user privacy by monitoring threats, assessing vulnerabilities, and strengthening defenses.",
        "salary_band": "$68,000 – $120,000 / yr",
        "growth_outlook": "+32% projected growth (Fastest Growing)",
        "degree_paths": ["B.S. Cybersecurity", "B.S. Information Technology", "CS with Security Track"],
        "subjects": ["Computer Networks", "Operating Systems", "Cryptography Basics", "Risk & Governance"],
        "admissions_steps": [
            "Learn core networking concepts (IP, DNS, HTTP/TLS) and Linux command-line basics.",
            "Target degree programs featuring hands-on security labs or Capture-The-Flag teams.",
            "Set up a safe home lab VM to practice defensive monitoring ethically.",
        ],
        "certifications": [
            "CompTIA Security+",
            "ISC2 Certified in Cybersecurity (CC)",
            "Google Cybersecurity Professional Certificate",
        ],
        "next_steps": [
            "Complete beginner defensive labs on TryHackMe or equivalent sandbox platforms.",
            "Document a security audit checklist for a small web application.",
            "Study OWASP Top 10 risks and remediation patterns.",
        ],
        "interest_weights": {"analytical": 0.40, "investigative": 0.35, "practical": 0.25},
        "personality_weights": {"structured": 0.40, "independent": 0.30, "curious": 0.30},
        "ability_weights": {"technical": 0.45, "critical_thinking": 0.40, "communication": 0.15},
        "required_skills": ["Cybersecurity", "Python", "SQL", "Cloud Computing", "Risk Management"],
        "nice_skills": ["Git", "System Design", "Testing & QA"],
    },
    # BUSINESS & FINANCE
    {
        "slug": "product-manager",
        "title": "Associate Product Manager",
        "field": "Business & Finance",
        "summary": "Bridge users, business strategy, and engineering teams to prioritize and ship products that solve meaningful problems.",
        "salary_band": "$64,000 – $118,000 / yr",
        "growth_outlook": "+12% projected growth (Strong)",
        "degree_paths": ["BBA / Business Management", "B.S. Engineering + Business Minor", "B.A. Economics"],
        "subjects": ["Product Strategy", "Microeconomics", "User Research", "Data Analytics", "Communication"],
        "admissions_steps": [
            "Combine quantitative or technical electives with economics, psychology, or communications.",
            "Lead a campus club, student publication, or side project from idea to launch.",
            "Prepare 2 product tear-downs analyzing user pain points and metrics.",
        ],
        "certifications": [
            "Certified Scrum Product Owner (CSPO)",
            "Google Project Management Certificate",
        ],
        "next_steps": [
            "Write a sample 2-page Product Requirements Document (PRD) for an app you use daily.",
            "Interview 5 real users to validate a feature hypothesis.",
            "Learn basic SQL and dashboarding to measure feature outcomes independently.",
        ],
        "interest_weights": {"business": 0.45, "analytical": 0.25, "social": 0.15, "creative": 0.15},
        "personality_weights": {"ambitious": 0.35, "collaborative": 0.35, "curious": 0.15, "empathetic": 0.15},
        "ability_weights": {"leadership": 0.35, "communication": 0.35, "critical_thinking": 0.30},
        "required_skills": ["Product Strategy", "Market Research", "Agile & Scrum", "Stakeholder Communication", "Data Visualization"],
        "nice_skills": ["SQL", "UX Research", "Excel Modeling"],
    },
    {
        "slug": "financial-analyst",
        "title": "Financial & Investment Analyst",
        "field": "Business & Finance",
        "summary": "Evaluate company performance, build financial forecasts, and guide responsible capital and budgeting decisions.",
        "salary_band": "$60,000 – $112,000 / yr",
        "growth_outlook": "+9% projected growth (Steady)",
        "degree_paths": ["B.Com / B.S. Finance", "B.A. Economics", "Accounting & Finance"],
        "subjects": ["Corporate Finance", "Financial Accounting", "Macroeconomics", "Quantitative Methods"],
        "admissions_steps": [
            "Build strong grades in mathematics, economics, and business studies.",
            "Research internships or student investment funds early in college.",
            "Practice reading annual reports and summarizing financial health clearly.",
        ],
        "certifications": [
            "CFA Level I Candidate / Investment Foundations",
            "Bloomberg Market Concepts (BMC)",
            "Corporate Finance Institute FMVA",
        ],
        "next_steps": [
            "Build a 3-statement financial forecast in Excel for a public company.",
            "Follow weekly economic briefings and maintain a brief memo journal.",
            "Network with alumni in FP&A, banking, and corporate strategy.",
        ],
        "interest_weights": {"business": 0.45, "analytical": 0.40, "investigative": 0.15},
        "personality_weights": {"structured": 0.40, "ambitious": 0.35, "independent": 0.25},
        "ability_weights": {"quantitative": 0.55, "critical_thinking": 0.30, "communication": 0.15},
        "required_skills": ["Excel Modeling", "Financial Analysis", "Accounting", "Statistics", "Stakeholder Communication"],
        "nice_skills": ["SQL", "Risk Management", "Business Intelligence"],
    },
    {
        "slug": "digital-marketing-specialist",
        "title": "Digital Marketing & Growth Strategist",
        "field": "Business & Finance",
        "summary": "Connect audiences with meaningful brands through ethical campaigns, SEO, analytics, and compelling storytelling.",
        "salary_band": "$48,000 – $88,000 / yr",
        "growth_outlook": "+10% projected growth (Strong)",
        "degree_paths": ["B.A. Marketing", "BBA Communications", "Media & Digital Business"],
        "subjects": ["Consumer Behavior", "Digital Analytics", "Copywriting", "Brand Strategy"],
        "admissions_steps": [
            "Grow a small passion newsletter, club page, or student campaign to practice audience insight.",
            "Review programs combining creative communication with marketing analytics.",
            "Document measurable results (reach, click-through rate, retention) in a portfolio.",
        ],
        "certifications": [
            "Google Digital Marketing & E-Commerce Certificate",
            "HubSpot Content Marketing Certification",
        ],
        "next_steps": [
            "Run a mock SEO audit and content calendar for a local nonprofit or business.",
            "Learn GA4 fundamentals and A/B testing basics.",
            "Create 3 concise campaign case studies showing hypothesis → execution → outcome.",
        ],
        "interest_weights": {"business": 0.35, "creative": 0.35, "social": 0.15, "analytical": 0.15},
        "personality_weights": {"ambitious": 0.35, "curious": 0.30, "collaborative": 0.35},
        "ability_weights": {"communication": 0.45, "visual": 0.25, "quantitative": 0.30},
        "required_skills": ["SEO & Digital Marketing", "Content Strategy", "Copywriting & Editing", "Market Research", "Data Visualization"],
        "nice_skills": ["Excel Modeling", "Figma", "Storytelling"],
    },
    # HEALTHCARE & LIFE SCIENCES
    {
        "slug": "health-informatics-specialist",
        "title": "Health Informatics Analyst",
        "field": "Healthcare & Life Sciences",
        "summary": "Improve patient safety and hospital efficiency by designing reliable clinical data systems, dashboards, and EHR workflows.",
        "salary_band": "$62,000 – $105,000 / yr",
        "growth_outlook": "+16% projected growth (High Demand)",
        "degree_paths": ["B.S. Health Informatics", "B.S. Public Health + Analytics", "Nursing / Bio + IT Diploma"],
        "subjects": ["Healthcare Systems", "Biostatistics", "Database Fundamentals", "Medical Ethics & Privacy"],
        "admissions_steps": [
            "Pair biology or health sciences coursework with introductory statistics and computing.",
            "Research accredited health informatics and public health programs with hospital practicums.",
            "Understand core patient-privacy laws (HIPAA/GDPR equivalents) early.",
        ],
        "certifications": [
            "CAHIMS (Healthcare Information & Management Systems)",
            "Google Data Analytics Certificate",
        ],
        "next_steps": [
            "Analyze an open public-health dataset to identify access or outcome gaps.",
            "Shadow or interview a hospital records coordinator or clinical analyst.",
            "Learn HL7/FHIR concepts and EHR workflow fundamentals.",
        ],
        "interest_weights": {"social": 0.35, "analytical": 0.35, "investigative": 0.30},
        "personality_weights": {"structured": 0.35, "empathetic": 0.35, "collaborative": 0.30},
        "ability_weights": {"quantitative": 0.35, "technical": 0.30, "critical_thinking": 0.35},
        "required_skills": ["Health Informatics", "HIPAA & Ethics", "SQL", "Biostatistics", "Data Visualization"],
        "nice_skills": ["EHR Systems", "Clinical Documentation", "Python"],
    },
    {
        "slug": "clinical-research-coordinator",
        "title": "Clinical Research & Public Health Associate",
        "field": "Healthcare & Life Sciences",
        "summary": "Coordinate ethical clinical studies, protect participant wellbeing, and help translate medical discoveries into real care.",
        "salary_band": "$52,000 – $92,000 / yr",
        "growth_outlook": "+13% projected growth (Strong)",
        "degree_paths": ["B.S. Biology / Life Sciences", "B.S. Public Health", "B.Pharm / Allied Health"],
        "subjects": ["Epidemiology", "Biology & Physiology", "Research Ethics", "Biostatistics"],
        "admissions_steps": [
            "Prioritize lab sciences, statistics, and scientific writing in school or early college.",
            "Volunteer in a community health clinic, university lab, or public health initiative.",
            "Read published study summaries to practice evaluating evidence quality.",
        ],
        "certifications": [
            "Good Clinical Practice (GCP) Certification",
            "ACRP / SOCRA Clinical Research Foundations",
        ],
        "next_steps": [
            "Complete an online course on clinical trial ethics and informed consent.",
            "Build strong documentation skills using structured checklists and protocol templates.",
            "Connect with university research labs seeking undergraduate assistants.",
        ],
        "interest_weights": {"social": 0.40, "investigative": 0.40, "practical": 0.20},
        "personality_weights": {"empathetic": 0.40, "structured": 0.35, "collaborative": 0.25},
        "ability_weights": {"critical_thinking": 0.40, "communication": 0.30, "quantitative": 0.30},
        "required_skills": ["Clinical Documentation", "HIPAA & Ethics", "Biostatistics", "Public Health", "Patient Care"],
        "nice_skills": ["Lab Techniques", "EHR Systems", "Qualitative Research"],
    },
    # DESIGN & CREATIVE MEDIA
    {
        "slug": "ux-ui-designer",
        "title": "UX / UI Product Designer",
        "field": "Design & Creative Media",
        "summary": "Research human needs and craft accessible, intuitive interfaces and design systems for web and mobile products.",
        "salary_band": "$58,000 – $112,000 / yr",
        "growth_outlook": "+14% projected growth (High Demand)",
        "degree_paths": ["B.Des Interaction Design", "B.A. Graphic Design / HCI", "Self-directed Portfolio Track"],
        "subjects": ["Human-Computer Interaction", "Visual Design", "Cognitive Psychology", "Typography & Layout"],
        "admissions_steps": [
            "Assemble 2–3 visual redesigns explaining the user problem, sketches, and final mockups.",
            "Check design schools that require a portfolio review well before application deadlines.",
            "Practice sketching flows on paper before opening software tools.",
        ],
        "certifications": [
            "Google UX Design Professional Certificate",
            "W3C Introduction to Web Accessibility",
        ],
        "next_steps": [
            "Run a 5-user usability test on an existing public website and synthesize insights.",
            "Build a reusable Figma component library following WCAG contrast guidelines.",
            "Publish 2 end-to-end case studies focusing on reasoning and iteration.",
        ],
        "interest_weights": {"creative": 0.45, "social": 0.25, "analytical": 0.20, "practical": 0.10},
        "personality_weights": {"empathetic": 0.40, "curious": 0.30, "collaborative": 0.30},
        "ability_weights": {"visual": 0.50, "communication": 0.25, "critical_thinking": 0.25},
        "required_skills": ["Figma", "UX Research", "Wireframing & Prototyping", "UI Design", "Accessibility (WCAG)"],
        "nice_skills": ["Information Architecture", "HTML & CSS", "Motion & Interaction"],
    },
    {
        "slug": "brand-visual-designer",
        "title": "Visual & Brand Media Designer",
        "field": "Design & Creative Media",
        "summary": "Shape visual identities, editorial campaigns, and motion graphics that communicate clarity and trust across media.",
        "salary_band": "$48,000 – $92,000 / yr",
        "growth_outlook": "+8% projected growth (Steady)",
        "degree_paths": ["B.F.A. Graphic Design", "B.Des Visual Communication", "Digital Media Diploma"],
        "subjects": ["Typography", "Color Theory", "Editorial Layout", "Digital Illustration", "Art History"],
        "admissions_steps": [
            "Curate 6–10 diverse visual pieces (posters, logos, layouts, digital art) in a cohesive PDF/site.",
            "Review university portfolio guidelines for sketchbooks and process documentation.",
            "Seek constructive critique from teachers or working designers before submitting.",
        ],
        "certifications": [
            "Adobe Certified Professional in Visual Design",
            "CalArts Graphic Design Specialization",
        ],
        "next_steps": [
            "Create a full mini brand guideline (logo, palette, type scale, social templates) for a fictional nonprofit.",
            "Learn basic motion design to stand out for digital-first roles.",
            "Share process breakdowns explaining why each visual choice serves the audience.",
        ],
        "interest_weights": {"creative": 0.60, "practical": 0.20, "business": 0.20},
        "personality_weights": {"curious": 0.35, "independent": 0.35, "collaborative": 0.30},
        "ability_weights": {"visual": 0.60, "communication": 0.25, "critical_thinking": 0.15},
        "required_skills": ["Adobe Creative Suite", "UI Design", "Figma", "Storytelling"],
        "nice_skills": ["Motion & Interaction", "Content Strategy", "Accessibility (WCAG)"],
    },
    # ARTS & HUMANITIES
    {
        "slug": "content-strategist",
        "title": "Content Strategist & Editorial Lead",
        "field": "Arts & Humanities",
        "summary": "Craft clear, trustworthy educational writing, brand narratives, and editorial strategies that inform and engage readers.",
        "salary_band": "$50,000 – $94,000 / yr",
        "growth_outlook": "+11% projected growth (Strong)",
        "degree_paths": ["B.A. English / Communications", "B.A. Journalism", "Media & Cultural Studies"],
        "subjects": ["Rhetoric & Writing", "Journalism Ethics", "Media Literacy", "Audience Research"],
        "admissions_steps": [
            "Publish essays, reviews, or community newsletters regularly to develop a distinct voice.",
            "Explore humanities degrees that include hands-on editorial labs or internships.",
            "Compile a clean writing clip portfolio of 4–5 strongest samples.",
        ],
        "certifications": [
            "HubSpot Content Marketing Certification",
            "Coursera Writing in the Sciences / Editorial Skills",
        ],
        "next_steps": [
            "Rewrite a dense technical FAQ into friendly, accessible plain language.",
            "Map a 30-day editorial calendar tied to clear audience goals.",
            "Pair writing skills with SEO basics and basic reader analytics.",
        ],
        "interest_weights": {"creative": 0.40, "social": 0.25, "investigative": 0.20, "business": 0.15},
        "personality_weights": {"empathetic": 0.30, "curious": 0.35, "independent": 0.35},
        "ability_weights": {"communication": 0.55, "critical_thinking": 0.30, "visual": 0.15},
        "required_skills": ["Copywriting & Editing", "Storytelling", "Content Strategy", "Qualitative Research"],
        "nice_skills": ["SEO & Digital Marketing", "Public Speaking", "UX Research"],
    },
    {
        "slug": "policy-research-analyst",
        "title": "Public Policy & Nonprofit Program Analyst",
        "field": "Arts & Humanities",
        "summary": "Research social challenges, evaluate education and community programs, and translate evidence into fair, actionable policy.",
        "salary_band": "$52,000 – $96,000 / yr",
        "growth_outlook": "+9% projected growth (Steady)",
        "degree_paths": ["B.A. Political Science / Sociology", "B.A. Public Policy", "International Studies"],
        "subjects": ["Civics & Governance", "Qualitative Research", "Economics", "Ethics & Law"],
        "admissions_steps": [
            "Participate in debate, model UN, student government, or community advocacy.",
            "Write a short policy brief analyzing a local education, transit, or housing issue.",
            "Explore universities with strong civic fellowships and research centers.",
        ],
        "certifications": [
            "Monitoring & Evaluation (M&E) Foundations",
            "Grant Writing & Nonprofit Management Certificate",
        ],
        "next_steps": [
            "Volunteer on a community survey or program evaluation team.",
            "Learn to combine qualitative interviews with basic spreadsheet charts.",
            "Build a portfolio with 2 concise 2-page policy briefs and executive summaries.",
        ],
        "interest_weights": {"social": 0.40, "investigative": 0.40, "business": 0.20},
        "personality_weights": {"empathetic": 0.35, "structured": 0.30, "collaborative": 0.35},
        "ability_weights": {"critical_thinking": 0.45, "communication": 0.40, "leadership": 0.15},
        "required_skills": ["Policy Analysis", "Qualitative Research", "Grant Writing", "Stakeholder Communication", "Project Coordination"],
        "nice_skills": ["Statistics", "Public Speaking", "Public Health"],
    },
]

COURSES_SEED = [
    # Engineering & CS
    ("CS50x: Introduction to Computer Science", "HarvardX", "Engineering & CS", "Beginner", "10 weeks", "Self-paced online", 1, "https://cs50.harvard.edu/x/", ["Python", "SQL", "HTML & CSS", "JavaScript", "Data Structures"], ["software-engineer", "cybersecurity-analyst"], "Builds rigorous problem-solving foundations across algorithms, web, and databases."),
    ("Full-Stack Web Engineering with REST APIs", "The Odin Project", "Engineering & CS", "Intermediate", "12 weeks", "Project-based", 1, "https://www.theodinproject.com/", ["JavaScript", "HTML & CSS", "Git", "REST APIs", "React"], ["software-engineer"], "Hands-on curriculum taking you from static pages to deployed full-stack apps."),
    ("SQL & Relational Database Mastery", "Mode / Khan Academy", "Engineering & CS", "Beginner", "4 weeks", "Interactive labs", 1, "https://mode.com/sql-tutorial/", ["SQL", "Statistics", "Data Visualization"], ["data-analyst", "software-engineer", "health-informatics-specialist"], "Essential querying skills tested in almost every analyst and developer interview."),
    ("Google Data Analytics Professional Certificate", "Coursera", "Engineering & CS", "Beginner", "16 weeks", "Guided certificate", 0, "https://grow.google/certificates/data-analytics/", ["SQL", "Excel Modeling", "Data Visualization", "Statistics"], ["data-analyst", "product-manager"], "Covers the end-to-end data lifecycle with portfolio-ready case studies."),
    ("TypeScript & Automated Testing Workshop", "FullStackOpen", "Engineering & CS", "Intermediate", "6 weeks", "Online modular", 1, "https://fullstackopen.com/", ["TypeScript", "React", "Testing & QA", "System Design"], ["software-engineer"], "Directly upgrades entry-level web projects to production engineering standards."),
    ("Google Cybersecurity Certificate", "Coursera", "Engineering & CS", "Beginner", "16 weeks", "Hands-on labs", 0, "https://grow.google/certificates/cybersecurity/", ["Cybersecurity", "Python", "Risk Management"], ["cybersecurity-analyst"], "Prepares learners for CompTIA Security+ and entry-level SOC analyst workflows."),
    ("AWS Cloud Foundations", "AWS Skill Builder", "Engineering & CS", "Beginner", "5 weeks", "Interactive online", 1, "https://skillbuilder.aws/", ["Cloud Computing", "System Design", "Cybersecurity"], ["software-engineer", "cybersecurity-analyst"], "Introduces deployment, storage, IAM, and cloud cost essentials."),
    # Business & Finance
    ("Financial Modeling & Valuation Basics", "Corporate Finance Institute", "Business & Finance", "Beginner", "6 weeks", "Guided online", 1, "https://corporatefinanceinstitute.com/", ["Excel Modeling", "Financial Analysis", "Accounting"], ["financial-analyst"], "Walks step-by-step through building clean 3-statement forecasts in spreadsheets."),
    ("Digital Product Management Foundations", "UVA Darden / Coursera", "Business & Finance", "Beginner", "5 weeks", "Video + quizzes", 1, "https://www.coursera.org/", ["Product Strategy", "Agile & Scrum", "Market Research", "Stakeholder Communication"], ["product-manager"], "Demystifies discovery, PRDs, prioritization frameworks, and agile sprints."),
    ("Google Digital Marketing & E-Commerce", "Coursera", "Business & Finance", "Beginner", "12 weeks", "Guided certificate", 0, "https://grow.google/certificates/digital-marketing-ecommerce/", ["SEO & Digital Marketing", "Content Strategy", "Market Research"], ["digital-marketing-specialist"], "Combines practical campaign setup, SEO audits, and conversion analytics."),
    ("Business Intelligence & Storytelling with Power BI", "Microsoft Learn", "Business & Finance", "Intermediate", "5 weeks", "Interactive labs", 1, "https://learn.microsoft.com/", ["Business Intelligence", "Data Visualization", "Excel Modeling"], ["data-analyst", "financial-analyst", "product-manager"], "Turns raw business tables into executive-ready dashboards."),
    # Healthcare & Life Sciences
    ("Introduction to Health Informatics", "Georgia Tech / Coursera", "Healthcare & Life Sciences", "Beginner", "6 weeks", "Self-paced online", 1, "https://www.coursera.org/", ["Health Informatics", "EHR Systems", "HIPAA & Ethics"], ["health-informatics-specialist"], "Connects clinical care workflows with interoperable data standards."),
    ("Biostatistics & Public Health Evidence", "Johns Hopkins / Coursera", "Healthcare & Life Sciences", "Intermediate", "8 weeks", "Guided online", 1, "https://www.coursera.org/", ["Biostatistics", "Public Health", "Statistics"], ["clinical-research-coordinator", "health-informatics-specialist"], "Teaches how to interpret clinical study outcomes accurately and responsibly."),
    ("Good Clinical Practice & Patient Ethics", "NIDA Clinical Trials", "Healthcare & Life Sciences", "Beginner", "3 weeks", "Self-paced module", 1, "https://gcp.nidatraining.org/", ["Clinical Documentation", "HIPAA & Ethics", "Patient Care"], ["clinical-research-coordinator"], "Widely recognized ethics foundation for students entering clinical research."),
    # Design & Creative Media
    ("Google UX Design Professional Certificate", "Coursera", "Design & Creative Media", "Beginner", "16 weeks", "Portfolio track", 0, "https://grow.google/certificates/ux-design/", ["Figma", "UX Research", "Wireframing & Prototyping", "UI Design"], ["ux-ui-designer"], "Guides learners through 3 complete UX case studies from user research to prototypes."),
    ("Introduction to Web Accessibility (W3Cx)", "edX / W3C", "Design & Creative Media", "Beginner", "4 weeks", "Self-paced online", 1, "https://www.edx.org/", ["Accessibility (WCAG)", "UI Design", "Information Architecture"], ["ux-ui-designer", "brand-visual-designer"], "Teaches inclusive design standards essential for modern accessible products."),
    ("Visual Branding & Typography Studio", "CalArts / Coursera", "Design & Creative Media", "Beginner", "6 weeks", "Project-based", 0, "https://www.coursera.org/", ["Adobe Creative Suite", "UI Design", "Storytelling", "Motion & Interaction"], ["brand-visual-designer", "ux-ui-designer"], "Strengthens visual hierarchy, brand consistency, and critique skills."),
    # Arts & Humanities
    ("Content Strategy & Editorial Systems", "Northwestern / Coursera", "Arts & Humanities", "Beginner", "5 weeks", "Self-paced online", 1, "https://www.coursera.org/", ["Content Strategy", "Copywriting & Editing", "Storytelling"], ["content-strategist", "digital-marketing-specialist"], "Builds practical skills in audience mapping, voice guidelines, and clear editing."),
    ("Qualitative Research & Interview Methods", "University of London", "Arts & Humanities", "Beginner", "6 weeks", "Guided online", 1, "https://www.coursera.org/", ["Qualitative Research", "UX Research", "Policy Analysis"], ["policy-research-analyst", "content-strategist", "ux-ui-designer"], "Equips learners to run unbiased interviews and synthesize themes responsibly."),
    ("Grant Writing & Program Evaluation", "NonprofitReady", "Arts & Humanities", "Beginner", "4 weeks", "Self-paced online", 1, "https://www.nonprofitready.org/", ["Grant Writing", "Policy Analysis", "Project Coordination", "Stakeholder Communication"], ["policy-research-analyst"], "Practical templates for writing evidence-backed proposals and tracking outcomes."),
]

PROJECTS_SEED = [
    ("Full-Stack Campus Resource Tracker", "Engineering & CS", "Intermediate", "3 weeks", "Build a searchable web app where students share verified scholarships, labs, and study guides.", ["REST API backend with SQL persistence", "Responsive UI with authentication", "Deployed demo + README"], ["Python", "JavaScript", "HTML & CSS", "SQL", "Git", "REST APIs", "React"]),
    ("Automated Unit Testing & CI Pipeline", "Engineering & CS", "Intermediate", "1 week", "Add automated tests, linting, and a GitHub Actions workflow to an existing web repo.", ["15+ passing unit/API tests", "Clean PR template", "Documented test coverage"], ["Testing & QA", "Git", "TypeScript", "System Design"]),
    ("Public Transit Delay Insights Dashboard", "Engineering & CS", "Beginner", "2 weeks", "Analyze open city transit data to uncover peak bottleneck routes and recommend schedule fixes.", ["Cleaned SQL queries", "Interactive dashboard", "1-page executive memo"], ["SQL", "Python", "Statistics", "Data Visualization", "Business Intelligence"]),
    ("Web App Security Audit & Hardening Lab", "Engineering & CS", "Intermediate", "2 weeks", "Audit a deliberately vulnerable demo site against OWASP Top 10 and submit a remediation report.", ["Threat model diagram", "Risk severity matrix", "Hardened patch checklist"], ["Cybersecurity", "Cloud Computing", "Risk Management"]),
    ("Product Requirements Doc & MVP Roadmap", "Business & Finance", "Beginner", "2 weeks", "Choose a real user friction point in an education or transit app and author a data-backed PRD.", ["5 user interview summaries", "Prioritized RICE roadmap", "Success KPIs & risks"], ["Product Strategy", "Market Research", "Agile & Scrum", "Stakeholder Communication"]),
    ("3-Statement Forecast Model for a Local Business", "Business & Finance", "Intermediate", "2 weeks", "Construct an integrated income, balance sheet, and cash-flow model with sensitivity scenarios.", ["Clean Excel/Sheets workbook", "Base/upside/downside toggles", "2-slide investment summary"], ["Excel Modeling", "Financial Analysis", "Accounting", "Risk Management"]),
    ("Ethical Growth & SEO Campaign Blueprint", "Business & Finance", "Beginner", "2 weeks", "Audit a nonprofit website's search visibility and design a 30-day content acquisition calendar.", ["Keyword gap sheet", "3 optimized sample articles", "Conversion funnel mockup"], ["SEO & Digital Marketing", "Content Strategy", "Copywriting & Editing", "Market Research"]),
    ("Clinic Wait-Time & Access Analytics Report", "Healthcare & Life Sciences", "Intermediate", "3 weeks", "Use anonymized healthcare data to model scheduling bottlenecks while ensuring strict privacy hygiene.", ["Privacy-compliance checklist", "Biostatistics summary", "Dashboard & recommendations"], ["Health Informatics", "HIPAA & Ethics", "Biostatistics", "EHR Systems", "SQL", "Data Visualization"]),
    ("Mock Clinical Trial Consent & Protocol Kit", "Healthcare & Life Sciences", "Beginner", "2 weeks", "Design an accessible, plain-language informed consent packet and SOP tracker for a pilot wellness study.", ["Readable consent form", "Structured data log sheet", "Ethics review checklist"], ["Clinical Documentation", "Patient Care", "Public Health", "HIPAA & Ethics"]),
    ("Accessible Mobile Onboarding Redesign", "Design & Creative Media", "Beginner", "2 weeks", "Test an existing app's sign-up flow with 5 users and redesign it to meet WCAG AA standards.", ["User journey map", "Figma interactive prototype", "Contrast & accessibility audit"], ["Figma", "UX Research", "Wireframing & Prototyping", "UI Design", "Accessibility (WCAG)", "Information Architecture"]),
    ("Community Brand Identity System", "Design & Creative Media", "Intermediate", "3 weeks", "Build a trustworthy visual identity kit for a fictional community library or climate startup.", ["Logo grid & usage rules", "Typography & palette tokens", "Social & poster templates"], ["Adobe Creative Suite", "UI Design", "Motion & Interaction", "Storytelling"]),
    ("Plain-Language Editorial Playbook", "Arts & Humanities", "Beginner", "2 weeks", "Transform a complex government or academic resource into a clear, engaging multi-channel guide.", ["Voice & tone matrix", "3 edited feature drafts", "Editorial workflow calendar"], ["Copywriting & Editing", "Content Strategy", "Storytelling", "Qualitative Research"]),
    ("Local Civic Policy Brief & Grant Proposal", "Arts & Humanities", "Intermediate", "3 weeks", "Research a community education gap, interview stakeholders, and draft a fundable pilot proposal.", ["2-page evidence brief", "Stakeholder interview synthesis", "Sample grant budget & timeline"], ["Policy Analysis", "Grant Writing", "Qualitative Research", "Project Coordination", "Public Speaking"]),
]

JOBS_SEED = [
    # VERIFIED JOBS (12)
    {
        "title": "Junior Full-Stack Software Engineer",
        "company": "Northstar EdTech Labs",
        "company_domain": "northstaredtech.org",
        "contact_email": "careers@northstaredtech.org",
        "field": "Engineering & CS",
        "job_type": "Full-time",
        "location": "Bengaluru / Hybrid",
        "is_remote": 1,
        "salary_text": "$55,000 – $72,000 / yr equivalent",
        "description": "Join our learning platform team building accessible web APIs and student dashboards. Standard 3-stage interview: recruiter screen, practical coding exercise, and team panel.",
        "requirements": ["Python", "JavaScript", "SQL", "Git", "REST APIs"],
        "career_slugs": ["software-engineer"],
        "application_url": "https://northstaredtech.org/careers/jr-fullstack",
        "verified_employer": 1,
        "days_ago": 2,
    },
    {
        "title": "Data Analytics Intern (Paid)",
        "company": "CivicMetric Analytics",
        "company_domain": "civicmetric.io",
        "contact_email": "university-talent@civicmetric.io",
        "field": "Engineering & CS",
        "job_type": "Internship",
        "location": "Remote",
        "is_remote": 1,
        "salary_text": "$22 – $26 / hr",
        "description": "Assist analysts cleaning municipal datasets, building SQL reports, and validating KPI dashboards. Mentorship included with formal virtual interview process.",
        "requirements": ["SQL", "Excel Modeling", "Statistics", "Data Visualization"],
        "career_slugs": ["data-analyst"],
        "application_url": "https://civicmetric.io/jobs/data-intern",
        "verified_employer": 1,
        "days_ago": 3,
    },
    {
        "title": "Associate SOC & Cybersecurity Analyst",
        "company": "ShieldGrid Security",
        "company_domain": "shieldgridsecurity.com",
        "contact_email": "hiring@shieldgridsecurity.com",
        "field": "Engineering & CS",
        "job_type": "Full-time",
        "location": "Austin, TX / Hybrid",
        "is_remote": 0,
        "salary_text": "$68,000 – $82,000 / yr",
        "description": "Monitor alerts, triage security tickets, and document incident playbooks alongside senior engineers. Technical screening and panel interview required.",
        "requirements": ["Cybersecurity", "Python", "Cloud Computing", "Risk Management"],
        "career_slugs": ["cybersecurity-analyst"],
        "application_url": "https://shieldgridsecurity.com/careers/soc-associate",
        "verified_employer": 1,
        "days_ago": 4,
    },
    {
        "title": "Associate Product Manager (Grad Program)",
        "company": "HarborPay Financial",
        "company_domain": "harborpay.com",
        "contact_email": "apm-program@harborpay.com",
        "field": "Business & Finance",
        "job_type": "Full-time",
        "location": "London / Hybrid",
        "is_remote": 0,
        "salary_text": "$62,000 – $78,000 / yr",
        "description": "Rotate across consumer onboarding and compliance squads, running user interviews and tracking feature adoption metrics. Includes structured product case interview.",
        "requirements": ["Product Strategy", "Market Research", "Agile & Scrum", "Stakeholder Communication"],
        "career_slugs": ["product-manager"],
        "application_url": "https://harborpay.com/careers/apm",
        "verified_employer": 1,
        "days_ago": 1,
    },
    {
        "title": "Junior Financial Analyst — FP&A",
        "company": "Meridian Renewable Energy",
        "company_domain": "meridianrenewables.com",
        "contact_email": "talent@meridianrenewables.com",
        "field": "Business & Finance",
        "job_type": "Full-time",
        "location": "Toronto / Hybrid",
        "is_remote": 0,
        "salary_text": "$60,000 – $74,000 / yr",
        "description": "Support quarterly budgeting, variance analysis, and clean-energy project forecasting using Excel and BI dashboards. Two interview rounds plus short spreadsheet exercise.",
        "requirements": ["Excel Modeling", "Financial Analysis", "Accounting", "Statistics"],
        "career_slugs": ["financial-analyst"],
        "application_url": "https://meridianrenewables.com/careers/fpa-jr",
        "verified_employer": 1,
        "days_ago": 5,
    },
    {
        "title": "Digital Marketing Coordinator",
        "company": "Greenleaf Books & Media",
        "company_domain": "greenleafmedia.co",
        "contact_email": "people@greenleafmedia.co",
        "field": "Business & Finance",
        "job_type": "Full-time",
        "location": "Remote",
        "is_remote": 1,
        "salary_text": "$46,000 – $58,000 / yr",
        "description": "Coordinate ethical SEO updates, newsletter campaigns, and audience growth experiments across our educational publications. Standard portfolio and interview review.",
        "requirements": ["SEO & Digital Marketing", "Content Strategy", "Copywriting & Editing", "Market Research"],
        "career_slugs": ["digital-marketing-specialist", "content-strategist"],
        "application_url": "https://greenleafmedia.co/jobs/marketing-coord",
        "verified_employer": 1,
        "days_ago": 6,
    },
    {
        "title": "Health Informatics Data Associate",
        "company": "St. Claire Health Network",
        "company_domain": "stclairehealth.org",
        "contact_email": "recruitment@stclairehealth.org",
        "field": "Healthcare & Life Sciences",
        "job_type": "Full-time",
        "location": "Boston, MA",
        "is_remote": 0,
        "salary_text": "$60,000 – $75,000 / yr",
        "description": "Collaborate with clinicians and IT to improve EHR reporting accuracy, patient safety dashboards, and HIPAA-compliant analytics. Formal HR and clinical panel interviews.",
        "requirements": ["Health Informatics", "HIPAA & Ethics", "SQL", "Biostatistics"],
        "career_slugs": ["health-informatics-specialist"],
        "application_url": "https://stclairehealth.org/careers/informatics-assoc",
        "verified_employer": 1,
        "days_ago": 2,
    },
    {
        "title": "Clinical Research Assistant (Entry-Level)",
        "company": "Oakridge Medical Research Institute",
        "company_domain": "oakridgemedical.org",
        "contact_email": "hr@oakridgemedical.org",
        "field": "Healthcare & Life Sciences",
        "job_type": "Full-time",
        "location": "Chicago, IL",
        "is_remote": 0,
        "salary_text": "$49,000 – $61,000 / yr",
        "description": "Coordinate participant scheduling, consent documentation, and protocol compliance for multi-site public health trials. Structured interview and reference checks.",
        "requirements": ["Clinical Documentation", "HIPAA & Ethics", "Patient Care", "Public Health"],
        "career_slugs": ["clinical-research-coordinator"],
        "application_url": "https://oakridgemedical.org/jobs/cra-entry",
        "verified_employer": 1,
        "days_ago": 7,
    },
    {
        "title": "Junior UX / UI Product Designer",
        "company": "Kindred Civic Design",
        "company_domain": "kindreddesign.studio",
        "contact_email": "studio@kindreddesign.studio",
        "field": "Design & Creative Media",
        "job_type": "Full-time",
        "location": "Remote",
        "is_remote": 1,
        "salary_text": "$56,000 – $70,000 / yr",
        "description": "Design accessible public-service interfaces, conduct usability tests, and contribute to our Figma design system. Includes portfolio walkthrough interview.",
        "requirements": ["Figma", "UX Research", "Wireframing & Prototyping", "Accessibility (WCAG)"],
        "career_slugs": ["ux-ui-designer"],
        "application_url": "https://kindreddesign.studio/careers/jr-ux",
        "verified_employer": 1,
        "days_ago": 1,
    },
    {
        "title": "Visual & Brand Design Intern",
        "company": "Canvas & Compass Press",
        "company_domain": "canvascompass.com",
        "contact_email": "careers@canvascompass.com",
        "field": "Design & Creative Media",
        "job_type": "Internship",
        "location": "New York / Hybrid",
        "is_remote": 0,
        "salary_text": "$20 – $24 / hr",
        "description": "Work with art directors on editorial layouts, educational infographics, and campaign visuals. Paid 12-week internship with formal portfolio review.",
        "requirements": ["Adobe Creative Suite", "UI Design", "Figma", "Storytelling"],
        "career_slugs": ["brand-visual-designer"],
        "application_url": "https://canvascompass.com/internships/design",
        "verified_employer": 1,
        "days_ago": 4,
    },
    {
        "title": "Junior Content Strategist & Editor",
        "company": "OpenLearn Foundation",
        "company_domain": "openlearn.org",
        "contact_email": "jobs@openlearn.org",
        "field": "Arts & Humanities",
        "job_type": "Full-time",
        "location": "Remote",
        "is_remote": 1,
        "salary_text": "$48,000 – $62,000 / yr",
        "description": "Write and edit accessible career guides, interview educators, and organize our quarterly editorial calendar. Includes a short paid editing sample during final round.",
        "requirements": ["Copywriting & Editing", "Content Strategy", "Storytelling", "Qualitative Research"],
        "career_slugs": ["content-strategist"],
        "application_url": "https://openlearn.org/careers/content-strategist",
        "verified_employer": 1,
        "days_ago": 3,
    },
    {
        "title": "Policy Research Fellow",
        "company": "EquityForward Institute",
        "company_domain": "equityforward.org",
        "contact_email": "fellowships@equityforward.org",
        "field": "Arts & Humanities",
        "job_type": "Fellowship",
        "location": "Washington, D.C. / Hybrid",
        "is_remote": 0,
        "salary_text": "$50,000 – $60,000 / yr",
        "description": "Synthesize education access data, support grant proposals, and co-author public policy briefs. Two panel interviews and writing sample required.",
        "requirements": ["Policy Analysis", "Qualitative Research", "Grant Writing", "Stakeholder Communication"],
        "career_slugs": ["policy-research-analyst"],
        "application_url": "https://equityforward.org/fellowships/policy",
        "verified_employer": 1,
        "days_ago": 5,
    },
    # FLAGGED SCAM / SUSPICIOUS LISTINGS (4) — clearly demonstrated for user safety education
    {
        "title": "Remote Data Entry — Earn $5,500 per week!!",
        "company": "Global FastCash Hiring",
        "company_domain": "fastcash-jobs-portal.xyz",
        "contact_email": "hr.instantpay99@gmail.com",
        "field": "Business & Finance",
        "job_type": "Remote",
        "location": "Anywhere",
        "is_remote": 1,
        "salary_text": "$120 / hr (no experience needed)",
        "description": "Urgent hiring!! No interview required, instant selection! Pay a small $75 refundable registration fee for your starter kit via gift card or wire transfer. Contact our manager on Telegram today to double your income.",
        "requirements": ["Excel Modeling"],
        "career_slugs": ["data-analyst", "financial-analyst"],
        "application_url": "https://bit.ly/instant-job-apply",
        "verified_employer": 0,
        "days_ago": 1,
    },
    {
        "title": "Junior Developer — Direct Joining Today",
        "company": "ApexTech Global Ventures",
        "company_domain": "apextech-hiring-now.top",
        "contact_email": "recruiter.apextech@outlook.com",
        "field": "Engineering & CS",
        "job_type": "Full-time",
        "location": "Remote",
        "is_remote": 1,
        "salary_text": "$95 / hr entry level",
        "description": "Limited seats! No resume needed and no interview required. Pay a $150 training fee and refundable deposit to receive company laptop equipment check. Message on WhatsApp immediately.",
        "requirements": ["Python", "JavaScript"],
        "career_slugs": ["software-engineer"],
        "application_url": "https://tinyurl.com/apex-fast-join",
        "verified_employer": 0,
        "days_ago": 2,
    },
    {
        "title": "Work-From-Home Graphic Designer (Guaranteed Placement)",
        "company": "StarMedia Promo Group",
        "company_domain": "starmedia-careers-fast.click",
        "contact_email": "starmediarecruit@yahoo.com",
        "field": "Design & Creative Media",
        "job_type": "Part-time",
        "location": "Remote",
        "is_remote": 1,
        "salary_text": "$4,200 per week",
        "description": "Act now! Guaranteed placement and guaranteed income with zero experience. Send bank details after our chat interview via Telegram to unlock upfront payment tasks.",
        "requirements": ["Figma", "Adobe Creative Suite"],
        "career_slugs": ["brand-visual-designer", "ux-ui-designer"],
        "application_url": "https://forms.gle/suspicious-demo",
        "verified_employer": 0,
        "days_ago": 3,
    },
    {
        "title": "Healthcare Billing Support Associate (Review Needed)",
        "company": "MedBridge Solutions LLC",
        "company_domain": "medbridgesol.co",
        "contact_email": "hiring.team@gmail.com",
        "field": "Healthcare & Life Sciences",
        "job_type": "Part-time",
        "location": "Remote",
        "is_remote": 1,
        "salary_text": "$28 – $34 / hr",
        "description": "Assist billing coordinators verifying claim codes and updating patient spreadsheets. Please send your CV and availability; virtual interview scheduled after review.",
        "requirements": ["Clinical Documentation", "HIPAA & Ethics"],
        "career_slugs": ["health-informatics-specialist"],
        "application_url": "https://medbridgesol.co/apply",
        "verified_employer": 0,
        "days_ago": 4,
    },
]

MENTORS_SEED = [
    {
        "email": "mentor.priya@getgoodguide.org",
        "full_name": "Dr. Priya Nair",
        "title": "Staff Software Engineer & CS Mentor",
        "company": "Northstar EdTech Labs",
        "field": "Engineering & CS",
        "years_experience": 11,
        "bio": "Helps students and fresh grads turn classroom fundamentals into production-ready portfolios, strong ATS resumes, and confident technical interviews.",
        "specialties": ["Full-Stack Career Paths", "Resume & Portfolio Audits", "Backend Interviews"],
        "languages": ["English", "Hindi"],
        "rating": 4.9,
        "review_count": 48,
        "hourly_label": "Free pilot review",
        "next_slots": ["Mon 6:00 PM IST", "Wed 7:30 PM IST", "Sat 10:30 AM IST"],
        "avatar_initials": "PN",
        "accent_color": "#8B0000",
    },
    {
        "email": "mentor.david@getgoodguide.org",
        "full_name": "David Morales",
        "title": "Senior Data Analytics Manager",
        "company": "CivicMetric Analytics",
        "field": "Engineering & CS",
        "years_experience": 9,
        "bio": "Guides career switchers and graduates on SQL projects, business storytelling, and navigating their first analytics offer without falling for ghost jobs.",
        "specialties": ["Data Analytics Roadmaps", "SQL Case Studies", "Offer Evaluation"],
        "languages": ["English", "Spanish"],
        "rating": 4.8,
        "review_count": 34,
        "hourly_label": "Free pilot review",
        "next_slots": ["Tue 8:00 AM EST", "Thu 5:30 PM EST", "Fri 4:00 PM EST"],
        "avatar_initials": "DM",
        "accent_color": "#6B0F1A",
    },
    {
        "email": "mentor.hannah@getgoodguide.org",
        "full_name": "Hannah Okafor",
        "title": "Group Product Manager",
        "company": "HarborPay Financial",
        "field": "Business & Finance",
        "years_experience": 10,
        "bio": "Former economics grad who mentors aspiring PMs and business analysts on breaking into product roles, writing PRDs, and sharpening leadership stories.",
        "specialties": ["APM Prep", "Business Case Interviews", "Cross-Functional Resumes"],
        "languages": ["English"],
        "rating": 4.9,
        "review_count": 41,
        "hourly_label": "Free pilot review",
        "next_slots": ["Tue 6:00 PM GMT", "Thu 7:00 PM GMT", "Sat 11:00 AM GMT"],
        "avatar_initials": "HO",
        "accent_color": "#991B1B",
    },
    {
        "email": "mentor.rohan@getgoodguide.org",
        "full_name": "Rohan Kulkarni",
        "title": "Senior FP&A Analyst, CFA",
        "company": "Meridian Renewable Energy",
        "field": "Business & Finance",
        "years_experience": 8,
        "bio": "Specializes in helping finance and commerce students choose certifications realistically (CFA vs. analytics) and build standout spreadsheet portfolios.",
        "specialties": ["Finance Certifications", "Excel Modeling Review", "Corporate Finance"],
        "languages": ["English", "Hindi"],
        "rating": 4.7,
        "review_count": 29,
        "hourly_label": "Free pilot review",
        "next_slots": ["Wed 6:30 PM IST", "Fri 8:00 PM IST", "Sun 11:00 AM IST"],
        "avatar_initials": "RK",
        "accent_color": "#7F1D1D",
    },
    {
        "email": "mentor.amira@getgoodguide.org",
        "full_name": "Dr. Amira Al-Mansoor",
        "title": "Director of Health Informatics",
        "company": "St. Claire Health Network",
        "field": "Healthcare & Life Sciences",
        "years_experience": 13,
        "bio": "Mentors life-science, nursing, and public-health students exploring ethical careers across clinical research, EHR systems, and health analytics.",
        "specialties": ["Health Informatics", "Clinical Ethics", "Graduate School Apps"],
        "languages": ["English"],
        "rating": 5.0,
        "review_count": 26,
        "hourly_label": "Free pilot review",
        "next_slots": ["Mon 5:00 PM EST", "Wed 4:30 PM EST", "Fri 1:00 PM EST"],
        "avatar_initials": "AA",
        "accent_color": "#881337",
    },
    {
        "email": "mentor.sofia@getgoodguide.org",
        "full_name": "Sofía Herrera",
        "title": "Lead UX / Accessibility Designer",
        "company": "Kindred Civic Design",
        "field": "Design & Creative Media",
        "years_experience": 9,
        "bio": "Reviews student portfolios with honest, encouraging feedback—helping designers articulate research reasoning and inclusive design decisions.",
        "specialties": ["UX Portfolio Critique", "Accessibility (WCAG)", "Design Admissions"],
        "languages": ["English", "Spanish"],
        "rating": 4.9,
        "review_count": 37,
        "hourly_label": "Free pilot review",
        "next_slots": ["Tue 2:00 PM EST", "Thu 3:30 PM EST", "Sat 12:00 PM EST"],
        "avatar_initials": "SH",
        "accent_color": "#9F1239",
    },
    {
        "email": "mentor.claire@getgoodguide.org",
        "full_name": "Claire Bennett",
        "title": "Editorial Director & Policy Advisor",
        "company": "OpenLearn Foundation",
        "field": "Arts & Humanities",
        "years_experience": 12,
        "bio": "Passionate about showing humanities, arts, and social-science graduates how their critical thinking and storytelling open diverse modern careers.",
        "specialties": ["Humanities Career Mapping", "Writing Portfolios", "Policy Fellowships"],
        "languages": ["English"],
        "rating": 4.8,
        "review_count": 22,
        "hourly_label": "Free pilot review",
        "next_slots": ["Mon 4:00 PM GMT", "Wed 5:00 PM GMT", "Fri 2:30 PM GMT"],
        "avatar_initials": "CB",
        "accent_color": "#6D2828",
    },
]


def seed_database(force: bool = False) -> None:
    init_db()
    conn = get_connection()
    try:
        existing_careers = conn.execute("SELECT COUNT(*) FROM careers").fetchone()[0]
        if existing_careers >= (len(CAREERS_SEED) + len(EXTRA_CAREERS)) and not force:
            # Ensure accepted demo booking exists even after upgrading older DB
            pass

        now = utc_now_iso()

        # 1. Seed Careers (base + expanded catalogue, idempotent)
        slug_to_id: dict[str, int] = {}
        for c in CAREERS_SEED + EXTRA_CAREERS:
            conn.execute(
                """
                INSERT OR IGNORE INTO careers (
                    slug, title, field, summary, salary_band, growth_outlook,
                    degree_paths_json, subjects_json, admissions_steps_json,
                    certifications_json, next_steps_json,
                    interest_weights_json, personality_weights_json, ability_weights_json,
                    required_skills_json, nice_skills_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    c["slug"], c["title"], c["field"], c["summary"],
                    c["salary_band"], c["growth_outlook"],
                    jdump(c["degree_paths"]), jdump(c["subjects"]),
                    jdump(c["admissions_steps"]), jdump(c["certifications"]),
                    jdump(c["next_steps"]),
                    jdump(c["interest_weights"]), jdump(c["personality_weights"]),
                    jdump(c["ability_weights"]),
                    jdump(c["required_skills"]), jdump(c["nice_skills"]),
                ),
            )
        for row in conn.execute("SELECT id, slug FROM careers").fetchall():
            slug_to_id[row["slug"]] = row["id"]

        # 2. Seed Courses (idempotent by title)
        existing_course_titles = {r["title"] for r in conn.execute("SELECT title FROM courses").fetchall()}
        for title, provider, field, level, duration, fmt, is_free, url, skills, career_slugs, rationale in COURSES_SEED + EXTRA_COURSES:
            if title in existing_course_titles:
                continue
            c_ids = [slug_to_id[s] for s in career_slugs if s in slug_to_id]
            conn.execute(
                """
                INSERT INTO courses (
                    title, provider, field, level, duration, format, is_free, url,
                    skills_json, career_ids_json, rationale
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (title, provider, field, level, duration, fmt, is_free, url, jdump(skills), jdump(c_ids), rationale),
            )

        # 3. Seed Projects (idempotent by title)
        existing_proj_titles = {r["title"] for r in conn.execute("SELECT title FROM projects").fetchall()}
        for title, field, difficulty, duration, summary, deliverables, skills in PROJECTS_SEED + EXTRA_PROJECTS:
            if title in existing_proj_titles:
                continue
            conn.execute(
                """
                INSERT INTO projects (
                    title, field, difficulty, duration, summary, deliverables_json, skills_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (title, field, difficulty, duration, summary, jdump(deliverables), jdump(skills)),
            )

        # 4. Seed Jobs (run real scam-check engine on every listing, idempotent by title+company)
        existing_jobs = {(r["title"], r["company"]) for r in conn.execute("SELECT title, company FROM jobs").fetchall()}
        for job in JOBS_SEED + EXTRA_JOBS:
            if (job["title"], job["company"]) in existing_jobs:
                continue
            trust = evaluate_job_trust(job)
            c_ids = [slug_to_id[s] for s in job["career_slugs"] if s in slug_to_id]
            conn.execute(
                """
                INSERT INTO jobs (
                    title, company, company_domain, contact_email, field, job_type,
                    location, is_remote, salary_text, description, requirements_json,
                    career_ids_json, application_url, verified_employer,
                    status, trust_score, scam_checks_json, posted_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job["title"], job["company"], job["company_domain"], job["contact_email"],
                    job["field"], job["job_type"], job["location"], job["is_remote"],
                    job["salary_text"], job["description"], jdump(job["requirements"]),
                    jdump(c_ids), job["application_url"], job["verified_employer"],
                    trust["status"], trust["trust_score"], jdump(trust["scam_checks"]),
                    _days_ago(job["days_ago"]),
                ),
            )

        # 5. Seed Mentor User Accounts & Mentor Profiles (idempotent by email)
        demo_pw_hash, demo_pw_salt = hash_password("DemoPass123!")
        existing_mentor_names = {r["full_name"] for r in conn.execute("SELECT full_name FROM mentors").fetchall()}
        primary_mentor_id = None
        for m in MENTORS_SEED + EXTRA_MENTORS:
            conn.execute(
                """
                INSERT OR IGNORE INTO users (email, password_hash, password_salt, role, full_name, preferred_language, created_at)
                VALUES (?, ?, ?, 'mentor', ?, 'en', ?)
                """,
                (m["email"], demo_pw_hash, demo_pw_salt, m["full_name"], now),
            )
            u_row = conn.execute("SELECT id FROM users WHERE email = ?", (m["email"],)).fetchone()
            u_id = u_row["id"]
            conn.execute(
                """
                INSERT OR IGNORE INTO profiles (user_id, education_level, field_of_interest, bio, current_skills_json, updated_at)
                VALUES (?, 'Senior Industry Mentor', ?, ?, '[]', ?)
                """,
                (u_id, m["field"], m["bio"], now),
            )
            if m["full_name"] not in existing_mentor_names:
                m_cur = conn.execute(
                    """
                    INSERT INTO mentors (
                        user_id, full_name, title, company, field, years_experience, bio,
                        specialties_json, languages_json, rating, review_count, hourly_label,
                        next_slots_json, avatar_initials, accent_color
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        u_id, m["full_name"], m["title"], m["company"], m["field"],
                        m["years_experience"], m["bio"], jdump(m["specialties"]),
                        jdump(m["languages"]), m["rating"], m["review_count"],
                        m["hourly_label"], jdump(m["next_slots"]),
                        m["avatar_initials"], m["accent_color"],
                    ),
                )
                if primary_mentor_id is None:
                    primary_mentor_id = m_cur.lastrowid
        if primary_mentor_id is None:
            pm_row = conn.execute("SELECT id FROM mentors WHERE full_name = 'Dr. Priya Nair'").fetchone()
            primary_mentor_id = pm_row["id"] if pm_row else None

        # 6. Seed Demo Student & Graduate Accounts with realistic AI artifacts
        student_row = conn.execute("SELECT id FROM users WHERE email = 'student@getgoodguide.org'").fetchone()
        if not student_row:
            st_cur = conn.execute(
                """
                INSERT INTO users (email, password_hash, password_salt, role, full_name, preferred_language, created_at)
                VALUES ('student@getgoodguide.org', ?, ?, 'student', 'Ananya Sharma', 'en', ?)
                """,
                (demo_pw_hash, demo_pw_salt, now),
            )
            student_id = st_cur.lastrowid
            se_id = slug_to_id.get("software-engineer")
            conn.execute(
                """
                INSERT INTO profiles (
                    user_id, education_level, field_of_interest, institution, graduation_year,
                    location, bio, current_skills_json, target_role_id, privacy_share_with_mentor, updated_at
                ) VALUES (?, 'High School Senior / Pre-University', 'Engineering & CS', 'Green Valley Public School', '2027',
                          'Bengaluru, India', 'Curious student exploring software engineering, data, and design before choosing a major.',
                          ?, ?, 1, ?)
                """,
                (student_id, jdump(["Python", "HTML & CSS", "Statistics"]), se_id, now),
            )
        else:
            student_id = student_row["id"]

        grad_row = conn.execute("SELECT id FROM users WHERE email = 'graduate@getgoodguide.org'").fetchone()
        if not grad_row:
            gr_cur = conn.execute(
                """
                INSERT INTO users (email, password_hash, password_salt, role, full_name, preferred_language, created_at)
                VALUES ('graduate@getgoodguide.org', ?, ?, 'graduate', 'Lucas Alvarez', 'en', ?)
                """,
                (demo_pw_hash, demo_pw_salt, now),
            )
            grad_id = gr_cur.lastrowid
            se_id = slug_to_id.get("software-engineer")
            conn.execute(
                """
                INSERT INTO profiles (
                    user_id, education_level, field_of_interest, institution, graduation_year,
                    location, bio, current_skills_json, target_role_id, privacy_share_with_mentor, updated_at
                ) VALUES (?, 'B.S. Computer Science (2026)', 'Engineering & CS', 'Metro State University', '2026',
                          'Austin, TX', 'Recent CS graduate actively seeking a verified junior full-stack or analytics role.',
                          ?, ?, 1, ?)
                """,
                (grad_id, jdump(["Python", "JavaScript", "HTML & CSS", "Git"]), se_id, now),
            )
        else:
            grad_id = grad_row["id"]

        # Load careers/courses/projects for generating realistic seeded AI outputs
        all_careers = []
        for r in conn.execute("SELECT * FROM careers").fetchall():
            import json
            all_careers.append({
                "id": r["id"],
                "slug": r["slug"],
                "title": r["title"],
                "field": r["field"],
                "summary": r["summary"],
                "salary_band": r["salary_band"],
                "growth_outlook": r["growth_outlook"],
                "degree_paths": json.loads(r["degree_paths_json"]),
                "subjects": json.loads(r["subjects_json"]),
                "admissions_steps": json.loads(r["admissions_steps_json"]),
                "certifications": json.loads(r["certifications_json"]),
                "next_steps": json.loads(r["next_steps_json"]),
                "interest_weights": json.loads(r["interest_weights_json"]),
                "personality_weights": json.loads(r["personality_weights_json"]),
                "ability_weights": json.loads(r["ability_weights_json"]),
                "required_skills": json.loads(r["required_skills_json"]),
                "nice_skills": json.loads(r["nice_skills_json"]),
            })
        all_courses = []
        for r in conn.execute("SELECT * FROM courses").fetchall():
            import json
            all_courses.append({
                "id": r["id"],
                "title": r["title"],
                "provider": r["provider"],
                "field": r["field"],
                "level": r["level"],
                "duration": r["duration"],
                "format": r["format"],
                "is_free": bool(r["is_free"]),
                "url": r["url"],
                "skills": json.loads(r["skills_json"]),
                "career_ids": json.loads(r["career_ids_json"]),
                "rationale": r["rationale"],
            })
        all_projects = []
        for r in conn.execute("SELECT * FROM projects").fetchall():
            import json
            all_projects.append({
                "id": r["id"],
                "title": r["title"],
                "field": r["field"],
                "difficulty": r["difficulty"],
                "duration": r["duration"],
                "summary": r["summary"],
                "deliverables": json.loads(r["deliverables_json"]),
                "skills": json.loads(r["skills_json"]),
            })

        # Seed Ananya's completed assessment so the Guidance view shines right away
        if conn.execute("SELECT COUNT(*) FROM assessments WHERE user_id = ?", (student_id,)).fetchone()[0] == 0:
            demo_answers = {
                "i1": 5, "i2": 3, "i3": 3, "i4": 3, "i5": 4, "i6": 5,
                "p1": 4, "p2": 4, "p3": 3, "p4": 4, "p5": 3, "p6": 5,
                "a1": 4, "a2": 3, "a3": 3, "a4": 5, "a5": 3, "a6": 5,
            }
            i_s, p_s, a_s = score_assessment(demo_answers)
            recs = recommend_careers(i_s, p_s, a_s, all_careers, all_courses, "Engineering & CS", limit=6)
            conn.execute(
                """
                INSERT INTO assessments (
                    user_id, answers_json, interest_scores_json, personality_scores_json,
                    ability_scores_json, recommendations_json, action_plan_progress_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    student_id, jdump(demo_answers), jdump(i_s), jdump(p_s), jdump(a_s),
                    jdump(recs), jdump({f"c{recs[0]['career_id']}_adm_0": True}), _days_ago(2),
                ),
            )

        # Seed Lucas's uploaded resume + ATS + skill-gap analysis
        if conn.execute("SELECT COUNT(*) FROM resumes WHERE user_id = ?", (grad_id,)).fetchone()[0] == 0:
            sample_resume = (
                "Lucas Alvarez\n"
                "lucas.alvarez@example.edu | +1 (512) 555-0194 | github.com/lucasalvarez\n\n"
                "Summary\n"
                "Recent Computer Science graduate focused on web development and reliable user-facing apps.\n\n"
                "Education\n"
                "B.S. in Computer Science, Metro State University (2026) — GPA 3.7/4.0\n\n"
                "Projects\n"
                "- Built a campus study-group scheduler using Python, JavaScript, HTML, CSS, and Git serving 180+ students.\n"
                "- Improved page load speed by 35% by compressing images and optimizing API requests.\n"
                "- Collaborated with 4 classmates to deliver an event check-in dashboard.\n\n"
                "Skills\n"
                "Python, JavaScript, HTML5, CSS3, Git, Problem Solving\n"
            )
            se_role = next((c for c in all_careers if c["slug"] == "software-engineer"), all_careers[0])
            ats = score_resume_ats(sample_resume, se_role)
            res_cur = conn.execute(
                """
                INSERT INTO resumes (
                    user_id, filename, content_type, raw_text, extracted_skills_json,
                    target_role_id, ats_score, ats_breakdown_json, ats_feedback_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    grad_id, "Lucas_Alvarez_Resume_2026.txt", "text/plain", sample_resume,
                    jdump(ats["extracted_skills"]), se_role["id"], ats["score"],
                    jdump(ats["breakdown"]), jdump(ats), _days_ago(1),
                ),
            )
            res_id = res_cur.lastrowid
            gap = analyze_skill_gap(
                se_role,
                ["Python", "JavaScript", "HTML & CSS", "Git"],
                sample_resume,
                all_courses,
                all_projects,
            )
            conn.execute(
                """
                INSERT INTO skill_gaps (
                    user_id, target_role_id, resume_id, match_percent,
                    matched_skills_json, missing_skills_json, nice_missing_json,
                    suggestions_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    grad_id, se_role["id"], res_id, gap["match_percent"],
                    jdump(gap["matched_skills"]), jdump(gap["missing_skills"]),
                    jdump(gap["nice_missing"]), jdump(gap["suggestions"]), _days_ago(1),
                ),
            )

        # Seed Mentor Review Bookings so Dr. Priya Nair's Mentor Review View has live items
        if primary_mentor_id and conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0] == 0:
            se_role = next((c for c in all_careers if c["slug"] == "software-engineer"), all_careers[0])
            grad_snap = {
                "user_name": "Lucas Alvarez",
                "user_role": "graduate",
                "target_role": se_role["title"],
                "ats_score": 74,
                "skill_match_percent": 53,
                "missing_skills": ["SQL", "REST APIs"],
                "summary": "Resume shows solid frontend/Git fundamentals and quantified impact; adding SQL + REST API project will lift interview readiness.",
            }
            conn.execute(
                """
                INSERT INTO bookings (
                    user_id, mentor_id, slot_time, topic, student_notes,
                    include_ai_snapshot, ai_snapshot_json, status,
                    mentor_feedback, mentor_action_items_json, created_at
                ) VALUES (?, ?, ?, ?, ?, 1, ?, 'pending', '', '[]', ?)
                """,
                (
                    grad_id, primary_mentor_id, "Mon 6:00 PM IST",
                    "Resume & SQL Skill-Gap Review",
                    "I scored 74 on ATS and want advice on the fastest project to prove SQL + REST API skills before applying to Northstar EdTech.",
                    jdump(grad_snap), _days_ago(1),
                ),
            )

            student_snap = {
                "user_name": "Ananya Sharma",
                "user_role": "student",
                "top_career": "Software Engineer (Full-Stack)",
                "match_score": 89,
                "dimension_scores": {"interests": 90, "ability": 90, "personality": 82},
                "summary": "Strong analytical and technical aptitude; choosing between CS and Data Science undergraduate programs.",
            }
            conn.execute(
                """
                INSERT INTO bookings (
                    user_id, mentor_id, slot_time, topic, student_notes,
                    include_ai_snapshot, ai_snapshot_json, status,
                    mentor_feedback, mentor_action_items_json, reviewed_at, created_at
                ) VALUES (?, ?, ?, ?, ?, 1, ?, 'reviewed', ?, ?, ?, ?)
                """,
                (
                    student_id, primary_mentor_id, "Sat 10:30 AM IST",
                    "Choosing Between CS and Data Science Major",
                    "My assessment ranked Software Engineering and Data Analyst closely. Could you share how to decide?",
                    jdump(student_snap),
                    "Your profile genuinely fits both tracks well! A B.S. in Computer Science keeps both Software Engineering and Data Analyst doors open because you can take Statistics & SQL electives in year 2. Before choosing, build one small project combining Python + SQL to see which part excites you most.",
                    jdump([
                        "Complete CS50x SQL week before applying to confirm interest.",
                        "Compare 3 university syllabi for statistics electives.",
                        "Revisit your action plan after your first deployed mini-project.",
                    ]),
                    _days_ago(1), _days_ago(3),
                ),
            )

        # Ensure at least one pre-accepted booking exists so users can immediately test the 1:1 Video Call Room
        if primary_mentor_id and conn.execute("SELECT COUNT(*) FROM bookings WHERE status = 'accepted'").fetchone()[0] == 0:
            se_role = next((c for c in all_careers if c["slug"] == "software-engineer"), all_careers[0])
            snap_live = {
                "user_name": "Lucas Alvarez",
                "user_role": "graduate",
                "target_role": se_role["title"],
                "ats_score": 74,
                "skill_match_percent": 53,
                "missing_skills": ["SQL", "REST APIs"],
                "summary": "Accepted 1:1 mentoring call — focus on SQL project roadmap and ATS improvements.",
            }
            conn.execute(
                """
                INSERT INTO bookings (
                    user_id, mentor_id, slot_time, topic, student_notes,
                    include_ai_snapshot, ai_snapshot_json, status,
                    mentor_decision_note, accepted_at,
                    mentor_feedback, mentor_action_items_json, created_at
                ) VALUES (?, ?, ?, ?, ?, 1, ?, 'accepted', ?, ?, '', '[]', ?)
                """,
                (
                    grad_id, primary_mentor_id, "Wed 7:30 PM IST",
                    "Live 1:1 Portfolio & Backend Mock Call",
                    "Excited to walk through my GitHub project and get live feedback on REST APIs and SQL.",
                    jdump(snap_live),
                    "Slot confirmed! Join the built-in 1:1 video call room anytime to test camera, mic, screen share, and live notes.",
                    now, _days_ago(1),
                ),
            )

        conn.commit()
    finally:
        conn.close()
