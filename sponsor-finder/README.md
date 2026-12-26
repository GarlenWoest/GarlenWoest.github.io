# Sponsor Finder

Which US employers sponsor H-1B visas, for which jobs, and at what pay?

**Try the search:** https://garlenwoest.github.io/sponsor-finder/

Most job ads don't say if the company sponsors. Employers have to file with the US Department of Labor before they can, and those filings are public. They just come as four very large Excel files. This project cleans a full year of them and makes them searchable.

## What I found (October 2025 to September 2026)

- **553,859** filings in the files. **66,941** are left after keeping certified, full-time H-1B filings for data, finance and consulting jobs. They come from **16,450** employers.
- I expected the 25 biggest sponsors to hold more than half of these filings. They hold **25%**. Sponsorship is much more spread out than I thought.
- Data and analytics jobs are at wage level II or higher in **81%** of filings, finance jobs in **78%**. Higher levels get more entries in the new H-1B lottery.
- Ohio ranks 13th, with **488** employers.

## How it works

| Step | Where |
| --- | --- |
| Read and clean the filings: company names, pay units, job families, and a reason for every dropped row | `src/sponsor_finder.py` |
| Load them into SQLite | `src/build_database.py`, `sql/schema.sql` |
| Answer the questions in SQL (joins, CTEs, window functions) | `sql/analysis.sql` |
| Write the data for the search page | `src/build_page.py`, `index.html`, `data.json` |
| Tests, including one that checks SQL and Python give the same answers | `tests/` |

## Run it

1. Download the four FY2026 "LCA Programs" files from the [Department of Labor](https://www.dol.gov/agencies/eta/foreign-labor/performance) into `data/`.
2. Then:

```bash
pip install -r requirements.txt
python src/build_database.py   # clean, load, print the SQL results
python src/sponsor_finder.py   # search in the terminal
python -m pytest               # tests, no download needed
```

The first run reads the big Excel files and takes a few minutes. After that it's a few seconds.

## Limits

- A filing shows that an employer planned to sponsor someone. It doesn't prove the visa was approved.
- Internships are not in the data, because CPT and OPT don't need this filing.
- "May skip the lottery" is a guess from the employer's name.
- One company can still appear under two legal names, for example Capital One.

It started as a class project. I used AI tools to help write and test the code. Data: US Department of Labor, Office of Foreign Labor Certification. Not legal advice.
