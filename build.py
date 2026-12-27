"""Rebuild the AAAI-26 technical proceedings index from public metadata."""

import argparse
from collections import Counter, defaultdict
from html import unescape
import json
from pathlib import Path
import re
import time
import unicodedata

from bs4 import BeautifulSoup
import requests


ARCHIVE = "https://aaai.org/proceeding/aaai-40-2026/"
AWARDS = "https://aaai.org/about-aaai/aaai-awards/aaai-conference-paper-awards-and-recognition/"
ARTICLE = "https://ojs.aaai.org/index.php/AAAI/article/view/"
CROSSREF = "https://api.crossref.org/journals/2374-3468/works"
OPENALEX = "https://api.openalex.org/works"
TRACKS = {
    "Main Technical Track": 4149,
    "AI Alignment": 106,
    "AI for Social Impact": 162,
}
AWARD_HEADINGS = {
    "AAAI-26 Outstanding Paper Awards": "Outstanding Paper Award",
    "AAAI-26 Best Paper Award – AI Alignment Track": "Best Paper Award – AI Alignment",
    "AAAI-26 Best Paper Award – AI for Social Impact Track": "Best Paper Award – AI for Social Impact",
    "AAAI-26 Best Poster Award": "Best Poster Award",
}
AWARD_COUNTS = dict(zip(AWARD_HEADINGS.values(), (5, 1, 2, 4)))


