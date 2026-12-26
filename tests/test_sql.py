"""The questions about the tool library answered a second time without SQL, and the rules that grade a query."""

from collections import Counter
from datetime import date
from statistics import mean, median

import pytest

from promptlab import sql
from promptlab.toolshare import QUESTIONS, SCHEMA, SEEDS, tables


class Library:
    """The rows as dictionaries, with the tool and the member put into every loan and repair."""

    def __init__(self, seed: int) -> None:
        rows = tables(seed)
        self.tools = [dict(zip(("id", "name", "category", "price", "bought"), r, strict=True)) for r in rows["tools"]]
        self.members = [dict(zip(("id", "name", "district", "joined"), r, strict=True)) for r in rows["members"]]
        tool, member = ({x["id"]: x for x in found} for found in (self.tools, self.members))
        self.loans = [
            {"tool": tool[t], "member": member[m], "lent": day(a), "due": day(b), "back": day(c)}
            for _, t, m, a, b, c in rows["loans"]
        ]
        self.repairs = [{"tool": tool[t], "day": day(d), "cost": cost} for _, t, d, cost in rows["repairs"]]
        self.back = [loan for loan in self.loans if loan["back"]]
        self.days = [(loan["back"] - loan["lent"]).days for loan in self.back]

    def borrowed(self) -> set[str]:
        return {loan["tool"]["name"] for loan in self.loans}

    def repaired(self) -> set[str]:
        return {repair["tool"]["name"] for repair in self.repairs}

    def costs(self, key) -> Counter:
        found = Counter()
        for repair in self.repairs:
            found[key(repair)] += repair["cost"]
        return found


def day(text):
    return date.fromisoformat(text) if text else None


def first(counts: Counter):
    """The only winner. A tie would make the question unclear, so it is an error."""
    (name, most), (_, second) = counts.most_common(2)
    assert most > second
    return name


def each(names) -> list[tuple]:
    return [(name,) for name in names]


BY_HAND = [
    lambda x: len(x.tools),
    lambda x: sum(t["category"] == "garden" for t in x.tools),
    lambda x: max(t["price"] for t in x.tools),
    lambda x: first(Counter({t["name"]: t["price"] for t in x.tools})),
    lambda x: sum(t["price"] for t in x.tools if t["category"] == "saws"),
    lambda x: sum(t["price"] > 500 for t in x.tools),
    lambda x: sum(m["district"] == "North" for m in x.members),
    lambda x: first(Counter(m["district"] for m in x.members)),
    lambda x: list(averages(x).items()),
    lambda x: len(x.loans) - len(x.back),
    lambda x: sum(r["cost"] for r in x.repairs),
    lambda x: len(x.repaired()),
    lambda x: each(name for name, price in averages(x).items() if price > 400),
    lambda x: each(cheapest(x, 3)),
    lambda x: sum(count > 8 for count in Counter(loan["member"]["id"] for loan in x.loans).values()),
    lambda x: median(t["price"] for t in x.tools),
    # Joins
    lambda x: sum(loan["tool"]["category"] == "ladders" for loan in x.loans),
    lambda x: first(Counter(loan["tool"]["name"] for loan in x.loans)),
    lambda x: each({t["name"] for t in x.tools} - x.borrowed()),
    lambda x: each({m["name"] for m in x.members} - {loan["member"]["name"] for loan in x.loans}),
    lambda x: list(Counter(loan["member"]["district"] for loan in x.loans).items()),
    lambda x: x.costs(lambda r: r["tool"]["category"])["drills"],
    lambda x: first(x.costs(lambda r: r["tool"]["category"])),
    lambda x: each(t["name"] for t in x.tools if x.costs(lambda r: r["tool"]["name"])[t["name"]] > t["price"]),
    lambda x: len({loan["member"]["id"] for loan in x.loans if loan["tool"]["category"] == "saws"}),
    lambda x: each({loan["tool"]["name"] for loan in x.loans if not loan["back"]}),
    lambda x: sum(loan["member"]["name"] == "Kaja" for loan in x.loans),
    lambda x: each({loan["tool"]["category"] for loan in x.loans if loan["member"]["name"] == "Leon"}),
    lambda x: first(Counter(loan["member"]["name"] for loan in x.loans)),
    lambda x: len(x.borrowed() & x.repaired()),
    lambda x: len(x.loans) / len(x.tools),
    lambda x: list(Counter(t["category"] for t in x.tools if t["name"] not in x.repaired()).items()),
    # Dates
    lambda x: sum(t["bought"].startswith("2024") for t in x.tools),
    lambda x: sum((loan["lent"].year, loan["lent"].month) == (2026, 3) for loan in x.loans),
    lambda x: sum(loan["back"] > loan["due"] for loan in x.back),
    lambda x: mean(x.days),
    lambda x: max(x.days),
    lambda x: list(Counter(loan["lent"].month for loan in x.loans if loan["lent"].year == 2026).items()),
    lambda x: first(Counter(m["joined"][:4] for m in x.members)),
    lambda x: sum(loan["lent"].weekday() >= 5 for loan in x.loans),
    lambda x: sum(not loan["back"] and loan["due"] < date(2026, 6, 30) for loan in x.loans),
    lambda x: sum(r["cost"] for r in x.repairs if r["day"].year == 2026 and r["day"].month <= 3),
    lambda x: sum(days <= 7 for days in x.days),
    lambda x: first(Counter({m["name"]: day(m["joined"]).toordinal() for m in x.members})),
    lambda x: first(x.costs(lambda r: f"{r['day']:%Y-%m}")),
    lambda x: sum((loan["lent"] - day(loan["member"]["joined"])).days < 30 for loan in x.loans),
    lambda x: 100 * sum(loan["back"] > loan["due"] for loan in x.back) / len(x.back),
    lambda x: (max(loan["lent"] for loan in x.loans) - min(loan["lent"] for loan in x.loans)).days,
]


