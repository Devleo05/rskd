"""Structured documentation content for the RiskOps Knowledge Center.

Kept separate from KPI business logic; imports only shared constants from kpis.py
so documented thresholds and SLA targets always stay synchronized with code.
"""
from kpis import AGE_BUCKETS, SLA_DAYS, TARGETS

REPO_URL = "https://github.com/fsn4k3/risk-kpi-dashboard"


def get_doc_groups():
    """Return ordered navigation groups and their articles."""
    sla_c = SLA_DAYS["Critical"]
    sla_h = SLA_DAYS["High"]
    sla_m = SLA_DAYS["Medium"]
    t_sla = TARGETS["sla_pct"]
    t_mttr = TARGETS["mttr_high"]
    t_phish = TARGETS["phish_click"]
    t_patch = TARGETS["patch_latency"]
    buckets_str = ", ".join(AGE_BUCKETS)

    return [
        {
            "id": "overview",
            "title": "Overview",
            "articles": [
                {
                    "id": "introduction",
                    "title": "Introduction",
                    "summary": "Platform purpose, core objectives, implemented capabilities, and explicit scope limitations.",
                    "related": ["risk-management", "security-kpis", "getting-started"],
                    "body": f"""
<h2 id="what-is-platform">What is the RiskOps Platform?</h2>
<p>
  <strong>RiskOps – Cybersecurity Risk Intelligence</strong> (<code>risk-kpi-dashboard</code>) is a lightweight,
  file-based cybersecurity risk register and security metrics platform. It reads structured CSV datasets
  covering organizational risks, security findings, phishing simulations, and patch deployments, computes
  standardized KPIs in Python, and generates a self-contained HTML dashboard with interactive visualizations.
</p>

<h2 id="why-developed">Why Was It Developed?</h2>
<p>
  Many security teams and learners face a gap between ad-hoc spreadsheets and expensive enterprise GRC suites.
  RiskOps demonstrates how a transparent, version-controlled, Python-based reporting workflow can deliver
  executive and operational visibility with zero backend infrastructure or external runtime dependencies.
</p>

<h2 id="main-objectives">Main Objectives</h2>
<ul>
  <li><strong>Quantify cyber risk consistently</strong> using a documented 5&times;5 likelihood &times; impact methodology.</li>
  <li><strong>Track remediation performance</strong> against explicit severity-based SLAs and program targets.</li>
  <li><strong>Keep narrative and data aligned</strong> by generating the executive summary directly from computed metrics.</li>
  <li><strong>Remain inspectable and portable</strong> through plain-text CSV schemas, unit-tested Python rules, and offline-ready HTML output.</li>
</ul>

<h2 id="existing-capabilities">Existing Capabilities</h2>
<ul>
  <li><strong>Risk Register</strong>: 60-risk register mapping assets, threats, vulnerabilities, ISO/IEC 27001:2022 Annex A control references, inherent/residual scores, owners, and treatment decisions.</li>
  <li><strong>Residual Risk Heatmap</strong>: Interactive 5&times;5 likelihood &times; impact grid with hover tooltips listing the risks in each cell.</li>
  <li><strong>Executive KPI Tiles</strong>: Quarter-over-quarter deltas and target status indicators (<em>On target</em>, <em>Attention</em>, <em>Off target</em>) for SLA compliance, High-severity MTTR, phishing click rate, and median patch latency.</li>
  <li><strong>Operational Trend Charts</strong>: Rolling 3-month SLA compliance, rolling MTTR by severity, open findings aging stacked bar ({buckets_str}), phishing click vs. report rates, and median patch latency by asset class.</li>
  <li><strong>Accessible Output</strong>: Light/dark theme toggle, WCAG-verified color contrast, and expandable HTML data tables beneath every chart.</li>
</ul>

<h2 id="project-limitations">Project Limitations</h2>
<div class="callout callout-warn">
  <strong>Scope Boundary:</strong> RiskOps is an offline reporting, risk-tracking, and learning platform. It does
  <strong>not</strong> perform automated network scanning, detect live security attacks, ingest SIEM/EDR telemetry in real time,
  or enforce regulatory compliance.
</div>
<ul>
  <li><strong>Static file inputs</strong>: Data must be provided as CSV files in <code>data/</code> (synthetic demo data is included via <code>generate_data.py</code>).</li>
  <li><strong>No multi-user backend</strong>: There is no authentication, role-based access control, or database-backed live editing.</li>
  <li><strong>Qualitative scoring</strong>: Risk scores follow a 5&times;5 ordinal matrix rather than probabilistic financial modeling (such as FAIR Monte Carlo simulations).</li>
</ul>
""",
                }
            ],
        },
        {
            "id": "risk-foundations",
            "title": "Risk Foundations",
            "articles": [
                {
                    "id": "risk-management",
                    "title": "Cybersecurity Risk Management",
                    "summary": "Core risk terminology and the end-to-end risk management lifecycle.",
                    "related": ["risk-assessment", "risk-remediation", "framework-iso27001"],
                    "body": """
<h2 id="what-is-risk">What Is Cybersecurity Risk?</h2>
<p>
  Cybersecurity risk is the potential for loss, disruption, or unauthorized disclosure resulting from a
  <strong>threat</strong> exploiting a <strong>vulnerability</strong> in an organizational <strong>asset</strong>.
  Effective risk management focuses leadership attention on the scenarios with the greatest business impact
  rather than treating every technical finding as equal.
</p>

<h2 id="threats-vulns-assets">Threats, Vulnerabilities, and Assets</h2>
<ul>
  <li><strong>Asset</strong>: Anything of value to the organization that requires protection &mdash; for example, the <em>Customer web portal</em>, <em>AWS production account</em>, <em>Active Directory</em>, or <em>Customer database</em>.</li>
  <li><strong>Threat</strong>: An event or actor capable of causing harm &mdash; such as <em>Credential stuffing</em>, <em>Phishing leading to account takeover</em>, <em>Ransomware</em>, or <em>Secrets leaked in repositories</em>.</li>
  <li><strong>Vulnerability</strong>: A weakness in a system, process, or control that a threat can exploit &mdash; such as <em>Weak or reused passwords</em>, <em>Delayed patching</em>, or <em>Missing secret scanning in CI</em>.</li>
</ul>

<h2 id="lifecycle">The Risk Management Lifecycle</h2>
<h3 id="risk-identification">1. Risk Identification</h3>
<p>
  Systematically catalog critical assets, realistic threat scenarios, underlying vulnerabilities, and responsible
  owners. In RiskOps, each identified risk is recorded as a row in <code>data/risks.csv</code> with a unique ID
  (<code>R-001</code> through <code>R-060</code>) and mapped to an ISO/IEC 27001:2022 Annex A control reference.
</p>

<h3 id="risk-analysis">2. Risk Analysis</h3>
<p>
  Estimate the likelihood of the threat occurring and the business impact if it succeeds. RiskOps records both
  <strong>inherent</strong> ratings (before controls) and <strong>residual</strong> ratings (after current treatment).
</p>

<h3 id="risk-evaluation">3. Risk Evaluation</h3>
<p>
  Compare computed risk scores against organizational risk tolerance bands (Low, Medium, High) to prioritize
  which risks require funded remediation versus periodic monitoring.
</p>

<h3 id="risk-treatment">4. Risk Treatment</h3>
<p>
  Select and implement an appropriate response &mdash; <em>Mitigate</em>, <em>Transfer</em>, <em>Avoid</em>, or
  <em>Accept</em> &mdash; and document the specific controls applied (for example, MFA rollout, immutable offline
  backups, or SAST in CI).
</p>

<h3 id="risk-acceptance">5. Risk Acceptance &amp; Review</h3>
<p>
  When the cost of additional controls exceeds the expected risk reduction, an authorized owner formally accepts
  the remaining residual risk and schedules a <code>next_review</code> date so acceptance never becomes permanent
  by neglect.
</p>
""",
                },
                {
                    "id": "risk-assessment",
                    "title": "Risk Assessment",
                    "summary": "5x5 likelihood and impact scales, inherent vs. residual scoring, severity banding, and heatmaps.",
                    "related": ["risk-management", "risk-remediation", "security-kpis"],
                    "body": """
<h2 id="likelihood-impact">Likelihood and Impact Scales</h2>
<p>
  RiskOps evaluates risks on a <strong>5&times;5 qualitative matrix</strong> aligned with ISO 27005 and NIST SP 800-30:
</p>
<table>
  <thead>
    <tr><th>Score</th><th>Likelihood</th><th>Impact</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>1</strong></td><td>Rare (not expected within 5 years)</td><td>Negligible (no business effect)</td></tr>
    <tr><td><strong>2</strong></td><td>Unlikely (once in 2&ndash;5 years)</td><td>Minor (limited effect, handled within team)</td></tr>
    <tr><td><strong>3</strong></td><td>Possible (once a year)</td><td>Moderate (noticeable disruption or cost)</td></tr>
    <tr><td><strong>4</strong></td><td>Likely (several times a year)</td><td>Major (serious disruption, regulatory interest)</td></tr>
    <tr><td><strong>5</strong></td><td>Almost certain (monthly or more)</td><td>Severe (threatens business objectives)</td></tr>
  </tbody>
</table>

<h2 id="risk-scoring">Risk Scoring &amp; Severity Bands</h2>
<div class="formula-block">
  <div class="formula-label">Risk Score Formula (implemented in generate_data.py &amp; kpis.py)</div>
  <code>Risk Score = Likelihood &times; Impact &nbsp;&nbsp;(range: 1 to 25)</code>
</div>
<p>
  Scores are mapped to severity bands by <code>risk_band(score)</code> in <code>kpis.py</code>:
</p>
<table>
  <thead>
    <tr><th>Band</th><th>Score Range</th><th>Management Expectation</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>Low</strong></td><td>1 &ndash; 6</td><td>Accept or monitor; review annually</td></tr>
    <tr><td><strong>Medium</strong></td><td>8 &ndash; 12</td><td>Treatment plan required; review quarterly</td></tr>
    <tr><td><strong>High</strong></td><td>15 &ndash; 25</td><td>Named owner, funded treatment, executive visibility</td></tr>
  </tbody>
</table>

<h2 id="inherent-vs-residual">Inherent Risk vs. Residual Risk</h2>
<ul>
  <li><strong>Inherent Risk</strong>: Exposure before security controls are applied (<code>likelihood &times; impact</code>).</li>
  <li><strong>Residual Risk</strong>: Remaining exposure after existing controls or treatments take effect (<code>residual_likelihood &times; residual_impact</code>).</li>
</ul>
<p>
  The RiskOps dashboard leads with <strong>residual risk</strong> because leadership decisions must focus on
  what remains exposed today rather than theoretical uncontrolled risk.
</p>

<h2 id="practical-example">Practical Worked Example</h2>
<div class="callout">
  <strong>Scenario &mdash; SQL Injection on Payment Provider Integration (<code>R-019</code>):</strong><br>
  &bull; <strong>Inherent</strong>: Likelihood <code>4</code> (Likely) &times; Impact <code>5</code> (Severe) = <strong>20 (High)</strong>.<br>
  &bull; <strong>Treatment</strong>: Risk transferred via contractual liability clauses and cyber insurance, reducing residual impact to <code>4</code> while likelihood remains <code>4</code>.<br>
  &bull; <strong>Residual</strong>: <code>4 &times; 4 = 16 (High)</code> &mdash; stays in the High band and appears in the <em>Top Residual Risks</em> table for management review.
</div>

<h2 id="risk-heatmaps">Risk Heatmaps</h2>
<p>
  A 5&times;5 risk heatmap plots <strong>Likelihood</strong> on the horizontal axis (1&ndash;5) against
  <strong>Impact</strong> on the vertical axis (1&ndash;5). Each cell displays the count of risks at that
  residual coordinate. In RiskOps, hovering over any populated cell reveals the exact risk IDs and threat names
  in that cell, enabling quick identification of high-exposure clusters in the upper-right quadrant.
</p>
""",
                },
                {
                    "id": "risk-remediation",
                    "title": "Risk Remediation",
                    "summary": "Treatment strategies, ownership accountability, severity SLAs, and residual evaluation.",
                    "related": ["risk-assessment", "security-kpis", "framework-cobit"],
                    "body": f"""
<h2 id="treatment-options">The Four Risk Treatment Options</h2>
<ul>
  <li><strong>Avoidance</strong>: Eliminate the risk entirely by discontinuing the risky activity, retiring an exposed legacy service, or removing unnecessary data collection.</li>
  <li><strong>Mitigation</strong>: Reduce likelihood and/or impact through technical or administrative controls (e.g., MFA rollout, SAST in CI, EDR deployment, monthly patch cycles).</li>
  <li><strong>Transfer</strong>: Shift financial or operational impact to a third party via cyber insurance, managed security contracts, or vendor liability clauses.</li>
  <li><strong>Acceptance</strong>: Consciously retain the risk at its current level when mitigation is impractical or disproportionate, backed by documented sign-off and an annual review cycle.</li>
</ul>

<h2 id="risk-owners">Risk Owners</h2>
<p>
  Every risk and finding must have a single named accountable owner &mdash; not a generic team alias. In RiskOps,
  risks and findings are assigned to accountable leadership roles (<code>CISO</code>, <code>Head of IT</code>,
  <code>IT Operations Lead</code>, <code>Engineering Lead</code>, <code>HR Director</code>, and
  <code>Procurement Lead</code>) so remediation progress and risk acceptance decisions remain traceable.
</p>

<h2 id="remediation-deadlines">Remediation Deadlines (SLAs)</h2>
<p>
  Operational findings are governed by severity-based Service Level Agreements defined in <code>kpis.py</code>
  (<code>SLA_DAYS</code>):
</p>
<table>
  <thead>
    <tr><th>Severity</th><th>Remediation SLA</th><th>Typical Trigger</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>Critical</strong></td><td>{sla_c} days</td><td>Directly exploitable high-impact flaws, exposed production credentials</td></tr>
    <tr><td><strong>High</strong></td><td>{sla_h} days</td><td>Significant vulnerability scan or penetration test findings</td></tr>
    <tr><td><strong>Medium</strong></td><td>{sla_m} days</td><td>Hardening gaps, defense-in-depth improvements, audit observations</td></tr>
  </tbody>
</table>
<p>
  Open findings that have not yet been closed are grouped into four aging buckets ({buckets_str}) via
  <code>age_bucket()</code> so overdue backlogs are immediately visible.
</p>

<h2 id="residual-evaluation">Residual Risk Evaluation</h2>
<p>
  Remediation is complete only when controls are verified and the residual score is re-evaluated. If a risk's
  residual score remains <strong>&ge; 15 (High)</strong> after initial treatment, RiskOps highlights it in both
  the executive summary count and the <em>Top Residual Risks</em> table so leadership can authorize additional
  funding, stronger compensating controls, or formal risk acceptance.
</p>
""",
                },
            ],
        },
        {
            "id": "metrics",
            "title": "Metrics & KPIs",
            "articles": [
                {
                    "id": "security-kpis",
                    "title": "Security KPIs",
                    "summary": "Exact definitions, formulas, worked examples, and targets for all four implemented KPIs.",
                    "related": ["risk-remediation", "risk-assessment", "faq"],
                    "body": f"""
<p>
  All four KPIs below are computed directly from <code>data/*.csv</code> in <code>build_dashboard.py</code>
  and evaluated against program targets defined in <code>kpis.py</code> (<code>TARGETS</code>).
</p>

<h2 id="sla-compliance">1. SLA Compliance</h2>
<p><strong>Definition:</strong> The percentage of resolved security findings closed on or before their severity-specific SLA due date, calculated over a 3-month rolling window.</p>
<p><strong>Why it matters:</strong> Raw closed-finding counts rise and fall with scanning volume. Measuring the on-time closure ratio reveals whether remediation teams keep pace with risk exposure as coverage scales.</p>
<div class="formula-block">
  <div class="formula-label">Exact Formula (build_dashboard.py)</div>
  <code>closed_on_time = (closed is not null) AND (closed &le; due)</code><br>
  <code>SLA Compliance % = round(100 &times; mean(closed_on_time for resolved findings in 3-month window), 1)</code>
</div>
<p><strong>Practical example:</strong> Over the last 3 months, 90 out of 100 resolved findings were closed on or before their due date: <code>round(100 &times; 90 / 100, 1) = 90.0%</code>.</p>
<p><strong>How the project uses it:</strong> Displayed as the first executive KPI tile (target <strong>&ge; {t_sla["target"]}%</strong>, amber tolerance &ge; {t_sla["amber"]}%, with quarter-over-quarter percentage-point delta) and plotted per severity (Critical, High, Medium) on the <em>Findings remediated within SLA</em> line chart with a dashed {t_sla["target"]}% target line.</p>

<h2 id="mttr">2. Mean Time to Remediate (MTTR)</h2>
<p><strong>Definition:</strong> The average number of calendar days between when a finding is opened and when it is closed, computed over a 3-month rolling window per severity.</p>
<p><strong>Why it matters:</strong> MTTR directly measures the window of exposure during which an attacker could exploit a known weakness. Tracking it by severity prevents fast Medium closures from masking slow Critical or High fixes.</p>
<div class="formula-block">
  <div class="formula-label">Exact Formula (build_dashboard.py)</div>
  <code>mttr_days = (closed - opened).days</code><br>
  <code>MTTR = round(mean(mttr_days for resolved findings of severity S in 3-month window), 1)</code>
</div>
<p><strong>Practical example:</strong> If three resolved High-severity findings took 12, 20, and 28 days to close, <code>MTTR (High) = round((12 + 20 + 28) / 3, 1) = 20.0 days</code>.</p>
<p><strong>How the project uses it:</strong> High-severity MTTR is featured as an executive KPI tile (target <strong>&le; {t_mttr["target"]} days</strong>, amber &le; {t_mttr["amber"]} days), and all three severities are charted on the <em>Mean time to remediate</em> 3-month rolling line chart.</p>

<h2 id="phishing-click-rate">3. Phishing Click Rate (and Report Rate)</h2>
<p><strong>Definition:</strong> The percentage of simulated phishing campaign recipients who clicked the simulated phishing link (paired with the percentage who reported the message to security).</p>
<p><strong>Why it matters:</strong> Click rate measures susceptibility to social engineering, while report rate measures positive defensive behavior &mdash; showing whether employees recognize and escalate suspicious emails.</p>
<div class="formula-block">
  <div class="formula-label">Exact Formula (build_dashboard.py)</div>
  <code>Click Rate % = round(100 &times; clicked / sent, 1)</code><br>
  <code>Report Rate % = round(100 &times; reported / sent, 1)</code>
</div>
<p><strong>Practical example:</strong> In a campaign sent to 200 employees where 16 clicked and 70 reported: <code>Click Rate = round(100 &times; 16 / 200, 1) = 8.0%</code> and <code>Report Rate = 35.0%</code>.</p>
<p><strong>How the project uses it:</strong> The latest campaign click rate appears as an executive KPI tile (target <strong>&lt; {t_phish["target"]}%</strong>, amber &le; {t_phish["amber"]}%, compared against 3 months prior), and both click and report rates are plotted together on the <em>Phishing simulation results</em> chart.</p>

<h2 id="patch-latency">4. Patch Latency</h2>
<p><strong>Definition:</strong> The median number of days elapsed between a vendor releasing a security patch and the organization deploying it.</p>
<p><strong>Why it matters:</strong> Patching distributions are typically right-skewed due to legacy exceptions; using the <strong>median</strong> prevents a few straggler systems from distorting the typical operational patching speed.</p>
<div class="formula-block">
  <div class="formula-label">Exact Formula (build_dashboard.py)</div>
  <code>latency_days = (patch_applied - patch_released).days</code><br>
  <code>Patch Latency = median(latency_days for patches released in last 3 months)</code>
</div>
<p><strong>Practical example:</strong> If five server patches were deployed in 4, 7, 10, 14, and 38 days, the median patch latency is <strong>10 days</strong> (whereas a mean would be skewed to 14.6 days).</p>
<p><strong>How the project uses it:</strong> Overall last-quarter median latency is shown as an executive KPI tile (target <strong>&le; {t_patch["target"]} days</strong>, amber &le; {t_patch["amber"]} days), and per-asset-class medians are displayed on the horizontal bar chart <em>Median patch latency by asset class</em> with a vertical {t_patch["target"]}d target reference line.</p>
""",
                }
            ],
        },
        {
            "id": "frameworks",
            "title": "Security Frameworks",
            "articles": [
                {
                    "id": "framework-iso27001",
                    "title": "ISO/IEC 27001",
                    "summary": "ISMS purpose, structure, Annex A controls, and how RiskOps aligns with ISO 27001 & ISO 27005.",
                    "related": ["framework-nist-csf", "framework-cobit", "risk-assessment"],
                    "body": """
<h2 id="iso-purpose">Purpose &amp; Overview</h2>
<p>
  <strong>ISO/IEC 27001</strong> is the international standard for establishing, implementing, maintaining,
  and continually improving an <strong>Information Security Management System (ISMS)</strong>. Rather than
  prescribing a single technology stack, it requires organizations to identify information security risks
  systematically and apply proportionate controls.
</p>

<h2 id="iso-structure">Structure of ISO/IEC 27001:2022</h2>
<ul>
  <li><strong>Management System Clauses (Clauses 4&ndash;10)</strong>: Context of the organization, leadership, risk-based planning, support, operation, performance evaluation, and continual improvement.</li>
  <li><strong>Annex A Reference Controls (93 controls across 4 themes)</strong>:
    <ul>
      <li><code>A.5</code> Organizational controls (e.g., <code>A.5.14</code> Information transfer, <code>A.5.17</code> Authentication information, <code>A.5.19</code> Supplier relationships)</li>
      <li><code>A.6</code> People controls (e.g., <code>A.6.3</code> Security awareness, education, and training)</li>
      <li><code>A.7</code> Physical controls (e.g., <code>A.7.9</code> Security of assets off-premises)</li>
      <li><code>A.8</code> Technological controls (e.g., <code>A.8.7</code> Malware protection, <code>A.8.8</code> Technical vulnerabilities, <code>A.8.9</code> Configuration management, <code>A.8.28</code> Secure coding)</li>
    </ul>
  </li>
</ul>

<h2 id="iso-relevance">Relevance to Security Management</h2>
<p>
  Mapping risks to Annex A controls creates a common language between engineering teams, security leadership,
  and auditors, while companion standard <strong>ISO/IEC 27005</strong> provides guidance on qualitative 5&times;5
  risk assessment and treatment.
</p>

<h2 id="iso-project-scope">Framework Concepts vs. Project Implementation</h2>
<table>
  <thead>
    <tr><th>ISO/IEC 27001 / 27005 Concept</th><th>Status in RiskOps</th></tr>
  </thead>
  <tbody>
    <tr><td>Risk register with assets, threats, vulnerabilities, owners, and treatment</td><td><strong>Implemented</strong> in <code>data/risks.csv</code> and dashboard register</td></tr>
    <tr><td>Annex A control reference traceability (<code>iso_ref</code>)</td><td><strong>Implemented</strong> per risk row (e.g., <code>A.8.8</code>, <code>A.6.3</code>)</td></tr>
    <tr><td>5&times;5 inherent &amp; residual scoring (ISO 27005 style)</td><td><strong>Implemented</strong> in <code>kpis.py</code> and <code>build_dashboard.py</code></td></tr>
    <tr><td>Statement of Applicability (SoA), internal audit workflows, certification</td><td><strong>Not implemented</strong> (out of scope for this static dashboard)</td></tr>
  </tbody>
</table>
""",
                },
                {
                    "id": "framework-nist-csf",
                    "title": "NIST Cybersecurity Framework",
                    "summary": "NIST CSF functions, NIST SP 800-30 risk assessment alignment, and project scope.",
                    "related": ["framework-iso27001", "framework-cobit", "security-kpis"],
                    "body": """
<h2 id="nist-purpose">Purpose &amp; Overview</h2>
<p>
  The <strong>NIST Cybersecurity Framework (CSF)</strong> provides a voluntary, outcome-based structure for
  managing and communicating cybersecurity risk across technical and executive stakeholders. It is frequently
  paired with <strong>NIST SP 800-30</strong> for conducting structured risk assessments.
</p>

<h2 id="nist-structure">Core Functions (CSF 2.0)</h2>
<ul>
  <li><strong>Govern (GV)</strong>: Establish organizational cybersecurity risk strategy, expectations, and oversight.</li>
  <li><strong>Identify (ID)</strong>: Understand assets, suppliers, vulnerabilities, and prioritized risks.</li>
  <li><strong>Protect (PR)</strong>: Implement safeguards such as identity management, awareness training, and platform hardening.</li>
  <li><strong>Detect (DE)</strong>: Identify the occurrence of cybersecurity events in a timely manner.</li>
  <li><strong>Respond (RS)</strong>: Take action regarding detected incidents and contain impact.</li>
  <li><strong>Recover (RC)</strong>: Restore impaired capabilities and services following an incident.</li>
</ul>

<h2 id="nist-relevance">Relevance to Security Management</h2>
<p>
  NIST CSF translates operational metrics into leadership-friendly outcomes. Tracking vulnerability remediation
  SLAs, phishing awareness, and patch latency provides measurable evidence of whether <em>Identify</em> and
  <em>Protect</em> controls are improving over time.
</p>

<h2 id="nist-project-scope">Framework Concepts vs. Project Implementation</h2>
<table>
  <thead>
    <tr><th>NIST CSF / SP 800-30 Concept</th><th>Status in RiskOps</th></tr>
  </thead>
  <tbody>
    <tr><td>5&times;5 likelihood &times; impact risk scoring (SP 800-30)</td><td><strong>Implemented</strong> in risk register and residual heatmap</td></tr>
    <tr><td>Identify &amp; Protect KPI tracking (patching, phishing, findings SLA)</td><td><strong>Implemented</strong> in <code>build_dashboard.py</code> charts &amp; tiles</td></tr>
    <tr><td>Govern executive reporting &amp; explicit KPI targets</td><td><strong>Implemented</strong> via <code>TARGETS</code> in <code>kpis.py</code> and executive summary</td></tr>
    <tr><td>Live Detect / Respond / Recover telemetry &amp; CSF tier maturity scoring</td><td><strong>Not implemented</strong> (no live SIEM/SOAR integration)</td></tr>
  </tbody>
</table>
""",
                },
                {
                    "id": "framework-cobit",
                    "title": "COBIT",
                    "summary": "IT governance vs. management objectives and how RiskOps supports measurable oversight.",
                    "related": ["framework-iso27001", "framework-nist-csf", "risk-remediation"],
                    "body": """
<h2 id="cobit-purpose">Purpose &amp; Overview</h2>
<p>
  <strong>COBIT</strong> (Control Objectives for Information and Related Technologies, published by ISACA) is a
  governance and management framework for enterprise IT. It bridges business goals and technical execution by
  emphasizing clear ownership, measurable targets, and continuous performance monitoring.
</p>

<h2 id="cobit-structure">Governance vs. Management Structure</h2>
<ul>
  <li><strong>Governance (EDM &mdash; Evaluate, Direct, and Monitor)</strong>: Board and executive oversight ensuring stakeholder needs, risk optimization (<code>EDM03</code>), and resource prioritization.</li>
  <li><strong>Management Domains</strong>:
    <ul>
      <li><strong>APO</strong> (Align, Plan, and Organize) &mdash; includes <code>APO12</code> (Managed Risk) and <code>APO13</code> (Managed Security).</li>
      <li><strong>BAI</strong> (Build, Acquire, and Implement) &mdash; change, configuration, and solution delivery.</li>
      <li><strong>DSS</strong> (Deliver, Service, and Support) &mdash; operational security services and vulnerability remediation.</li>
      <li><strong>MEA</strong> (Monitor, Evaluate, and Assess) &mdash; performance and compliance monitoring against targets.</li>
    </ul>
  </li>
</ul>

<h2 id="cobit-relevance">Relevance to Security Management</h2>
<p>
  COBIT reinforces that security metrics are only useful when paired with explicit targets, named owners, and a
  predictable reporting cadence &mdash; preventing KPI dashboards from becoming passive "vanity metrics."
</p>

<h2 id="cobit-project-scope">Framework Concepts vs. Project Implementation</h2>
<table>
  <thead>
    <tr><th>COBIT Concept</th><th>Status in RiskOps</th></tr>
  </thead>
  <tbody>
    <tr><td>Named risk ownership &amp; documented treatment decisions (APO12)</td><td><strong>Implemented</strong> in <code>data/risks.csv</code></td></tr>
    <tr><td>Target-based KPI monitoring &amp; quarterly executive review (MEA01 / EDM03)</td><td><strong>Implemented</strong> via KPI target tiles and quarterly deltas</td></tr>
    <tr><td>Full enterprise IT governance design factors &amp; capability maturity audits</td><td><strong>Not implemented</strong> (beyond the scope of a lightweight risk dashboard)</td></tr>
  </tbody>
</table>
""",
                },
            ],
        },
        {
            "id": "usage",
            "title": "Practical Guide",
            "articles": [
                {
                    "id": "getting-started",
                    "title": "Getting Started",
                    "summary": "Step-by-step local setup, data generation, dashboard building, and running automated tests.",
                    "related": ["introduction", "security-kpis", "faq"],
                    "body": f"""
<h2 id="prerequisites">Prerequisites</h2>
<ul>
  <li><strong>Python 3.10+</strong> (CI runs Python 3.12)</li>
  <li><strong>Git</strong> for cloning the repository</li>
  <li>Any modern web browser (no web server required to open generated HTML files)</li>
</ul>

<h2 id="clone-repo">1. Clone the Repository</h2>
<pre><code>git clone {REPO_URL}.git
cd risk-kpi-dashboard</code></pre>

<h2 id="venv-setup">2. Create a Virtual Environment</h2>
<pre><code>python3 -m venv venv
source venv/bin/activate</code></pre>
<p>On Windows (PowerShell): <code>venv\\Scripts\\Activate.ps1</code></p>

<h2 id="install-deps">3. Install Dependencies</h2>
<p>Runtime requires only <code>pandas&gt;=2.0</code> (listed in <code>requirements.txt</code>). Install <code>pytest</code> to run the test suite:</p>
<pre><code>pip install -r requirements.txt
pip install pytest</code></pre>

<h2 id="generate-data">4. Generate Sample Data</h2>
<p>Runs the deterministic seeder (<code>random.seed(20261108)</code>) and writes <code>data/risks.csv</code>, <code>data/findings.csv</code>, <code>data/phishing.csv</code>, and <code>data/patching.csv</code>:</p>
<pre><code>python generate_data.py</code></pre>

<h2 id="build-outputs">5. Build the Dashboard, Landing Page &amp; Documentation</h2>
<pre><code>python build_dashboard.py
python build_landing.py
python build_docs.py</code></pre>
<p>
  Open <code>dist/index.html</code> (Landing Page), <code>dist/dashboard.html</code> (Risk KPI Dashboard),
  or <code>dist/docs.html</code> (Knowledge Center) directly in your browser.
</p>

<h2 id="run-tests">6. Run Automated Tests</h2>
<pre><code>python -m pytest tests/ -q</code></pre>
<p>
  Tests validate shared KPI rules in <code>tests/test_kpis.py</code> as well as landing page and documentation
  build verification.
</p>
""",
                },
                {
                    "id": "faq",
                    "title": "FAQ",
                    "summary": "Common questions on risk scoring, sample data, dashboard builds, KPI interpretation, and limitations.",
                    "related": ["getting-started", "security-kpis", "introduction"],
                    "body": """
<h2 id="faq-scoring">How are risk scores and bands calculated?</h2>
<p>
  Every risk is scored as <code>Likelihood &times; Impact</code> on a 1&ndash;5 scale (range 1&ndash;25).
  <code>risk_band()</code> in <code>kpis.py</code> maps <strong>1&ndash;6</strong> to Low,
  <strong>8&ndash;12</strong> to Medium, and <strong>15&ndash;25</strong> to High. The dashboard emphasizes
  <em>residual</em> scores (after controls) while preserving <em>inherent</em> scores in the full register.
</p>

<h2 id="faq-sample-data">Is the included data real? Can I use my own data?</h2>
<p>
  No &mdash; the default files in <code>data/*.csv</code> are synthetic demo data generated deterministically by
  <code>generate_data.py</code>. To use real organizational data, replace the CSVs in <code>data/</code> while
  preserving the column headers documented in <code>README.md</code>, then re-run <code>python build_dashboard.py</code>.
</p>

<h2 id="faq-dashboard-gen">Does the dashboard require a running backend server or internet access?</h2>
<p>
  No. <code>build_dashboard.py</code> inlines Chart.js v4.4.1 (<code>vendor/chart.umd.js</code>) and all computed
  data directly into <code>dist/dashboard.html</code>. You can open it offline via <code>file://</code> or host
  the static files on GitHub Pages (<code>docs/</code>).
</p>

<h2 id="faq-rolling-window">Why do SLA compliance and MTTR use a 3-month rolling window?</h2>
<p>
  Monthly Critical-severity finding counts are often small (sometimes only a handful per month). Plotting raw
  single-month percentages creates noisy spikes that mislead executives. A 3-month rolling window smooths small-sample
  volatility while remaining responsive to quarterly improvements.
</p>

<h2 id="faq-median-patch">Why is patch latency measured as a median instead of a mean?</h2>
<p>
  Patch deployment timelines are typically right-skewed: most systems patch quickly, while a few legacy hosts wait
  for maintenance windows. A mean would be pulled upward by a few outliers, whereas the median accurately reflects
  typical operational patching speed.
</p>

<h2 id="faq-limitations">Does RiskOps scan my network or certify ISO 27001 compliance?</h2>
<p>
  No. RiskOps does not perform vulnerability scanning, live attack detection, or compliance auditing. It is a
  transparent reporting and quantification tool that visualizes risk and remediation data you provide.
</p>
""",
                },
            ],
        },
    ]
