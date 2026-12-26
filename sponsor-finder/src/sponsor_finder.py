"""Find US employers that sponsor H-1B visas, from US Department of Labor filings (FY2026)."""
import csv
import os
from decimal import Decimal, InvalidOperation

# Constants for the whole project

# Files in the data folder
EXCEL_START = "LCA_Disclosure_Data"  # DOL file names start like this, e.g. LCA_Disclosure_Data_FY2026_Q1.xlsx
SMALL_CSV = "lca_small.csv"
FISCAL_YEAR = "FY2026"               # for chart titles

# The only columns I need from the DOL file
NEEDED_COLUMNS = [
    "CASE_STATUS",
    "VISA_CLASS",
    "JOB_TITLE",
    "SOC_CODE",
    "FULL_TIME_POSITION",
    "EMPLOYER_NAME",
    "WORKSITE_CITY",
    "WORKSITE_STATE",
    "WAGE_RATE_OF_PAY_FROM",
    "WAGE_UNIT_OF_PAY",
    "PW_WAGE_LEVEL",
    "NEW_EMPLOYMENT",
]

# Wages
HOURS_PER_YEAR = 2080  # 40 hours x 52 weeks
PAY_PERIODS = {  # how many times a year each pay unit is paid
    "Year": 1,
    "Month": 12,
    "Bi-Weekly": 26,
    "Week": 52,
    "Hour": HOURS_PER_YEAR,
}
MIN_WAGE = Decimal("20000")    # less than this a year is almost surely a typo
MAX_WAGE = Decimal("1000000")  # more than this a year is almost surely a typo

# Endings to drop from employer names, so "Deloitte LLP" and "Deloitte" match.
# "AND" is here because "Goldman Sachs & Co." becomes "GOLDMAN SACHS AND" once "CO" is gone.
NAME_ENDINGS = ["LLC", "LLP", "LP", "INC", "INCORPORATED", "CORP", "CORPORATION",
                "CO", "COMPANY", "LTD", "PLLC", "PC", "NA", "AND"]

# Same company filed under different legal names. I add to this after checking the top lists by hand.
NAME_FIXES = {
    "JPMORGAN CHASE BANK": "JPMORGAN CHASE",
}

# Job families, by SOC occupation code
SOC_TO_FAMILY = {
    "15-2051": "Data and Analytics",   # Data Scientists
    "15-2041": "Data and Analytics",   # Statisticians
    "13-1161": "Data and Analytics",   # Market Research Analysts
    "13-2051": "Finance",              # Financial and Investment Analysts
    "13-2054": "Finance",              # Financial Risk Specialists
    "13-2011": "Finance",              # Accountants and Auditors
    "11-3031": "Finance",              # Financial Managers
    "13-1111": "Consulting",           # Management Analysts
}
FAMILIES = ["Data and Analytics", "Finance", "Consulting"]

# Backup: title words, only checked for business and management codes (11- and 13-).
# Computer jobs (15-1...) are left out on purpose, because "Data Engineer" or
# "SAP Consultant" are software jobs, not the jobs I'm looking at.
BACKUP_SOC_GROUPS = ["11-", "13-"]
TITLE_WORDS = {
    "Data and Analytics": ["data", "analytics", "business intelligence"],
    "Finance": ["finance", "financial", "accountant", "accounting", "investment", "risk", "audit"],
    "Consulting": ["consultant", "consulting", "strategy"],
}

# Wage levels
ALL_LEVELS = ["I", "II", "III", "IV"]
HIGHER_LEVELS = ["II", "III", "IV"]  # more lottery entries than level I

# Words in a name that usually mean a lottery-exempt employer (only a guess)
EXEMPT_WORDS = ["UNIVERSITY", "COLLEGE", "HOSPITAL", "HOSPITALS", "CLINIC",
                "HEALTH SYSTEM", "MEDICAL CENTER", "RESEARCH INSTITUTE"]

VALID_STATES = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL",
    "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE",
    "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "PR", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
]

TOP_COUNT = 25       # size of the top lists
SEARCH_RESULTS = 10  # how many employers a search shows


