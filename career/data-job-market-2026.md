# The data job market: where SQL takes you

*Detailed version · 18 December 2026 · for students finishing **Introduction to Databases & SQL***

The short, visual version is [data-job-market-2026.html](data-job-market-2026.html). This file holds the same figures plus the numbers behind them, the definitions, and every caveat the sources state.

> **How this report is sourced.** Every number and every claim about the market links to a page that was opened and read on 18–19 Dec 2026; the number in brackets points to the [Sources](#sources) list. Facts about this course link to the course's own files. Where no source states something, the report does not say it.

## Contents

- [Abbreviations](#abbreviations)
- [1. The market](#1-the-market)
- [2. Entry-level jobs](#2-entry-level-jobs)
- [3. The roles](#3-the-roles)
- [4. The skills employers ask for](#4-the-skills-employers-ask-for)
- [5. This course in job postings](#5-this-course-in-job-postings)
- [6. AI at work](#6-ai-at-work)
- [7. Continuing this course](#7-continuing-this-course)
- [8. Directions: what to learn to become a …](#8-directions-what-to-learn-to-become-a)
- [9. Getting the job](#9-getting-the-job)
- [10. Armenia](#10-armenia)
- [11. What this report cannot tell you](#11-what-this-report-cannot-tell-you)
- [Sources](#sources)

## Abbreviations

| Term | Meaning |
|---|---|
| **L2 … L11** | Lecture 2 … Lecture 11 of this course (L7 = Lecture 7: performance, indexes) |
| **FP** | Final project of this course: MongoDB → DuckDB warehouse → tested SQL answers |
| **BLS** | US Bureau of Labor Statistics, the US government's job-statistics office |
| **2025–35** | BLS projection period: change in number of jobs from 2025 to 2035 |
| **DBA** | Database administrator: keeps a database running, fast and safe |
| **BI** | Business intelligence: dashboards and reports (Power BI, Tableau, Looker) |
| **ETL / ELT** | Extract, transform, load: moving data from sources into a warehouse (Lectures 8, 11) |
| **dbt** | A tool that runs SQL transformations as files, in order, with tests (Lecture 11) |
| **CTE** | Common table expression, a WITH … query (Lecture 5) |
| **DAX** | The formula and query language of Power BI |
| **AI agent** | An AI tool that carries out multi-step tasks itself, not only answers |
| **LLM** | Large language model, the kind of AI behind chat assistants |
| **Embedding** | A numerical representation of data (a list of numbers), so that similar meanings can be found |
| **Vector database** | A database that stores embeddings and finds the most similar ones |
| **RAG** | Retrieval-augmented generation: find relevant data first, then give it to the LLM with the question |
| **MCP** | Model Context Protocol, an open standard for connecting AI applications to data and tools |
| **CDC** | Change data capture: recording every change in a database as it happens |
| **MLOps** | Running machine-learning models in production |
| **Entry-level** | A job for people with little or no work experience |

**L7** next to a topic means it is taught in Lecture 7; **FP** is the final project ([final-project/task.md](../final-project/task.md)).

## 1. The market

**Finding:** US jobs that analyse data are projected to grow; database administration and plain programming are not.

**How to read "2025–35".** The US Bureau of Labor Statistics (BLS) publishes the *Occupational Outlook Handbook*. For each occupation it projects how many people will be employed in 2035 compared with 2025. "+35%" for data scientists means 35% more data-scientist jobs in 2035 than in 2025. It is a forecast, and it covers the United States only. "Openings per year" counts jobs that open each year on average, including people who leave or retire.

![Projected change in US jobs 2025–35](figures/01-growth.svg)

| Occupation | Change 2025–35 | Median pay, May 2025 | Openings per year | Jobs in 2025 | Source |
|---|---:|---:|---:|---:|---|
| Data scientists | +35% | $120,230 | 24,800 | 275,600 | [BLS [1]](https://www.bls.gov/ooh/math/data-scientists.htm) |
| Operations research analysts | +12% | $88,940 | 7,500 | 113,100 | [BLS [2]](https://www.bls.gov/ooh/math/operations-research-analysts.htm) |
| Database architects | +9% | $139,500 | 7,300* | 69,500 | [BLS [3]](https://www.bls.gov/ooh/computer-and-information-technology/database-administrators.htm) |
| Market research analysts | +7% | $78,760 | 82,000 | 952,700 | [BLS [4]](https://www.bls.gov/ooh/business-and-financial/market-research-analysts.htm) |
| Database administrators | +0% | $104,620 | 7,300* | 75,000 | [BLS [3]](https://www.bls.gov/ooh/computer-and-information-technology/database-administrators.htm) |
| Computer programmers | -7% | $100,390 | 4,400 | 110,800 | [BLS [5]](https://www.bls.gov/ooh/computer-and-information-technology/computer-programmers.htm) |

\* 7,300 openings a year for database administrators and architects together; BLS does not split them.

**Why administrators are flat and architects grow.** BLS: demand for database administrators "may be limited as fewer of these workers are expected to be needed as many companies operate in the cloud, allowing fewer administrators to serve more companies at the same time." Architect employment "is projected to grow in response to the growing need to provide quality data infrastructure" [BLS [3]](https://www.bls.gov/ooh/computer-and-information-technology/database-administrators.htm).

## 2. Entry-level jobs

**Finding:** in the US jobs most exposed to AI, entry-level postings fell from 29% to 10% of all postings between 2021 and 2026.

![Entry-level vs senior share of postings](figures/02-entry-level.svg)

| What | Figure | Scope and caveat | Source |
|---|---|---|---|
| Entry-level share of postings, most AI-exposed occupations | 29% (2021) → 10% (2026) | US; only postings that list an annual salary, which "skew considerably more senior"; in the least-exposed occupations the shift was "around a third as large" | [Indeed Hiring Lab [6]](https://hiringlab.indeed.com/2026/09/17/ai-exposure-isnt-squeezing-advertised-pay-in-the-us-its-boosting-it/) |
| Senior share, same occupations | 22% → 47% | same | [Indeed Hiring Lab [6]](https://hiringlab.indeed.com/2026/09/17/ai-exposure-isnt-squeezing-advertised-pay-in-the-us-its-boosting-it/) |
| All US entry-level postings | down about 35% since early 2023 | Revelio: the decline "alone does not establish AI as the cause" | [Revelio Labs [7]](https://www.reveliolabs.com/blog/fast-company-entry-level-hiring) |
| Entry-level jobs that require AI skills | more than one-third; nearly triple fall 2025 | NACE spring 2026 survey, 185 employers, 12 Feb – 17 Mar 2026 | [NACE [8]](https://naceweb.org/job-market/trends-and-predictions/demand-for-ai-skills-in-entry-level-jobs-nearly-triples-since-fall-2025) |

## 3. The roles

**Finding:** five data jobs sit along one chain, from the systems where data is born to the people who use it. The chain is the one Lecture 11 draws ([Lecture 11 notes](../lectures/lecture_11/lecture-11-notes.md)).

![Five data roles along the chain](figures/03-roles.svg)

| Role | Definition, as the source puts it | Source | Works on |
|---|---|---|---|
| Database administrator | "ensure databases run efficiently" | [BLS [3]](https://www.bls.gov/ooh/computer-and-information-technology/database-administrators.htm) | sources (the database itself) |
| Data engineer | "build systems to collect and process data" | [dbt Labs [12]](https://www.getdbt.com/blog/analytics-engineer-vs-data-analyst-vs-data-engineer) | ingest |
| Analytics engineer | "provide clean data sets to users"; "focus on cleaning, transforming, testing, deploying, and documenting data" | [dbt Labs [12]](https://www.getdbt.com/blog/analytics-engineer-vs-data-analyst-vs-data-engineer) | transform |
| Data analyst | "transform raw data into business insights" | [dbt Labs [12]](https://www.getdbt.com/blog/analytics-engineer-vs-data-analyst-vs-data-engineer) | use |
| Data scientist | "use analytical tools and techniques to extract meaningful insights from data" | [BLS [1]](https://www.bls.gov/ooh/math/data-scientists.htm) | use |

## 4. The skills employers ask for

**Finding:** SQL is the skill data-analyst postings name most often, in 76.0% of them. Python is second, then the BI tools.

![Skills named in data-analyst postings](figures/04-skills.svg)

Data: [Skillenai [9]](https://skillenai.com/data/role/data-analyst) indexed 3,591 "Data Analyst" postings over the 90 days to 17 Dec 2026. The table is the page's full list.

| # | Skill | Postings naming it | Share |
|---:|---|---:|---:|
| 1 | SQL | 2,729 | 76.0% |
| 2 | Python | 2,015 | 56.1% |
| 3 | Power BI | 1,324 | 36.9% |
| 4 | Tableau | 1,228 | 34.2% |
| 5 | Data visualization | 1,117 | 31.1% |
| 6 | R | 709 | 19.7% |
| 7 | Excel | 705 | 19.6% |
| 8 | Dashboards | 667 | 18.6% |
| 9 | Data modeling | 661 | 18.4% |
| 10 | Data analysis | 538 | 15.0% |
| 11 | Looker | 529 | 14.7% |
| 12 | Snowflake | 456 | 12.7% |
| 13 | dbt | 442 | 12.3% |
| 14 | ETL | 390 | 10.9% |
| 15 | Machine learning | 388 | 10.8% |

**Studies count differently.** A smaller study of 855 US Indeed postings found SQL in 52.9% of them [365 Data Science [10]](https://365datascience.com/career-advice/the-data-analyst-job-market/). Both studies put SQL first.

### Databases in use

![Databases used, Stack Overflow 2025](figures/05-databases.svg)

Among Stack Overflow's 2025 respondents, PostgreSQL, the database of this course, is the most used; SQL is the most used language (58.6%), ahead of Python (57.9%) [Stack Overflow [11]](https://survey.stackoverflow.co/2025/technology/).

### Experience and degree asked

From the same 855 US postings [365 Data Science [10]](https://365datascience.com/career-advice/the-data-analyst-job-market/):

| Experience asked | Share |
|---|---:|
| No experience stated | 84.9% |
| 0–2 years | 5.1% |
| 2–4 years | 6.4% |
| Other / unclear | 3.6% |

| Degree asked | Share |
|---|---:|
| Bachelor's | 45.0% |
| Master's | 34.0% |
| PhD | 2.0% |
| No degree stated | 18.4% |

"Other / unclear" is what remains of 100% after the three shares the study states.

## 5. This course in job postings

**Finding:** SQL is in the top 15 skills of all 11 roles, from 13.1% to 91.9% of postings.

![This course's topics across roles](figures/06-course-topics.svg)

| Topic | Taught in | Roles with it in their top 15 |
|---|---|---|
| SQL | L2–L7, L10, L11 | Analytics engineer 91.9%; Data analyst 76.0%; Data engineer 74.2%; BI analyst 71.9%; Data scientist 61.4%; AI data engineer 56.8%; Data architect 50.9%; Database administrator 33.0%; MLOps engineer 17.3%; AI engineer 16.1%; Machine learning engineer 13.1% |
| Python | L8, L9 | Data scientist 80.6%; MLOps engineer 79.6%; Machine learning engineer 75.9%; Data engineer 74.3%; AI data engineer 72.7%; AI engineer 70.4%; Analytics engineer 64.9%; Data analyst 56.1%; BI analyst 37.1%; Data architect 35.8%; Database administrator 25.1% |
| Data modeling | L2, L4, L11 | Analytics engineer 48.1%; Data architect 41.5%; Data engineer 29.9%; BI analyst 29.1%; Data analyst 18.4% |
| ETL | L8, L11 | Data engineer 41.3%; Data architect 30.8%; AI data engineer 27.3%; Analytics engineer 22.6%; BI analyst 16.0%; Data analyst 10.9% |
| ELT | L11 | Data engineer 26.1%; Data architect 23.3%; Analytics engineer 18.9%; AI data engineer 15.9% |
| Data pipelines | L8 | AI data engineer 29.5%; Data engineer 19.0% |
| Dimensional modeling | L4 | Analytics engineer 19.0% |
| Data warehouses | L11 | AI data engineer 13.6% |
| PostgreSQL | L2–L7, L10, L11 | Database administrator 38.0% |
| Performance tuning | L7 | Database administrator 30.5% |
| Git | FP | AI data engineer 27.3%; Analytics engineer 26.9%; Data engineer 18.3% |

Sources: [Skillenai [9]](https://skillenai.com/data/role/data-analyst) [Skillenai BI [27]](https://skillenai.com/data/role/business-intelligence-analyst) [Skillenai AE [28]](https://skillenai.com/data/role/analytics-engineer) [Skillenai DE [29]](https://skillenai.com/data/role/data-engineer) [Skillenai architect [32]](https://skillenai.com/data/role/data-architect) [Skillenai DBA [31]](https://skillenai.com/data/role/database-administrator) [Skillenai AI-DE [33]](https://skillenai.com/data/role/ai-data-engineer) [Skillenai AI [34]](https://skillenai.com/data/role/ai-engineer) [Skillenai ML [35]](https://skillenai.com/data/role/machine-learning-engineer) [Skillenai MLOps [36]](https://skillenai.com/data/role/mlops-engineer) [Skillenai DS [30]](https://skillenai.com/data/role/data-scientist); lectures read from the [lecture notes](../lectures/).

## 6. AI at work

**Finding:** 84% of Stack Overflow's 2025 developer-survey respondents use or plan to use AI tools, but only 32.7% trust the accuracy of its output.

### 6.1 How often developers use AI

![How often developers use AI](figures/07-ai-use.svg)

| Stack Overflow 2025: "Do you currently use AI tools in your development process?" | Share |
|---|---:|
| Yes, daily | 47.1% |
| Yes, weekly | 17.7% |
| Yes, monthly or infrequently | 13.7% |
| No, but I plan to soon | 5.3% |
| No, and I don't plan to | 16.2% |

All respondents; 33,662 answered this question (68.7% of respondents). Professional developers alone: daily 50.6%, weekly 17.4%, monthly or infrequently 12.8%, plan to 4.6%, not planning 14.7%. Source: [Stack Overflow AI [19]](https://survey.stackoverflow.co/2025/ai).

- 84% use or plan to use AI tools, up from 76% in 2024 [Stack Overflow press [20]](https://stackoverflow.co/company/press/archive/stack-overflow-2025-developer-survey/).
- AI agents: 31% use them, 17% plan to, 38% do not plan to [Stack Overflow press [20]](https://stackoverflow.co/company/press/archive/stack-overflow-2025-developer-survey/).
- Data practitioners: "80% of data practitioners are using AI in some way as part of their workflows". Uses named: "Better define requirements"; "Improve code quality and efficiency"; "Connect BI tools to data using text-to-SQL capabilities"; the primary use is "to reduce drudgery and generate code" [dbt Labs 2025 [21]](https://www.getdbt.com/blog/state-of-analytics-engineering-2025-summary).

### 6.2 Trust

![Trust in AI accuracy](figures/08-ai-trust.svg)

| "How much do you trust the accuracy of the output from AI tools as part of your development workflow?" | Share |
|---|---:|
| Highly trust | 3.1% |
| Somewhat trust | 29.6% |
| Somewhat distrust | 26.1% |
| Highly distrust | 19.6% |

Trust: 32.7%; distrust: 45.7%. 33,244 answered; the four answers add up to 78.4%, and the page does not say what the other 21.6% answered [Stack Overflow AI [19]](https://survey.stackoverflow.co/2025/ai). Distrust was 31% in 2024; 45% say debugging AI-generated code is time-consuming [Stack Overflow press [20]](https://stackoverflow.co/company/press/archive/stack-overflow-2025-developer-survey/).

![Data teams and AI](figures/09-ai-data-teams.svg)

dbt Labs' 2026 survey of 363 data practitioners and leaders [dbt Labs 2026 [13]](https://www.getdbt.com/blog/new-dbt-labs-report-finds-ai-driven-acceleration-is-outpacing-trust-and-governance):

| Statement | Share |
|---|---:|
| Trust in data is an organisational priority | 83% |
| Leaders push teams to be more productive with AI | 77% |
| Prioritise AI-assisted coding | 72% |
| Wrong AI output reaching stakeholders is a top concern | 71% |
| Prioritise AI-assisted pipeline management, incl. testing | 24% |

Trust in data as an organisational priority rose from 66% to 83% in a year. The gap between 72% (AI for coding) and 24% (AI for testing) is the point: teams use AI to write more than to check.

### 6.3 AI inside the analyst's tools

![AI inside analyst tools](figures/10-ai-tools.svg)

| Tool | What the vendor says it does | What the vendor says to watch | Source |
|---|---|---|---|
| Copilot in Power BI (Microsoft) | writes DAX queries, explains queries and DAX topics; you can "Run the DAX query before you keep it" | "DAX functions added recently may not be known to the Copilot, and explanations may be incorrect" | [Microsoft Learn [24]](https://learn.microsoft.com/en-us/power-bi/transform-model/dax-query-copilot-create) |
| Gemini in BigQuery (Google) | generates SQL from natural language, explains queries, fixes SQL errors | "can generate output that seems plausible but is factually incorrect. We recommend that you validate all output" | [Google Cloud [25]](https://docs.cloud.google.com/bigquery/docs/write-sql-gemini) |
| Cortex Analyst (Snowflake) | "helps you create applications capable of reliably answering business questions based on your structured data" | "uses Semantic Views to understand your data and generate accurate SQL queries" | [Snowflake docs [26]](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst) |

The checks this course drilled work on any query, whoever wrote it: does a JOIN multiply rows ([Lecture 4](../lectures/lecture_4/lecture-04-notes.md)), does NOT IN meet a NULL ([Lecture 5](../lectures/lecture_5/lecture-05-notes.md)), do the totals pass a data test ([Lecture 11](../lectures/lecture_11/lecture-11-notes.md)).

### 6.4 Working with AI vs handing tasks over

![Augmented vs automated use](figures/11-ai-modes.svg)

Anthropic classifies Claude.ai conversations into two modes [Anthropic [23]](https://www.anthropic.com/research/anthropic-economic-index-january-2026-report):

- **Automation** "encompasses interaction patterns focused on task completion": *directive* ("Users give Claude a task and it completes it with minimal back-and-forth") and *feedback loops*.
- **Augmentation** "focuses on collaborative interaction patterns": *learning* ("Users ask Claude for information or explanations"), *task iteration*, and *validation* ("Users ask Claude for feedback on their work").

In November 2025, "the share of conversations classified as augmented jumped 5pp to 52% and the share deemed automated fell 4pp to 45%". The data: about 1 million Claude.ai conversations from 13–20 November 2025. Computer and mathematical tasks are "a third of conversations on Claude.ai".

### 6.5 What employers pay and ask for

- Postings that include AI skills advertise 28% higher pay, "nearly $18,000 more per year", across "over 1.3 billion job postings"; "51% of job postings requiring AI skills are outside IT and computer science occupations" (2024) [Lightcast [22]](https://lightcast.io/resources/blog/beyond-the-buzz-press-release-2025-07-23). This compares postings; it does not show that learning AI raises any one person's pay.
- "More than one-third of entry-level jobs require AI skills", nearly triple the share in fall 2025 [NACE [8]](https://naceweb.org/job-market/trends-and-predictions/demand-for-ai-skills-in-entry-level-jobs-nearly-triples-since-fall-2025).

## 7. Continuing this course

Topics that can be taught after Lecture 11. Only those that grow out of databases and data pipelines are here. The selection, the order and the links to lectures are this report's proposal; the shares are from job postings.

![Eight topics that can continue this course](figures/12-continue-the-course.svg)

| # | Topic | Builds on | Covers | In job postings | In the words of its makers |
|---:|---|---|---|---|---|
| 1 | **Transformations as a project** | L10 views, L11 data tests | dbt models, tests and documentation; Git and CI/CD for SQL | dbt 69.0% (Analytics engineer) [Skillenai AE [28]](https://skillenai.com/data/role/analytics-engineer); CI/CD 34.1% (Data engineer) [Skillenai DE [29]](https://skillenai.com/data/role/data-engineer) | dbt runs SQL transformations inside a platform; its Semantic Layer lets teams “define metrics on top of existing models” [dbt docs [42]](https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-sl) |
| 2 | **Scheduling and monitoring** | L8 pipeline, L11 ELT | run a pipeline every day, retry it, know when it failed | Airflow 24.5% (Analytics engineer) [Skillenai AE [28]](https://skillenai.com/data/role/analytics-engineer); Airflow 22.6% (Data engineer) [Skillenai DE [29]](https://skillenai.com/data/role/data-engineer) | Airflow is “an open-source platform for developing, scheduling, and monitoring workflows” [Airflow [43]](https://airflow.apache.org/docs/apache-airflow/stable/index.html) |
| 3 | **Cloud warehouse and lakehouse** | L8 Parquet, L11 lakehouse | Snowflake, BigQuery, Databricks; open table formats such as Iceberg | Snowflake 39.8% (Analytics engineer) [Skillenai AE [28]](https://skillenai.com/data/role/analytics-engineer); Databricks 32.1% (Data engineer) [Skillenai DE [29]](https://skillenai.com/data/role/data-engineer) | Iceberg is “a high-performance format for huge analytic tables” [Iceberg [47]](https://iceberg.apache.org/) |
| 4 | **Processing at scale** | L7 partitions, L8 Parquet | Spark: the same GROUP BY and JOIN spread over many machines | Spark 21.6% (Data engineer) [Skillenai DE [29]](https://skillenai.com/data/role/data-engineer); PySpark 19.4% (Data engineer) [Skillenai DE [29]](https://skillenai.com/data/role/data-engineer) | Spark is “a unified analytics engine for large-scale data processing” [Spark [44]](https://spark.apache.org/docs/latest/) |
| 5 | **Changes and streams** | L10 transactions, L11 freshness | change data capture with Debezium; event streaming with Kafka | not in the top 15 of any role here | Debezium captures “changes in your databases”; event streaming captures “data in real-time from event sources like databases” [Debezium [45]](https://debezium.io/documentation/reference/stable/index.html) [Kafka [46]](https://kafka.apache.org/intro) |
| 6 | **Running a database** | L7 performance, L10 access | backup and recovery, high availability, tuning a live server | Disaster recovery 30.5% (Database administrator) [Skillenai DBA [31]](https://skillenai.com/data/role/database-administrator); Backup and recovery 26.8% (Database administrator) [Skillenai DBA [31]](https://skillenai.com/data/role/database-administrator) | — |
| 7 | **Governance and quality** | L10 permissions, L11 data tests | who owns and may use the data; lineage; data quality rules | Data governance 50.5% (Data architect) [Skillenai architect [32]](https://skillenai.com/data/role/data-architect); Data lineage 21.7% (Data architect) [Skillenai architect [32]](https://skillenai.com/data/role/data-architect) | — |
| 8 | **Data engineering for AI** | L2–L9 databases, L11 pipelines | embeddings and vector search, RAG, giving AI tools safe access to data | RAG 32.2% (AI engineer) [Skillenai AI [34]](https://skillenai.com/data/role/ai-engineer); Vector databases 16.6% (AI engineer) [Skillenai AI [34]](https://skillenai.com/data/role/ai-engineer) | RAG is “the process of optimizing the output of a large language model” with data from outside its training [AWS [37]](https://aws.amazon.com/what-is/retrieval-augmented-generation/) [pgvector [38]](https://github.com/pgvector/pgvector) [MCP [41]](https://modelcontextprotocol.io/introduction) |

### Data engineering for AI

An AI assistant that answers from a company's own data needs that data loaded, cleaned, searchable and up to date. The common pattern is RAG, retrieval-augmented generation [AWS [37]](https://aws.amazon.com/what-is/retrieval-augmented-generation/).

![How RAG works and where a database fits](figures/14-data-engineering-for-ai.svg)

| Step (AWS's heading) | What happens | Data skills it uses |
|---|---|---|
| Create external data | a model "converts data into numerical representations and stores it in a vector database" | extract, clean, load (L8, L11) |
| Retrieve relevant information | the question is compared with the stored vectors | querying and indexes (L3, L7) |
| Augment the LLM prompt | the pieces found are added to the question | choosing and joining the right rows (L4) |
| Update external data | the stored data is refreshed when the source changes | pipelines, freshness, data tests (L8, L11) |

**The three databases of this course can all store vectors:**

- **PostgreSQL** with pgvector: "Store your vectors with the rest of your data" [pgvector [38]](https://github.com/pgvector/pgvector)
- **MongoDB** Vector Search: search and index "your vector data alongside your other MongoDB data" [MongoDB docs [40]](https://www.mongodb.com/docs/atlas/atlas-vector-search/vector-search-overview/)
- **DuckDB** with vss: "an experimental extension" that speeds up vector similarity search [DuckDB docs [39]](https://duckdb.org/docs/2.0/core_extensions/vss.html)

**Exact or fast.** pgvector "performs exact nearest neighbor search, which provides perfect recall"; an index gives approximate search, "which trades some recall for speed" [pgvector [38]](https://github.com/pgvector/pgvector). In [Lecture 7](../lectures/lecture_7/lecture-07-notes.md) an index changed only the speed; here it can change the answer.

**AI that queries tables.** MCP is "an open-source standard for connecting AI applications to external systems", including databases [MCP [41]](https://modelcontextprotocol.io/introduction). Views and permissions ([Lecture 10](../lectures/lecture_10/lecture-10-notes.md)) decide what it may read, and one definition per metric (the dbt Semantic Layer aims at "consistent self-service access to these metrics" [dbt docs [42]](https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-sl)) keeps its answers consistent.

**Two different jobs.** AI *data* engineer postings name SQL in 56.8% of cases [Skillenai AI-DE [33]](https://skillenai.com/data/role/ai-data-engineer), but there are only 44 of them, so treat it as a rough figure. AI engineer postings name SQL in 16.1% and RAG in 32.2% [Skillenai AI [34]](https://skillenai.com/data/role/ai-engineer).

## 8. Directions: what to learn to become a …

The 15 skills that each role's job postings name most, with the number of postings naming each and their share of the role's postings. Skillenai counts postings from "across the open web" over 90 days; it does not say how it detects a skill in the text.

### Data roles

| Role | Postings | Five most-named skills | Source |
|---|---:|---|---|
| Data analyst | 3,591 | SQL 76.0%, Python 56.1%, Power BI 36.9%, Tableau 34.2%, Data visualization 31.1% | [Skillenai [9]](https://skillenai.com/data/role/data-analyst) |
| BI analyst | 388 | SQL 71.9%, Power BI 60.1%, Tableau 42.0%, Python 37.1%, Data visualization 36.6% | [Skillenai BI [27]](https://skillenai.com/data/role/business-intelligence-analyst) |
| Analytics engineer | 880 | SQL 91.9%, dbt 69.0%, Python 64.9%, Data modeling 48.1%, Snowflake 39.8% | [Skillenai AE [28]](https://skillenai.com/data/role/analytics-engineer) |
| Data engineer | 6,580 | Python 74.3%, SQL 74.2%, ETL 41.3%, CI/CD 34.1%, Databricks 32.1% | [Skillenai DE [29]](https://skillenai.com/data/role/data-engineer) |
| Data architect | 812 | SQL 50.9%, Data governance 50.5%, Data modeling 41.5%, Python 35.8%, Databricks 31.2% | [Skillenai architect [32]](https://skillenai.com/data/role/data-architect) |
| Database administrator | 645 | PostgreSQL 38.0%, SQL 33.0%, Disaster recovery 30.5%, Performance tuning 30.5%, Backup and recovery 26.8% | [Skillenai DBA [31]](https://skillenai.com/data/role/database-administrator) |

#### Become a data analyst

<img src="figures/15-direction-data-analyst.svg" width="460" alt="Skills in Data analyst postings">

3,591 postings in the 90 days to 17 Dec 2026 [Skillenai [9]](https://skillenai.com/data/role/data-analyst).

| # | Skill | Postings | Share |
|---:|---|---:|---:|
| 1 | SQL | 2,729 | 76.0% |
| 2 | Python | 2,015 | 56.1% |
| 3 | Power BI | 1,324 | 36.9% |
| 4 | Tableau | 1,228 | 34.2% |
| 5 | Data visualization | 1,117 | 31.1% |
| 6 | R | 709 | 19.7% |
| 7 | Excel | 705 | 19.6% |
| 8 | Dashboards | 667 | 18.6% |
| 9 | Data modeling | 661 | 18.4% |
| 10 | Data analysis | 538 | 15.0% |
| 11 | Looker | 529 | 14.7% |
| 12 | Snowflake | 456 | 12.7% |
| 13 | dbt | 442 | 12.3% |
| 14 | ETL | 390 | 10.9% |
| 15 | Machine learning | 388 | 10.8% |

#### Become a BI analyst

<img src="figures/16-direction-bi-analyst.svg" width="460" alt="Skills in BI analyst postings">

388 postings in the 90 days to 17 Dec 2026 [Skillenai BI [27]](https://skillenai.com/data/role/business-intelligence-analyst).

| # | Skill | Postings | Share |
|---:|---|---:|---:|
| 1 | SQL | 279 | 71.9% |
| 2 | Power BI | 233 | 60.1% |
| 3 | Tableau | 163 | 42.0% |
| 4 | Python | 144 | 37.1% |
| 5 | Data visualization | 142 | 36.6% |
| 6 | Data modeling | 113 | 29.1% |
| 7 | Excel | 99 | 25.5% |
| 8 | Business intelligence | 79 | 20.4% |
| 9 | DAX | 77 | 19.8% |
| 10 | Dashboards | 77 | 19.8% |
| 11 | ETL | 62 | 16.0% |
| 12 | Power Query | 52 | 13.4% |
| 13 | Data governance | 50 | 12.9% |
| 14 | Snowflake | 45 | 11.6% |
| 15 | R | 42 | 10.8% |

#### Become an analytics engineer

<img src="figures/17-direction-analytics-engineer.svg" width="460" alt="Skills in Analytics engineer postings">

880 postings in the 90 days to 17 Dec 2026 [Skillenai AE [28]](https://skillenai.com/data/role/analytics-engineer).

| # | Skill | Postings | Share |
|---:|---|---:|---:|
| 1 | SQL | 809 | 91.9% |
| 2 | dbt | 607 | 69.0% |
| 3 | Python | 571 | 64.9% |
| 4 | Data modeling | 423 | 48.1% |
| 5 | Snowflake | 350 | 39.8% |
| 6 | BigQuery | 239 | 27.2% |
| 7 | Git | 237 | 26.9% |
| 8 | Looker | 232 | 26.4% |
| 9 | Airflow | 216 | 24.5% |
| 10 | Tableau | 203 | 23.1% |
| 11 | CI/CD | 202 | 23.0% |
| 12 | ETL | 199 | 22.6% |
| 13 | Dimensional modeling | 167 | 19.0% |
| 14 | ELT | 166 | 18.9% |
| 15 | Power BI | 162 | 18.4% |

#### Become a data engineer

<img src="figures/18-direction-data-engineer.svg" width="460" alt="Skills in Data engineer postings">

6,580 postings in the 90 days to 16 Dec 2026 [Skillenai DE [29]](https://skillenai.com/data/role/data-engineer).

| # | Skill | Postings | Share |
|---:|---|---:|---:|
| 1 | Python | 4,886 | 74.3% |
| 2 | SQL | 4,880 | 74.2% |
| 3 | ETL | 2,717 | 41.3% |
| 4 | CI/CD | 2,244 | 34.1% |
| 5 | Databricks | 2,115 | 32.1% |
| 6 | Data modeling | 1,967 | 29.9% |
| 7 | AWS | 1,957 | 29.7% |
| 8 | Snowflake | 1,884 | 28.6% |
| 9 | ELT | 1,717 | 26.1% |
| 10 | dbt | 1,658 | 25.2% |
| 11 | Airflow | 1,489 | 22.6% |
| 12 | Spark | 1,418 | 21.6% |
| 13 | PySpark | 1,274 | 19.4% |
| 14 | Data pipelines | 1,253 | 19.0% |
| 15 | Git | 1,206 | 18.3% |

#### Become a data architect

<img src="figures/19-direction-data-architect.svg" width="460" alt="Skills in Data architect postings">

812 postings in the 90 days to 18 Dec 2026 [Skillenai architect [32]](https://skillenai.com/data/role/data-architect).

| # | Skill | Postings | Share |
|---:|---|---:|---:|
| 1 | SQL | 413 | 50.9% |
| 2 | Data governance | 410 | 50.5% |
| 3 | Data modeling | 337 | 41.5% |
| 4 | Python | 291 | 35.8% |
| 5 | Databricks | 253 | 31.2% |
| 6 | ETL | 250 | 30.8% |
| 7 | Snowflake | 237 | 29.2% |
| 8 | Data architecture | 235 | 28.9% |
| 9 | ELT | 189 | 23.3% |
| 10 | CI/CD | 188 | 23.2% |
| 11 | AWS | 180 | 22.2% |
| 12 | Data lineage | 176 | 21.7% |
| 13 | Data quality | 153 | 18.8% |
| 14 | Azure | 144 | 17.7% |
| 15 | Metadata management | 142 | 17.5% |

#### Become a database administrator

<img src="figures/20-direction-database-administrator.svg" width="460" alt="Skills in Database administrator postings">

645 postings in the 90 days to 18 Dec 2026 [Skillenai DBA [31]](https://skillenai.com/data/role/database-administrator). BLS: a database administrator typically needs a bachelor’s degree in computer and information technology or a related field [BLS [3]](https://www.bls.gov/ooh/computer-and-information-technology/database-administrators.htm).

| # | Skill | Postings | Share |
|---:|---|---:|---:|
| 1 | PostgreSQL | 245 | 38.0% |
| 2 | SQL | 213 | 33.0% |
| 3 | Disaster recovery | 197 | 30.5% |
| 4 | Performance tuning | 197 | 30.5% |
| 5 | Backup and recovery | 173 | 26.8% |
| 6 | Python | 162 | 25.1% |
| 7 | MySQL | 161 | 25.0% |
| 8 | Database administration | 151 | 23.4% |
| 9 | SQL Server | 149 | 23.1% |
| 10 | Oracle | 137 | 21.2% |
| 11 | Microsoft SQL Server | 133 | 20.6% |
| 12 | Linux | 131 | 20.3% |
| 13 | PowerShell | 128 | 19.8% |
| 14 | High availability | 125 | 19.4% |
| 15 | AWS | 114 | 17.7% |

### AI roles

| Role | Postings | Five most-named skills | Source |
|---|---:|---|---|
| AI data engineer | 44 | Python 72.7%, SQL 56.8%, Data pipelines 29.5%, ETL 27.3%, Git 27.3% | [Skillenai AI-DE [33]](https://skillenai.com/data/role/ai-data-engineer) |
| AI engineer | 5,156 | Python 70.4%, RAG 32.2%, Prompt engineering 28.4%, CI/CD 28.0%, AWS 22.4% | [Skillenai AI [34]](https://skillenai.com/data/role/ai-engineer) |
| Machine learning engineer | 2,338 | Python 75.9%, Machine learning 63.6%, PyTorch 51.6%, TensorFlow 34.2%, Deep learning 28.2% | [Skillenai ML [35]](https://skillenai.com/data/role/machine-learning-engineer) |
| MLOps engineer | 226 | Python 79.6%, MLOps 72.1%, Kubernetes 71.7%, CI/CD 69.5%, Docker 54.0% | [Skillenai MLOps [36]](https://skillenai.com/data/role/mlops-engineer) |
| Data scientist | 5,258 | Python 80.6%, SQL 61.4%, Machine learning 55.7%, R 26.1%, Data visualization 18.0% | [Skillenai DS [30]](https://skillenai.com/data/role/data-scientist) |

#### Become an AI data engineer

<img src="figures/21-direction-ai-data-engineer.svg" width="460" alt="Skills in AI data engineer postings">

44 postings in the 90 days to 16 Dec 2026 [Skillenai AI-DE [33]](https://skillenai.com/data/role/ai-data-engineer). A small sample: read the shares as rough.

| # | Skill | Postings | Share |
|---:|---|---:|---:|
| 1 | Python | 32 | 72.7% |
| 2 | SQL | 25 | 56.8% |
| 3 | Data pipelines | 13 | 29.5% |
| 4 | ETL | 12 | 27.3% |
| 5 | Git | 12 | 27.3% |
| 6 | CI/CD | 9 | 20.5% |
| 7 | AWS | 9 | 20.5% |
| 8 | RAG | 9 | 20.5% |
| 9 | Azure | 8 | 18.2% |
| 10 | Machine learning | 8 | 18.2% |
| 11 | ELT | 7 | 15.9% |
| 12 | Java | 7 | 15.9% |
| 13 | Databricks | 7 | 15.9% |
| 14 | Spark | 6 | 13.6% |
| 15 | Data warehouses | 6 | 13.6% |

#### Become an AI engineer

<img src="figures/22-direction-ai-engineer.svg" width="460" alt="Skills in AI engineer postings">

5,156 postings in the 90 days to 18 Dec 2026 [Skillenai AI [34]](https://skillenai.com/data/role/ai-engineer).

| # | Skill | Postings | Share |
|---:|---|---:|---:|
| 1 | Python | 3,628 | 70.4% |
| 2 | RAG | 1,662 | 32.2% |
| 3 | Prompt engineering | 1,466 | 28.4% |
| 4 | CI/CD | 1,443 | 28.0% |
| 5 | AWS | 1,154 | 22.4% |
| 6 | LLM | 1,136 | 22.0% |
| 7 | LangChain | 1,061 | 20.6% |
| 8 | Machine learning | 1,000 | 19.4% |
| 9 | LangGraph | 943 | 18.3% |
| 10 | TypeScript | 875 | 17.0% |
| 11 | Generative AI | 873 | 16.9% |
| 12 | AI agents | 865 | 16.8% |
| 13 | Vector databases | 854 | 16.6% |
| 14 | Docker | 850 | 16.5% |
| 15 | SQL | 828 | 16.1% |

#### Become a machine learning engineer

<img src="figures/23-direction-machine-learning-engineer.svg" width="460" alt="Skills in Machine learning engineer postings">

2,338 postings in the 90 days to 18 Dec 2026 [Skillenai ML [35]](https://skillenai.com/data/role/machine-learning-engineer).

| # | Skill | Postings | Share |
|---:|---|---:|---:|
| 1 | Python | 1,775 | 75.9% |
| 2 | Machine learning | 1,487 | 63.6% |
| 3 | PyTorch | 1,207 | 51.6% |
| 4 | TensorFlow | 800 | 34.2% |
| 5 | Deep learning | 659 | 28.2% |
| 6 | C++ | 435 | 18.6% |
| 7 | AWS | 374 | 16.0% |
| 8 | Java | 371 | 15.9% |
| 9 | Spark | 360 | 15.4% |
| 10 | Kubernetes | 353 | 15.1% |
| 11 | scikit-learn | 343 | 14.7% |
| 12 | Computer vision | 336 | 14.4% |
| 13 | MLOps | 307 | 13.1% |
| 14 | SQL | 307 | 13.1% |
| 15 | CI/CD | 298 | 12.7% |

#### Become an MLOps engineer

<img src="figures/24-direction-mlops-engineer.svg" width="460" alt="Skills in MLOps engineer postings">

226 postings in the 90 days to 16 Dec 2026 [Skillenai MLOps [36]](https://skillenai.com/data/role/mlops-engineer).

| # | Skill | Postings | Share |
|---:|---|---:|---:|
| 1 | Python | 180 | 79.6% |
| 2 | MLOps | 163 | 72.1% |
| 3 | Kubernetes | 162 | 71.7% |
| 4 | CI/CD | 157 | 69.5% |
| 5 | Docker | 122 | 54.0% |
| 6 | Terraform | 102 | 45.1% |
| 7 | MLflow | 101 | 44.7% |
| 8 | AWS | 77 | 34.1% |
| 9 | GitHub Actions | 58 | 25.7% |
| 10 | Kubeflow | 52 | 23.0% |
| 11 | PyTorch | 48 | 21.2% |
| 12 | Infrastructure as code | 45 | 19.9% |
| 13 | GCP | 41 | 18.1% |
| 14 | Airflow | 40 | 17.7% |
| 15 | SQL | 39 | 17.3% |

#### Become a data scientist

<img src="figures/25-direction-data-scientist.svg" width="460" alt="Skills in Data scientist postings">

5,258 postings in the 90 days to 18 Dec 2026 [Skillenai DS [30]](https://skillenai.com/data/role/data-scientist). BLS: a data scientist typically needs at least a bachelor’s degree in mathematics, statistics, computer science, or a related field [BLS [1]](https://www.bls.gov/ooh/math/data-scientists.htm).

| # | Skill | Postings | Share |
|---:|---|---:|---:|
| 1 | Python | 4,237 | 80.6% |
| 2 | SQL | 3,229 | 61.4% |
| 3 | Machine learning | 2,931 | 55.7% |
| 4 | R | 1,372 | 26.1% |
| 5 | Data visualization | 948 | 18.0% |
| 6 | A/B testing | 870 | 16.5% |
| 7 | Causal inference | 865 | 16.5% |
| 8 | Statistics | 783 | 14.9% |
| 9 | Statistical modeling | 768 | 14.6% |
| 10 | scikit-learn | 765 | 14.5% |
| 11 | Predictive modeling | 746 | 14.2% |
| 12 | PyTorch | 709 | 13.5% |
| 13 | AWS | 682 | 13.0% |
| 14 | Deep learning | 677 | 12.9% |
| 15 | Statistical analysis | 669 | 12.7% |

## 9. Getting the job

![Interview stages](figures/13-interview.svg)

Stages, in the order the [Aced [14]](https://www.aced.io/blog/data-analyst-interview-guide) guide lists them:

1. **Recruiter screen**
2. **Hiring manager screen**
3. **Technical screen**: "often a timed SQL challenge" where you "must demonstrate mastery of joins, window functions, and CTEs"
4. **Business case round**
5. **Take-home case study**: "a take-home assignment where you're given a business problem (usually with a dataset) and asked to analyze it, draw conclusions, and present recommendations to a panel"; 4 to 7 days, then a 45–60 minute presentation to a panel of 2 to 4 people [Penn Career Services [15]](https://careerservices.upenn.edu/blog/2026/01/29/data-analyst-case-study-interview-2026-guide/)
6. **Behavioral & cultural fit**

Companies vary; these are one guide's typical stages.

### SQL topics the technical screen tests, and the lecture for each

| Topic named in the guide [Aced [14]](https://www.aced.io/blog/data-analyst-interview-guide) | In this course |
|---|---|
| Joins | [Lecture 4](../lectures/lecture_4/lecture-04-notes.md) |
| Subqueries, CTEs | [Lecture 5](../lectures/lecture_5/lecture-05-notes.md) |
| Window functions (RANK, LEAD, LAG) | [Lecture 6](../lectures/lecture_6/lecture-06-notes.md) |
| Performance optimization and readability | [Lecture 7](../lectures/lecture_7/lecture-07-notes.md) |
| Take-home case with a dataset [Penn Career Services [15]](https://careerservices.upenn.edu/blog/2026/01/29/data-analyst-case-study-interview-2026-guide/) | [Final project](../final-project/task.md) |

### Before the first interview

- Advice from [Analythical [16]](https://analythical.com/blog/the-data-job-market-in-2026): get visible (GitHub projects, a personal site), check your résumé and portfolio, prefer warm outreach to cold applications, and expect AI-based assessments.
- The final project is built to be shown: its brief asks that an employer understand the repository "within two minutes" ([final-project/task.md](../final-project/task.md)).

## 10. Armenia

| Measure | 2024 | 2025 | Source |
|---|---:|---:|---|
| IT companies | 8,396 | 12,026 | [ARKA [17]](https://arkatelecom.am/en/news/telecom/over-12-000-it-companies-with-41-400-employees-operate-in-armenia-minister) |
| IT specialists employed | 41,541 | 41,431 | [ARKA [17]](https://arkatelecom.am/en/news/telecom/over-12-000-it-companies-with-41-400-employees-operate-in-armenia-minister) |
| Median yearly pay, data analyst | — | 5,790,600 AMD | [TalentUp [18]](https://talentup.io/salary/data-analyst/armenia) |

Companies rose 43% in a year while staff numbers stayed flat (ARKA, Minister of High-Tech Industry's 2025 results). The pay figure is one salary site's estimate; its junior and senior ranges are behind a login. No verified source on Armenian data-analyst demand was found.

## 11. What this report cannot tell you

- Most market data here is from the **United States**; Armenia has only the two sources in section 10.
- **No source tracks junior data-analyst hiring on its own.** The entry-level figures cover AI-exposed occupations or all jobs.
- **Studies differ** in method: SQL is in 76.0% of postings in one study and 52.9% in another.
- **Left out because they could not be verified:** World Economic Forum *Future of Jobs 2025* rankings and PwC's *2025 AI Jobs Barometer* (both sites refused automated reading); a Greenhouse job-search statistic (no primary page found); a Stack Overflow "almost right, but not quite" figure (not in the page text that was read).

## Sources

All opened and read on 18–19 Dec 2026.

1. [BLS Occupational Outlook Handbook: Data Scientists (modified 30 Nov 2026)](https://www.bls.gov/ooh/math/data-scientists.htm) — pay, jobs, 2025–35 growth, openings; role summary.  
   `https://www.bls.gov/ooh/math/data-scientists.htm`
2. [BLS OOH: Operations Research Analysts (modified 29 Oct 2026)](https://www.bls.gov/ooh/math/operations-research-analysts.htm) — pay, jobs, growth, openings.  
   `https://www.bls.gov/ooh/math/operations-research-analysts.htm`
3. [BLS OOH: Database Administrators and Architects (modified 30 Nov 2026)](https://www.bls.gov/ooh/computer-and-information-technology/database-administrators.htm) — pay, jobs, growth, openings; why DBA demand is flat; role summary.  
   `https://www.bls.gov/ooh/computer-and-information-technology/database-administrators.htm`
4. [BLS OOH: Market Research Analysts (modified 27 Aug 2026)](https://www.bls.gov/ooh/business-and-financial/market-research-analysts.htm) — pay, jobs, growth, openings.  
   `https://www.bls.gov/ooh/business-and-financial/market-research-analysts.htm`
5. [BLS OOH: Computer Programmers (modified 30 Nov 2026)](https://www.bls.gov/ooh/computer-and-information-technology/computer-programmers.htm) — pay, jobs, growth, openings.  
   `https://www.bls.gov/ooh/computer-and-information-technology/computer-programmers.htm`
6. [Indeed Hiring Lab, 17 Sep 2026: AI Exposure Isn't Squeezing Advertised Pay in the US — It's Boosting It](https://hiringlab.indeed.com/2026/09/17/ai-exposure-isnt-squeezing-advertised-pay-in-the-us-its-boosting-it/) — entry-level 29% → 10%, senior 22% → 47%, and its caveats.  
   `https://hiringlab.indeed.com/2026/09/17/ai-exposure-isnt-squeezing-advertised-pay-in-the-us-its-boosting-it/`
7. [Revelio Labs: Entry-Level Job Postings Are Down 35% (updated 18 Dec 2026)](https://www.reveliolabs.com/blog/fast-company-entry-level-hiring) — US entry-level postings down about 35% since early 2023.  
   `https://www.reveliolabs.com/blog/fast-company-entry-level-hiring`
8. [NACE, 20 Apr 2026: Demand for AI Skills in Entry-Level Jobs Nearly Triples Since Fall 2025](https://naceweb.org/job-market/trends-and-predictions/demand-for-ai-skills-in-entry-level-jobs-nearly-triples-since-fall-2025) — more than one-third of entry-level jobs require AI skills (185 employers).  
   `https://naceweb.org/job-market/trends-and-predictions/demand-for-ai-skills-in-entry-level-jobs-nearly-triples-since-fall-2025`
9. [Skillenai: Data Analyst jobs — required skills (3,591 postings, 90 days to 17 Dec 2026)](https://skillenai.com/data/role/data-analyst) — share of analyst postings naming each skill.  
   `https://skillenai.com/data/role/data-analyst`
10. [365 Data Science, 28 Apr 2026: Data Analyst Job Market in 2026 (855 US Indeed postings)](https://365datascience.com/career-advice/the-data-analyst-job-market/) — experience and degree asked; SQL share.  
   `https://365datascience.com/career-advice/the-data-analyst-job-market/`
11. [Stack Overflow Developer Survey 2025: Technology](https://survey.stackoverflow.co/2025/technology/) — databases and languages used.  
   `https://survey.stackoverflow.co/2025/technology/`
12. [dbt Labs, 5 Feb 2024: Analytics engineer vs data analyst vs data engineer](https://www.getdbt.com/blog/analytics-engineer-vs-data-analyst-vs-data-engineer) — one-line role definitions.  
   `https://www.getdbt.com/blog/analytics-engineer-vs-data-analyst-vs-data-engineer`
13. [dbt Labs, 14 Apr 2026: report finds AI-driven acceleration is outpacing trust and governance (363 respondents)](https://www.getdbt.com/blog/new-dbt-labs-report-finds-ai-driven-acceleration-is-outpacing-trust-and-governance) — how data teams use AI; trust.  
   `https://www.getdbt.com/blog/new-dbt-labs-report-finds-ai-driven-acceleration-is-outpacing-trust-and-governance`
14. [Aced: Data Analyst Interview Prep (2026 Guide)](https://www.aced.io/blog/data-analyst-interview-guide) — interview stages; SQL topics tested.  
   `https://www.aced.io/blog/data-analyst-interview-guide`
15. [Penn Career Services, 29 Jan 2026: Data Analyst Case Study Interview (2026 Guide)](https://careerservices.upenn.edu/blog/2026/01/29/data-analyst-case-study-interview-2026-guide/) — what the take-home case round is.  
   `https://careerservices.upenn.edu/blog/2026/01/29/data-analyst-case-study-interview-2026-guide/`
16. [Analythical (2026): How to Land a Data Job in 2026: What's Changed and How to Adapt](https://analythical.com/blog/the-data-job-market-in-2026) — job-search advice: visibility, portfolio, warm outreach.  
   `https://analythical.com/blog/the-data-job-market-in-2026`
17. [ARKA, 16 Feb 2026: Over 12,000 IT companies with 41,400 employees operate in Armenia](https://arkatelecom.am/en/news/telecom/over-12-000-it-companies-with-41-400-employees-operate-in-armenia-minister) — IT companies and employees in Armenia, 2024 and 2025.  
   `https://arkatelecom.am/en/news/telecom/over-12-000-it-companies-with-41-400-employees-operate-in-armenia-minister`
18. [TalentUp: Data Analyst Salaries in Armenia 2026](https://talentup.io/salary/data-analyst/armenia) — median data-analyst pay in Armenia (estimate).  
   `https://talentup.io/salary/data-analyst/armenia`
19. [Stack Overflow Developer Survey 2025: AI](https://survey.stackoverflow.co/2025/ai) — how often developers use AI; trust in its accuracy.  
   `https://survey.stackoverflow.co/2025/ai`
20. [Stack Overflow, 29 Jul 2025: 2025 Developer Survey press release (49,000+ responses, 177 countries)](https://stackoverflow.co/company/press/archive/stack-overflow-2025-developer-survey/) — 84% use or plan to use AI; 46% distrust its accuracy; 45% find debugging AI code slow; AI agents.  
   `https://stackoverflow.co/company/press/archive/stack-overflow-2025-developer-survey/`
21. [dbt Labs, 16 May 2025: State of Analytics Engineering 2025, summary](https://www.getdbt.com/blog/state-of-analytics-engineering-2025-summary) — 80% of data practitioners use AI; what they use it for.  
   `https://www.getdbt.com/blog/state-of-analytics-engineering-2025-summary`
22. [Lightcast, 24 Jul 2025: AI Skills Command 28% Salary Premium as Demand Shifts Beyond Tech Industry](https://lightcast.io/resources/blog/beyond-the-buzz-press-release-2025-07-23) — 28% (≈$18,000) higher advertised pay for AI skills; 51% of AI-skill postings outside IT.  
   `https://lightcast.io/resources/blog/beyond-the-buzz-press-release-2025-07-23`
23. [Anthropic Economic Index, 15 Jan 2026 report](https://www.anthropic.com/research/anthropic-economic-index-january-2026-report) — augmented 52% vs automated 45% of Claude.ai conversations (Nov 2025); definitions.  
   `https://www.anthropic.com/research/anthropic-economic-index-january-2026-report`
24. [Microsoft Learn: Use Copilot to write and explain DAX queries (Power BI)](https://learn.microsoft.com/en-us/power-bi/transform-model/dax-query-copilot-create) — what Copilot in Power BI does; its warning.  
   `https://learn.microsoft.com/en-us/power-bi/transform-model/dax-query-copilot-create`
25. [Google Cloud: Write queries with Gemini assistance (BigQuery)](https://docs.cloud.google.com/bigquery/docs/write-sql-gemini) — what Gemini in BigQuery does; its warning.  
   `https://docs.cloud.google.com/bigquery/docs/write-sql-gemini`
26. [Snowflake: Cortex Analyst](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst) — what Cortex Analyst does; semantic views.  
   `https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst`
27. [Skillenai: Business Intelligence Analyst jobs (388 postings, 90 days to 17 Dec 2026)](https://skillenai.com/data/role/business-intelligence-analyst) — skills in BI-analyst postings.  
   `https://skillenai.com/data/role/business-intelligence-analyst`
28. [Skillenai: Analytics Engineer jobs (880 postings, 90 days to 17 Dec 2026)](https://skillenai.com/data/role/analytics-engineer) — skills in analytics-engineer postings.  
   `https://skillenai.com/data/role/analytics-engineer`
29. [Skillenai: Data Engineer jobs (6,580 postings, 90 days to 16 Dec 2026)](https://skillenai.com/data/role/data-engineer) — skills in data-engineer postings.  
   `https://skillenai.com/data/role/data-engineer`
30. [Skillenai: Data Scientist jobs (5,258 postings, 90 days to 18 Dec 2026)](https://skillenai.com/data/role/data-scientist) — skills in data-scientist postings.  
   `https://skillenai.com/data/role/data-scientist`
31. [Skillenai: Database Administrator jobs (645 postings, 90 days to 18 Dec 2026)](https://skillenai.com/data/role/database-administrator) — skills in DBA postings.  
   `https://skillenai.com/data/role/database-administrator`
32. [Skillenai: Data Architect jobs (812 postings, 90 days to 18 Dec 2026)](https://skillenai.com/data/role/data-architect) — skills in data-architect postings.  
   `https://skillenai.com/data/role/data-architect`
33. [Skillenai: AI Data Engineer jobs (44 postings, 90 days to 16 Dec 2026)](https://skillenai.com/data/role/ai-data-engineer) — skills in AI-data-engineer postings (small sample).  
   `https://skillenai.com/data/role/ai-data-engineer`
34. [Skillenai: AI Engineer jobs (5,156 postings, 90 days to 18 Dec 2026)](https://skillenai.com/data/role/ai-engineer) — skills in AI-engineer postings.  
   `https://skillenai.com/data/role/ai-engineer`
35. [Skillenai: Machine Learning Engineer jobs (2,338 postings, 90 days to 18 Dec 2026)](https://skillenai.com/data/role/machine-learning-engineer) — skills in ML-engineer postings.  
   `https://skillenai.com/data/role/machine-learning-engineer`
36. [Skillenai: MLOps Engineer jobs (226 postings, 90 days to 16 Dec 2026)](https://skillenai.com/data/role/mlops-engineer) — skills in MLOps-engineer postings.  
   `https://skillenai.com/data/role/mlops-engineer`
37. [AWS: What is Retrieval-Augmented Generation?](https://aws.amazon.com/what-is/retrieval-augmented-generation/) — definition and steps of RAG.  
   `https://aws.amazon.com/what-is/retrieval-augmented-generation/`
38. [pgvector: open-source vector similarity search for Postgres](https://github.com/pgvector/pgvector) — vectors inside PostgreSQL; exact and approximate search.  
   `https://github.com/pgvector/pgvector`
39. [DuckDB: Vector Similarity Search extension (experimental)](https://duckdb.org/docs/2.0/core_extensions/vss.html) — vector search inside DuckDB.  
   `https://duckdb.org/docs/2.0/core_extensions/vss.html`
40. [MongoDB: Vector Search overview](https://www.mongodb.com/docs/atlas/atlas-vector-search/vector-search-overview/) — vector search inside MongoDB.  
   `https://www.mongodb.com/docs/atlas/atlas-vector-search/vector-search-overview/`
41. [Model Context Protocol: Introduction](https://modelcontextprotocol.io/introduction) — standard for connecting AI applications to data sources.  
   `https://modelcontextprotocol.io/introduction`
42. [dbt: Semantic Layer](https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-sl) — one definition of each metric.  
   `https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-sl`
43. [Apache Airflow documentation](https://airflow.apache.org/docs/apache-airflow/stable/index.html) — definition.  
   `https://airflow.apache.org/docs/apache-airflow/stable/index.html`
44. [Apache Spark documentation](https://spark.apache.org/docs/latest/) — definition.  
   `https://spark.apache.org/docs/latest/`
45. [Debezium documentation](https://debezium.io/documentation/reference/stable/index.html) — capturing database changes.  
   `https://debezium.io/documentation/reference/stable/index.html`
46. [Apache Kafka: Introduction](https://kafka.apache.org/intro) — event streaming.  
   `https://kafka.apache.org/intro`
47. [Apache Iceberg](https://iceberg.apache.org/) — open table format.  
   `https://iceberg.apache.org/`
