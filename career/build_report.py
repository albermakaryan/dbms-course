"""Build career/data-job-market-2026.html: the data job-market report for students.

Rule: every figure and every claim about the market links to a page that was opened and read
(all on 2026-12-18). Course facts link to the course's own files. Advice that no source states
is left out. Charts are drawn from the DATA rows below, so a changed number redraws its bar.

Run:  python3 career/build_report.py
"""
from pathlib import Path
from html import escape

HERE = Path(__file__).parent
OUT = HERE / "data-job-market-2026.html"

# palette: same as lectures/lecture_4/slides/build_dark.py
BG, SURF, SURF2, LINE = "#0E1116", "#161B22", "#1C2430", "#30363D"
FG, SOFT, FAINT = "#E6EDF3", "#A3AEBB", "#7D8793"
GREEN, AMBER, RED, BLUE, PURPLE, SKY = "#7EE787", "#F2CC60", "#FF7B72", "#79C0FF", "#D2A8FF", "#A5D6FF"
GREY = "#4A5563"
M = "'JetBrains Mono', 'DejaVu Sans Mono', Consolas, monospace"
S = "'IBM Plex Sans', 'Segoe UI', Arial, sans-serif"

# ---------------------------------------------------------------- sources (all opened 2026-12-18)
# key: (short label shown in text, full title, url, what it supports here)
SOURCES = {
    "bls-ds": ("BLS", "BLS Occupational Outlook Handbook: Data Scientists (modified 30 Nov 2026)",
               "https://www.bls.gov/ooh/math/data-scientists.htm", "pay, jobs, 2025–35 growth, openings; role summary"),
    "bls-or": ("BLS", "BLS OOH: Operations Research Analysts (modified 29 Oct 2026)",
               "https://www.bls.gov/ooh/math/operations-research-analysts.htm", "pay, jobs, growth, openings"),
    "bls-db": ("BLS", "BLS OOH: Database Administrators and Architects (modified 30 Nov 2026)",
               "https://www.bls.gov/ooh/computer-and-information-technology/database-administrators.htm",
               "pay, jobs, growth, openings; why DBA demand is flat; role summary"),
    "bls-mr": ("BLS", "BLS OOH: Market Research Analysts (modified 27 Aug 2026)",
               "https://www.bls.gov/ooh/business-and-financial/market-research-analysts.htm", "pay, jobs, growth, openings"),
    "bls-cp": ("BLS", "BLS OOH: Computer Programmers (modified 30 Nov 2026)",
               "https://www.bls.gov/ooh/computer-and-information-technology/computer-programmers.htm", "pay, jobs, growth, openings"),
    "indeed": ("Indeed Hiring Lab", "Indeed Hiring Lab, 17 Sep 2026: AI Exposure Isn't Squeezing Advertised Pay in the US — It's Boosting It",
               "https://hiringlab.indeed.com/2026/09/17/ai-exposure-isnt-squeezing-advertised-pay-in-the-us-its-boosting-it/",
               "entry-level 29% → 10%, senior 22% → 47%, and its caveats"),
    "revelio": ("Revelio Labs", "Revelio Labs: Entry-Level Job Postings Are Down 35% (updated 18 Dec 2026)",
                "https://www.reveliolabs.com/blog/fast-company-entry-level-hiring", "US entry-level postings down about 35% since early 2023"),
    "nace": ("NACE", "NACE, 20 Apr 2026: Demand for AI Skills in Entry-Level Jobs Nearly Triples Since Fall 2025",
             "https://naceweb.org/job-market/trends-and-predictions/demand-for-ai-skills-in-entry-level-jobs-nearly-triples-since-fall-2025",
             "more than one-third of entry-level jobs require AI skills (185 employers)"),
    "skillenai": ("Skillenai", "Skillenai: Data Analyst jobs — required skills (3,591 postings, 90 days to 17 Dec 2026)",
                  "https://skillenai.com/data/role/data-analyst", "share of analyst postings naming each skill"),
    "365": ("365 Data Science", "365 Data Science, 28 Apr 2026: Data Analyst Job Market in 2026 (855 US Indeed postings)",
            "https://365datascience.com/career-advice/the-data-analyst-job-market/", "experience and degree asked; SQL share"),
    "so": ("Stack Overflow", "Stack Overflow Developer Survey 2025: Technology",
           "https://survey.stackoverflow.co/2025/technology/", "databases and languages used"),
    "dbt-roles": ("dbt Labs", "dbt Labs, 5 Feb 2024: Analytics engineer vs data analyst vs data engineer",
                  "https://www.getdbt.com/blog/analytics-engineer-vs-data-analyst-vs-data-engineer", "one-line role definitions"),
    "dbt-2026": ("dbt Labs 2026", "dbt Labs, 14 Apr 2026: report finds AI-driven acceleration is outpacing trust and governance (363 respondents)",
                 "https://www.getdbt.com/blog/new-dbt-labs-report-finds-ai-driven-acceleration-is-outpacing-trust-and-governance",
                 "how data teams use AI; trust"),
    "aced": ("Aced", "Aced: Data Analyst Interview Prep (2026 Guide)",
             "https://www.aced.io/blog/data-analyst-interview-guide", "interview stages; SQL topics tested"),
    "upenn": ("Penn Career Services", "Penn Career Services, 29 Jan 2026: Data Analyst Case Study Interview (2026 Guide)",
              "https://careerservices.upenn.edu/blog/2026/01/29/data-analyst-case-study-interview-2026-guide/",
              "what the take-home case round is"),
    "analythical": ("Analythical", "Analythical (2026): How to Land a Data Job in 2026: What's Changed and How to Adapt",
                    "https://analythical.com/blog/the-data-job-market-in-2026", "job-search advice: visibility, portfolio, warm outreach"),
    "arka": ("ARKA", "ARKA, 16 Feb 2026: Over 12,000 IT companies with 41,400 employees operate in Armenia",
             "https://arkatelecom.am/en/news/telecom/over-12-000-it-companies-with-41-400-employees-operate-in-armenia-minister",
             "IT companies and employees in Armenia, 2024 and 2025"),
    "talentup": ("TalentUp", "TalentUp: Data Analyst Salaries in Armenia 2026",
                 "https://talentup.io/salary/data-analyst/armenia", "median data-analyst pay in Armenia (estimate)"),
    # --- AI usage
    "so-ai": ("Stack Overflow AI", "Stack Overflow Developer Survey 2025: AI",
              "https://survey.stackoverflow.co/2025/ai", "how often developers use AI; trust in its accuracy"),
    "so-press": ("Stack Overflow press", "Stack Overflow, 29 Jul 2025: 2025 Developer Survey press release (49,000+ responses, 177 countries)",
                 "https://stackoverflow.co/company/press/archive/stack-overflow-2025-developer-survey/",
                 "84% use or plan to use AI; 46% distrust its accuracy; 45% find debugging AI code slow; AI agents"),
    "dbt-2025": ("dbt Labs 2025", "dbt Labs, 16 May 2025: State of Analytics Engineering 2025, summary",
                 "https://www.getdbt.com/blog/state-of-analytics-engineering-2025-summary",
                 "80% of data practitioners use AI; what they use it for"),
    "lightcast": ("Lightcast", "Lightcast, 24 Jul 2025: AI Skills Command 28% Salary Premium as Demand Shifts Beyond Tech Industry",
                  "https://lightcast.io/resources/blog/beyond-the-buzz-press-release-2025-07-23",
                  "28% (≈$18,000) higher advertised pay for AI skills; 51% of AI-skill postings outside IT"),
    "anthropic": ("Anthropic", "Anthropic Economic Index, 15 Jan 2026 report",
                  "https://www.anthropic.com/research/anthropic-economic-index-january-2026-report",
                  "augmented 52% vs automated 45% of Claude.ai conversations (Nov 2025); definitions"),
    "ms-copilot": ("Microsoft Learn", "Microsoft Learn: Use Copilot to write and explain DAX queries (Power BI)",
                   "https://learn.microsoft.com/en-us/power-bi/transform-model/dax-query-copilot-create", "what Copilot in Power BI does; its warning"),
    "gcp-gemini": ("Google Cloud", "Google Cloud: Write queries with Gemini assistance (BigQuery)",
                   "https://docs.cloud.google.com/bigquery/docs/write-sql-gemini", "what Gemini in BigQuery does; its warning"),
    "snow-cortex": ("Snowflake docs", "Snowflake: Cortex Analyst",
                    "https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst", "what Cortex Analyst does; semantic views"),
    # --- skills per role (Skillenai role pages, 90-day windows)
    "sk-bi": ("Skillenai BI", "Skillenai: Business Intelligence Analyst jobs (388 postings, 90 days to 17 Dec 2026)",
              "https://skillenai.com/data/role/business-intelligence-analyst", "skills in BI-analyst postings"),
    "sk-ae": ("Skillenai AE", "Skillenai: Analytics Engineer jobs (880 postings, 90 days to 17 Dec 2026)",
              "https://skillenai.com/data/role/analytics-engineer", "skills in analytics-engineer postings"),
    "sk-de": ("Skillenai DE", "Skillenai: Data Engineer jobs (6,580 postings, 90 days to 16 Dec 2026)",
              "https://skillenai.com/data/role/data-engineer", "skills in data-engineer postings"),
    "sk-ds": ("Skillenai DS", "Skillenai: Data Scientist jobs (5,258 postings, 90 days to 18 Dec 2026)",
              "https://skillenai.com/data/role/data-scientist", "skills in data-scientist postings"),
    "sk-dba": ("Skillenai DBA", "Skillenai: Database Administrator jobs (645 postings, 90 days to 18 Dec 2026)",
               "https://skillenai.com/data/role/database-administrator", "skills in DBA postings"),
    "sk-arch": ("Skillenai architect", "Skillenai: Data Architect jobs (812 postings, 90 days to 18 Dec 2026)",
                "https://skillenai.com/data/role/data-architect", "skills in data-architect postings"),
    "sk-ade": ("Skillenai AI-DE", "Skillenai: AI Data Engineer jobs (44 postings, 90 days to 16 Dec 2026)",
               "https://skillenai.com/data/role/ai-data-engineer", "skills in AI-data-engineer postings (small sample)"),
    "sk-aie": ("Skillenai AI", "Skillenai: AI Engineer jobs (5,156 postings, 90 days to 18 Dec 2026)",
               "https://skillenai.com/data/role/ai-engineer", "skills in AI-engineer postings"),
    "sk-mle": ("Skillenai ML", "Skillenai: Machine Learning Engineer jobs (2,338 postings, 90 days to 18 Dec 2026)",
               "https://skillenai.com/data/role/machine-learning-engineer", "skills in ML-engineer postings"),
    "sk-mlops": ("Skillenai MLOps", "Skillenai: MLOps Engineer jobs (226 postings, 90 days to 16 Dec 2026)",
                 "https://skillenai.com/data/role/mlops-engineer", "skills in MLOps-engineer postings"),
    # --- data engineering for AI, and the other continuation topics (official pages)
    "aws-rag": ("AWS", "AWS: What is Retrieval-Augmented Generation?",
                "https://aws.amazon.com/what-is/retrieval-augmented-generation/", "definition and steps of RAG"),
    "pgvector": ("pgvector", "pgvector: open-source vector similarity search for Postgres",
                 "https://github.com/pgvector/pgvector", "vectors inside PostgreSQL; exact and approximate search"),
    "duck-vss": ("DuckDB docs", "DuckDB: Vector Similarity Search extension (experimental)",
                 "https://duckdb.org/docs/2.0/core_extensions/vss.html", "vector search inside DuckDB"),
    "mongo-vs": ("MongoDB docs", "MongoDB: Vector Search overview",
                 "https://www.mongodb.com/docs/atlas/atlas-vector-search/vector-search-overview/", "vector search inside MongoDB"),
    "mcp": ("MCP", "Model Context Protocol: Introduction",
            "https://modelcontextprotocol.io/introduction", "standard for connecting AI applications to data sources"),
    "dbt-sl": ("dbt docs", "dbt: Semantic Layer",
               "https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-sl", "one definition of each metric"),
    "airflow": ("Airflow", "Apache Airflow documentation",
                "https://airflow.apache.org/docs/apache-airflow/stable/index.html", "definition"),
    "spark": ("Spark", "Apache Spark documentation", "https://spark.apache.org/docs/latest/", "definition"),
    "debezium": ("Debezium", "Debezium documentation",
                 "https://debezium.io/documentation/reference/stable/index.html", "capturing database changes"),
    "kafka": ("Kafka", "Apache Kafka: Introduction", "https://kafka.apache.org/intro", "event streaming"),
    "iceberg": ("Iceberg", "Apache Iceberg", "https://iceberg.apache.org/", "open table format"),
}
ORDER = list(SOURCES)


