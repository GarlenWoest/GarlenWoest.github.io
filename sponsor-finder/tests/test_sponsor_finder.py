"""Tests with small made-up rows, so every expected answer can be checked by hand."""
import os
import sys
from decimal import Decimal

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from build_database import build_database, read_queries
from sponsor_finder import (Employer, annual_wage, build_employers, check_search_input, clean_filing, clean_name,
                            higher_level_share, job_family, median_wage, search_sponsors)


def make_row(**changes):
    """A made-up filing that passes every rule, with some fields replaced."""
    row = {
        "CASE_STATUS": "Certified", "VISA_CLASS": "H-1B", "JOB_TITLE": "Financial Analyst", "SOC_CODE": "13-2051.00",
        "FULL_TIME_POSITION": "Y", "EMPLOYER_NAME": "Example Bank, N.A.", "WORKSITE_CITY": "CLEVELAND",
        "WORKSITE_STATE": "OH", "WAGE_RATE_OF_PAY_FROM": "80000", "WAGE_UNIT_OF_PAY": "Year",
        "PW_WAGE_LEVEL": "II", "NEW_EMPLOYMENT": "1",
    }
    row.update(changes)
    return row


@pytest.fixture
def filings():
    rows = [("60000", "I", "0"), ("80000", "II", "1"), ("100000", "III", "5"), ("90000", "N/A", "0")]
    return [clean_filing(make_row(WAGE_RATE_OF_PAY_FROM=wage, PW_WAGE_LEVEL=level, NEW_EMPLOYMENT=new))[0]
            for wage, level, new in rows]


@pytest.mark.parametrize("name, expected", [
    ("Deloitte Consulting, L.L.P.", "DELOITTE CONSULTING"),
    ("KeyBank National Association, N.A.", "KEYBANK NATIONAL ASSOCIATION"),
    ("Goldman Sachs & Co. LLC", "GOLDMAN SACHS"),
    ("JPMorgan Chase Bank, N.A.", "JPMORGAN CHASE"),
    ("JPMorgan Chase & Co.", "JPMORGAN CHASE"),
])
def test_clean_name(name, expected):
    assert clean_name(name) == expected


@pytest.mark.parametrize("text, unit, expected", [
    ("$95,000.00", "Year", "95000"), ("7000", "Month", "84000"), ("3000", "Bi-Weekly", "78000"),
    ("1500", "Week", "78000"), ("40", "Hour", "83200"), ("40", "hour", "83200"),
])
def test_every_pay_unit_becomes_yearly(text, unit, expected):
    assert annual_wage(text, unit) == Decimal(expected)


@pytest.mark.parametrize("text, unit", [
    ("", "Year"), ("abc", "Year"), ("nan", "Year"), ("85000", "Piece Rate"), ("7", "Year"), ("90000000", "Year"),
])
def test_broken_wages_are_dropped(text, unit):
    assert annual_wage(text, unit) is None


@pytest.mark.parametrize("code, title, expected", [
    ("15-2051.00", "Data Scientist", "Data and Analytics"),
    ("13-1111.00", "Senior Consultant", "Consulting"),
    ("13-1199.00", "Senior Data Analyst", "Data and Analytics"),
    ("15-1252.00", "Software Engineer, Data", "Other"),
])
def test_job_family(code, title, expected):
    assert job_family(code, title) == expected


@pytest.mark.parametrize("changes, reason", [
    ({"CASE_STATUS": "Denied"}, "not certified"),
    ({"VISA_CLASS": "E-3 Australian"}, "not H-1B"),
    ({"FULL_TIME_POSITION": "N"}, "not full-time"),
    ({"WORKSITE_STATE": ""}, "no valid state"),
    ({"SOC_CODE": "29-1141.00", "JOB_TITLE": "Nurse"}, "other job family"),
    ({"WAGE_RATE_OF_PAY_FROM": ""}, "missing or broken wage"),
])
def test_skipped_rows_say_why(changes, reason):
    assert clean_filing(make_row(**changes)) == (None, reason)


def test_employer_numbers(filings):
    employer = build_employers(filings)["EXAMPLE BANK"]
    assert employer.filing_count() == 4
    assert employer.new_hire_count() == 2
    assert median_wage(filings) == Decimal("85000")
    assert median_wage(filings[:3]) == Decimal("80000")
    assert median_wage([]) is None
    assert higher_level_share(filings) == Decimal(2) / Decimal(3)


@pytest.mark.parametrize("name, expected", [
    ("CLEVELAND CLINIC FOUNDATION", True), ("CASE WESTERN RESERVE UNIVERSITY", True), ("CLINICAL INK", False),
])
def test_exempt_guess(name, expected):
    assert Employer(name).is_lottery_exempt() == expected


@pytest.mark.parametrize("family, state, salary", [
    ("Marketing", "OH", "65000"), ("2", "ZZ", "65000"), ("2", "Ohio", "65000"), ("2", "OH", "sixty"), ("2", "OH", "-5"),
])
def test_bad_searches_get_a_message(family, state, salary):
    search, problem = check_search_input(family, state, salary)
    assert search is None and problem


def test_search(filings):
    search, problem = check_search_input(" 2 ", "oh", "$95,000")
    assert problem is None
    assert search_sponsors(filings, **search)[0].filing_count() == 1
    assert search_sponsors(filings, "Finance", "WY", Decimal("0")) == []


def test_database_gives_the_same_answers_as_python(filings):
    database = build_database(filings)
    queries = read_queries()
    assert database.execute(queries["pay_by_family"]).fetchall() == [("Finance", 4, float(median_wage(filings)))]
    assert database.execute(queries["level_share"]).fetchall() == [("Finance", 3, 66.7)]
    place, name, count, new_hires, share, running = database.execute(queries["top_employers"]).fetchone()
    assert (place, name, count, new_hires, share, running) == (1, "Example Bank, N.A.", 4, 2, 100.0, 100.0)
