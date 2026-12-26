"""Twenty-four small functions with a description, a right solution, one planted mistake and two sets of tests.

The first three tests may be shown to a model. The others are kept back and decide whether a function is right.
A mistake is given as a pair: a part of the right solution and what stands there in the wrong one.
"""

from __future__ import annotations

from dataclasses import dataclass
from textwrap import dedent

SHOWN = 3


@dataclass(frozen=True)
class Task:
    name: str
    asked: str
    solution: str
    mistake: tuple[str, str]
    cases: tuple

    @property
    def shown(self) -> tuple:
        return self.cases[:SHOWN]

    @property
    def hidden(self) -> tuple:
        return self.cases[SHOWN:]

    @property
    def wrong(self) -> str:
        right, wrong = self.mistake
        assert self.solution.count(right) == 1, self.name
        return self.solution.replace(right, wrong)


def _task(name: str, asked: str, solution: str, mistake: tuple[str, str], *cases) -> Task:
    return Task(name, asked, dedent(solution).strip(), mistake, cases)


TASKS = [
    _task(
        "ranges",
        "ranges(numbers) takes a list of whole numbers in any order, possibly with repeats, and returns text with the "
        "numbers in growing order separated by commas. Three or more numbers in a row are written as first-last. "
        "Two numbers in a row are written separately. An empty list gives an empty text.",
        """
        def ranges(numbers):
            runs = []
            for number in sorted(set(numbers)):
                if runs and number == runs[-1][-1] + 1:
                    runs[-1].append(number)
                else:
                    runs.append([number])
            parts = []
            for run in runs:
                if len(run) >= 3:
                    parts.append(f"{run[0]}-{run[-1]}")
                else:
                    parts.extend(str(number) for number in run)
            return ",".join(parts)
        """,
        ("len(run) >= 3", "len(run) >= 2"),
        ([[1, 2, 3, 5]], "1-3,5"),
        ([[7, 6]], "6,7"),
        ([[]], ""),
        ([[4]], "4"),
        ([[3, 1, 2, 2, 9, 10, 11, 12]], "1-3,9-12"),
        ([[1, 2, 4, 5, 6]], "1,2,4-6"),
        ([[0, -1, -2, 5]], "-2-0,5"),
    ),
    _task(
        "working_day",
        "working_day(day, holidays) takes a date as text YYYY-MM-DD and a list of such dates. It returns the first day "
        "after the given one that is not a Saturday, not a Sunday and not in the list, in the same form.",
        """
        from datetime import date, timedelta

        def working_day(day, holidays):
            current = date.fromisoformat(day) + timedelta(days=1)
            while current.weekday() >= 5 or current.isoformat() in holidays:
                current += timedelta(days=1)
            return current.isoformat()
        """,
        ("weekday() >= 5", "weekday() > 5"),
        (["2026-03-02", []], "2026-03-03"),
        (["2026-03-06", []], "2026-03-09"),
        (["2026-03-06", ["2026-03-09"]], "2026-03-10"),
        (["2026-12-24", ["2026-12-25", "2026-12-28"]], "2026-12-29"),
        (["2026-02-28", []], "2026-03-02"),
        (["2026-12-31", ["2027-01-01"]], "2027-01-04"),
        (["2026-03-07", ["2026-03-07"]], "2026-03-09"),
    ),
    _task(
        "seconds",
        "seconds(text) reads a time such as '1h 20m 5s' and returns the number of seconds. Any of the three parts may "
        "be missing, but the order is always h, m, s, and parts are separated by one space. For any other text, also "
        "an empty one, it returns None.",
        """
        import re

        def seconds(text):
            found = re.fullmatch(r"(?:(\\d+)h)?(?: ?(\\d+)m)?(?: ?(\\d+)s)?", text)
            if not text or not found or text.startswith(" ") or re.search(r"[hm]\\d", text):
                return None
            hours, minutes, rest = (int(part or 0) for part in found.groups())
            return hours * 3600 + minutes * 60 + rest
        """,
        (' or re.search(r"[hm]\\d", text)', ""),
        (["1h 20m 5s"], 4805),
        (["45m"], 2700),
        ([""], None),
        (["2h 3s"], 7203),
        (["5s 1h"], None),
        (["90"], None),
        (["0s"], 0),
        (["1h20m"], None),
        (["100m 1s"], 6001),
    ),
    _task(
        "duration",
        "duration(seconds) takes a whole number of seconds, zero or more, and returns text such as '1h 0m 5s'. "
        "Units that are zero are left out at the beginning, but kept inside and at the end. Zero gives '0s'.",
        """
        def duration(seconds):
            hours, rest = divmod(seconds, 3600)
            minutes, rest = divmod(rest, 60)
            if hours:
                return f"{hours}h {minutes}m {rest}s"
            if minutes:
                return f"{minutes}m {rest}s"
            return f"{rest}s"
        """,
        ("if minutes:", "if minutes and rest:"),
        ([3605], "1h 0m 5s"),
        ([59], "59s"),
        ([0], "0s"),
        ([60], "1m 0s"),
        ([3600], "1h 0m 0s"),
        ([90061], "25h 1m 1s"),
        ([125], "2m 5s"),
    ),
    _task(
        "price",
        "price(amount) takes an amount as text, for example '2.675', and returns text with exactly two decimal places. "
        "Halves are always rounded away from zero, so '2.675' gives '2.68' and '-0.125' gives '-0.13'.",
        """
        from decimal import ROUND_HALF_UP, Decimal

        def price(amount):
            return str(Decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        """,
        (
            'return str(Decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))',
            'return f"{float(amount):.2f}"',
        ),
        (["2.675"], "2.68"),
        (["3"], "3.00"),
        (["-0.125"], "-0.13"),
        (["1.005"], "1.01"),
        (["0.125"], "0.13"),
        (["10.994"], "10.99"),
        (["99.995"], "100.00"),
    ),
    _task(
        "merged",
        "merged(intervals) takes a list of pairs [start, end] in any order and joins pairs that overlap or touch. "
        "[1, 3] and [3, 5] touch and become [1, 5]. It returns a list of lists in growing order.",
        """
        def merged(intervals):
            result = []
            for start, end in sorted(intervals):
                if result and start <= result[-1][1]:
                    result[-1][1] = max(result[-1][1], end)
                else:
                    result.append([start, end])
            return result
        """,
        ("max(result[-1][1], end)", "end"),
        ([[[1, 3], [2, 6]]], [[1, 6]]),
        ([[[1, 3], [3, 5]]], [[1, 5]]),
        ([[]], []),
        ([[[1, 10], [2, 3]]], [[1, 10]]),
        ([[[8, 9], [1, 2]]], [[1, 2], [8, 9]]),
        ([[[1, 10], [2, 3], [4, 11], [12, 13]]], [[1, 11], [12, 13]]),
        ([[[5, 5], [5, 5]]], [[5, 5]]),
    ),
    _task(
        "shifted",
        "shifted(text, step) moves every English letter by step places in the alphabet and goes round at its ends. "
        "Capital letters stay capital, other characters do not change, and step may be negative or larger than 26.",
        """
        def shifted(text, step):
            result = []
            for character in text:
                if "a" <= character <= "z":
                    result.append(chr((ord(character) - 97 + step) % 26 + 97))
                elif "A" <= character <= "Z":
                    result.append(chr((ord(character) - 65 + step) % 26 + 65))
                else:
                    result.append(character)
            return "".join(result)
        """,
        ("(ord(character) - 65 + step) % 26 + 65", "(ord(character) - 97 + step) % 26 + 65"),
        (["abc", 1], "bcd"),
        (["Zz!", 1], "Aa!"),
        (["abc", -1], "zab"),
        (["Hello, 5", 27], "Ifmmp, 5"),
        (["ż", 3], "ż"),
        (["XYZ", 3], "ABC"),
        (["", 4], ""),
    ),
    _task(
        "top_words",
        "top_words(text, count) returns a list of the most frequent words of a text. A word is a group of letters, and "
        "large and small letters are the same. Words are given in small letters, the most frequent first. Words with "
        "the same frequency are in alphabetical order.",
        """
        import re
        from collections import Counter

        def top_words(text, count):
            found = Counter(re.findall(r"[^\\W\\d_]+", text.lower()))
            return sorted(found, key=lambda word: (-found[word], word))[:count]
        """,
        ("(-found[word], word)", "-found[word]"),
        (["b a b", 1], ["b"]),
        (["One two. Two!", 2], ["two", "one"]),
        (["", 3], []),
        (["pear fig apple", 2], ["apple", "fig"]),
        (["a1b a", 5], ["a", "b"]),
        (["z y x z y x w", 3], ["x", "y", "z"]),
        (["Go go GO stop", 0], []),
    ),
    _task(
        "balanced",
        "balanced(text) checks the brackets (), [] and {} in a text. It returns True when every opening bracket is "
        "closed by the right one in the right order. Brackets between two double quotes are ignored. "
        "Other characters do not matter.",
        """
        def balanced(text):
            pairs = {")": "(", "]": "[", "}": "{"}
            waiting, quoted = [], False
            for character in text:
                if character == '"':
                    quoted = not quoted
                elif quoted:
                    continue
                elif character in "([{":
                    waiting.append(character)
                elif character in pairs and (not waiting or waiting.pop() != pairs[character]):
                    return False
            return not waiting
        """,
        ("return not waiting", "return True"),
        (["f(a[1])"], True),
        (["(]"], False),
        (['(")")'], True),
        (["(("], False),
        ([""], True),
        ([")("], False),
        (['"(" ('], False),
        (["{[()]}"], True),
    ),
    _task(
        "columns",
        "columns(rows, fill) turns rows into columns. Rows are lists of different lengths. Missing places are filled "
        "with the value fill. It returns a list of lists. An empty list gives an empty list.",
        """
        def columns(rows, fill):
            width = max((len(row) for row in rows), default=0)
            return [[row[i] if i < len(row) else fill for row in rows] for i in range(width)]
        """,
        ("max((len(row) for row in rows), default=0)", "len(rows[0]) if rows else 0"),
        ([[[1, 2], [3, 4]], 0], [[1, 3], [2, 4]]),
        ([[[1, 2, 3], [4]], 0], [[1, 4], [2, 0], [3, 0]]),
        ([[], 0], []),
        ([[[1], [2, 3]], None], [[1, 2], [None, 3]]),
        ([[[], []], 0], []),
        ([[["a"]], "-"], [["a"]]),
        ([[[], [5, 6]], 9], [[9, 5], [9, 6]]),
    ),
    _task(
        "luhn",
        "luhn(text) checks a card number. Spaces are ignored, any other character that is not a digit gives False, and "
        "so does a number with fewer than two digits. From the right, every second digit is doubled, and 9 is "
        "subtracted from results above 9. The number is good when the sum of all digits can be divided by 10.",
        """
        def luhn(text):
            digits = text.replace(" ", "")
            if len(digits) < 2 or not (digits.isascii() and digits.isdigit()):
                return False
            total = 0
            for place, character in enumerate(reversed(digits)):
                value = int(character)
                if place % 2 == 1:
                    value = value * 2 - 9 if value > 4 else value * 2
                total += value
            return total % 10 == 0
        """,
        ("reversed(digits)", "digits"),
        (["4539 3195 0343 6467"], True),
        (["8273 1232 7352 0569"], False),
        (["0"], False),
        (["059"], True),
        (["0 0"], True),
        (["055-444-285"], False),
        (["18"], True),
        (["91"], True),
        (["234 567 891 234"], True),
    ),
    _task(
        "middle",
        "middle(values) returns the median of a list of numbers. None in the list means a missing value and is left "
        "out. The list itself must not be changed. When no numbers are left, the result is None. For an even count "
        "it is the mean of the two middle numbers.",
        """
        def middle(values):
            known = sorted(value for value in values if value is not None)
            if not known:
                return None
            half = len(known) // 2
            if len(known) % 2:
                return known[half]
            return (known[half - 1] + known[half]) / 2
        """,
        ("if value is not None", "if value"),
        ([[3, 1, 2]], 2),
        ([[4, None, 2]], 3.0),
        ([[None]], None),
        ([[0, 0, 5]], 0),
        ([[]], None),
        ([[1, 2, 3, 10]], 2.5),
        ([[-1, None, 0, 7]], 0),
    ),
    _task(
        "shares",
        "shares(total, people) divides an amount in whole cents among people as evenly as possible. It returns a list "
        "of whole numbers whose sum is exactly the total. The larger shares come first.",
        """
        def shares(total, people):
            share, rest = divmod(total, people)
            return [share + 1] * rest + [share] * (people - rest)
        """,
        ("[share + 1] * rest + [share] * (people - rest)", "[share] * (people - rest) + [share + 1] * rest"),
        ([100, 4], [25, 25, 25, 25]),
        ([100, 3], [34, 33, 33]),
        ([0, 2], [0, 0]),
        ([2, 3], [1, 1, 0]),
        ([101, 2], [51, 50]),
        ([7, 1], [7]),
        ([1000, 7], [143, 143, 143, 143, 143, 143, 142]),
    ),
    _task(
        "snake",
        "snake(name) changes a name such as 'readFile' into 'read_file'. A group of capital letters is one word, but "
        "its last letter begins the next word when a small letter follows: 'HTTPServer' gives 'http_server'. "
        "Digits stay with the letters before them.",
        """
        import re

        def snake(name):
            name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\\1_\\2", name)
            name = re.sub(r"([a-z0-9])([A-Z])", r"\\1_\\2", name)
            return name.lower()
        """,
        ("[a-z0-9])([A-Z]", "[a-z])([A-Z]"),
        (["readFile"], "read_file"),
        (["HTTPServer"], "http_server"),
        (["name"], "name"),
        (["file2Text"], "file2_text"),
        (["parseJSON"], "parse_json"),
        (["A"], "a"),
        (["getHTTPResponseCode"], "get_http_response_code"),
    ),
    _task(
        "streak",
        "streak(values, limit) looks for the longest group of neighbouring values greater than limit. It returns a "
        "list with the index where the group starts and its length. Of two equally long groups the first one counts. "
        "When no value is greater than limit, the result is [-1, 0].",
        """
        def streak(values, limit):
            best, start = [-1, 0], 0
            for place, value in enumerate(values):
                if value <= limit:
                    start = place + 1
                elif place - start + 1 > best[1]:
                    best = [start, place - start + 1]
            return best
        """,
        ("+ 1 > best[1]", "+ 1 >= best[1]"),
        ([[1, 5, 6, 1], 4], [1, 2]),
        ([[1, 2], 4], [-1, 0]),
        ([[], 0], [-1, 0]),
        ([[5, 5, 1, 5, 5], 4], [0, 2]),
        ([[1, 9, 1, 9, 9, 9], 4], [3, 3]),
        ([[4, 4], 4], [-1, 0]),
        ([[7], 4], [0, 1]),
    ),
    _task(
        "changes",
        "changes(old, new) compares two lists of names. It returns a dictionary with the keys 'added' and 'removed'. "
        "Repeats count: from ['a'] to ['a', 'a'] one 'a' was added. Both lists in the result are in "
        "alphabetical order.",
        """
        from collections import Counter

        def changes(old, new):
            before, after = Counter(old), Counter(new)
            return {
                "added": sorted((after - before).elements()),
                "removed": sorted((before - after).elements()),
            }
        """,
        ("sorted((after - before).elements())", "sorted(set(new) - set(old))"),
        ([["a"], ["a", "b"]], {"added": ["b"], "removed": []}),
        ([["a"], ["a", "a"]], {"added": ["a"], "removed": []}),
        ([[], []], {"added": [], "removed": []}),
        ([["b", "a", "a"], ["a"]], {"added": [], "removed": ["a", "b"]}),
        ([["x"], ["z", "y"]], {"added": ["y", "z"], "removed": ["x"]}),
        ([["a", "b"], ["b", "a"]], {"added": [], "removed": []}),
        ([["a"], ["b", "b"]], {"added": ["b", "b"], "removed": ["a"]}),
    ),
    _task(
        "wrapped",
        "wrapped(text, width) breaks a text into lines of at most width characters and returns a list of lines. As "
        "many words as possible go into each line, separated by one space. A word longer than width is cut into pieces "
        "of width characters, and such a word starts on a new line. Its last piece may be followed by more words.",
        """
        def wrapped(text, width):
            lines, line = [], ""
            for word in text.split():
                if line and len(line) + 1 + len(word) <= width:
                    line += " " + word
                    continue
                if line:
                    lines.append(line)
                while len(word) > width:
                    lines.append(word[:width])
                    word = word[width:]
                line = word
            return lines + [line] if line else lines
        """,
        ("len(line) + 1 + len(word) <= width", "len(line) + 1 + len(word) < width"),
        (["one two three", 7], ["one two", "three"]),
        (["abcdef", 4], ["abcd", "ef"]),
        (["", 5], []),
        (["a b c", 1], ["a", "b", "c"]),
        (["to abcdefgh i", 4], ["to", "abcd", "efgh", "i"]),
        (["abcde f", 4], ["abcd", "e f"]),
        (["ab cd ef", 5], ["ab cd", "ef"]),
        (["  two   gaps ", 20], ["two gaps"]),
    ),
    _task(
        "versions",
        "versions(names) sorts a list of version numbers such as '1.10' and '1.9' from the oldest to the newest. Parts "
        "are compared as numbers. A missing part counts as zero, and versions that are then equal keep their order. "
        "The list itself must not be changed.",
        """
        def versions(names):
            def key(name):
                parts = [int(part) for part in name.split(".")]
                while parts and parts[-1] == 0:
                    parts.pop()
                return parts
            return sorted(names, key=key)
        """,
        ('[int(part) for part in name.split(".")]', '[part for part in name.split(".")]'),
        ([["1.10", "1.9"]], ["1.9", "1.10"]),
        ([["2.0", "1.0.1"]], ["1.0.1", "2.0"]),
        ([[]], []),
        ([["1.0", "1"]], ["1.0", "1"]),
        ([["1.0.0", "1.0.1", "1"]], ["1.0.0", "1", "1.0.1"]),
        ([["10", "9.9.9", "2"]], ["2", "9.9.9", "10"]),
        ([["0.1", "0.0.9"]], ["0.0.9", "0.1"]),
    ),
    _task(
        "column_name",
        "column_name(number) gives the name of a spreadsheet column: 1 is 'A', 26 is 'Z', 27 is 'AA', 28 is 'AB'. "
        "For numbers below 1 it returns an empty text.",
        """
        def column_name(number):
            name = ""
            while number > 0:
                number, letter = divmod(number - 1, 26)
                name = chr(65 + letter) + name
            return name
        """,
        ("divmod(number - 1, 26)", "divmod(number, 26)"),
        ([1], "A"),
        ([28], "AB"),
        ([0], ""),
        ([26], "Z"),
        ([52], "AZ"),
        ([702], "ZZ"),
        ([703], "AAA"),
    ),
    _task(
        "clock_angle",
        "clock_angle(hour, minute) returns the smaller angle in degrees between the two hands of a clock. The hour "
        "hand moves slowly between the hours. The hour may be from 0 to 23.",
        """
        def clock_angle(hour, minute):
            angle = abs((hour % 12) * 30 + minute * 0.5 - minute * 6)
            return min(angle, 360 - angle)
        """,
        ("min(angle, 360 - angle)", "angle"),
        ([3, 0], 90),
        ([12, 30], 165),
        ([0, 0], 0),
        ([9, 0], 90),
        ([15, 15], 7.5),
        ([11, 5], 57.5),
        ([23, 59], 5.5),
    ),
    _task(
        "fewest_coins",
        "fewest_coins(amount, coins) returns the smallest number of coins that make up the amount exactly. Every kind "
        "of coin may be used many times. When it is not possible, the result is -1. The amount 0 needs 0 coins.",
        """
        def fewest_coins(amount, coins):
            best = [0] + [None] * amount
            for value in range(1, amount + 1):
                ways = [best[value - coin] for coin in coins if coin <= value and best[value - coin] is not None]
                best[value] = min(ways) + 1 if ways else None
            return -1 if best[amount] is None else best[amount]
        """,
        ("if coin <= value and", "if coin < value and"),
        ([7, [1, 2, 5]], 2),
        ([3, [2]], -1),
        ([0, [5]], 0),
        ([6, [1, 3, 4]], 2),
        ([11, [5, 2]], 4),
        ([30, [1, 15, 25]], 2),
        ([4, []], -1),
    ),
    _task(
        "fields",
        "fields(line) splits one line of a CSV file at commas and returns a list of texts. A field may stand in double "
        "quotes: then commas inside it do not split, and two double quotes inside it mean one. The outer quotes are "
        "removed. An empty line gives a list with one empty text.",
        """
        def fields(line):
            result, current, quoted, place = [], "", False, 0
            while place < len(line):
                character = line[place]
                if quoted and character == '"' and line[place + 1 : place + 2] == '"':
                    current += '"'
                    place += 1
                elif character == '"':
                    quoted = not quoted
                elif character == "," and not quoted:
                    result.append(current)
                    current = ""
                else:
                    current += character
                place += 1
            return result + [current]
        """,
        ("return result + [current]", "return result + [current] if current else result"),
        (["a,b"], ["a", "b"]),
        (['"a,b",c'], ["a,b", "c"]),
        ([""], [""]),
        (["a,,b"], ["a", "", "b"]),
        (['"say ""hi""",x'], ['say "hi"', "x"]),
        (["a,"], ["a", ""]),
        (['"",z'], ["", "z"]),
    ),
    _task(
        "ordinal",
        "ordinal(number) takes a positive whole number and returns it with its English ending: 1st, 2nd, 3rd, 4th, "
        "11th, 21st, 112th.",
        """
        def ordinal(number):
            if number % 100 in (11, 12, 13):
                return f"{number}th"
            return f"{number}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(number % 10, 'th') }"
        """,
        ("number % 100 in (11, 12, 13)", "number in (11, 12, 13)"),
        ([1], "1st"),
        ([11], "11th"),
        ([22], "22nd"),
        ([113], "113th"),
        ([103], "103rd"),
        ([10], "10th"),
        ([1012], "1012th"),
        ([121], "121st"),
    ),
    _task(
        "seats",
        "seats(rows, taken) looks for free places in a cinema. rows is a list with the number of seats in each row, "
        "taken is a list of texts such as '2-5' (row 2, seat 5, both counted from 1). It returns a list with the "
        "number of free seats in each row. Texts that name a row or a seat that does not exist, and repeats, "
        "are ignored.",
        """
        def seats(rows, taken):
            free = list(rows)
            for name in set(taken):
                row, seat = map(int, name.split("-"))
                if 1 <= row <= len(rows) and 1 <= seat <= rows[row - 1]:
                    free[row - 1] -= 1
            return free
        """,
        ("in set(taken)", "in taken"),
        ([[3, 4], ["1-1", "2-4"]], [2, 3]),
        ([[3], ["1-9", "5-1"]], [3]),
        ([[], []], []),
        ([[2, 2], ["1-1", "1-1"]], [1, 2]),
        ([[2], ["1-0", "0-1"]], [2]),
        ([[1, 1, 1], ["3-1"]], [1, 1, 0]),
        ([[5], ["1-5", "1-4", "1-5"]], [3]),
    ),
]
BY_NAME = {task.name: task for task in TASKS}