def cite(*keys):
    """Inline citation: the source's name linked straight to its page, plus its number in the list."""
    return " ".join(
        f'<a class="ref" href="{SOURCES[k][2]}" title="{escape(SOURCES[k][1])}">{escape(SOURCES[k][0])}&nbsp;[{ORDER.index(k) + 1}]</a>'
        for k in keys)


def local(path, label):
    return f'<a class="ref" href="../{path}">{escape(label)}</a>'


# ---------------------------------------------------------------- data
# BLS OOH: pay = May 2025 median; growth = projected change in jobs 2025 -> 2035; openings = average per year
BLS = [
    ("Data scientists", 35, 120_230, "24,800", "275,600"),
    ("Operations research analysts", 12, 88_940, "7,500", "113,100"),
    ("Database architects", 9, 139_500, "7,300*", "69,500"),
    ("Market research analysts", 7, 78_760, "82,000", "952,700"),
    ("Database administrators", 0, 104_620, "7,300*", "75,000"),
    ("Computer programmers", -7, 100_390, "4,400", "110,800"),
]

# Skillenai, 3,591 "Data Analyst" postings, 90 days to 2026-12-17: the page's full table (15 rows)
SKILLS = [
    ("SQL", 76.0), ("Python", 56.1), ("Power BI", 36.9), ("Tableau", 34.2), ("Data visualization", 31.1),
    ("R", 19.7), ("Excel", 19.6), ("Dashboards", 18.6), ("Data modeling", 18.4), ("Data analysis", 15.0),
    ("Looker", 14.7), ("Snowflake", 12.7), ("dbt", 12.3), ("ETL", 10.9), ("Machine learning", 10.8),
]

# topics this course teaches that also appear in a role's top-15 list, with where they are taught (read from the lecture notes)
COURSE_TOPICS = [
    ("SQL", [2, 3, 4, 5, 6, 7, 10, 11]), ("Python", [8, 9]), ("Data modeling", [2, 4, 11]), ("ETL", [8, 11]), ("ELT", [11]),
    ("Data pipelines", [8]), ("Dimensional modeling", [4]), ("Data warehouses", [11]), ("PostgreSQL", [2, 3, 4, 5, 6, 7, 10, 11]),
    ("Performance tuning", [7]), ("Git", ["FP"]),
]

# Stack Overflow Developer Survey 2025, all respondents, databases used
DBS = [
    ("PostgreSQL", 55.6), ("MySQL", 40.5), ("SQLite", 37.5), ("Microsoft SQL Server", 30.1),
    ("Redis", 28.0), ("MongoDB", 24.0), ("DuckDB", 3.3),
]

# Indeed Hiring Lab: most AI-exposed occupations, share of postings
SENIORITY = [("Entry-level", 29, 10), ("Senior", 22, 47)]

# 365 Data Science, 855 US data-analyst postings ("Other / unclear" = 100 minus the three stated shares)
EXPERIENCE = [("No experience stated", 84.9), ("0–2 years", 5.1), ("2–4 years", 6.4), ("Other / unclear", 3.6)]
DEGREE = [("Bachelor's", 45.0), ("Master's", 34.0), ("PhD", 2.0), ("No degree stated", 18.4)]

# dbt Labs 2026 report (press release), share of respondents
DBT_AI = [
    ("Trust in data is an organisational priority", 83),
    ("Leaders push teams to be more productive with AI", 77),
    ("Prioritise AI-assisted coding", 72),
    ("Wrong AI output reaching stakeholders is a top concern", 71),
    ("Prioritise AI-assisted pipeline management, incl. testing", 24),
]

# Stack Overflow 2025 AI page, all respondents: "Do you currently use AI tools in your development process?"
SO_USE = [("Yes, daily", 47.1), ("Yes, weekly", 17.7), ("Yes, monthly or infrequently", 13.7), ("No, but I plan to soon", 5.3), ("No, and I don't plan to", 16.2)]
# same page: "How much do you trust the accuracy of the output from AI tools as part of your development workflow?"
# 33,244 responses; the four options sum to 78.4% and the page does not say what the other 21.6% answered
SO_TRUST = [("Highly trust", 3.1), ("Somewhat trust", 29.6), ("Somewhat distrust", 26.1), ("Highly distrust", 19.6)]

# AI inside the tools analysts use: (product, vendor, what it does, the vendor's own warning, source key)
AI_TOOLS = [
    ("Copilot in Power BI", "Microsoft", ["writes DAX queries,", "explains queries", "and DAX topics"],
     ["\u201cexplanations may", "be incorrect\u201d"], "ms-copilot"),
    ("Gemini in BigQuery", "Google", ["turns natural language", "into SQL; explains", "and fixes queries"],
     ["\u201cvalidate all output", "\u2026 before you use it\u201d"], "gcp-gemini"),
    ("Cortex Analyst", "Snowflake", ["answers business", "questions over your", "tables with SQL"],
     ["uses semantic views \u201cto", "understand your data\u201d"], "snow-cortex"),
]

# ---- directions: each role's top-15 skills from its Skillenai page (skill, postings, share %), copied 18 Dec 2026
ROLES = [
    ("Data analyst", "skillenai", 3591, "17 Dec 2026", None, [
        ("SQL", 2729, 76.0), ("Python", 2015, 56.1), ("Power BI", 1324, 36.9), ("Tableau", 1228, 34.2),
        ("Data visualization", 1117, 31.1), ("R", 709, 19.7), ("Excel", 705, 19.6), ("Dashboards", 667, 18.6),
        ("Data modeling", 661, 18.4), ("Data analysis", 538, 15.0), ("Looker", 529, 14.7), ("Snowflake", 456, 12.7),
        ("dbt", 442, 12.3), ("ETL", 390, 10.9), ("Machine learning", 388, 10.8)]),
    ("BI analyst", "sk-bi", 388, "17 Dec 2026", None, [
        ("SQL", 279, 71.9), ("Power BI", 233, 60.1), ("Tableau", 163, 42.0), ("Python", 144, 37.1),
        ("Data visualization", 142, 36.6), ("Data modeling", 113, 29.1), ("Excel", 99, 25.5),
        ("Business intelligence", 79, 20.4), ("DAX", 77, 19.8), ("Dashboards", 77, 19.8), ("ETL", 62, 16.0),
        ("Power Query", 52, 13.4), ("Data governance", 50, 12.9), ("Snowflake", 45, 11.6), ("R", 42, 10.8)]),
    ("Analytics engineer", "sk-ae", 880, "17 Dec 2026", None, [
        ("SQL", 809, 91.9), ("dbt", 607, 69.0), ("Python", 571, 64.9), ("Data modeling", 423, 48.1),
        ("Snowflake", 350, 39.8), ("BigQuery", 239, 27.2), ("Git", 237, 26.9), ("Looker", 232, 26.4),
        ("Airflow", 216, 24.5), ("Tableau", 203, 23.1), ("CI/CD", 202, 23.0), ("ETL", 199, 22.6),
        ("Dimensional modeling", 167, 19.0), ("ELT", 166, 18.9), ("Power BI", 162, 18.4)]),
    ("Data engineer", "sk-de", 6580, "16 Dec 2026", None, [
        ("Python", 4886, 74.3), ("SQL", 4880, 74.2), ("ETL", 2717, 41.3), ("CI/CD", 2244, 34.1),
        ("Databricks", 2115, 32.1), ("Data modeling", 1967, 29.9), ("AWS", 1957, 29.7), ("Snowflake", 1884, 28.6),
        ("ELT", 1717, 26.1), ("dbt", 1658, 25.2), ("Airflow", 1489, 22.6), ("Spark", 1418, 21.6),
        ("PySpark", 1274, 19.4), ("Data pipelines", 1253, 19.0), ("Git", 1206, 18.3)]),
    ("Data scientist", "sk-ds", 5258, "18 Dec 2026",
     ("at least a bachelor\u2019s degree in mathematics, statistics, computer science, or a related field", "bls-ds"), [
        ("Python", 4237, 80.6), ("SQL", 3229, 61.4), ("Machine learning", 2931, 55.7), ("R", 1372, 26.1),
        ("Data visualization", 948, 18.0), ("A/B testing", 870, 16.5), ("Causal inference", 865, 16.5),
        ("Statistics", 783, 14.9), ("Statistical modeling", 768, 14.6), ("scikit-learn", 765, 14.5),
        ("Predictive modeling", 746, 14.2), ("PyTorch", 709, 13.5), ("AWS", 682, 13.0), ("Deep learning", 677, 12.9),
        ("Statistical analysis", 669, 12.7)]),
    ("Database administrator", "sk-dba", 645, "18 Dec 2026",
     ("a bachelor\u2019s degree in computer and information technology or a related field", "bls-db"), [
        ("PostgreSQL", 245, 38.0), ("SQL", 213, 33.0), ("Disaster recovery", 197, 30.5), ("Performance tuning", 197, 30.5),
        ("Backup and recovery", 173, 26.8), ("Python", 162, 25.1), ("MySQL", 161, 25.0), ("Database administration", 151, 23.4),
        ("SQL Server", 149, 23.1), ("Oracle", 137, 21.2), ("Microsoft SQL Server", 133, 20.6), ("Linux", 131, 20.3),
        ("PowerShell", 128, 19.8), ("High availability", 125, 19.4), ("AWS", 114, 17.7)]),
]

ROLES += [
    ("Data architect", "sk-arch", 812, "18 Dec 2026", None, [
        ("SQL", 413, 50.9), ("Data governance", 410, 50.5), ("Data modeling", 337, 41.5), ("Python", 291, 35.8),
        ("Databricks", 253, 31.2), ("ETL", 250, 30.8), ("Snowflake", 237, 29.2), ("Data architecture", 235, 28.9),
        ("ELT", 189, 23.3), ("CI/CD", 188, 23.2), ("AWS", 180, 22.2), ("Data lineage", 176, 21.7), ("Data quality", 153, 18.8),
        ("Azure", 144, 17.7), ("Metadata management", 142, 17.5)]),
    ("AI data engineer", "sk-ade", 44, "16 Dec 2026", None, [
        ("Python", 32, 72.7), ("SQL", 25, 56.8), ("Data pipelines", 13, 29.5), ("ETL", 12, 27.3), ("Git", 12, 27.3),
        ("CI/CD", 9, 20.5), ("AWS", 9, 20.5), ("RAG", 9, 20.5), ("Azure", 8, 18.2), ("Machine learning", 8, 18.2),
        ("ELT", 7, 15.9), ("Java", 7, 15.9), ("Databricks", 7, 15.9), ("Spark", 6, 13.6), ("Data warehouses", 6, 13.6)]),
    ("AI engineer", "sk-aie", 5156, "18 Dec 2026", None, [
        ("Python", 3628, 70.4), ("RAG", 1662, 32.2), ("Prompt engineering", 1466, 28.4), ("CI/CD", 1443, 28.0),
        ("AWS", 1154, 22.4), ("LLM", 1136, 22.0), ("LangChain", 1061, 20.6), ("Machine learning", 1000, 19.4),
        ("LangGraph", 943, 18.3), ("TypeScript", 875, 17.0), ("Generative AI", 873, 16.9), ("AI agents", 865, 16.8),
        ("Vector databases", 854, 16.6), ("Docker", 850, 16.5), ("SQL", 828, 16.1)]),
    ("Machine learning engineer", "sk-mle", 2338, "18 Dec 2026", None, [
        ("Python", 1775, 75.9), ("Machine learning", 1487, 63.6), ("PyTorch", 1207, 51.6), ("TensorFlow", 800, 34.2),
        ("Deep learning", 659, 28.2), ("C++", 435, 18.6), ("AWS", 374, 16.0), ("Java", 371, 15.9), ("Spark", 360, 15.4),
        ("Kubernetes", 353, 15.1), ("scikit-learn", 343, 14.7), ("Computer vision", 336, 14.4), ("MLOps", 307, 13.1),
        ("SQL", 307, 13.1), ("CI/CD", 298, 12.7)]),
    ("MLOps engineer", "sk-mlops", 226, "16 Dec 2026", None, [
        ("Python", 180, 79.6), ("MLOps", 163, 72.1), ("Kubernetes", 162, 71.7), ("CI/CD", 157, 69.5), ("Docker", 122, 54.0),
        ("Terraform", 102, 45.1), ("MLflow", 101, 44.7), ("AWS", 77, 34.1), ("GitHub Actions", 58, 25.7), ("Kubeflow", 52, 23.0),
        ("PyTorch", 48, 21.2), ("Infrastructure as code", 45, 19.9), ("GCP", 41, 18.1), ("Airflow", 40, 17.7), ("SQL", 39, 17.3)]),
]
DATA_ROLES = ["Data analyst", "BI analyst", "Analytics engineer", "Data engineer", "Data architect", "Database administrator"]
AI_ROLES = ["AI data engineer", "AI engineer", "Machine learning engineer", "MLOps engineer", "Data scientist"]
ROLE = {r[0]: r for r in ROLES}
ROLE_KEYS = [ROLE[n][1] for n in DATA_ROLES + AI_ROLES]