# Public AAAI Press headings and award titles captured on 27 December 2026.
# Used only when the corresponding source page is temporarily unavailable.
ISSUE_SECTIONS = {
    1: ["Application Domains I"],
    2: ["Application Domains II"],
    3: ["Cognitive Modeling & Cognitive Systems"],
    4: ["Computer Vision I"],
    5: ["Computer Vision II"],
    6: ["Computer Vision III"],
    7: ["Computer Vision IV"],
    8: ["Computer Vision V"],
    9: ["Computer Vision VI"],
    10: ["Computer Vision VII"],
    11: ["Computer Vision VIII"],
    12: ["Computer Vision IX"],
    13: ["Computer Vision X"],
    14: ["Computer Vision XI"],
    15: ["Computer Vision XII"],
    16: ["Computer Vision XIII"],
    17: ["Constraint Satisfaction and Optimization", "Data Mining & Knowledge Management I"],
    18: ["Data Mining & Knowledge Management II"],
    19: ["Data Mining & Knowledge Management III"],
    20: ["Game Theory and Economic Paradigms"],
    21: ["Humans and AI"],
    22: ["Intelligent Robotics"],
    23: ["Knowledge Representation and Reasoning"],
    24: ["Machine Learning I"],
    25: ["Machine Learning II"],
    26: ["Machine Learning III"],
    27: ["Machine Learning IV"],
    28: ["Machine Learning V"],
    29: ["Machine Learning VI"],
    30: ["Machine Learning VII"],
    31: ["Machine Learning VIII"],
    32: ["Machine Learning IX"],
    33: ["Machine Learning X"],
    34: ["Machine Learning XI"],
    35: ["Multiagent Systems"],
    36: ["Natural Language Processing I"],
    37: ["Natural Language Processing II"],
    38: ["Natural Language Processing III"],
    39: ["Natural Language Processing IV"],
    40: ["Natural Language Processing V"],
    41: ["Natural Language Processing VI"],
    42: ["Philosophy and Ethics of AI"],
    43: ["Planning, Routing, and Scheduling", "Reasoning under Uncertainty", "Search and Optimization"],
    44: ["AI Alignment"],
    45: ["AI for Social Impact I"],
    46: ["AI for Social Impact II", "Senior Member Presentation"],
}
AWARDED_TITLES = {
    "Outstanding Paper Award": [
        "Model Change for Description Logic Concepts",
        "Causal Structure Learning for Dynamical Systems with Theoretical Score Analysis",
        "ReconVLA: Reconstructive Vision-Language-Action Model as Effective Robot Perceiver",
        "High-Pass Matters: Theoretical Insights and Sheaflet-Based Design for Hypergraph Neural Networks",
        "LLM2CLIP: Powerful Language Model Unlocks Richer Cross-Modality Representation",
    ],
    "Best Paper Award – AI Alignment": [
        "On the Alignment of Large Language Models with Global Human Opinion",
    ],
    "Best Paper Award – AI for Social Impact": [
        "PlantTraitNet: An Uncertainty-Aware Multimodal Framework for Global-Scale Plant Trait Inference from Citizen Science Data",
        "Generalizable Slum Detection from Satellite Imagery with Mixture-of-Experts",
    ],
    "Best Poster Award": [
        "MindCross: Fast New Subject Adaptation with Limited Data for Cross-subject Video Reconstruction from Brain Signals",
        "CAMAR: Continuous Actions Multi-Agent Routing",
        "Preference Elicitation for Step-Wise Explanations in Logic Puzzles",
        "Fractured Glass, Failing Cameras: Simulating PhysicsBased Adversarial Samples for Autonomous Driving Systems",
    ],
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def clean(s):
    return " ".join(unescape(s or "").split())


def key(s):
    value = unicodedata.normalize("NFKD", clean(s)).casefold()
    return "".join(c for c in value if c.isalnum())


def download(client, url, params=None):
    for pause in (4, 12, 30, 0):
        try:
            response = client.get(url, params=params, timeout=(12, 120))
            response.raise_for_status()
            return response
        except requests.HTTPError as exc:
            if not pause or exc.response.status_code not in (429, 500, 502, 503, 504):
                raise
        except requests.RequestException:
            if not pause:
                raise
        time.sleep(pause)


def crossref_works(client):
    params = {
        "filter": "from-pub-date:2026-01-01,until-pub-date:2026-12-31",
        "select": "title,DOI,author,issue,volume,page", "rows": 500, "cursor": "*",
    }
    rows = []
    while True:
        result = download(client, CROSSREF, params).json()["message"]
        rows.extend(p for p in result["items"] if p.get("volume") == "40")
        if len(result["items"]) < params["rows"] or len(rows) >= result["total-results"]:
            break
        params["cursor"] = result["next-cursor"]
        time.sleep(1)
    return rows


def sections(raw):
    soup = BeautifulSoup(raw, "html.parser")
    names = defaultdict(list)
    issue_numbers = {}
    for link in soup.select('a[href*="/AAAI/issue/view/"]'):
        url = link["href"].split("#")[0].rstrip("/")
        if "#" not in link["href"]:
            match = re.match(r"Vol 40 No\. (\d+):", clean(link.get_text(" ", strip=True)))
            if match:
                issue_numbers[url] = int(match[1])
            continue
        number = issue_numbers[url]
        if 1 <= number <= 46:
            name = clean(link.get_text(" ", strip=True))
            names[number].append(re.sub(r"^AAAI (Technical|Special) Track on ", "", name))
    require(set(names) == set(range(1, 47)), "Review AAAI Press issue links")
    require(names[46][-1] == "Senior Member Presentation", "Review issue 46 boundary")
    require(sum(map(len, names.values())) == 50, "Unexpected number of sections")
    return names


def awards(raw):
    soup = BeautifulSoup(raw, "html.parser")
    result = {}
    for heading in soup.select("h4"):
        award = AWARD_HEADINGS.get(clean(heading.get_text(" ", strip=True)))
        if not award:
            continue
        for el in heading.find_next_siblings():
            if el.name in ("h2", "h3", "h4"):
                break
            if el.name == "p" and el.strong:
                result[key(el.strong.get_text(" ", strip=True))] = award
    require(Counter(result.values()) == AWARD_COUNTS, "Review AAAI award headings and titles")
    return result


def source_page(client, url, parse, fallback):
    try:
        raw = download(client, url).content
    except requests.RequestException as exc:
        print(f"{exc}. Using the reviewed AAAI-26 metadata snapshot.", flush=True)
        return fallback
    result = parse(raw)
    require(result == fallback, f"Check for changed AAAI-26 metadata at {url}")
    return result


def pages(work):
    return tuple(int(x) for x in work["page"].split("-"))


def index_works(works, headings, prizes):
    require(len(works) == len({w["DOI"] for w in works}) == 4920, "Review volume 40 coverage")
    result = []
    for issue in range(1, 47):
        group = sorted((w for w in works if int(w["issue"]) == issue), key=pages)
        # Each additional section in a mixed issue follows a one-page divider.
        # Check these breaks explicitly rather than assuming that article IDs
        # are sequential across the volume.
        breaks = [pages(b)[0] for a, b in zip(group, group[1:]) if pages(b)[0] != pages(a)[1] + 1]
        expected = {17: [14441], 43: [36601, 36785], 46: [39666]}.get(issue, [])
        require(breaks == expected and len(headings[issue]) == len(breaks) + 1,
                f"Review section starts in issue {issue}")
        for work in group:
            start, _ = pages(work)
            section = headings[issue][sum(start >= n for n in breaks)]
            if section == "Senior Member Presentation":
                continue
            track = "Main Technical Track" if issue < 44 else (
                "AI Alignment" if issue == 44 else "AI for Social Impact")
            doi = work["DOI"].lower()
            article_id = doi.rsplit(".", 1)[1]
            title = clean(work["title"][0])
            authors = [clean(a.get("given", "") + " " + a["family"]) for a in work["author"]]
            item = {
                "id": article_id, "title": title, "authors": authors,
                "session": section, "code": f"40.{issue}", "type": track,
                "url": ARTICLE + article_id, "doi": doi,
            }
            if key(title) in prizes:
                item["award"] = prizes[key(title)]
            result.append(item)
    return result


def openalex_works(client):
    params = {
        "filter": "primary_location.source.issn:2374-3468,publication_year:2026",
        "select": "doi,authorships,title", "per_page": 200, "page": 1,
    }
    while True:
        result = download(client, OPENALEX, params).json()
        for work in result["results"]:
            yield {
                "doi": work.get("doi"), "title": work.get("title"),
                "authors": [(a.get("raw_author_name"), a.get("raw_affiliation_strings"))
                            for a in work["authorships"]],
            }
        if params["page"] * params["per_page"] >= result["meta"]["count"]:
            break
        params["page"] += 1
        time.sleep(0.5)


def add_affiliations(items, works):
    wanted = {p["doi"]: p for p in items}
    for work in works:
        doi = (work["doi"] or "").lower().removeprefix("https://doi.org/")
        if doi not in wanted:
            continue
        item = wanted[doi]
        require(key(item["title"]) == key(work["title"]), f"Review OpenAlex title for {doi}")
        require([key(a) for a in item["authors"]] == [key(a) for a, _ in work["authors"]],
                f"Review OpenAlex byline for {doi}")
        labels = {}
        for _, affiliations in work["authors"]:
            for group in affiliations or []:
                for raw in group.splitlines():
                    name = clean(raw.replace("\u200c", "").replace(r"\&", "&"))
                    if name:
                        labels.setdefault(name.casefold(), name)
        item["affiliations"] = list(labels.values())
    missing = [p["doi"] for p in items if not p.get("affiliations")]
    require(not missing, f"Check {len(missing)} missing OpenAlex entries, including {missing[:3]}")


def validate(items):
    required = {"id", "title", "authors", "affiliations", "session", "code", "type", "url", "doi"}
    for field in ("id", "title", "doi", "url"):
        require(len(items) == len({p[field] for p in items}) == 4417, f"Review {field} coverage")
    require(len({i["session"] for i in items}) == 49, "Unexpected section count")
    require(len({i["code"] for i in items}) == 46, "Unexpected issue count")
    require(Counter(p["type"] for p in items) == TRACKS, "Review technical tracks")
    require(Counter(p["award"] for p in items if "award" in p) == AWARD_COUNTS,
            "Review award matches")
    require(sum(len(p["authors"]) for p in items) == 25072, "Review byline coverage")
    for p in items:
        require(required <= p.keys() <= required | {"award"}, p["id"])
        require(all(p.values()) and all(p["authors"]) and all(p["affiliations"]), p["id"])
        require(len(p["affiliations"]) == len({a.casefold() for a in p["affiliations"]}), p["id"])
        require(re.fullmatch(r"\d+", p["id"]) and p["url"] == ARTICLE + p["id"], p["id"])
        volume, issue = p["code"].split(".")
        require(volume == "40" and 1 <= int(issue) <= 46, p["code"])
        require(p["doi"] == f"10.1609/aaai.v40i{issue}." + p["id"], p["doi"])
        # Lab labels such as MMLab@HKUST are public institution names.
        text = json.dumps(p, ensure_ascii=False)
        require(not re.search(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}|mailto:|\.pdf\b|abstract:", text, re.I),
                p["id"])
        require(text.count("https://") == 1 and "http://" not in text, p["id"])
    print(f"{len(items)} papers, 49 sections, 12 awards, all with affiliations and DOIs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("data.json"))
    parser.add_argument("--check", action="store_true", help="Validate existing JSON offline")
    args = parser.parse_args()
    if args.check:
        validate(json.loads(args.output.read_text(encoding="utf-8")))
        return
    with requests.Session() as client:
        headings = source_page(client, ARCHIVE, sections, ISSUE_SECTIONS)
        winners = {key(t): prize for prize, titles in AWARDED_TITLES.items() for t in titles}
        prizes = source_page(client, AWARDS, awards, winners)
        print("Reading volume 40 metadata from Crossref", flush=True)
        items = index_works(crossref_works(client), headings, prizes)
        print("Matching public OpenAlex affiliations to the proceedings", flush=True)
        add_affiliations(items, openalex_works(client))
    validate(items)
    args.output.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
