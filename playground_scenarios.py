"""Fictional cybersecurity scenarios and scoring/evaluation logic for the rskd Playground.

Kept strictly separate from core KPI calculations in kpis.py; imports only
kpis.risk_band so risk assessment scoring stays consistent with the platform.
All scenarios are fictional and educational (no real attacks, no credential collection).
"""
from kpis import risk_band

EXERCISES = [
    {
        "id": "risk-identification",
        "title": "Risk Identification Simulation",
        "difficulty": "Beginner",
        "minutes": 3,
        "summary": "Inspect fictional company Northstar Retail's infrastructure weaknesses and classify each risk and severity.",
        "lesson": "Effective risk identification links concrete technical weaknesses to business impact and severity tiers so remediation teams focus on the highest exposure first.",
        "docLink": "./docs.html#risk-management",
        "docTitle": "Cybersecurity Risk Management",
        "orgContext": "Northstar Retail is a mid-sized e-commerce company preparing for its first security review. Analysts uncovered four weaknesses across its environment.",
        "items": [
            {
                "id": "ri-1",
                "weakness": "Outdated public-facing web server running unpatched software with known remote code execution flaws",
                "expectedCategory": "Unpatched Vulnerability",
                "expectedSeverity": "High",
                "explanation": "Internet-facing unpatched software with known RCE is high likelihood and high impact (High severity), requiring rapid patching under Critical/High SLAs.",
            },
            {
                "id": "ri-2",
                "weakness": "Weak, reused employee passwords on corporate email with no multi-factor authentication (MFA)",
                "expectedCategory": "Identity & Access",
                "expectedSeverity": "High",
                "explanation": "Reused passwords without MFA expose accounts to credential stuffing and takeover (ISO 27001 A.5.17).",
            },
            {
                "id": "ri-3",
                "weakness": "Customer database port exposed directly to the public internet without network segmentation",
                "expectedCategory": "Data Exposure",
                "expectedSeverity": "High",
                "explanation": "Direct internet exposure of a customer database creates severe breach and regulatory risk; databases must reside in private subnets.",
            },
            {
                "id": "ri-4",
                "weakness": "No regular automated backups or restore testing for core operational servers",
                "expectedCategory": "Availability & Recovery",
                "expectedSeverity": "Medium",
                "explanation": "Missing backups amplify ransomware and hardware-failure impact (ISO 27001 A.8.13). Implementing immutable offline backups and restore drills mitigates this risk.",
            },
        ],
        "categoryOptions": [
            "Unpatched Vulnerability",
            "Identity & Access",
            "Data Exposure",
            "Availability & Recovery",
        ],
        "severityOptions": ["Low", "Medium", "High"],
    },
    {
        "id": "risk-assessment",
        "title": "Risk Assessment Challenge",
        "difficulty": "Intermediate",
        "minutes": 4,
        "summary": "Score Likelihood (1–5), Impact (1–5), and select the right Risk Treatment using rskd 5×5 methodology.",
        "lesson": "Consistent 5×5 scoring (Low 1–6, Medium 8–12, High 15–25) pairs quantitative prioritization with proportionate treatment (Avoid, Mitigate, Transfer, Accept).",
        "docLink": "./docs.html#interactive-methodology",
        "docTitle": "Interactive Risk Methodology",
        "scenarios": [
            {
                "id": "ra-1",
                "title": "Unencrypted Production API Tokens in Public Repository",
                "description": "An automated check discovers live cloud API keys committed to a public code repository with broad write permissions.",
                "expectedBand": "High",
                "expectedTreatment": "Mitigate",
                "recommendedScore": "4 × 5 = 20 (High)",
                "explanation": "Publicly leaked live keys are exploited rapidly (Likelihood 4–5) with major/severe blast radius (Impact 4–5 → High band 15–25). Immediate Mitigation (revoke keys, enable secret scanning in CI) is required.",
            },
            {
                "id": "ra-2",
                "title": "Unmaintained Legacy Internal File Server",
                "description": "A 10-year-old internal FTP server with no active business owner still sits on the corporate network even though teams migrated to cloud storage.",
                "expectedBand": "Medium",
                "expectedTreatment": "Avoid",
                "recommendedScore": "3 × 3 = 9 (Medium)",
                "explanation": "Internal-only exposure places this in Medium (8–12). Because the server is no longer needed, the cleanest treatment is Avoid — decommission it entirely rather than spending effort patching it.",
            },
            {
                "id": "ra-3",
                "title": "Rare Cosmetic Defacement on Static Event Microsite",
                "description": "A temporary, read-only public event schedule page holds zero customer data and is hosted behind a managed CDN with strict access controls.",
                "expectedBand": "Low",
                "expectedTreatment": "Accept",
                "recommendedScore": "1 × 2 = 2 (Low)",
                "explanation": "Very low likelihood and negligible/minor impact (score 1–6 → Low band). Standard controls suffice; formal Acceptance with periodic review is proportionate.",
            },
        ],
        "treatmentOptions": ["Avoid", "Mitigate", "Transfer", "Accept"],
    },
    {
        "id": "phishing-awareness",
        "title": "Phishing Awareness Simulation",
        "difficulty": "Beginner",
        "minutes": 3,
        "summary": "Inspect fictional corporate emails and flag suspicious indicators such as spoofed domains, urgent payment demands, and credential links.",
        "lesson": "Verifying sender domains, questioning artificial urgency, avoiding unexpected attachments, and reporting suspicious messages keeps phishing click rates below the 10% target.",
        "docLink": "./docs.html#security-kpis",
        "docTitle": "Security KPIs (Phishing Metrics)",
        "emails": [
            {
                "id": "ph-1",
                "from": "billing-urgent@northstar-payr0ll.example",
                "to": "finance-team@northstar-retail.example",
                "subject": "URGENT: Wire Transfer Approval Required Within 30 Minutes",
                "attachment": "Invoice_Q4_Updated.zip",
                "body": "Hi,\n\nI am in a board meeting and cannot take calls. Please process the attached vendor invoice ($48,500) immediately and confirm your corporate login at http://login-northstar-verify.example/auth before 3 PM.\n\nSent from mobile",
                "indicators": [
                    {"id": "domain", "label": "Suspicious / lookalike sender domain (northstar-payr0ll.example)", "isSuspicious": True},
                    {"id": "urgency", "label": "Urgent payment request pressuring you to bypass verification", "isSuspicious": True},
                    {"id": "attachment", "label": "Unexpected compressed attachment (Invoice_Q4_Updated.zip)", "isSuspicious": True},
                    {"id": "link", "label": "Credential harvesting link on an untrusted external domain", "isSuspicious": True},
                    {"id": "greeting", "label": "Standard internal newsletter footer", "isSuspicious": False},
                ],
                "explanation": "This fictional Business Email Compromise (BEC) / phishing message combines four classic red flags: a lookalike domain ('payr0ll'), artificial urgency to bypass dual approval, an unexpected .zip attachment, and an external credential-harvesting URL.",
            },
            {
                "id": "ph-2",
                "from": "it-helpdesk@northstar-retail.example",
                "to": "all-staff@northstar-retail.example",
                "subject": "Scheduled Maintenance Window — Sunday 02:00 UTC",
                "attachment": "None",
                "body": "Hello team,\n\nRoutine patch maintenance for internal wiki servers is scheduled for Sunday 02:00–03:00 UTC. No action or login is required. Check the internal status portal via your bookmarked intranet link if needed.\n\nIT Operations",
                "indicators": [
                    {"id": "domain", "label": "Suspicious / lookalike sender domain", "isSuspicious": False},
                    {"id": "urgency", "label": "Urgent payment or password-reset demand", "isSuspicious": False},
                    {"id": "attachment", "label": "Unexpected attachment", "isSuspicious": False},
                    {"id": "link", "label": "Credential harvesting link", "isSuspicious": False},
                    {"id": "benign", "label": "Legitimate informational notice — no suspicious indicators", "isSuspicious": True},
                ],
                "explanation": "This email comes from the legitimate corporate domain, asks for no credentials or payments, has no attachments, and directs users to their own bookmarked intranet portal.",
            },
        ],
    },
    {
        "id": "incident-classification",
        "title": "Incident Classification Exercise",
        "difficulty": "Intermediate",
        "minutes": 4,
        "summary": "Triage fictional security incidents by classifying incident type, severity, business impact, and initial response priority.",
        "lesson": "Accurate incident triage ensures critical threats receive immediate containment (P1) while lower-impact hygiene events do not exhaust responder capacity.",
        "docLink": "./docs.html#framework-nist-csf",
        "docTitle": "NIST Cybersecurity Framework",
        "incidents": [
            {
                "id": "inc-1",
                "title": "Active File Encryption Across Shared Finance Drives",
                "description": "Endpoint alerts show an automated process renaming and encrypting files on multiple finance department workstations and a mapped network share, accompanied by a ransom note.",
                "expected": {
                    "type": "Ransomware / Malware",
                    "severity": "Critical",
                    "impact": "Severe Operational Disruption",
                    "priority": "P1 – Immediate Containment",
                },
                "explanation": "Active ransomware spreading across shared drives is a Critical incident causing severe business disruption. P1 immediate containment (network isolation, disabling compromised accounts, engaging incident response) is mandatory.",
            },
            {
                "id": "inc-2",
                "title": "Repeated Failed SSH Logins Against Bastion Host",
                "description": "Logs show 400 automated failed SSH login attempts from external IPs over 2 hours against a key-only bastion host. Password authentication is disabled and zero logins succeeded.",
                "expected": {
                    "type": "Unauthorized Access Attempt",
                    "severity": "Low",
                    "impact": "Minimal / No Compromise",
                    "priority": "P3 – Standard Monitoring",
                },
                "explanation": "Unsuccessful automated brute-force noise against a hardened key-only host with no compromise is Low severity with minimal impact (P3: verify rate-limiting/IP blocking and log for trend monitoring).",
            },
        ],
        "options": {
            "type": ["Ransomware / Malware", "Unauthorized Access Attempt", "Data Exfiltration", "Denial of Service"],
            "severity": ["Low", "Medium", "High", "Critical"],
            "impact": ["Minimal / No Compromise", "Localized Team Impact", "Severe Operational Disruption"],
            "priority": ["P1 – Immediate Containment", "P2 – Urgent Investigation", "P3 – Standard Monitoring"],
        },
    },
    {
        "id": "access-control",
        "title": "Access Control & RBAC Scenarios",
        "difficulty": "Beginner",
        "minutes": 3,
        "summary": "Evaluate Role-Based Access Control (RBAC) requests using the Principle of Least Privilege and Separation of Duties.",
        "lesson": "The Principle of Least Privilege grants each identity only the minimum permissions required for its role — and uses just-in-time elevation for administrative tasks.",
        "docLink": "./docs.html#framework-iso27001",
        "docTitle": "ISO/IEC 27001 Access Controls",
        "questions": [
            {
                "id": "ac-1",
                "prompt": "Should a junior developer have direct write access to the production customer database?",
                "expected": "No",
                "explanation": "No. Developers should work in isolated development/staging environments and deploy schema changes through reviewed CI/CD pipelines. Direct production database access violates Least Privilege and increases accidental or malicious breach impact.",
            },
            {
                "id": "ac-2",
                "prompt": "Should an HR employee have access to corporate financial accounting ledgers and wire-transfer systems?",
                "expected": "No",
                "explanation": "No. HR personnel require access to employee records, not financial accounting or payment systems. Enforcing Separation of Duties prevents unauthorized fund transfers and limits lateral blast radius if an account is compromised.",
            },
            {
                "id": "ac-3",
                "prompt": "Should a system administrator use an unrestricted standing root/domain-admin account for daily email and web browsing?",
                "expected": "No",
                "explanation": "No. Administrators should use a standard unprivileged account for daily work and elevate via a separate, MFA-protected Just-In-Time (JIT) administrative role only when performing privileged maintenance.",
            },
        ],
    },
]