def make_small_csv(excel_paths, csv_path):
    """Read only the needed columns from each DOL Excel file and save them together as one CSV."""
    import pandas as pd  # only needed the first time, to open the big Excel files

    # check every file first, so a bad file stops it before anything is written
    for excel_path in excel_paths:
        header = pd.read_excel(excel_path, nrows=0)
        missing = []
        for column in NEEDED_COLUMNS:
            if column not in header.columns:
                missing.append(column)
        if missing:
            raise ValueError(f"These columns are not in {excel_path}: {missing}")

    first_file = True
    for excel_path in excel_paths:
        print("    reading", os.path.basename(excel_path))
        table = pd.read_excel(excel_path, usecols=NEEDED_COLUMNS, dtype=str)
        table = table[NEEDED_COLUMNS]  # same column order for every file
        if first_file:
            table.to_csv(csv_path, index=False)
            first_file = False
        else:
            table.to_csv(csv_path, index=False, header=False, mode="a")  # add to the end


def find_excel_files(folder):
    """Return the paths of all the DOL Excel files in the folder, oldest quarter first."""
    found = []
    for file_name in sorted(os.listdir(folder)):
        if file_name.startswith(EXCEL_START) and file_name.endswith(".xlsx"):
            found.append(os.path.join(folder, file_name))
    return found