def share(role, skill):
    """Share of the role's postings naming the skill, or None when it is not in the role's top 15."""
    return next((sh for n, _, sh in ROLE[role][5] if n == skill), None)


# what can be taught after Lecture 11. The choice, order and "builds on" are this report's proposal;
# the shares come from ROLES. (title, builds on, [what it covers], [(skill, role)], [source keys], definition)
MODULES = [
    ("Transformations as a project", "L10 views, L11 data tests", ["dbt models, tests and documentation;", "Git and CI/CD for SQL"],
     [("dbt", "Analytics engineer"), ("CI/CD", "Data engineer")], ["dbt-sl"],
     "dbt runs SQL transformations inside a platform; its Semantic Layer lets teams \u201cdefine metrics on top of existing models\u201d"),
    ("Scheduling and monitoring", "L8 pipeline, L11 ELT", ["run a pipeline every day, retry it,", "know when it failed"],
     [("Airflow", "Analytics engineer"), ("Airflow", "Data engineer")], ["airflow"],
     "Airflow is \u201can open-source platform for developing, scheduling, and monitoring workflows\u201d"),
    ("Cloud warehouse and lakehouse", "L8 Parquet, L11 lakehouse", ["Snowflake, BigQuery, Databricks;", "open table formats such as Iceberg"],
     [("Snowflake", "Analytics engineer"), ("Databricks", "Data engineer")], ["iceberg"],
     "Iceberg is \u201ca high-performance format for huge analytic tables\u201d"),
    ("Processing at scale", "L7 partitions, L8 Parquet", ["Spark: the same GROUP BY and JOIN", "spread over many machines"],
     [("Spark", "Data engineer"), ("PySpark", "Data engineer")], ["spark"],
     "Spark is \u201ca unified analytics engine for large-scale data processing\u201d"),
    ("Changes and streams", "L10 transactions, L11 freshness", ["change data capture with Debezium;", "event streaming with Kafka"],
     [], ["debezium", "kafka"],
     "Debezium captures \u201cchanges in your databases\u201d; event streaming captures \u201cdata in real-time from event sources like databases\u201d"),
    ("Running a database", "L7 performance, L10 access", ["backup and recovery, high availability,", "tuning a live server"],
     [("Disaster recovery", "Database administrator"), ("Backup and recovery", "Database administrator")], [], ""),
    ("Governance and quality", "L10 permissions, L11 data tests", ["who owns and may use the data; lineage;", "data quality rules"],
     [("Data governance", "Data architect"), ("Data lineage", "Data architect")], [], ""),
    ("Data engineering for AI", "L2\u2013L9 databases, L11 pipelines", ["embeddings and vector search, RAG,", "giving AI tools safe access to data"],
     [("RAG", "AI engineer"), ("Vector databases", "AI engineer")], ["aws-rag", "pgvector", "mcp"],
     "RAG is \u201cthe process of optimizing the output of a large language model\u201d with data from outside its training"),
]

# every abbreviation the report uses
GLOSSARY = [
    ("L2 … L11", "Lecture 2 … Lecture 11 of this course (L7 = Lecture 7: performance, indexes)"),
    ("FP", "Final project of this course: MongoDB → DuckDB warehouse → tested SQL answers"),
    ("BLS", "US Bureau of Labor Statistics, the US government's job-statistics office"),
    ("2025–35", "BLS projection period: change in number of jobs from 2025 to 2035"),
    ("DBA", "Database administrator: keeps a database running, fast and safe"),
    ("BI", "Business intelligence: dashboards and reports (Power BI, Tableau, Looker)"),
    ("ETL / ELT", "Extract, transform, load: moving data from sources into a warehouse (Lectures 8, 11)"),
    ("dbt", "A tool that runs SQL transformations as files, in order, with tests (Lecture 11)"),
    ("CTE", "Common table expression, a WITH … query (Lecture 5)"),
    ("DAX", "The formula and query language of Power BI"),
    ("AI agent", "An AI tool that carries out multi-step tasks itself, not only answers"),
    ("LLM", "Large language model, the kind of AI behind chat assistants"),
    ("Embedding", "A numerical representation of data (a list of numbers), so that similar meanings can be found"),
    ("Vector database", "A database that stores embeddings and finds the most similar ones"),
    ("RAG", "Retrieval-augmented generation: find relevant data first, then give it to the LLM with the question"),
    ("MCP", "Model Context Protocol, an open standard for connecting AI applications to data and tools"),
    ("CDC", "Change data capture: recording every change in a database as it happens"),
    ("MLOps", "Running machine-learning models in production"),
    ("Entry-level", "A job for people with little or no work experience"),
]


# ---------------------------------------------------------------- svg helpers
def t(x, y, s, size=15, fill=FG, anchor="start", weight=400, font=S):
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}">{escape(str(s))}</text>')


def svg(h, body, label):
    return (f'<svg viewBox="0 0 960 {h}" role="img" aria-label="{escape(label)}" '
            f'xmlns="http://www.w3.org/2000/svg">{body}</svg>')


def arrow_defs(cid, color=FAINT):
    return (f'<defs><marker id="{cid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{color}"/></marker></defs>')


def line(x1, y1, x2, y2, mid=None, color=FAINT, dash=False):
    d = ' stroke-dasharray="5 5"' if dash else ""
    m = f' marker-end="url(#{mid})"' if mid else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.5"{d}{m}/>'


def tinted(x, y, w, h, col, sw=1.5):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{col}" fill-opacity="0.10" stroke="{col}" stroke-width="{sw}"/>'


# ---------------------------------------------------------------- charts
def chart_growth():
    zero, unit = 300, 6.0
    y0, rh = 70, 46
    b = [t(0, 22, "Change in number of US jobs, 2025 → 2035 (projected)", 13, SOFT),
         t(690, 22, "Median pay 2025", 13, SOFT, "end"), t(810, 22, "Openings/yr", 13, SOFT, "end"),
         t(935, 22, "Jobs 2025", 13, SOFT, "end")]
    b.append(line(zero, 40, zero, y0 + rh * len(BLS) - 10, color=GREY))
    for i, (name, g, pay, op, jobs) in enumerate(BLS):
        y = y0 + i * rh
        w = abs(g) * unit
        col = BLUE if i == 0 else (RED if g < 0 else GREY)
        x = zero if g >= 0 else zero - w
        b.append(t(zero - 60 if g < 0 else zero - 12, y + 5, name, 15, FG, "end"))
        if g == 0:
            b.append(f'<rect x="{zero - 1}" y="{y - 13}" width="3" height="26" fill="{GREY}"/>')
        else:
            b.append(f'<rect x="{x}" y="{y - 13}" width="{w}" height="26" rx="3" fill="{col}" fill-opacity="{0.85 if i == 0 else 0.7}"/>')
        label = f"{g:+d}%" if g else "0%"
        if g < 0:
            b.append(t(zero + 10, y + 5, label, 14, RED, "start", 600, M))
        else:
            b.append(t(zero + w + 8 if g else zero + 10, y + 5, label, 14, BLUE if i == 0 else FG, "start", 600, M))
        b.append(t(690, y + 5, f"${pay:,}", 14, FG, "end", 400, M))
        b.append(t(810, y + 5, op, 14, FG, "end", 400, M))
        b.append(t(935, y + 5, jobs, 14, SOFT, "end", 400, M))
    h = y0 + rh * len(BLS) + 6
    b.append(t(0, h, "* 7,300 openings a year for database administrators and architects together.", 12, FAINT))
    return svg(h + 14, "".join(b), "Projected change in US jobs 2025 to 2035 by occupation")


def chart_slope():
    xa, xb, yb, ys = 300, 640, 290, 4.6
    b = [t(xa, 30, "2021", 15, SOFT, "middle", 600, M), t(xb, 30, "2026", 15, SOFT, "middle", 600, M)]
    b.append(line(xa, 44, xa, yb, color=LINE))
    b.append(line(xb, 44, xb, yb, color=LINE))
    for name, a, c in SENIORITY:
        col = RED if name == "Entry-level" else BLUE
        ya, yc = yb - a * ys, yb - c * ys
        b.append(f'<line x1="{xa}" y1="{ya}" x2="{xb}" y2="{yc}" stroke="{col}" stroke-width="3"/>')
        b.append(f'<circle cx="{xa}" cy="{ya}" r="6" fill="{col}"/><circle cx="{xb}" cy="{yc}" r="6" fill="{col}"/>')
        b.append(t(xa - 16, ya + 5, f"{name}  {a}%", 16, col, "end", 600, M))
        b.append(t(xb + 16, yc + 5, f"{c}%  {name}", 16, col, "start", 600, M))
    b.append(t(480, yb + 30, "share of job postings in the most AI-exposed occupations (US, postings that list a salary)", 13, FAINT, "middle"))
    return svg(yb + 44, "".join(b), "Entry-level share of postings fell from 29 to 10 percent")


def hbars(rows, unit_px=7.0, label_w=210, accent=(), fmt="{:.1f}%", fsize=15):
    rh, y0 = 34, 12
    b = []
    for i, (name, v) in enumerate(rows):
        y = y0 + i * rh
        hot = name in accent
        col = BLUE if hot else GREY
        b.append(t(label_w - 12, y + 16, name, fsize, FG, "end", 600 if hot else 400))
        b.append(f'<rect x="{label_w}" y="{y + 2}" width="{v * unit_px}" height="22" rx="3" fill="{col}" fill-opacity="{0.9 if hot else 0.75}"/>')
        b.append(t(label_w + v * unit_px + 8, y + 18, fmt.format(v), 14, BLUE if hot else SOFT, "start", 600, M))
    return svg(y0 + rh * len(rows) + 6, "".join(b), "bar chart")


def stacked(rows, colors, title):
    x0, w = 210, 700
    b = [t(x0 - 12, 30, title, 15, FG, "end", 600)]
    x = x0
    for (name, v), col in zip(rows, colors):
        ww = v / 100 * w
        b.append(f'<rect x="{x}" y="12" width="{ww}" height="28" fill="{col}" stroke="{BG}" stroke-width="2"/>')
        if ww > 70:
            b.append(t(x + 8, 31, f"{v:g}%", 13, BG, "start", 700, M))
        x += ww
    lx, ly = x0, 52          # legend wraps to a new row when the next item would pass the right edge
    for (name, v), col in zip(rows, colors):
        lab = f"{name} {v:g}%"
        wid = 26 + len(lab) * 7.2
        if lx + wid > 950:
            lx, ly = x0, ly + 22
        b.append(f'<rect x="{lx}" y="{ly}" width="12" height="12" rx="2" fill="{col}"/>')
        b.append(t(lx + 18, ly + 11, lab, 13, SOFT))
        lx += wid
    return svg(ly + 22, "".join(b), title)