def averages(x) -> dict[str, float]:
    kinds = {t["category"] for t in x.tools}
    return {kind: mean(t["price"] for t in x.tools if t["category"] == kind) for kind in kinds}


def cheapest(x, number: int) -> list[str]:
    order = sorted(x.tools, key=lambda t: t["price"])
    assert order[number - 1]["price"] < order[number]["price"]
    return [t["name"] for t in order[:number]]


@pytest.mark.parametrize("seed", SEEDS)
def test_every_answer_is_found_again_without_sql(seed):
    library = Library(seed)
    for question, solve in zip(QUESTIONS, BY_HAND, strict=True):
        found = solve(library)
        found = found if isinstance(found, list) else [(found,)]
        rows, error = sql.run(question.sql, seed)
        assert not error
        assert sql.same(rows, found), (question.id, question.text, rows, found)


def test_the_right_queries_are_right_and_no_other_question_has_the_same_answer():
    for question in QUESTIONS:
        assert sql.grade(question.id, question.sql) == sql.RIGHT
        others = [q.id for q in QUESTIONS if q != question and sql.grade(question.id, q.sql) == sql.RIGHT]
        assert others == [], question.id


def test_a_query_may_only_read():
    for query in ("DROP TABLE tools", "DELETE FROM loans", "UPDATE tools SET price = 0", "PRAGMA user_version = 3"):
        assert sql.run(query)[0] is None, query
    assert sql.run("SELECT COUNT(*) FROM tools") == ([(30,)], "")


def test_a_query_that_never_ends_is_stopped():
    endless = "WITH RECURSIVE a(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM a) SELECT COUNT(*) FROM a"
    assert sql.run(endless) == (None, "interrupted")
    assert sql.run("SELECT 1") == ([(1,)], "")


@pytest.mark.parametrize(
    ("rows", "wanted", "equal"),
    [
        ([(1, "a"), (2, "b")], [(2, "b"), (1, "a")], True),  # another order
        ([("a", 1)], [(1, "a")], True),  # other order of columns
        ([("x", 5)], [(5,)], True),  # one column more
        ([(5,), (6,)], [(5,)], False),  # one row more
        ([(5,), (5,)], [(5,)], False),
        ([("2024",)], [(2024,)], True),
        ([(14.46,)], [(14.458333,)], True),
        ([(0.5069,)], [(50.69,)], False),
        ([(None,)], [(0,)], False),
        ([], [(0,)], False),
        (None, [(0,)], False),
    ],
)
def test_equal_results(rows, wanted, equal):
    assert sql.same(rows, wanted) == equal


def test_a_result_that_is_right_by_luck_does_not_count():
    price = QUESTIONS[2]
    assert sql.grade(price.id, "SELECT 850.0") == sql.WRONG
    assert sql.right_by_luck(price.id, "SELECT 850.0")
    assert not sql.right_by_luck(price.id, "SELECT 851.0")
    assert not sql.right_by_luck(price.id, price.sql)
    assert sql.grade(price.id, "SELECT YEAR(bought_on) FROM tools") == sql.REFUSED


@pytest.mark.parametrize(
    ("reply", "query"),
    [
        ("```sql\nSELECT 1\n```", "SELECT 1"),
        ("First try:\n```sql\nSELECT 1\n```\nBetter:\n```\nSELECT 2;\n```", "SELECT 2;"),
        ("```sql\nSELECT 1", "SELECT 1"),
        ("The query is: select name from tools", "select name from tools"),
        ("I cannot do it.", ""),
    ],
)
def test_finding_the_query(reply, query):
    assert sql.find_query(reply) == query


@pytest.mark.parametrize(
    ("reply", "value", "said"),
    [
        ("There are 13 tools.", 13, True),
        ("There are 130 tools.", 13, False),
        ("On average 14.46 days.", 14.458333, True),
        ("About 14 days.", 14.458333, True),
        ("It cost 1,711.5 zloty.", 1711.5, True),
        ("It was Spade 3.", "Spade 3", True),
        ("It was Spade 31.", "Spade 3", False),
        ("In 2023.", "2023", True),
        ("In 2025-10.", "2025-10", True),
        ("In October 2025.", "2025-10", True),
        ("In November 2025.", "2025-10", False),
        ("On average 5.3333 loans.", 5.333333, True),
        ("On average 5.34 loans.", 5.333333, False),
        ("Six members did.", 6, True),
        ("Sixty members did.", 6, False),
    ],
)
def test_a_value_in_a_sentence(reply, value, said):
    assert sql.says(reply, value) == said


def test_the_model_sees_the_whole_schema_and_not_the_answer():
    text = sql.first_chat(QUESTIONS[15])[-1]["content"]
    assert SCHEMA in text and QUESTIONS[15].text in text
    assert QUESTIONS[15].sql not in text and "455" not in text


def test_the_median_does_not_depend_on_the_version_of_sqlite():
    assert sql.run("SELECT median(price) FROM tools") == ([(455.5,)], "")
    assert sql.run("SELECT median(price) FROM tools WHERE price < 0") == ([(None,)], "")
