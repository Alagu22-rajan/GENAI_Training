"""Refresh the Markdown only after checking the TNAU table layout."""

import re
from pathlib import Path
import requests
from lxml import html

URL = "https://agritech.tnau.ac.in/expert_system/paddy/Schemes.html#cs"
FILE = Path(__file__).with_name("schemes.md")


def clean(element):
    return (
        " ".join(" ".join(element.itertext()).split())
        .replace("&amp;", "&")
        .replace("otherFarm", "other Farm")
        .replace("Certifiedseeds", "Certified seeds")
    )


def convert(raw):
    tables = html.fromstring(raw).xpath("//table")
    if (
        len(tables) != 25
        or "Seed Multiplication" not in clean(tables[4])
        or "Central Schemes" not in clean(tables[21])
    ):
        raise ValueError(
            "TNAU layout changed. Review table mappings before refreshing."
        )
    rows = [
        [[clean(c) for c in r.xpath("td|th")] for r in t.xpath(".//tr")] for t in tables
    ]
    out = [
        "# Paddy schemes | TNAU Agritech",
        URL,
        "Historical portal snapshot. Verify current availability and rates with the department.",
    ]

    def add(scope, title, facts):
        out.append("## " + scope + " | " + re.sub(r"^\w[.]\s*", "", title))
        out.append(
            "\n".join("- " + key + ": " + value for key, value in facts if value)
        )

    ag = rows[4]
    for heading, start, end in [
        (1, 3, 7),
        (8, 9, 12),
        (12, 13, 17),
        (17, 18, 22),
        (22, 23, 24),
    ]:
        facts = []
        for benefit, rule, official in ag[start:end]:
            parts = re.split(
                r" (?=Inputs for the Demonstration|Production incentive|Distribution subsidy|Incentives for|Plant Protection Chemicals|Distribution of Transplanter)",
                benefit,
            )
            facts.extend(("Benefit", p) for p in parts)
            facts.extend([("Eligibility", rule), ("Contact", official)])
        add("Tamil Nadu", ag[heading][0], facts)

    for index in (5, 6, 8, 11, 12):
        title = rows[index][0][-1]
        facts = []
        if index == 11:
            area = clean(tables[11].getprevious()).split("Programme ", 2)
            title = area[0] + "Programme " + area[1] + "Programme"
            facts.append(("Area", area[2]))
        for k in {5: [5], 6: [6, 7], 8: [8, 9, 10], 11: [11], 12: [12, 13, 14]}[index]:
            for row in rows[k]:
                key = row[0]
                if k == 7:
                    if key.isdigit():
                        facts.append(
                            ("Hire", row[1] + " • Rs. " + row[2] + " per hour")
                        )
                elif k == 9:
                    if key.isdigit():
                        facts.append(("Works", row[1] + " — " + row[2]))
                elif k == 13:
                    if key != "Description":
                        for j, val in enumerate(row[1:], 1):
                            group = rows[k][0][j] if len(row) == 3 else "shared cell"
                            facts.append(("Benefit", key + " (" + group + ") " + val))
                elif row[-1] and key != "Name of Scheme":
                    label = (
                        "Contact"
                        if key.startswith("Officer")
                        else "Benefit" if key.startswith("Benefits") else key
                    )
                    facts.append((label, row[-1]))
        add("Tamil Nadu", title, facts)

    for k in (22, 23):
        for name, eligible, details in rows[k][1:]:
            add(
                "Central",
                "Institutional Credit Facilities — " + name,
                [("Eligibility", eligible), ("Facilities", details)],
            )
    sections = re.split(
        r"(?:Top )?[2345]\.\s*(?=Integrated Cereal|Minikit Programme|Minimum support|National Agricult)",
        clean(tables[21]),
    )
    if len(sections) != 5:
        raise ValueError("Review central headings")
    for part, marker in zip(
        sections[1:],
        ["Sponsored by", "Sponsored by", "Minimum price", "Beneficiaries:"],
    ):
        title, _, body = part.partition(marker)
        if not body:
            raise ValueError(part[:100])
        add(
            "Central",
            title.strip().replace("Agricult-ural", "Agricultural"),
            [("Details", marker + body.removesuffix(" Top"))],
        )
    return "\n\n".join(out) + "\n"


if __name__ == "__main__":
    response = requests.get(
        URL.split("#")[0], timeout=60, headers={"User-Agent": "PaddyAI-Education/1.0"}
    )
    response.raise_for_status()
    content = convert(response.content)
    FILE.write_text(content, encoding="utf8")
    print("Saved", content.count("## "), "entries to", FILE)
