"""A made-up library that lends tools: a small SQLite database, and questions about it with checked answers.

Every row is generated from a fixed seed, so nothing here describes real people or a real place.
"""

from __future__ import annotations

import random
import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta

SCHEMA = """\
CREATE TABLE tools (
  id INTEGER PRIMARY KEY,
  name TEXT,            -- unique, for example 'Drill 1'
  category TEXT,        -- 'drills', 'saws', 'garden', 'ladders', 'painting' or 'measuring'
  price REAL,           -- in zloty
  bought_on TEXT        -- date as YYYY-MM-DD
);
CREATE TABLE members (
  id INTEGER PRIMARY KEY,
  name TEXT,            -- unique
  district TEXT,        -- 'North', 'South', 'Centre' or 'Riverside'
  joined_on TEXT        -- date as YYYY-MM-DD
);
CREATE TABLE loans (
  id INTEGER PRIMARY KEY,
  tool_id INTEGER REFERENCES tools(id),
  member_id INTEGER REFERENCES members(id),
  lent_on TEXT,         -- date as YYYY-MM-DD
  due_on TEXT,          -- date as YYYY-MM-DD
  returned_on TEXT      -- date as YYYY-MM-DD, NULL while the tool is still with the member
);
CREATE TABLE repairs (
  id INTEGER PRIMARY KEY,
  tool_id INTEGER REFERENCES tools(id),
  repaired_on TEXT,     -- date as YYYY-MM-DD
  cost REAL             -- in zloty
);"""

CATEGORIES = {"drills": "Drill", "saws": "Saw", "garden": "Spade", "ladders": "Ladder", "painting": "Roller",
              "measuring": "Level"}  # fmt: skip
DISTRICTS = ("North", "South", "Centre", "Riverside")
NAMES = ("Ada", "Bruno", "Celina", "Dawid", "Edyta", "Filip", "Gaja", "Hubert", "Irma", "Jakub", "Kaja", "Leon",
         "Maja", "Norbert", "Oliwia", "Patryk", "Roza", "Szymon", "Tola", "Wiktor", "Zofia", "Igor",
         "Lena", "Marek")  # fmt: skip
LAST_DAY = date(2026, 6, 30)


# The first database is the one that a model asks. The others have the same tables with other rows: a query that gives
# the right result only by luck in the first one fails there.
SEEDS = (20260630, 50, 82)


def tables(seed: int = SEEDS[0]) -> dict[str, list[tuple]]:
    """All rows. Only `random()` is used, because its numbers do not change between versions of Python."""
    draw = random.Random(seed).random

    def whole(low: int, high: int) -> int:
        return low + int(draw() * (high - low + 1))

    def day(first: date, last: date) -> date:
        return first + timedelta(days=whole(0, (last - first).days))

    tools = []
    for category, word in CATEGORIES.items():
        for number in range(1, 6):
            price = whole(4, 90) * 10 + 0.5 * whole(0, 1)
            bought = day(date(2022, 1, 10), date(2025, 9, 30))
            tools.append((len(tools) + 1, f"{word} {number}", category, price, str(bought)))
    members = [
        (i, name, DISTRICTS[whole(0, 3)], str(day(date(2023, 1, 5), date(2026, 3, 31))))
        for i, name in enumerate(NAMES, 1)
    ]
    loans = []
    # The last three tools and the last two members stay without a loan, so that "never" has an answer.
    while len(loans) < 160:
        member = members[whole(0, len(members) - 3)]
        lent = day(date(2025, 10, 1), LAST_DAY)
        if str(lent) < member[3]:
            continue
        due = lent + timedelta(days=7 * whole(1, 3))
        back = lent + timedelta(days=whole(1, 30))
        returned = str(back) if back <= LAST_DAY and draw() < 0.93 else None
        loans.append((len(loans) + 1, whole(1, len(tools) - 3), member[0], str(lent), str(due), returned))
    # The first repair is of a tool that nobody borrowed, so that "borrowed and repaired" differs from "repaired".
    repairs = [
        (
            i,
            whole(1, len(tools) - 3) if i > 1 else len(tools) - 2,
            str(day(date(2025, 10, 1), LAST_DAY)),
            whole(10, 160) + 0.5 * whole(0, 1),
        )
        for i in range(1, 41)
    ]
    return {"tools": tools, "members": members, "loans": loans, "repairs": repairs}


def database(seed: int = SEEDS[0]) -> sqlite3.Connection:
    connection = sqlite3.connect(":memory:")
    connection.executescript(SCHEMA)
    for name, rows in tables(seed).items():
        connection.executemany(f"INSERT INTO {name} VALUES ({', '.join('?' * len(rows[0]))})", rows)
    connection.commit()
    return connection


@dataclass(frozen=True)
class Question:
    id: str
    level: str  # one table, joins, dates
    text: str
    sql: str