def evaluate_risk_identification(answers: dict) -> dict:
    """Evaluate user category & severity selections for Risk Identification."""
    ex = EXERCISES[0]
    total = len(ex["items"]) * 2
    score = 0
    details = []
    for item in ex["items"]:
        ans = answers.get(item["id"], {})
        cat_ok = ans.get("category") == item["expectedCategory"]
        sev_ok = ans.get("severity") == item["expectedSeverity"]
        score += int(cat_ok) + int(sev_ok)
        details.append({
            "id": item["id"],
            "correct": cat_ok and sev_ok,
            "expected": f"{item['expectedCategory']} · {item['expectedSeverity']}",
            "explanation": item["explanation"],
        })
    return {"score": score, "total": total, "details": details}


def evaluate_risk_assessment(answers: dict) -> dict:
    """Evaluate Likelihood/Impact/Treatment selections against kpis.risk_band."""
    ex = EXERCISES[1]
    total = len(ex["scenarios"]) * 2
    score = 0
    details = []
    for sc in ex["scenarios"]:
        ans = answers.get(sc["id"], {})
        lik = int(ans.get("likelihood", 0))
        imp = int(ans.get("impact", 0))
        band = risk_band(lik * imp) if (1 <= lik <= 5 and 1 <= imp <= 5) else "Invalid"
        band_ok = band == sc["expectedBand"]
        treat_ok = ans.get("treatment") == sc["expectedTreatment"]
        score += int(band_ok) + int(treat_ok)
        details.append({
            "id": sc["id"],
            "computedScore": lik * imp,
            "computedBand": band,
            "correct": band_ok and treat_ok,
            "expected": f"{sc['expectedBand']} band · {sc['expectedTreatment']}",
            "explanation": sc["explanation"],
        })
    return {"score": score, "total": total, "details": details}


