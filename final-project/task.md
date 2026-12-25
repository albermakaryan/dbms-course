# Final project: from source data to answers you can trust


## The job

You choose a business and its data. Imagine you join that business as its first data analyst: its data lives in a **source** (a database such as MongoDB, an API, a website to scrape, raw files …), and management has questions that the source can't answer well.

Your job is to build a small, reliable data platform:
1. **extract** the data from the source;
2. **load** it into a **DuckDB data warehouse** or a **DuckLake lakehouse** (your choice);
3. **transform** it with SQL into tables built for analysis;
4. **test** that the numbers can be trusted;
5. **answer** your business questions, each with its own SQL query.

This is also your **portfolio project**.

You may use any tools. AI use is mandatory, and you document it (R9.5). At the exam you explain and change your own work without AI tools (see [The exam](#the-exam)).

## The data

You may use any data that meets every requirement below. If you don't want to look for data, use the course dataset: **[TBD: name, where to get it]**.

**D1. A business process.** The data records what a business does: orders, bookings, trips, listings, job ads, transactions …, so that the questions are business questions.

**D2. Related entities.** At least three related kinds of records (for example orders, customers and products), so that the star schema and the joins are real.

**D3. Enough of it.** At least **10,000** rows in the largest table after flattening.

**D4. Time.** Every event has a date, and the dates cover at least **12 months**, for the questions over periods (R11).

**D5. Repeat actors.** The same customer, user or other actor appears in many events, for the cohort and segmentation questions (R11).

**D6. A real source, not clean.**
- You extract it yourself: from a database, an API, a website, or raw files as they were published.
- It needs cleaning: missing values, duplicates, nested records, wrong types or similar. A single tidy table ready for analysis (a typical Kaggle CSV) does not qualify.
- Not a dataset used in this course (Chinook, the course shop).

**D7. Allowed.**
- Its license or terms let you use it and publish your snapshot (R6). For a website: its terms and `robots.txt` allow scraping; no logins or paywalls; wait at least one second between requests.
- No personal data about private people.
- If you may use the data but not publish it, commit a small sample as the snapshot and say so in the README.

Keep any credentials in a `.env` file and never commit them.

## Requirements

Your project must meet every requirement below. How you organize it (folders, file names, libraries, number of layers, extraction method) is up to you, and is part of what is graded.

**R1. One command.** `python main.py` runs the whole pipeline from an empty state: extract → load → transform → test → answer. It reads its settings and credentials from `.env`.

**R2. SQL does the data work.**
- Every transformation, every data test and every business answer is a **`.sql` file**.
- Each business question has **its own `.sql` file**.
- Python only reads and runs the SQL files and writes the results. No SQL written inside Python strings, except connecting and attaching databases. Values reach the SQL only as parameters (R7), never pasted into the SQL text.

**R3. A warehouse or a lakehouse, in layers.**
- Store the data in a DuckDB database file or in a DuckLake.
- Organize it in layers: raw (as extracted) → cleaned → tables for analysis.
- The analysis layer is a **star schema**: at least one fact table and two dimension tables. State the **grain** of each fact table (what one row is).

**R4. Data tests that stop the pipeline.**
- At least **five** SQL tests. Each returns the rows that break a rule; 0 rows means pass.
- They must include:
  - a uniqueness test;
  - a missing-values test;
  - a test of allowed values;
  - a **reconciliation** with the source: a count or a total in the source equals the same count or total in your warehouse. When it runs from the snapshot (R6), it compares with the source counts saved at extract time.
- If any test fails, `main.py` stops with a clear message, and no answers are written.

**R5. Rerunnable.** Running `main.py` twice in a row gives exactly the same answers. Nothing is loaded twice.

**R6. Runs without the source.**
- `main.py` saves the raw extract as Parquet files, together with the source counts or totals that the reconciliation test needs (R4).
- With a setting in `.env` (for example `SOURCE=snapshot`), it runs from those files instead of the source.
- Commit a snapshot, so that anyone who clones your repository can run the project later, when the source has changed or is gone.

**R7. Parameters.** Values that a business user would change (a year, a region, a top-N …) are variables at the top of `main.py`, never written into the SQL, and the queries use them as named parameters: write `$year` in the `.sql` file, and pass the value when you run it, `con.execute(sql, {"year": YEAR})`. Never build SQL text with f-strings or `.format()` (Lecture 8, 5.3: SQL injection).

**R8. Answers in the warehouse.**
- Each business question is stored as a table in an `answers` schema, named after the question (`answers.q1` … ), and rebuilt on every run. DuckDB has no `CREATE MATERIALIZED VIEW`; a table built with `CREATE OR REPLACE TABLE … AS SELECT` does the same job.
- Each table has exactly the columns you give for its question (R11). A table has no row order: the `ORDER BY` you give says how to read it, including how ties are broken.

**R9. A README for an employer.** In this order:
1. **Summary:** the business and its data, the business questions, your key findings in numbers, and your recommendations.
2. **2–3 charts** made from your answer tables, as images.
3. **How to run it:** Python version; how to create the environment and install the packages (pip, uv or any other manager); `.env`; `python main.py`.
4. **How it works:**
   - a diagram of the layers and the star schema;
   - why you chose a warehouse or a lakehouse;
   - the data problems you found, and how you handled each one.
5. **How I used AI:** for what, and what you checked or corrected yourself. Include at least one case where the AI's output was wrong: what it produced, how you caught it (a test, a reconciliation, a manual check), and what you changed.

**R10. A real repository.** A Git repository with a commit history that shows how the project grew, a dependency file with pinned versions (`requirements.txt`, `pyproject.toml` with a lock file …), and a `.gitignore` that keeps `.env` out.

**R11. Your business questions.** Write 8–10 questions about your data. For each one, in the README: the question in business words, who would act on the answer, its output columns, and its sort order. Together they require:

- joins across tables or collections, after nested data has been flattened;
- window functions: running totals, change from the previous period, ranking with ties, top N per group;
- one cohort or retention question (for example: of the customers who first bought in a month, how many bought again within 90 days?);
- one segmentation question (for example: RFM groups with `NTILE`);
- one share-of-total or funnel question;
- one question that reports **as of when** the data is (the load time).

## Notes

You may use other tools or concepts than the ones named in the requirements, for example a PostgreSQL warehouse instead of DuckDB, as long as your project still meets what the requirements ask for.

## The exam

About 15 minutes, on your own laptop, without AI tools:

1. **Run it:** clone your repository into an empty folder and run `python main.py` from the snapshot.
2. **Walk through it:** explain how your project is organized, and why.
3. **Explain one query:** the examiner picks one of your SQL files, and you explain it line by line: the joins, the window frames, what happens to ties and missing values.
4. **Change it live:** a small change to one answer, for example per quarter instead of per month, or with returns excluded.
5. **Defend a choice:** warehouse or lakehouse, and how you handled one data problem.

## Grading

| Part | Weight |
|---|---|
| Business questions and correct answers (R11), checked at the exam and against your tests | 15% |
| Data (D1–D7), SQL quality and data model (R2, R3) | 15% |
| Data tests, rerunnable, runs without the source (R4–R6) | 10% |
| README and repository (R9, R10) | 10% |
| Exam: explanation and live change | 50% |

## Hand-in

Email the link to your GitHub repository to **alber.makaryan@ysu.am** by **20 January 2027**, before the exam. Make the repository public: it is your portfolio.