def load_filings(folder):
    """Return every row of the DOL data as a list of dictionaries."""
    csv_path = os.path.join(folder, SMALL_CSV)

    if not os.path.exists(csv_path):
        excel_paths = find_excel_files(folder)
        if len(excel_paths) == 0:
            raise FileNotFoundError(f"Put the DOL files ({EXCEL_START}...xlsx) in {folder} first.")
        print(f"First run: making the small CSV from {len(excel_paths)} DOL files.")
        print("Reading the big Excel files can take a few minutes.")
        make_small_csv(excel_paths, csv_path)

    rows = []
    with open(csv_path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            rows.append(row)
    return rows


def clean_name(name):
    """Uppercase a company name and drop punctuation and endings like LLC or INC."""
    name = name.upper().replace("&", " AND ")
    for mark in ".,'\"()":
        name = name.replace(mark, "")
    words = name.split()
    while words and words[-1] in NAME_ENDINGS:
        words.pop()
    name = " ".join(words)
    return NAME_FIXES.get(name, name)


def annual_wage(wage_text, unit):
    """Turn a wage and its pay unit into a yearly Decimal, or None if it doesn't make sense."""
    cleaned = wage_text.replace("$", "").replace(",", "").strip()
    try:
        amount = Decimal(cleaned)
    except InvalidOperation:
        return None
    if not amount.is_finite():
        return None

    unit = unit.strip().title()
    if unit not in PAY_PERIODS:
        return None

    yearly = amount * PAY_PERIODS[unit]
    if yearly < MIN_WAGE or yearly > MAX_WAGE:
        return None
    return yearly


def job_family(soc_code, title):
    """Put a job into Data and Analytics, Finance, Consulting or Other."""
    code = soc_code.strip()[:7]  # "15-2051.00" -> "15-2051"
    if code in SOC_TO_FAMILY:
        return SOC_TO_FAMILY[code]

    # Only business and management codes get the title-word backup
    if code[:3] not in BACKUP_SOC_GROUPS:
        return "Other"

    title = title.lower()
    for family in TITLE_WORDS:
        for word in TITLE_WORDS[family]:
            if word in title:
                return family
    return "Other"


def whole_number(text):
    """Turn a count like "2" or "2.0" into an int. Blank or broken counts become 0."""
    try:
        return int(Decimal(text))
    except (InvalidOperation, ValueError):
        return 0


def clean_filing(row):
    """Clean one DOL row. Returns (filing, None) if it's kept, or (None, reason) if it's skipped."""
    if row["CASE_STATUS"].strip() != "Certified":
        return None, "not certified"
    if row["VISA_CLASS"].strip() != "H-1B":
        return None, "not H-1B"
    if row["FULL_TIME_POSITION"].strip() != "Y":
        return None, "not full-time"

    state = row["WORKSITE_STATE"].strip().upper()
    if state not in VALID_STATES:
        return None, "no valid state"

    family = job_family(row["SOC_CODE"], row["JOB_TITLE"])
    if family == "Other":
        return None, "other job family"

    wage = annual_wage(row["WAGE_RATE_OF_PAY_FROM"], row["WAGE_UNIT_OF_PAY"])
    if wage is None:
        return None, "missing or broken wage"

    filing = {
        "employer": clean_name(row["EMPLOYER_NAME"]),  # used to group filings
        "employer_name": row["EMPLOYER_NAME"].strip(),  # the name as filed, for showing
        "title": row["JOB_TITLE"].strip(),
        "family": family,
        "city": row["WORKSITE_CITY"].strip().title(),
        "state": state,
        "wage": wage,
        "level": row["PW_WAGE_LEVEL"].strip(),
        "new_hires": whole_number(row["NEW_EMPLOYMENT"]),
    }
    return filing, None

def load_clean_filings(folder):
    """Load the data and return (kept filings, reason -> skipped rows)."""
    kept = []
    skipped = {}
    for row in load_filings(folder):
        filing, reason = clean_filing(row)
        if filing is None:
            skipped[reason] = skipped.get(reason, 0) + 1
        else:
            kept.append(filing)
    return kept, skipped


def median_wage(filings):
    """Return the middle yearly wage of some filings as a Decimal, or None if there are none."""
    wages = []
    for filing in filings:
        wages.append(filing["wage"])
    if not wages:
        return None

    wages = sorted(wages)
    middle = len(wages) // 2
    if len(wages) % 2 == 1:
        return wages[middle]
    return (wages[middle - 1] + wages[middle]) / 2


def higher_level_share(filings):
    """Return the share of filings at wage level II, III or IV, or None if no level is known."""
    known = 0
    higher = 0
    for filing in filings:
        if filing["level"] in ALL_LEVELS:
            known += 1
            if filing["level"] in HIGHER_LEVELS:
                higher += 1
    if known == 0:
        return None
    return Decimal(higher) / Decimal(known)


class Employer:
    def __init__(self, name):
        self.name = name        # cleaned name, used to group filings
        self.filings = []
        self.filed_names = {}   # name as filed -> how many times

    def __repr__(self):
        return f"{self.name} ({self.filing_count()} filings)"

    def add_filing(self, filing):
        """Add one cleaned filing to this employer."""
        self.filings.append(filing)
        filed = filing["employer_name"]
        self.filed_names[filed] = self.filed_names.get(filed, 0) + 1

    def display_name(self):
        """Return the name this employer files under most often, for tables and charts."""
        best_name = self.name
        best_count = 0
        for filed in self.filed_names:
            if self.filed_names[filed] > best_count:
                best_name = filed
                best_count = self.filed_names[filed]
        return best_name

    def filing_count(self):
        """Return how many filings this employer has."""
        return len(self.filings)

    def new_hire_count(self):
        """Return how many filings are for at least one new hire, not only visa extensions."""
        # I count filings, not workers, because one LCA can cover dozens of workers
        count = 0
        for filing in self.filings:
            if filing["new_hires"] > 0:
                count += 1
        return count

    def median_wage(self):
        """Return this employer's middle yearly wage."""
        return median_wage(self.filings)

    def higher_level_share(self):
        """Return this employer's share of filings at wage level II or higher."""
        return higher_level_share(self.filings)

    def is_lottery_exempt(self):
        """True if the name looks like a university, college or hospital. Only a guess."""
        padded = f" {self.name} "
        for word in EXEMPT_WORDS:
            if f" {word} " in padded:
                return True
        return False


def build_employers(filings):
    """Return a dictionary of employer name -> Employer object."""
    employers = {}
    for filing in filings:
        name = filing["employer"]
        if name not in employers:
            employers[name] = Employer(name)
        employers[name].add_filing(filing)
    return employers


def rank_employers(employers, count):
    """Return the employers with the most filings, biggest first."""
    ranked = sorted(employers.values(), key=Employer.filing_count, reverse=True)
    return ranked[:count]


def filter_filings(filings, family=None, state=None, min_salary=None):
    """Return the filings that match a job family, state and minimum salary. None means any."""
    matches = []
    for filing in filings:
        if family is not None and filing["family"] != family:
            continue
        if state is not None and filing["state"] != state:
            continue
        if min_salary is not None and filing["wage"] < min_salary:
            continue
        matches.append(filing)
    return matches


def count_by(filings, field):
    """Count filings by one field, like "state" or "family"."""
    counts = {}
    for filing in filings:
        value = filing[field]
        counts[value] = counts.get(value, 0) + 1
    return counts


def show_percent(share):
    """Format a share like Decimal("0.4") as "40%", or "n/a" if it's None."""
    if share is None:
        return "n/a"
    return f"{share:.0%}"


def print_employers(ranked):
    """Print a numbered table of employers."""
    print(f"{'#':>3}  {'Employer':<42}{'Filings':>8}{'New hires':>11}"
          f"{'Median pay':>13}{'Level II+':>11}  Exempt?")
    rank = 1
    for employer in ranked:
        exempt = "maybe" if employer.is_lottery_exempt() else ""
        print(f"{rank:>3}  {employer.display_name()[:41]:<42}{employer.filing_count():>8,}"
              f"{employer.new_hire_count():>11,}{employer.median_wage():>13,.0f}"
              f"{show_percent(employer.higher_level_share()):>11}  {exempt}")
        rank += 1


def check_search_input(family_text, state_text, salary_text):
    """Check a search. Returns (search, None) if it's fine, or (None, message) if not."""
    family = None
    for number, name in enumerate(FAMILIES, start=1):
        if family_text.strip().lower() in (str(number), name.lower()):
            family = name
    if family is None:
        return None, f"Pick a job family: 1 = {FAMILIES[0]}, 2 = {FAMILIES[1]}, 3 = {FAMILIES[2]}"

    state = state_text.strip().upper()
    if state not in VALID_STATES:
        return None, f"{state_text!r} is not a state. Use 2 letters, like OH."

    salary_text = salary_text.replace("$", "").replace(",", "").strip()
    if salary_text == "":
        salary_text = "0"
    try:
        min_salary = Decimal(salary_text)
    except InvalidOperation:
        return None, "Type the salary as a number, like 65000."
    if not min_salary.is_finite() or min_salary < 0:
        return None, "Type the salary as a number, like 65000."

    return {"family": family, "state": state, "min_salary": min_salary}, None


def search_sponsors(filings, family, state, min_salary):
    """Return the top employers for one job family, state and minimum salary."""
    matches = filter_filings(filings, family=family, state=state, min_salary=min_salary)
    return rank_employers(build_employers(matches), SEARCH_RESULTS)


def show_search(filings, search):
    """Print the results of one search, or a national list if nothing matches."""
    if search["min_salary"] > 0:
        pay = f"paying at least ${search['min_salary']:,.0f}"
    else:
        pay = "at any salary"
    print(f"\n{search['family']} jobs in {search['state']} {pay}")
    results = search_sponsors(filings, search["family"], search["state"], search["min_salary"])
    if not results:
        print("No matches. Here is the national top 10 for that job family instead:")
        results = search_sponsors(filings, search["family"], None, search["min_salary"])
    print_employers(results)


def run_search(filings):
    """Ask for searches until the user types quit."""
    print("Sponsor search. Type quit to stop.")
    while True:
        family_text = input(f"\nJob family (1 = {FAMILIES[0]}, 2 = {FAMILIES[1]}, "
                            f"3 = {FAMILIES[2]}) or quit: ")
        if family_text.strip().lower() == "quit":
            break
        state_text = input("State, 2 letters: ")
        salary_text = input("Minimum yearly salary (blank for any): ")

        search, problem = check_search_input(family_text, state_text, salary_text)
        if problem is not None:
            print(problem)
            continue
        show_search(filings, search)
    print("Done.")

if __name__ == "__main__":
    folder = os.path.join(os.path.dirname(__file__), "..", "data")
    filings, skipped = load_clean_filings(folder)
    print(f"{len(filings):,} filings from {len(build_employers(filings)):,} employers")
    run_search(filings)