ONE, JOINS, DATES = "one table", "joins", "dates"
_ROWS = [
    # One table
    (ONE, "How many tools does the library have?", "SELECT COUNT(*) FROM tools"),
    (ONE, "How many tools are in the category garden?", "SELECT COUNT(*) FROM tools WHERE category = 'garden'"),
    (ONE, "What is the price of the most expensive tool?", "SELECT MAX(price) FROM tools"),
    (ONE, "What is the name of the most expensive tool?", "SELECT name FROM tools ORDER BY price DESC LIMIT 1"),
    (ONE, "What is the total price of all saws?", "SELECT SUM(price) FROM tools WHERE category = 'saws'"),
    (ONE, "How many tools cost more than 500 zloty?", "SELECT COUNT(*) FROM tools WHERE price > 500"),
    (ONE, "How many members live in the district North?", "SELECT COUNT(*) FROM members WHERE district = 'North'"),
    (
        ONE,
        "In which district do the most members live? Return only the district.",
        "SELECT district FROM members GROUP BY district ORDER BY COUNT(*) DESC LIMIT 1",
    ),
    (
        ONE,
        "What is the average price of a tool in each category? Return the category and the average.",
        "SELECT category, AVG(price) FROM tools GROUP BY category",
    ),
    (ONE, "How many loans have not been returned yet?", "SELECT COUNT(*) FROM loans WHERE returned_on IS NULL"),
    (ONE, "What was the total cost of all repairs?", "SELECT SUM(cost) FROM repairs"),
    (ONE, "How many different tools have been repaired at least once?", "SELECT COUNT(DISTINCT tool_id) FROM repairs"),
    (
        ONE,
        "Which categories have an average tool price above 400 zloty? Return only the categories.",
        "SELECT category FROM tools GROUP BY category HAVING AVG(price) > 400",
    ),
    (
        ONE,
        "What are the names of the three cheapest tools?",
        "SELECT name FROM tools ORDER BY price LIMIT 3",
    ),
    (
        ONE,
        "How many members have borrowed something more than eight times?",
        "SELECT COUNT(*) FROM (SELECT member_id FROM loans GROUP BY member_id HAVING COUNT(*) > 8)",
    ),
    (
        ONE,
        "What is the median price of a tool?",
        "SELECT AVG(price) FROM (SELECT price FROM tools ORDER BY price LIMIT 2 - (SELECT COUNT(*) FROM tools) % 2 "
        "OFFSET (SELECT (COUNT(*) - 1) / 2 FROM tools))",
    ),
    # Joins
    (
        JOINS,
        "How many times were ladders borrowed?",
        "SELECT COUNT(*) FROM loans JOIN tools ON tools.id = tool_id WHERE category = 'ladders'",
    ),
    (
        JOINS,
        "What is the name of the tool that was borrowed most often?",
        "SELECT name FROM loans JOIN tools ON tools.id = tool_id GROUP BY tools.id ORDER BY COUNT(*) DESC LIMIT 1",
    ),
    (
        JOINS,
        "What are the names of the tools that were never borrowed?",
        "SELECT name FROM tools WHERE id NOT IN (SELECT tool_id FROM loans)",
    ),
    (
        JOINS,
        "What are the names of the members who never borrowed anything?",
        "SELECT name FROM members WHERE id NOT IN (SELECT member_id FROM loans)",
    ),
    (
        JOINS,
        "How many loans did the members from each district make? Return the district and the number.",
        "SELECT district, COUNT(*) FROM loans JOIN members ON members.id = member_id GROUP BY district",
    ),
    (
        JOINS,
        "What was the total cost of repairs of drills?",
        "SELECT SUM(cost) FROM repairs JOIN tools ON tools.id = tool_id WHERE category = 'drills'",
    ),
    (
        JOINS,
        "Which category cost the most to repair in total? Return only the category.",
        "SELECT category FROM repairs JOIN tools ON tools.id = tool_id GROUP BY category "
        "ORDER BY SUM(cost) DESC LIMIT 1",
    ),
    (
        JOINS,
        "What are the names of the tools whose repairs cost more in total than the tool itself?",
        "SELECT name FROM tools JOIN repairs ON tools.id = tool_id GROUP BY tools.id HAVING SUM(cost) > price",
    ),
    (
        JOINS,
        "How many different members borrowed a saw?",
        "SELECT COUNT(DISTINCT member_id) FROM loans JOIN tools ON tools.id = tool_id WHERE category = 'saws'",
    ),
    (
        JOINS,
        "What are the names of the tools that members have not returned yet? List every tool once.",
        "SELECT DISTINCT name FROM loans JOIN tools ON tools.id = tool_id WHERE returned_on IS NULL",
    ),
    (
        JOINS,
        "How many loans did Kaja make?",
        "SELECT COUNT(*) FROM loans JOIN members ON members.id = member_id WHERE name = 'Kaja'",
    ),
    (
        JOINS,
        "Which different categories has Leon borrowed from?",
        "SELECT DISTINCT category FROM loans JOIN tools ON tools.id = tool_id JOIN members ON members.id = member_id "
        "WHERE members.name = 'Leon'",
    ),
    (
        JOINS,
        "What is the name of the member with the most loans?",
        "SELECT name FROM loans JOIN members ON members.id = member_id GROUP BY members.id "
        "ORDER BY COUNT(*) DESC LIMIT 1",
    ),
    (
        JOINS,
        "How many tools have been both borrowed and repaired?",
        "SELECT COUNT(*) FROM tools WHERE id IN (SELECT tool_id FROM loans) AND id IN (SELECT tool_id FROM repairs)",
    ),
    (
        JOINS,
        "What is the average number of loans per tool, counting also the tools that were never borrowed?",
        "SELECT 1.0 * (SELECT COUNT(*) FROM loans) / (SELECT COUNT(*) FROM tools)",
    ),
    (
        JOINS,
        "For each category, how many of its tools were never repaired? Return the category and the number, and leave "
        "out categories without such tools.",
        "SELECT category, COUNT(*) FROM tools WHERE id NOT IN (SELECT tool_id FROM repairs) GROUP BY category",
    ),
    # Dates
    (
        DATES,
        "How many tools were bought in 2024?",
        "SELECT COUNT(*) FROM tools WHERE strftime('%Y', bought_on) = '2024'",
    ),
    (
        DATES,
        "How many loans started in March 2026?",
        "SELECT COUNT(*) FROM loans WHERE strftime('%Y-%m', lent_on) = '2026-03'",
    ),
    (
        DATES,
        "How many loans were returned after the due date?",
        "SELECT COUNT(*) FROM loans WHERE returned_on > due_on",
    ),
    (
        DATES,
        "How many days did a returned loan last on average?",
        "SELECT AVG(julianday(returned_on) - julianday(lent_on)) FROM loans WHERE returned_on IS NOT NULL",
    ),
    (
        DATES,
        "How many days did the longest returned loan last?",
        "SELECT CAST(MAX(julianday(returned_on) - julianday(lent_on)) AS INTEGER) FROM loans",
    ),
    (
        DATES,
        "How many loans started in each month of 2026? Return the month as a number from 1 to 6 "
        "and the number of loans.",
        "SELECT CAST(strftime('%m', lent_on) AS INTEGER) AS month, COUNT(*) FROM loans WHERE lent_on >= '2026-01-01' "
        "GROUP BY month",
    ),
    (
        DATES,
        "In which year did the most members join?",
        "SELECT strftime('%Y', joined_on) AS year FROM members GROUP BY year ORDER BY COUNT(*) DESC LIMIT 1",
    ),
    (
        DATES,
        "How many loans started on a Saturday or a Sunday?",
        "SELECT COUNT(*) FROM loans WHERE strftime('%w', lent_on) IN ('0', '6')",
    ),
    (
        DATES,
        "How many loans were overdue on 30 June 2026, that is not returned and with an earlier due date?",
        "SELECT COUNT(*) FROM loans WHERE returned_on IS NULL AND due_on < '2026-06-30'",
    ),
    (
        DATES,
        "What was the total cost of repairs in the first quarter of 2026?",
        "SELECT SUM(cost) FROM repairs WHERE repaired_on BETWEEN '2026-01-01' AND '2026-03-31'",
    ),
    (
        DATES,
        "How many loans were returned within 7 days from the day they started?",
        "SELECT COUNT(*) FROM loans WHERE julianday(returned_on) - julianday(lent_on) <= 7",
    ),
    (
        DATES,
        "What is the name of the member who joined most recently?",
        "SELECT name FROM members ORDER BY joined_on DESC LIMIT 1",
    ),
    (
        DATES,
        "In which month, written as YYYY-MM, was the most money spent on repairs?",
        "SELECT strftime('%Y-%m', repaired_on) AS month FROM repairs GROUP BY month ORDER BY SUM(cost) DESC LIMIT 1",
    ),
    (
        DATES,
        "How many loans started less than 30 days after the member joined?",
        "SELECT COUNT(*) FROM loans JOIN members ON members.id = member_id "
        "WHERE julianday(lent_on) - julianday(joined_on) < 30",
    ),
    (
        DATES,
        "What percentage of returned loans came back after the due date?",
        "SELECT 100.0 * SUM(returned_on > due_on) / COUNT(*) FROM loans WHERE returned_on IS NOT NULL",
    ),
    (
        DATES,
        "How many days passed between the first and the last loan?",
        "SELECT CAST(julianday(MAX(lent_on)) - julianday(MIN(lent_on)) AS INTEGER) FROM loans",
    ),
]
QUESTIONS = tuple(Question(f"q{i:02}", *row) for i, row in enumerate(_ROWS, 1))