def chart_trust():
    """Diverging bars about zero: trust to the right, distrust to the left."""
    zero, unit, y0 = 480, 7.0, 40
    b = [t(zero - 12, 22, "← distrust", 13, RED, "end", 600), t(zero + 12, 22, "trust →", 13, BLUE, "start", 600)]
    trust = [r for r in SO_TRUST if "distrust" not in r[0]]
    dist = [r for r in SO_TRUST if "distrust" in r[0]]
    # one stacked bar each side: strong part at the outer end
    xt = zero
    for name, v in sorted(trust, key=lambda r: r[0] != "Somewhat trust"):
        w = v * unit
        op = 0.55 if name.startswith("Somewhat") else 0.95
        b.append(f'<rect x="{xt}" y="{y0}" width="{w}" height="34" fill="{BLUE}" fill-opacity="{op}"/>')
        b.append(t(xt + w / 2, y0 + (58 if name.startswith("Somewhat") else 78), f"{name} {v}%", 12.5, BLUE, "middle"))
        xt += w
    xd = zero
    for name, v in sorted(dist, key=lambda r: r[0] != "Somewhat distrust"):
        w = v * unit
        op = 0.55 if name.startswith("Somewhat") else 0.95
        b.append(f'<rect x="{xd - w}" y="{y0}" width="{w}" height="34" fill="{RED}" fill-opacity="{op}"/>')
        b.append(t(xd - w / 2, y0 + (58 if name.startswith("Somewhat") else 78), f"{name} {v}%", 12.5, RED, "middle"))
        xd -= w
    tsum = round(sum(v for _, v in trust), 1)
    dsum = round(sum(v for _, v in dist), 1)
    b.append(t(xt + 10, y0 + 23, f"{tsum}%", 16, BLUE, "start", 700, M))
    b.append(t(xd - 10, y0 + 23, f"{dsum}%", 16, RED, "end", 700, M))
    b.append(line(zero, y0 - 6, zero, y0 + 40, color=FG))
    return svg(y0 + 92, "".join(b), "More developers distrust than trust the accuracy of AI output")


def diagram_ai_tools():
    """AI built into the analyst's tools, each vendor's own warning, and the check that follows."""
    b = [arrow_defs("at")]
    w, gap, x0 = 290, 25, 15
    for i, (name, vendor, does, warn, _src) in enumerate(AI_TOOLS):
        x = x0 + i * (w + gap)
        b.append(tinted(x, 10, w, 190, BLUE, 1.25))
        b.append(t(x + w / 2, 38, name, 15, FG, "middle", 700))
        b.append(t(x + w / 2, 57, vendor, 12, FAINT, "middle"))
        for k, ln in enumerate(does):
            b.append(t(x + w / 2, 84 + k * 18, ln, 13, SOFT, "middle"))
        b.append(line(x + 20, 140, x + w - 20, 140, color=LINE))
        for k, ln in enumerate(warn):
            b.append(t(x + w / 2, 162 + k * 17, ln, 12.5, AMBER, "middle", 600))
        b.append(line(x + w / 2, 202, x + w / 2, 236, "at"))
    b.append(tinted(15, 240, 930, 74, GREEN))
    b.append(t(480, 268, "You check the query before anyone sees the number", 15, GREEN, "middle", 700))
    b.append(t(480, 292, "does a JOIN multiply rows (L4) · does NOT IN meet a NULL (L5) · do totals pass a data test (L11)", 13, FG, "middle", 400, M))
    return svg(326, "".join(b), "AI inside analyst tools, each with a vendor warning to check its output")


def chart_modes():
    """Anthropic: augmented vs automated share of conversations, two points in time."""
    rows = [("Jan 2025", 56, 41), ("Nov 2025", 52, 45)]
    x0, unit = 150, 7.4
    b = []
    for i, (when, aug, auto) in enumerate(rows):
        y = 18 + i * 52
        b.append(t(x0 - 14, y + 22, when, 14, FG, "end", 600, M))
        b.append(f'<rect x="{x0}" y="{y}" width="{aug * unit}" height="32" fill="{BLUE}" fill-opacity="0.8"/>')
        b.append(t(x0 + 10, y + 21, f"augmented {aug}%", 13, BG, "start", 700))
        b.append(f'<rect x="{x0 + aug * unit}" y="{y}" width="{auto * unit}" height="32" fill="{GREY}"/>')
        b.append(t(x0 + aug * unit + 10, y + 21, f"automated {auto}%", 13, FG, "start", 600))
    b.append(t(x0, 132, "rest: neither mode", 12, FAINT))
    return svg(142, "".join(b), "Augmented use of Claude is more common than automated use")


def role_card(role):
    """One role's top-15 skills, one colour."""
    name, _src, n_posts, asof, _edu, skills = role
    b = [t(0, 20, name, 17, FG, "start", 700, M), t(0, 40, f"{n_posts:,} postings, 90 days to {asof}" + (" (small sample)" if n_posts < 100 else ""), 12.5, SOFT)]
    for i, (sk, _cnt, sh) in enumerate(skills):
        y = 54 + i * 22
        b.append(t(160, y + 14, sk, 13, FG, "end"))
        b.append(f'<rect x="170" y="{y + 2}" width="{sh * 2.5}" height="16" rx="2" fill="{BLUE}" fill-opacity="0.75"/>')
        b.append(t(176 + sh * 2.5, y + 14, f"{sh}%", 12, SOFT, "start", 400, M))
    return svg(54 + 15 * 22 + 4, "".join(b), f"Skills named in {name} postings").replace('viewBox="0 0 960', 'viewBox="0 0 460', 1)


def chart_course_topics():
    """Heatmap: the course's own topics x all roles."""
    x0, cw, rh, y0 = 226, 66, 30, 64
    heads = {"Data analyst": ("Data", "analyst"), "BI analyst": ("BI", "analyst"), "Analytics engineer": ("Analytics", "eng."),
             "Data engineer": ("Data", "eng."), "Data architect": ("Data", "architect"), "Database administrator": ("DB", "admin"),
             "AI data engineer": ("AI data", "eng."), "AI engineer": ("AI", "eng."), "Machine learning engineer": ("ML", "eng."),
             "MLOps engineer": ("MLOps", "eng."), "Data scientist": ("Data", "scientist")}
    b = []
    for k, r in enumerate(DATA_ROLES + AI_ROLES):
        for m, w in enumerate(heads[r]):
            b.append(t(x0 + k * cw + cw / 2, 24 + m * 16, w, 12.5, SOFT, "middle", 600))
    for i, (topic, lec) in enumerate(COURSE_TOPICS):
        y = y0 + i * rh
        b.append(t(0, y + 18, topic, 14, FG, "start", 600))
        b.append(t(x0 - 8, y + 18, "" if topic in ("SQL", "PostgreSQL") else lectures_text(lec), 11, FAINT, "end", 400, M))
        if topic in ("SQL", "PostgreSQL"):
            b.append(t(x0 - 8, y + 18, "L2\u2013L7, L10\u201311", 11, FAINT, "end", 400, M))
        for k, r in enumerate(DATA_ROLES + AI_ROLES):
            v, x = share(r, topic), x0 + k * cw
            if v is None:
                b.append(t(x + cw / 2, y + 18, "\u00b7", 13, GREY, "middle"))
            else:
                b.append(f'<rect x="{x + 2}" y="{y}" width="{cw - 4}" height="{rh - 4}" rx="3" fill="{BLUE}" fill-opacity="{0.10 + v / 100 * 0.6:.2f}"/>')
                b.append(t(x + cw / 2, y + 18, f"{v}%", 12, FG, "middle", 600, M))
    h = y0 + rh * len(COURSE_TOPICS) + 14
    b.append(t(0, h, "% = share of the role's postings naming the topic.  Brighter = more.  Dot = not in that role's top 15.", 12.5, FAINT))
    return svg(h + 10, "".join(b), "How often each role's postings name this course's topics")


def lectures_text(xs):
    """[2, 3, 4, 5, 7, 10, 'FP'] -> 'L2–L5, L7, L10, FP' (runs of 3+ consecutive lectures become a range)."""
    nums = sorted(x for x in xs if x != "FP")
    parts, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        parts += [f"L{nums[i]}–L{nums[j]}"] if j - i >= 2 else [f"L{n}" for n in nums[i:j + 1]]
        i = j + 1
    return ", ".join(parts + (["FP"] if "FP" in xs else [])) or "—"


# ---------------------------------------------------------------- diagrams
def diagram_roles():
    """Top: the chain from Lecture 11. Bottom: who works where, definitions quoted from BLS / dbt Labs."""
    b = [arrow_defs("ra")]
    b.append(t(20, 20, "The chain from Lecture 11", 12.5, FAINT))
    chain = [(20, "sources", "PostgreSQL, MongoDB, files"), (210, "ingest", "a pipeline or a tool"),
             (400, "store", "warehouse, lake, lakehouse"), (590, "transform", "SQL; dbt"),
             (780, "use", "BI tools, notebooks, ML")]
    for x, name, sub in chain:
        b.append(f'<rect x="{x}" y="34" width="160" height="62" rx="8" fill="{SURF2}" stroke="{LINE}" stroke-width="1.25"/>')
        b.append(t(x + 80, 60, name, 15, FG, "middle", 600, M))
        b.append(t(x + 80, 81, sub, 11.5, SOFT, "middle"))
    for x in (180, 370, 560, 750):
        b.append(line(x, 65, x + 28, 65, "ra"))
    # (x, name, quote lines, source, colour, x of the chain link it works on)
    roles = [
        (20, "Database administrator", ["\u201censure databases", "run efficiently\u201d"], "BLS", PURPLE, 100),
        (210, "Data engineer", ["\u201cbuild systems to collect", "and process data\u201d"], "dbt Labs", AMBER, 290),
        (400, "Analytics engineer", ["\u201cprovide clean", "data sets to users\u201d"], "dbt Labs", SKY, 670),
        (590, "Data analyst", ["\u201ctransform raw data", "into business insights\u201d"], "dbt Labs", BLUE, 840),
        (780, "Data scientist", ["\u201cextract meaningful", "insights from data\u201d"], "BLS", GREEN, 880),
    ]
    ys = 150
    for i, (x, name, quote, src, col, ax) in enumerate(roles):
        b.append(tinted(x, ys, 160, 98, col))
        b.append(t(x + 80, ys + 24, name, 13.5, FG, "middle", 700))
        b.append(t(x + 80, ys + 48, quote[0], 12.5, SOFT, "middle"))
        b.append(t(x + 80, ys + 65, quote[1], 12.5, SOFT, "middle"))
        b.append(t(x + 80, ys + 83, "— " + src, 11.5, FAINT, "middle"))
        lev = 112 + 7 * i
        b.append(f'<path d="M{x + 80} {ys - 2} V{lev} H{ax} V{98}" fill="none" stroke="{col}" stroke-width="1.25" stroke-dasharray="4 4"/>')
    b.append(t(480, 276, "Dashed line = the link of the chain the role works on.", 12.5, FAINT, "middle"))
    return svg(290, "".join(b), "Five data roles along the chain from sources to use")