def evaluate_phishing(answers: dict) -> dict:
    """Evaluate selected phishing indicators per email."""
    ex = EXERCISES[2]
    total = len(ex["emails"])
    score = 0
    details = []
    for em in ex["emails"]:
        expected_ids = {ind["id"] for ind in em["indicators"] if ind["isSuspicious"]}
        chosen_ids = set(answers.get(em["id"], []))
        ok = chosen_ids == expected_ids
        score += int(ok)
        details.append({
            "id": em["id"],
            "correct": ok,
            "expected": sorted(expected_ids),
            "explanation": em["explanation"],
        })
    return {"score": score, "total": total, "details": details}


def evaluate_incident(answers: dict) -> dict:
    """Evaluate incident classification fields (type, severity, impact, priority)."""
    ex = EXERCISES[3]
    fields = ("type", "severity", "impact", "priority")
    total = len(ex["incidents"]) * len(fields)
    score = 0
    details = []
    for inc in ex["incidents"]:
        ans = answers.get(inc["id"], {})
        field_hits = sum(1 for f in fields if ans.get(f) == inc["expected"][f])
        score += field_hits
        details.append({
            "id": inc["id"],
            "correct": field_hits == len(fields),
            "expected": inc["expected"],
            "explanation": inc["explanation"],
        })
    return {"score": score, "total": total, "details": details}


def evaluate_access_control(answers: dict) -> dict:
    """Evaluate RBAC Yes/No responses."""
    ex = EXERCISES[4]
    total = len(ex["questions"])
    score = 0
    details = []
    for q in ex["questions"]:
        ok = answers.get(q["id"]) == q["expected"]
        score += int(ok)
        details.append({
            "id": q["id"],
            "correct": ok,
            "expected": q["expected"],
            "explanation": q["explanation"],
        })
    return {"score": score, "total": total, "details": details}


def get_playground_payload() -> dict:
    """Export all scenarios plus the kpis.risk_band lookup table for static HTML rendering."""
    band_by_score = {s: risk_band(s) for s in range(1, 26)}
    return {"exercises": EXERCISES, "bandByScore": band_by_score}