def diagram_modules():
    """Eight possible continuations, each tied to the lectures it builds on."""
    b, w, h, gx, gy = [], 466, 142, 28, 16
    b.append(tinted(0, 2, 960, 44, GREEN))
    b.append(t(480, 30, "This course: SQL \u00b7 modeling \u00b7 performance \u00b7 files and Python \u00b7 MongoDB \u00b7 transactions \u00b7 warehouse and lakehouse", 14, FG, "middle", 600))
    for i, (name, builds, covers, demand, _src, _d) in enumerate(MODULES):
        x, y = (i % 2) * (w + gx), 66 + (i // 2) * (h + gy)
        b.append(tinted(x, y, w, h, BLUE, 1.25))
        b.append(t(x + 18, y + 28, f"{i + 1}. {name}", 16, BLUE, "start", 700))
        b.append(t(x + 18, y + 49, "builds on " + builds, 12, FAINT, "start", 400, M))
        for k, ln in enumerate(covers):
            b.append(t(x + 18, y + 73 + k * 18, ln, 13.5, FG))
        txt = " \u00b7 ".join(f"{sk} {share(r, sk)}% ({r.replace('Database administrator', 'DBA').lower().replace('dba', 'DBA').replace('ai ', 'AI ')})" for sk, r in demand)
        b.append(t(x + 18, y + 126, txt or "not in the top 15 of any role here", 12, AMBER if txt else FAINT, "start", 600 if txt else 400))
    H = 66 + 4 * (h + gy)
    b.append(t(480, H + 6, "Yellow = share of that role's job postings naming the skill.", 12.5, FAINT, "middle"))
    return svg(H + 16, "".join(b), "Eight topics that can continue this course")


def diagram_rag():
    """RAG steps under AWS's own headings, and the databases from this course that can hold the vectors."""
    b = [arrow_defs("rg")]
    steps = [("Create external data", ["documents and tables", "become embeddings"]), ("Retrieve information", ["find the pieces most", "similar to the question"]),
             ("Augment the prompt", ["question + the", "pieces found"]), ("LLM answers", ["from your data, not", "only its training"])]
    w, g = 210, 40
    for i, (n, ls) in enumerate(steps):
        x = i * (w + g)
        b.append(tinted(x, 10, w, 92, PURPLE))
        b.append(t(x + w / 2, 38, n, 15, FG, "middle", 700))
        for k, ln in enumerate(ls):
            b.append(t(x + w / 2, 62 + k * 18, ln, 13, SOFT, "middle"))
        if i < 3:
            b.append(line(x + w + 2, 56, x + w + g - 2, 56, "rg"))
    b.append(t(0, 150, "Where the vectors can live: the databases of this course", 14, FG, "start", 700))
    for i, (n, l1, l2) in enumerate([("PostgreSQL + pgvector", "\u201cStore your vectors with", "the rest of your data\u201d"),
                                     ("MongoDB Vector Search", "indexes vectors \u201calongside", "your other MongoDB data\u201d"),
                                     ("DuckDB + vss", "vector similarity search;", "an \u201cexperimental extension\u201d")]):
        x = i * 330
        b.append(tinted(x, 166, 300, 84, BLUE, 1.25))
        b.append(t(x + 150, 192, n, 15, FG, "middle", 700))
        b.append(t(x + 150, 215, l1, 13, SOFT, "middle"))
        b.append(t(x + 150, 233, l2, 13, SOFT, "middle"))
    b.append(t(480, 280, "The data work: load, clean, test, and \u201cupdate external data\u201d when the source changes, as in Lectures 8 and 11.", 13, AMBER, "middle", 600))
    return svg(292, "".join(b), "Retrieval-augmented generation and the databases that can store its vectors")


def diagram_interview():
    stages = [
        ("Recruiter screen", [], SOFT),
        ("Hiring manager", ["screen"], SOFT),
        ("Technical screen", ["\u201coften a timed SQL", "challenge\u201d: joins,", "window functions,", "CTEs"], BLUE),
        ("Business case", ["round"], SOFT),
        ("Take-home case", ["dataset \u2192 analysis", "\u2192 recommendations;", "4–7 days, then a", "45–60 min talk"], GREEN),
        ("Behavioral", ["& cultural fit"], SOFT),
    ]
    b = [arrow_defs("iv")]
    w, gap, x0 = 140, 20, 10
    for i, (name, lines_, col) in enumerate(stages):
        x = x0 + i * (w + gap)
        hot = col != SOFT
        b.append(tinted(x, 16, w, 170, col if hot else LINE, 1.5 if hot else 1.25))
        b.append(t(x + w / 2, 42, f"{i + 1}", 13, col if hot else FAINT, "middle", 700, M))
        b.append(t(x + w / 2, 64, name, 13.5, FG, "middle", 700))
        for k, ln in enumerate(lines_):
            b.append(t(x + w / 2, 90 + k * 18, ln, 12, SOFT, "middle"))
        if i < len(stages) - 1:
            b.append(line(x + w + 1, 100, x + w + gap - 1, 100, "iv"))
    b.append(t(480, 212, "Stages and SQL topics: Aced guide.  Take-home details: Penn Career Services.  Companies vary.", 12.5, FAINT, "middle"))
    return svg(224, "".join(b), "Data analyst interview stages")


def kpis(items):
    cells = "".join(
        f'<div class="kpi"><div class="kv" style="color:{c}">{escape(v)}</div><div class="kl">{escape(l)}</div><div class="ks">{s}</div></div>'
        for v, l, c, s in items)
    return f'<div class="kpis">{cells}</div>'


def fig(svg_html, title, src):
    cap = f'<figcaption class="ft">{title}</figcaption>' if title else ""
    return f'<figure>{cap}{svg_html}<div class="src">Source: {src}</div></figure>'


# ---------------------------------------------------------------- page
def build():
    sky = kpis([
        ("76.0%", "of data-analyst job postings name SQL", BLUE, cite("skillenai")),
        ("+35%", "projected change in US data-scientist jobs from 2025 to 2035", GREEN, cite("bls-ds")),
        ("29% → 10%", "entry-level share of postings in the most AI-exposed US jobs, 2021 → 2026", RED, cite("indeed")),
        ("71%", "of data professionals worry about wrong AI output reaching stakeholders", AMBER, cite("dbt-2026")),
    ])
    armenia = kpis([
        ("41,431", "IT specialists in Armenia, 2025 (41,541 in 2024)", BLUE, cite("arka")),
        ("12,026", "IT companies, 2025 (8,396 in 2024)", SOFT, cite("arka")),
        ("5.79M AMD", "median yearly pay of a data analyst in Armenia (aggregator estimate)", GREEN, cite("talentup")),
    ])
    trust = round(sum(v for n, v in SO_TRUST if "distrust" not in n), 1)
    ai_kpis = kpis([
        ("84%", "of Stack Overflow survey respondents use or plan to use AI tools (76% in 2024)", BLUE, cite("so-press")),
        ("80%", "of data practitioners use AI in their work", SKY, cite("dbt-2025")),
        (f"{trust}%", "of survey respondents trust the accuracy of AI output (highly + somewhat)", RED, cite("so-ai")),
        ("+28%", "higher advertised pay in postings that ask for AI skills", GREEN, cite("lightcast")),
    ])
    role_html = lambda names: '<div class="cards">' + "".join(
        fig(role_card(ROLE[n]), "", cite(ROLE[n][1]) + (f" \u00b7 BLS: typically needs {ROLE[n][4][0]} {cite(ROLE[n][4][1])}" if ROLE[n][4] else ""))
        for n in names) + "</div>"
    sources_html = "".join(
        f'<li id="src-{k}"><a href="{u}">{escape(full)}</a><br><span class="small">{escape(what)} · <span class="url">{escape(u)}</span></span></li>'
        for k, (_s, full, u, what) in SOURCES.items())

    sections = f"""
<header>
  <div class="eyebrow">-- career report · 18 December 2026</div>
  <h1>The data job market: where SQL takes you</h1>
  <p class="lead">For students finishing <em>Introduction to Databases &amp; SQL</em>. SQL is the skill data-analyst job postings
  name most often (76.0%) {cite("skillenai")}. US jobs that analyse data are projected to grow {cite("bls-ds")}. In the US jobs most
  exposed to AI, postings have shifted from entry-level to senior {cite("indeed")}. And 84% of Stack Overflow's developer-survey respondents use or plan to
  use AI tools {cite("so-press")}, while fewer than a third trust its accuracy {cite("so-ai")}.</p>
  <p class="note">Every number links to the page it comes from; all pages were opened on 18–19 Dec 2026. Course facts link to
  the course files. Where no source states something, the report does not say it. A longer version with more detail:
  <a href="data-job-market-2026.md">data-job-market-2026.md</a>.</p>
  {sky}
  <details class="gloss" open><summary>Abbreviations used in this report</summary>
  <table>{"".join(f"<tr><td><b>{escape(a)}</b></td><td>{escape(d)}</td></tr>" for a, d in GLOSSARY)}</table>
  </details>
</header>

<section>
  <div class="eyebrow">-- 1 · the market</div>
  <h2>Jobs that analyse data grow; database administration and programming do not</h2>
  <p class="what"><b>How to read "2025–35":</b> the US Bureau of Labor Statistics (BLS) projects how many people each occupation will
  employ in 2035, compared with 2025. "+35%" means 35% more data-scientist jobs in 2035 than in 2025. It is a forecast, for the United States only.</p>
  {fig(chart_growth(), "US Bureau of Labor Statistics, Occupational Outlook Handbook", cite("bls-ds", "bls-or", "bls-db", "bls-mr", "bls-cp"))}
  <p>Why administrators are flat: BLS says "fewer of these workers are expected to be needed as many companies operate in the cloud,
  allowing fewer administrators to serve more companies at the same time." Architects grow "in response to the growing need to provide
  quality data infrastructure" {cite("bls-db")}.</p>
</section>

<section>
  <div class="eyebrow">-- 2 · the catch</div>
  <h2>Entry-level postings are shrinking</h2>
  {fig(chart_slope(), "Seniority mix of US postings, most AI-exposed occupations", cite("indeed"))}
  <ul class="tight">
    <li>Indeed's caveat: the data covers only postings that list an annual salary, which "skew considerably more senior" {cite("indeed")}.</li>
    <li>Across all US jobs, entry-level postings "have fallen about 35% since early 2023"; Revelio adds that this "alone does not establish AI as the cause" {cite("revelio")}.</li>
    <li>Employers in NACE's spring 2026 survey (185 respondents) say "more than one-third of entry-level jobs require AI skills", nearly triple the share in fall 2025 {cite("nace")}.</li>
  </ul>
</section>

<section>
  <div class="eyebrow">-- 3 · the roles</div>
  <h2>Five data roles along one chain, from source systems to use</h2>
  {fig(diagram_roles(), "Who works where", "chain: " + local("lectures/lecture_11/lecture-11-notes.md", "Lecture 11 notes") + "; role definitions quoted from " + cite("bls-db", "dbt-roles", "bls-ds"))}
</section>

<section>
  <div class="eyebrow">-- 4 · the skills</div>
  <h2>SQL first, then Python, then a BI tool</h2>
  {fig(hbars(SKILLS, unit_px=8.6, accent=("SQL",)), "Share of 3,591 data-analyst postings that name each skill (90 days to 17 Dec 2026; the page's full list)", cite("skillenai"))}
  {fig(hbars(DBS, unit_px=10.5, label_w=230, accent=("PostgreSQL",)), "Databases used by Stack Overflow survey respondents, 2025", cite("so") + " · in the same survey SQL is used by 58.6% of respondents and Python by 57.9%.")}
  {fig(stacked(EXPERIENCE, [GREEN, SKY, BLUE, GREY], "Experience asked") + stacked(DEGREE, [BLUE, PURPLE, RED, GREEN], "Degree asked"), "855 US data-analyst postings on Indeed", cite("365"))}
  <p>Studies count differently: SQL appears in 76.0% of postings in {cite("skillenai")} and in 52.9% in {cite("365")}. Both put it first.</p>
</section>

<section>
  <div class="eyebrow">-- 5 · this course in job postings</div>
  <h2>SQL appears in the top 15 skills of all eleven roles, from 13% to 92% of postings</h2>
  {fig(chart_course_topics(), "This course's topics in the job postings of eleven data and AI roles", cite(*ROLE_KEYS) + "; lectures: " + local("lectures/", "lectures/"))}
</section>

<section>
  <div class="eyebrow">-- 6 · AI at work</div>
  <h2>Almost everyone uses AI; fewer than a third trust its answers</h2>
  {ai_kpis}
  <h3>6.1 How often developers use AI</h3>
  {fig(stacked(SO_USE, [BLUE, SKY, PURPLE, AMBER, GREY], "All respondents"), "Stack Overflow Developer Survey 2025: “Do you currently use AI tools in your development process?” (all respondents; 33,662 answered)", cite("so-ai"))}
  <p>84% use or plan to use AI tools, up from 76% in 2024. AI agents are rarer: 31% use them, 17% plan to and 38% do not plan to {cite("so-press")}.
  Among data practitioners, 80% use AI in their work; they use it to "reduce drudgery and generate code", to "improve code quality and
  efficiency" and to "connect BI tools to data using text-to-SQL" {cite("dbt-2025")}.</p>

  <h3>6.2 Trust is the problem</h3>
  {fig(chart_trust(), "Stack Overflow 2025: “How much do you trust the accuracy of the output from AI tools as part of your development workflow?” (33,244 answered)", cite("so-ai") + " · the four answers add up to 78.4%; the page does not say what the other 21.6% answered.")}
  <p>Distrust rose from 31% in 2024 to 46%, and 45% say debugging AI-generated code takes more time {cite("so-press")}.
  In data teams, 71% fear wrong AI output reaching stakeholders, but only 24% prioritise AI for testing:</p>
  {fig(hbars(DBT_AI, unit_px=4.4, label_w=440, accent=("Wrong AI output reaching stakeholders is a top concern",), fmt="{:.0f}%", fsize=13.5), "Share of 363 data practitioners and leaders, dbt Labs 2026 report", cite("dbt-2026") + " · trust as a priority rose from 66% a year earlier.")}

  <h3>6.3 AI is already inside the analyst's tools</h3>
  {fig(diagram_ai_tools(), "AI built into BI and warehouse tools, and each vendor's own note", cite("ms-copilot", "gcp-gemini", "snow-cortex") + "; checks: " + local("lectures/lecture_4/lecture-04-notes.md", "L4") + " " + local("lectures/lecture_5/lecture-05-notes.md", "L5") + " " + local("lectures/lecture_11/lecture-11-notes.md", "L11"))}
  <p>Google's own documentation says Gemini "can generate output that seems plausible but is factually incorrect" {cite("gcp-gemini")}.
  That is why the checks this course drilled matter more, not less, when AI writes the first draft.</p>

  <h3>6.4 People mostly work with AI rather than hand tasks over</h3>
  {fig(chart_modes(), "Share of Claude.ai conversations by mode, Anthropic Economic Index", cite("anthropic"))}
  <p>Anthropic's definitions: <b>automation</b> "encompasses interaction patterns focused on task completion"; <b>augmentation</b>
  "focuses on collaborative interaction patterns": learning, iterating on a task, or asking for feedback on your own work {cite("anthropic")}.</p>

  <h3>6.5 What employers pay and ask for</h3>
  <p>Job postings that include AI skills advertise 28% higher pay, nearly $18,000 a year, across 1.3 billion postings; 51% of postings
  asking for AI skills are outside IT {cite("lightcast")}. More than a third of entry-level jobs now require AI skills {cite("nace")}.
  Use AI, and be the person who can tell when it is wrong.</p>
</section>

<section>
  <div class="eyebrow">-- 7 · continuing this course</div>
  <h2>Eight topics that can follow Lecture 11</h2>
  <p>Only topics that grow out of databases and data pipelines. The selection and the links to lectures are this report's proposal;
  the percentages are from job postings.</p>
  {fig(diagram_modules(), "What can be taught next", "shares " + cite("sk-ae", "sk-de", "sk-dba", "sk-arch", "sk-aie") + "; tools " + cite("dbt-sl", "airflow", "iceberg", "spark", "debezium", "kafka"))}
  <h3>Data engineering for AI</h3>
  <p>An AI assistant that answers from a company's own data needs that data loaded, cleaned, searchable and up to date.
  The common pattern is RAG, retrieval-augmented generation {cite("aws-rag")}:</p>
  {fig(diagram_rag(), "How RAG works, and where a database fits", cite("aws-rag", "pgvector", "mongo-vs", "duck-vss"))}
  <ul class="tight">
    <li><b>Exact or fast:</b> pgvector searches exactly by default; an index gives approximate search, "which trades some recall for speed" {cite("pgvector")}. It is Lecture 7's index question again, except that here the index can change the answer.</li>
    <li><b>AI that queries tables:</b> MCP is "an open-source standard for connecting AI applications to external systems", databases included {cite("mcp")}. Views and permissions (Lecture 10) decide what it may read.</li>
    <li><b>Two different jobs:</b> AI <em>data</em> engineer postings name SQL in {share("AI data engineer", "SQL")}% of cases {cite("sk-ade")} (only 44 postings, so a rough figure); AI engineer postings in {share("AI engineer", "SQL")}%, with RAG at {share("AI engineer", "RAG")}% {cite("sk-aie")}.</li>
  </ul>
</section>

<section>
  <div class="eyebrow">-- 8 · directions</div>
  <h2>What to learn to become a … : eleven directions</h2>
  <p>The 15 skills each role's job postings name most, from the most asked down.</p>
  <h3>Data roles</h3>
  {role_html(DATA_ROLES)}
  <h3>AI roles</h3>
  {role_html(AI_ROLES)}
</section>

<section>
  <div class="eyebrow">-- 9 · getting the job</div>
  <h2>Six interview stages; SQL is tested in the third</h2>
  {fig(diagram_interview(), "Typical data analyst interview", cite("aced", "upenn"))}
  <h3>SQL topics the technical screen tests, and the lecture for each</h3>
  <table>
    <tr><th>Topic named in the interview guide {cite("aced")}</th><th>In this course</th></tr>
    <tr><td>Joins</td><td>{local("lectures/lecture_4/lecture-04-notes.md", "Lecture 4")}</td></tr>
    <tr><td>Subqueries, CTEs</td><td>{local("lectures/lecture_5/lecture-05-notes.md", "Lecture 5")}</td></tr>
    <tr><td>Window functions (RANK, LEAD, LAG)</td><td>{local("lectures/lecture_6/lecture-06-notes.md", "Lecture 6")}</td></tr>
    <tr><td>Performance optimization and readability</td><td>{local("lectures/lecture_7/lecture-07-notes.md", "Lecture 7")}</td></tr>
    <tr><td>Take-home case: a dataset, analysis, recommendations {cite("upenn")}</td><td>{local("final-project/task.md", "Final project")}</td></tr>
  </table>
  <h3>Before the first interview</h3>
  <ul class="tight">
    <li>Get seen: GitHub projects and a personal site; check your résumé and portfolio; prefer warm outreach to cold applications; expect AI-based assessments {cite("analythical")}.</li>
    <li>The final project is built for this: its brief asks that an employer understand the repository "within two minutes" ({local("final-project/task.md", "final-project/task.md")}).</li>
  </ul>
</section>

<section>
  <div class="eyebrow">-- 10 · armenia</div>
  <h2>Armenia: 43% more IT companies in a year, the same number of IT staff</h2>
  {armenia}
  <p>The salary figure comes from one salary site; its junior and senior ranges are behind a login {cite("talentup")}.
  No verified source on Armenian data-analyst demand was found.</p>
</section>

<section class="sources">
  <div class="eyebrow">-- sources</div>
  <h2>Sources</h2>
  <p class="small">All opened and read on 18–19 Dec 2026. Left out because they could not be verified: the World Economic Forum's
  Future of Jobs 2025 rankings and PwC's 2025 AI Jobs Barometer (both sites refused automated reading), a Greenhouse job-search statistic (no primary page found), and a Stack Overflow "almost right" figure (not in the page text).</p>
  <ol>{sources_html}</ol>
</section>
"""
    css = f"""
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600;700&family=JetBrains+Mono:wght@400;600;700&display=swap');
:root{{ --bg:{BG}; --surf:{SURF}; --line:{LINE}; --fg:{FG}; --soft:{SOFT}; --faint:{FAINT}; }}
*{{ box-sizing:border-box; }}
body{{ margin:0; background:var(--bg); color:var(--fg); font-family:{S}; font-variant-ligatures:none; line-height:1.55; }}
main{{ max-width:1040px; margin:0 auto; padding:48px 32px 80px; }}
.eyebrow{{ font-family:{M}; color:{GREEN}; font-size:14px; letter-spacing:.02em; margin-bottom:6px; }}
h1{{ font-family:{M}; font-size:36px; margin:0 0 12px; }}
h2{{ font-family:{M}; font-size:23px; margin:0 0 16px; }}
h3{{ font-family:{M}; font-size:17px; margin:28px 0 10px; }}
.lead{{ font-size:18px; color:var(--soft); max-width:880px; }}
.lead em{{ color:var(--fg); }}
.note{{ font-size:14px; color:var(--faint); max-width:880px; }}
.what{{ background:var(--surf); border-left:3px solid {AMBER}; padding:10px 14px; border-radius:4px; }}
section{{ margin-top:56px; padding-top:28px; border-top:1px solid var(--line); }}
figure{{ margin:0 0 18px; background:var(--surf); border:1px solid var(--line); border-radius:12px; padding:18px 20px 12px; }}
figure svg{{ width:100%; height:auto; display:block; }}
.ft{{ font-size:14px; color:var(--soft); margin-bottom:10px; font-weight:600; }}
.src{{ font-size:12.5px; color:var(--faint); margin-top:8px; }}
a{{ color:{BLUE}; }} a.ref{{ text-decoration:none; font-size:.85em; white-space:nowrap; border-bottom:1px dotted {BLUE}; }}
p{{ max-width:880px; }} p, li{{ font-size:16px; }}
ul.tight li{{ margin-bottom:8px; color:var(--soft); }}
.kpis{{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:14px; margin:22px 0 8px; }}
.kpi{{ background:var(--surf); border:1px solid var(--line); border-radius:12px; padding:16px 18px; }}
.kv{{ font-family:{M}; font-size:30px; font-weight:700; }}
.kl{{ color:var(--soft); font-size:14.5px; margin-top:4px; }}
.ks{{ font-size:12px; margin-top:6px; }}
table{{ border-collapse:collapse; width:100%; max-width:880px; font-size:15px; }}
th,td{{ text-align:left; padding:9px 12px; border-bottom:1px solid var(--line); }}
th{{ color:var(--soft); font-weight:600; }}
.sources li{{ font-size:14.5px; margin-bottom:10px; }} .small{{ font-size:13px; color:var(--faint); }}
.url{{ font-family:{M}; font-size:11.5px; word-break:break-all; }}
.cards{{ display:grid; grid-template-columns:repeat(auto-fit,minmax(420px,1fr)); gap:16px; }} .cards figure{{ margin:0; }}
.gloss{{ margin-top:18px; background:var(--surf); border:1px solid var(--line); border-radius:12px; padding:12px 18px; }}
.gloss summary{{ cursor:pointer; font-family:{M}; color:{AMBER}; font-size:15px; }}
.gloss td{{ font-size:14px; padding:6px 10px; }} .gloss td:first-child{{ font-family:{M}; color:{AMBER}; white-space:nowrap; }}
"""
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>The data job market: where SQL takes you (Dec 2026)</title><style>{css}</style></head>
<body><main>{sections}</main></body></html>"""
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT} ({len(html):,} bytes)")


# ---------------------------------------------------------------- markdown version (more detail)
MD_OUT = HERE / "data-job-market-2026.md"
FIG_DIR = HERE / "figures"

# Skillenai posting counts behind the shares (same page, same 90 days)
SKILL_COUNTS = {"SQL": 2729, "Python": 2015, "Power BI": 1324, "Tableau": 1228, "Data visualization": 1117, "R": 709,
                "Excel": 705, "Dashboards": 667, "Data modeling": 661, "Data analysis": 538, "Looker": 529,
                "Snowflake": 456, "dbt": 442, "ETL": 390, "Machine learning": 388}


def save_fig(name, svg_html):
    """Write a figure as its own .svg with the dark card behind it, so it reads in any Markdown viewer."""
    FIG_DIR.mkdir(exist_ok=True)
    body = svg_html.replace(">", f'><rect x="-20" y="-20" width="1000" height="2000" fill="{SURF}"/>', 1)
    (FIG_DIR / f"{name}.svg").write_text(body, encoding="utf-8")
    return f"figures/{name}.svg"


def mcite(*keys):
    return " ".join(f"[{SOURCES[k][0]} [{ORDER.index(k) + 1}]]({SOURCES[k][2]})" for k in keys)


def mlocal(path, label):
    return f"[{label}](../{path})"


def a_role(name):
    """'Analytics engineer' -> 'an analytics engineer'; keeps 'BI' capitalised."""
    n = name if name[:2] in ("BI", "AI", "ML") else name.lower()
    return ("an " if n[0].lower() in "aeiou" or n.startswith("ML") else "a ") + n


def build_md():
    for old in FIG_DIR.glob("*.svg"):
        old.unlink()          # every figure is written again below
    f = {
        "growth": save_fig("01-growth", chart_growth()),
        "slope": save_fig("02-entry-level", chart_slope()),
        "roles": save_fig("03-roles", diagram_roles()),
        "skills": save_fig("04-skills", hbars(SKILLS, unit_px=8.6, accent=("SQL",))),
        "dbs": save_fig("05-databases", hbars(DBS, unit_px=10.5, label_w=230, accent=("PostgreSQL",))),
        "map": save_fig("06-course-topics", chart_course_topics()),
        "use": save_fig("07-ai-use", stacked(SO_USE, [BLUE, SKY, PURPLE, AMBER, GREY], "All respondents")),
        "trust": save_fig("08-ai-trust", chart_trust()),
        "dbt": save_fig("09-ai-data-teams", hbars(DBT_AI, unit_px=4.4, label_w=440, accent=("Wrong AI output reaching stakeholders is a top concern",), fmt="{:.0f}%", fsize=13.5)),
        "tools": save_fig("10-ai-tools", diagram_ai_tools()),
        "modes": save_fig("11-ai-modes", chart_modes()),
        "next": save_fig("12-continue-the-course", diagram_modules()),
        "rag": save_fig("14-data-engineering-for-ai", diagram_rag()),
        "interview": save_fig("13-interview", diagram_interview()),
    }
    for i, r in enumerate(ROLE[n] for n in DATA_ROLES + AI_ROLES):
        f["role-" + r[0]] = save_fig(f"{15 + i:02d}-direction-{r[0].lower().replace(' ', '-')}", role_card(r))
    trust = round(sum(v for n, v in SO_TRUST if "distrust" not in n), 1)
    distrust = round(sum(v for n, v in SO_TRUST if "distrust" in n), 1)
    L = lambda n: mlocal(f"lectures/lecture_{n}/lecture-{n:02d}-notes.md", f"Lecture {n}")
    md = []
    a = md.append
    a("# The data job market: where SQL takes you\n")
    a("*Detailed version · 18 December 2026 · for students finishing **Introduction to Databases & SQL***\n")
    a("The short, visual version is [data-job-market-2026.html](data-job-market-2026.html). This file holds the same figures "
      "plus the numbers behind them, the definitions, and every caveat the sources state.\n")
    a("> **How this report is sourced.** Every number and every claim about the market links to a page that was opened and read on "
      "18–19 Dec 2026; the number in brackets points to the [Sources](#sources) list. Facts about this course link to the course's own files. "
      "Where no source states something, the report does not say it.\n")

    a("## Contents\n")
    for i, s_ in enumerate(["Abbreviations", "1. The market", "2. Entry-level jobs", "3. The roles", "4. The skills employers ask for",
                            "5. This course in job postings", "6. AI at work", "7. Continuing this course", "8. Directions: what to learn to become a …",
                            "9. Getting the job", "10. Armenia", "11. What this report cannot tell you", "Sources"]):
        anchor = s_.lower().replace(".", "").replace(":", "").replace("…", "").replace(" ", "-").rstrip("-")
        a(f"- [{s_}](#{anchor})")
    a("")

    a("## Abbreviations\n")
    a("| Term | Meaning |\n|---|---|")
    for t_, d in GLOSSARY:
        a(f"| **{t_}** | {d} |")
    a("\n**L7** next to a topic means it is taught in Lecture 7; **FP** is the final project "
      f"({mlocal('final-project/task.md', 'final-project/task.md')}).\n")

    # 1
    a("## 1. The market\n")
    a("**Finding:** US jobs that analyse data are projected to grow; database administration and plain programming are not.\n")
    a("**How to read \"2025–35\".** The US Bureau of Labor Statistics (BLS) publishes the *Occupational Outlook Handbook*. For each "
      "occupation it projects how many people will be employed in 2035 compared with 2025. \"+35%\" for data scientists means 35% more "
      "data-scientist jobs in 2035 than in 2025. It is a forecast, and it covers the United States only. \"Openings per year\" counts "
      "jobs that open each year on average, including people who leave or retire.\n")
    a(f"![Projected change in US jobs 2025–35]({f['growth']})\n")
    a("| Occupation | Change 2025–35 | Median pay, May 2025 | Openings per year | Jobs in 2025 | Source |\n|---|---:|---:|---:|---:|---|")
    keys = ["bls-ds", "bls-or", "bls-db", "bls-mr", "bls-db", "bls-cp"]
    for (name, g, pay, op, jobs), k in zip(BLS, keys):
        a(f"| {name} | {g:+d}% | ${pay:,} | {op} | {jobs} | {mcite(k)} |")
    a("\n\\* 7,300 openings a year for database administrators and architects together; BLS does not split them.\n")
    a(f"**Why administrators are flat and architects grow.** BLS: demand for database administrators \"may be limited as fewer of these "
      f"workers are expected to be needed as many companies operate in the cloud, allowing fewer administrators to serve more companies "
      f"at the same time.\" Architect employment \"is projected to grow in response to the growing need to provide quality data "
      f"infrastructure\" {mcite('bls-db')}.\n")

    # 2
    a("## 2. Entry-level jobs\n")
    a("**Finding:** in the US jobs most exposed to AI, entry-level postings fell from 29% to 10% of all postings between 2021 and 2026.\n")
    a(f"![Entry-level vs senior share of postings]({f['slope']})\n")
    a("| What | Figure | Scope and caveat | Source |\n|---|---|---|---|")
    a(f"| Entry-level share of postings, most AI-exposed occupations | 29% (2021) → 10% (2026) | US; only postings that list an annual salary, which \"skew considerably more senior\"; in the least-exposed occupations the shift was \"around a third as large\" | {mcite('indeed')} |")
    a(f"| Senior share, same occupations | 22% → 47% | same | {mcite('indeed')} |")
    a(f"| All US entry-level postings | down about 35% since early 2023 | Revelio: the decline \"alone does not establish AI as the cause\" | {mcite('revelio')} |")
    a(f"| Entry-level jobs that require AI skills | more than one-third; nearly triple fall 2025 | NACE spring 2026 survey, 185 employers, 12 Feb – 17 Mar 2026 | {mcite('nace')} |")
    a("")

    # 3
    a("## 3. The roles\n")
    a(f"**Finding:** five data jobs sit along one chain, from the systems where data is born to the people who use it. The chain is the one "
      f"Lecture 11 draws ({mlocal('lectures/lecture_11/lecture-11-notes.md', 'Lecture 11 notes')}).\n")
    a(f"![Five data roles along the chain]({f['roles']})\n")
    a("| Role | Definition, as the source puts it | Source | Works on |\n|---|---|---|---|")
    a(f"| Database administrator | \"ensure databases run efficiently\" | {mcite('bls-db')} | sources (the database itself) |")
    a(f"| Data engineer | \"build systems to collect and process data\" | {mcite('dbt-roles')} | ingest |")
    a(f"| Analytics engineer | \"provide clean data sets to users\"; \"focus on cleaning, transforming, testing, deploying, and documenting data\" | {mcite('dbt-roles')} | transform |")
    a(f"| Data analyst | \"transform raw data into business insights\" | {mcite('dbt-roles')} | use |")
    a(f"| Data scientist | \"use analytical tools and techniques to extract meaningful insights from data\" | {mcite('bls-ds')} | use |")
    a("")

    # 4
    a("## 4. The skills employers ask for\n")
    a(f"**Finding:** SQL is the skill data-analyst postings name most often, in {SKILLS[0][1]}% of them. Python is second, then the BI tools.\n")
    a(f"![Skills named in data-analyst postings]({f['skills']})\n")
    a(f"Data: {mcite('skillenai')} indexed 3,591 \"Data Analyst\" postings over the 90 days to 17 Dec 2026. The table is the page's full list.\n")
    a("| # | Skill | Postings naming it | Share |\n|---:|---|---:|---:|")
    for i, (n, v) in enumerate(SKILLS, 1):
        a(f"| {i} | {n} | {SKILL_COUNTS[n]:,} | {v}% |")
    a(f"\n**Studies count differently.** A smaller study of 855 US Indeed postings found SQL in 52.9% of them {mcite('365')}. "
      "Both studies put SQL first.\n")
    a("### Databases in use\n")
    a(f"![Databases used, Stack Overflow 2025]({f['dbs']})\n")
    a(f"Among Stack Overflow's 2025 respondents, PostgreSQL, the database of this course, is the most used; SQL is the most used "
      f"language (58.6%), ahead of Python (57.9%) {mcite('so')}.\n")
    a("### Experience and degree asked\n")
    a(f"From the same 855 US postings {mcite('365')}:\n")
    a("| Experience asked | Share |\n|---|---:|")
    for n, v in EXPERIENCE:
        a(f"| {n} | {v}% |")
    a("\n| Degree asked | Share |\n|---|---:|")
    for n, v in DEGREE:
        a(f"| {n} | {v}% |")
    a("\n\"Other / unclear\" is what remains of 100% after the three shares the study states.\n")

    # 5
    a("## 5. This course in job postings\n")
    sq = [share(r, "SQL") for r in DATA_ROLES + AI_ROLES]
    a(f"**Finding:** SQL is in the top 15 skills of all {len(sq)} roles, from {min(sq)}% to {max(sq)}% of postings.\n")
    a(f"![This course's topics across roles]({f['map']})\n")
    a("| Topic | Taught in | Roles with it in their top 15 |\n|---|---|---|")
    for n, lec in COURSE_TOPICS:
        got = sorted(((r, share(r, n)) for r in DATA_ROLES + AI_ROLES if share(r, n)), key=lambda x: -x[1])
        a(f"| {n} | {lectures_text(lec)} | {'; '.join(f'{r} {v}%' for r, v in got)} |")
    a(f"\nSources: {mcite(*ROLE_KEYS)}; lectures read from the {mlocal('lectures/', 'lecture notes')}.\n")

    # 6
    a("## 6. AI at work\n")
    a(f"**Finding:** 84% of Stack Overflow's 2025 developer-survey respondents use or plan to use AI tools, but only {trust}% trust the accuracy of its output.\n")
    a("### 6.1 How often developers use AI\n")
    a(f"![How often developers use AI]({f['use']})\n")
    a("| Stack Overflow 2025: \"Do you currently use AI tools in your development process?\" | Share |\n|---|---:|")
    for n, v in SO_USE:
        a(f"| {n} | {v}% |")
    a(f"\nAll respondents; 33,662 answered this question (68.7% of respondents). Professional developers alone: daily 50.6%, weekly 17.4%, "
      f"monthly or infrequently 12.8%, plan to 4.6%, not planning 14.7%. Source: {mcite('so-ai')}.\n")
    a(f"- 84% use or plan to use AI tools, up from 76% in 2024 {mcite('so-press')}.")
    a(f"- AI agents: 31% use them, 17% plan to, 38% do not plan to {mcite('so-press')}.")
    a(f"- Data practitioners: \"80% of data practitioners are using AI in some way as part of their workflows\". Uses named: "
      f"\"Better define requirements\"; \"Improve code quality and efficiency\"; \"Connect BI tools to data using text-to-SQL "
      f"capabilities\"; the primary use is \"to reduce drudgery and generate code\" {mcite('dbt-2025')}.\n")
    a("### 6.2 Trust\n")
    a(f"![Trust in AI accuracy]({f['trust']})\n")
    a("| \"How much do you trust the accuracy of the output from AI tools as part of your development workflow?\" | Share |\n|---|---:|")
    for n, v in SO_TRUST:
        a(f"| {n} | {v}% |")
    a(f"\nTrust: {trust}%; distrust: {distrust}%. 33,244 answered; the four answers add up to 78.4%, and the page does not say what the other 21.6% answered {mcite('so-ai')}. "
      f"Distrust was 31% in 2024; 45% say debugging AI-generated code is time-consuming {mcite('so-press')}.\n")
    a(f"![Data teams and AI]({f['dbt']})\n")
    a(f"dbt Labs' 2026 survey of 363 data practitioners and leaders {mcite('dbt-2026')}:\n")
    a("| Statement | Share |\n|---|---:|")
    for n, v in DBT_AI:
        a(f"| {n} | {v}% |")
    a("\nTrust in data as an organisational priority rose from 66% to 83% in a year. The gap between 72% (AI for coding) and 24% "
      "(AI for testing) is the point: teams use AI to write more than to check.\n")
    a("### 6.3 AI inside the analyst's tools\n")
    a(f"![AI inside analyst tools]({f['tools']})\n")
    a("| Tool | What the vendor says it does | What the vendor says to watch | Source |\n|---|---|---|---|")
    a(f"| Copilot in Power BI (Microsoft) | writes DAX queries, explains queries and DAX topics; you can \"Run the DAX query before you keep it\" | \"DAX functions added recently may not be known to the Copilot, and explanations may be incorrect\" | {mcite('ms-copilot')} |")
    a(f"| Gemini in BigQuery (Google) | generates SQL from natural language, explains queries, fixes SQL errors | \"can generate output that seems plausible but is factually incorrect. We recommend that you validate all output\" | {mcite('gcp-gemini')} |")
    a(f"| Cortex Analyst (Snowflake) | \"helps you create applications capable of reliably answering business questions based on your structured data\" | \"uses Semantic Views to understand your data and generate accurate SQL queries\" | {mcite('snow-cortex')} |")
    a(f"\nThe checks this course drilled work on any query, whoever wrote it: does a JOIN multiply rows ({L(4)}), does NOT IN meet a "
      f"NULL ({L(5)}), do the totals pass a data test ({L(11)}).\n")
    a("### 6.4 Working with AI vs handing tasks over\n")
    a(f"![Augmented vs automated use]({f['modes']})\n")
    a(f"Anthropic classifies Claude.ai conversations into two modes {mcite('anthropic')}:\n")
    a("- **Automation** \"encompasses interaction patterns focused on task completion\": *directive* (\"Users give Claude a task and it "
      "completes it with minimal back-and-forth\") and *feedback loops*.")
    a("- **Augmentation** \"focuses on collaborative interaction patterns\": *learning* (\"Users ask Claude for information or explanations\"), "
      "*task iteration*, and *validation* (\"Users ask Claude for feedback on their work\").\n")
    a("In November 2025, \"the share of conversations classified as augmented jumped 5pp to 52% and the share deemed automated fell 4pp to 45%\". "
      "The data: about 1 million Claude.ai conversations from 13–20 November 2025. Computer and mathematical tasks are \"a third of "
      "conversations on Claude.ai\".\n")
    a("### 6.5 What employers pay and ask for\n")
    a(f"- Postings that include AI skills advertise 28% higher pay, \"nearly $18,000 more per year\", across \"over 1.3 billion job postings\"; "
      f"\"51% of job postings requiring AI skills are outside IT and computer science occupations\" (2024) {mcite('lightcast')}. "
      "This compares postings; it does not show that learning AI raises any one person's pay.")
    a(f"- \"More than one-third of entry-level jobs require AI skills\", nearly triple the share in fall 2025 {mcite('nace')}.\n")

    # 7
    a("## 7. Continuing this course\n")
    a("Topics that can be taught after Lecture 11. Only those that grow out of databases and data pipelines are here. The selection, the order "
      "and the links to lectures are this report's proposal; the shares are from job postings.\n")
    a(f"![Eight topics that can continue this course]({f['next']})\n")
    a("| # | Topic | Builds on | Covers | In job postings | In the words of its makers |\n|---:|---|---|---|---|---|")
    for i, (name, builds, covers, demand, src, d) in enumerate(MODULES, 1):
        dem = "; ".join(f"{sk} {share(r, sk)}% ({r}) {mcite(ROLE[r][1])}" for sk, r in demand) or "not in the top 15 of any role here"
        a(f"| {i} | **{name}** | {builds} | {' '.join(covers)} | {dem} | {d + ' ' + mcite(*src) if src else '—'} |")
    a("")
    a("### Data engineering for AI\n")
    a("An AI assistant that answers from a company's own data needs that data loaded, cleaned, searchable and up to date. "
      f"The common pattern is RAG, retrieval-augmented generation {mcite('aws-rag')}.\n")
    a(f"![How RAG works and where a database fits]({f['rag']})\n")
    a("| Step (AWS's heading) | What happens | Data skills it uses |\n|---|---|---|")
    a("| Create external data | a model \"converts data into numerical representations and stores it in a vector database\" | extract, clean, load (L8, L11) |")
    a("| Retrieve relevant information | the question is compared with the stored vectors | querying and indexes (L3, L7) |")
    a("| Augment the LLM prompt | the pieces found are added to the question | choosing and joining the right rows (L4) |")
    a("| Update external data | the stored data is refreshed when the source changes | pipelines, freshness, data tests (L8, L11) |\n")
    a("**The three databases of this course can all store vectors:**\n")
    a(f"- **PostgreSQL** with pgvector: \"Store your vectors with the rest of your data\" {mcite('pgvector')}")
    a(f"- **MongoDB** Vector Search: search and index \"your vector data alongside your other MongoDB data\" {mcite('mongo-vs')}")
    a(f"- **DuckDB** with vss: \"an experimental extension\" that speeds up vector similarity search {mcite('duck-vss')}\n")
    a(f"**Exact or fast.** pgvector \"performs exact nearest neighbor search, which provides perfect recall\"; an index gives approximate search, "
      f"\"which trades some recall for speed\" {mcite('pgvector')}. In {L(7)} an index changed only the speed; here it can change the answer.\n")
    a(f"**AI that queries tables.** MCP is \"an open-source standard for connecting AI applications to external systems\", including databases "
      f"{mcite('mcp')}. Views and permissions ({L(10)}) decide what it may read, and one definition per metric (the dbt Semantic Layer aims at "
      f"\"consistent self-service access to these metrics\" {mcite('dbt-sl')}) keeps its answers consistent.\n")
    a(f"**Two different jobs.** AI *data* engineer postings name SQL in {share('AI data engineer', 'SQL')}% of cases {mcite('sk-ade')}, but there are only "
      f"44 of them, so treat it as a rough figure. AI engineer postings name SQL in {share('AI engineer', 'SQL')}% and RAG in "
      f"{share('AI engineer', 'RAG')}% {mcite('sk-aie')}.\n")

    # 8 directions
    a("## 8. Directions: what to learn to become a …\n")
    a("The 15 skills that each role's job postings name most, with the number of postings naming each and their share of the role's postings. "
      "Skillenai counts postings from \"across the open web\" over 90 days; it does not say how it detects a skill in the text.\n")
    for title, names in (("Data roles", DATA_ROLES), ("AI roles", AI_ROLES)):
        a(f"### {title}\n")
        a("| Role | Postings | Five most-named skills | Source |\n|---|---:|---|---|")
        for n in names:
            r = ROLE[n]
            a(f"| {n} | {r[2]:,} | {', '.join(f'{k} {v}%' for k, _, v in r[5][:5])} | {mcite(r[1])} |")
        a("")
        for n in names:
            name, src, n_posts, asof, edu, skills = ROLE[n]
            a(f"#### Become {a_role(name)}\n")
            a(f'<img src="{f["role-" + name]}" width="460" alt="Skills in {name} postings">\n')
            a(f"{n_posts:,} postings in the 90 days to {asof} {mcite(src)}." + (" A small sample: read the shares as rough." if n_posts < 100 else "")
              + (f" BLS: {a_role(name)} typically needs {edu[0]} {mcite(edu[1])}." if edu else ""))
            a("\n| # | Skill | Postings | Share |\n|---:|---|---:|---:|")
            for i, (sk, cnt, sh) in enumerate(skills, 1):
                a(f"| {i} | {sk} | {cnt:,} | {sh}% |")
            a("")

    # 8
    a("## 9. Getting the job\n")
    a(f"![Interview stages]({f['interview']})\n")
    a(f"Stages, in the order the {mcite('aced')} guide lists them:\n")
    a("1. **Recruiter screen**\n2. **Hiring manager screen**\n3. **Technical screen**: \"often a timed SQL challenge\" where you "
      "\"must demonstrate mastery of joins, window functions, and CTEs\"\n4. **Business case round**\n"
      f"5. **Take-home case study**: \"a take-home assignment where you're given a business problem (usually with a dataset) and asked to "
      f"analyze it, draw conclusions, and present recommendations to a panel\"; 4 to 7 days, then a 45–60 minute presentation to a panel of "
      f"2 to 4 people {mcite('upenn')}\n6. **Behavioral & cultural fit**\n")
    a("Companies vary; these are one guide's typical stages.\n")
    a("### SQL topics the technical screen tests, and the lecture for each\n")
    a(f"| Topic named in the guide {mcite('aced')} | In this course |\n|---|---|")
    a(f"| Joins | {L(4)} |\n| Subqueries, CTEs | {L(5)} |\n| Window functions (RANK, LEAD, LAG) | {L(6)} |"
      f"\n| Performance optimization and readability | {L(7)} |\n| Take-home case with a dataset {mcite('upenn')} | {mlocal('final-project/task.md', 'Final project')} |\n")
    a("### Before the first interview\n")
    a(f"- Advice from {mcite('analythical')}: get visible (GitHub projects, a personal site), check your résumé and portfolio, prefer warm "
      "outreach to cold applications, and expect AI-based assessments.")
    a(f"- The final project is built to be shown: its brief asks that an employer understand the repository \"within two minutes\" "
      f"({mlocal('final-project/task.md', 'final-project/task.md')}).\n")

    # 9
    a("## 10. Armenia\n")
    a("| Measure | 2024 | 2025 | Source |\n|---|---:|---:|---|")
    a(f"| IT companies | 8,396 | 12,026 | {mcite('arka')} |")
    a(f"| IT specialists employed | 41,541 | 41,431 | {mcite('arka')} |")
    a(f"| Median yearly pay, data analyst | — | 5,790,600 AMD | {mcite('talentup')} |")
    a("\nCompanies rose 43% in a year while staff numbers stayed flat (ARKA, Minister of High-Tech Industry's 2025 results). The pay figure "
      "is one salary site's estimate; its junior and senior ranges are behind a login. No verified source on Armenian data-analyst demand was found.\n")

    # 10
    a("## 11. What this report cannot tell you\n")
    a("- Most market data here is from the **United States**; Armenia has only the two sources in section 10.")
    a("- **No source tracks junior data-analyst hiring on its own.** The entry-level figures cover AI-exposed occupations or all jobs.")
    a("- **Studies differ** in method: SQL is in 76.0% of postings in one study and 52.9% in another.")
    a("- **Left out because they could not be verified:** World Economic Forum *Future of Jobs 2025* rankings and PwC's *2025 AI Jobs Barometer* "
      "(both sites refused automated reading); a Greenhouse job-search statistic (no primary page found); a Stack Overflow "
      "\"almost right, but not quite\" figure (not in the page text that was read).\n")

    a("## Sources\n")
    a("All opened and read on 18–19 Dec 2026.\n")
    for i, (k, (_s, full, u, what)) in enumerate(SOURCES.items(), 1):
        a(f"{i}. [{full}]({u}) — {what}.  \n   `{u}`")
    a("")
    MD_OUT.write_text("\n".join(md), encoding="utf-8")
    print(f"wrote {MD_OUT} and {len(f)} figures in {FIG_DIR}")


if __name__ == "__main__":
    build()
    build_md()
