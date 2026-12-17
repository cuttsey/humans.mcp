# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=2,<3"]
# ///
"""humans.mcp: evidence-graded defaults about customers, and a test for product decisions.

Layers cascade from the general to the specific:
  1 individual   psychology of one person deciding
  2 motivation   self-determination theory
  3 strategic    game theory between a person, a firm and other people
  4 population   who your customers are likely to be
  5 context      behavioural, social and financial circumstances
  6 project      your own evidence, which outranks the defaults above

The server never judges a product by itself. A person or model answers each check
and cites evidence; the server applies the same rules every time.
"""
from __future__ import annotations

import json
import os
import random
import sys
from datetime import date
from pathlib import Path
from typing import Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field

PROJECT_FILE = Path(os.environ.get("HUMANS_PROJECT_FILE", "humans.project.json"))
# Web mode is shared by strangers: it holds no project evidence and never writes to disk.
PUBLIC = "--http" in sys.argv
MAX_ITEMS = 20 if PUBLIC else 50

# Design judgements, not research findings. Change them if your team disagrees.
STRENGTH_WEIGHT = {"strong": 1.0, "moderate": 0.7, "contested": 0.4, "theoretical": 0.25}
EVIDENCE_QUALITY = {"observed": 1.0, "research": 0.7, "assumption": 0.4}
FLIP_CHANCE = {"observed": 0.05, "research": 0.2, "assumption": 0.5}
VALUE = {"supports": 1, "neutral": 0, "harms": -1}

# ---------------------------------------------------------------- sources
SOURCES = {
    "defaults": ("Jachimowicz and others (2019), When and why defaults influence decisions",
                 "https://ideas.repec.org/a/cup/bpubpo/v3y2019i02p159-186_00.html"),
    "nudge_bias": ("Maier and others (2022), No evidence for nudging after adjusting for publication bias",
                   "https://pmc.ncbi.nlm.nih.gov/articles/PMC9351501/"),
    "intention": ("Webb and Sheeran (2006), Does changing behavioural intentions engender behaviour change?",
                  "https://pubmed.ncbi.nlm.nih.gov/16536643/"),
    "loss_meta": ("Brown and others (2024), Meta-analysis of empirical estimates of loss aversion",
                  "https://www.aeaweb.org/doi/10.1257/jel.20221698"),
    "loss_critique": ("Gal and Rucker (2018), The loss of loss aversion",
                      "https://papers.ssrn.com/abstract=3049660"),
    "choice": ("Scheibehenne and others (2010), Can there ever be too many options?",
               "https://edoc.unibas.ch/48789"),
    "sdt_review": ("Ryan and others (2022), A meta-review of meta-analyses of self-determination theory",
                   "https://selfdeterminationtheory.org/wp-content/uploads/2023/01/2023_RyanDuineveldDiDomenicoEtAl_Meta.pdf"),
    "sdt_support": ("Slemp and others (2024), Interpersonal supports for basic psychological needs",
                    "https://selfdeterminationtheory.org/wp-content/uploads/2024/02/2024_SlempFieldRyanEtAl_Interpersonal.pdf"),
    "cooperation": ("Thoni and Volk (2018), Conditional cooperation: review and refinement",
                    "https://econpapers.repec.org/RePEc:eee:ecolet:v:171:y:2018:i:c:p:37-40"),
    "ultimatum": ("Oosterbeek and others (2004), Cultural differences in ultimatum game experiments",
                  "https://econwpa.ub.uni-muenchen.de/econ-wp/exp/papers/0401/0401003.pdf"),
    "trust": ("Johnson and Mislin (2011), Trust games: a meta-analysis",
              "https://econpapers.repec.org/RePEc:eee:joepsy:v:32:y:2011:i:5:p:865-889"),
    "weird": ("Henrich and others (2010), The weirdest people in the world?",
              "https://pubmed.ncbi.nlm.nih.gov/20550733/"),
    "piaac": ("OECD Survey of Adult Skills 2023, England country note",
              "https://www.oecd.org/en/publications/survey-of-adults-skills-2023-country-notes_ab4f6b8c-en/united-kingdom_02bc78e4-en.html"),
    "frs": ("DWP Family Resources Survey, 2024 to 2025",
            "https://www.gov.uk/government/statistics/family-resources-survey-financial-year-2024-to-2025/family-resources-survey-financial-year-2024-to-2025"),
    "fls": ("FCA Financial Lives 2024, key findings",
            "https://www.fca.org.uk/publication/financial-lives/financial-lives-survey-2024-key-findings.pdf"),
    "fls_inclusion": ("FCA Financial Lives 2024, financial inclusion",
                      "https://www.fca.org.uk/publication/financial-lives/fls-2024-financial-inclusion.pdf"),
    "duty": ("FCA Handbook PRIN 2A.2, Consumer Duty cross-cutting obligations",
             "https://handbook.fca.org.uk/handbook/PRIN/2A/2.html"),
}


def P(id, layer, title, default, check, find_out, strength, boundary, sources=(), gate=False, when=None):
    return dict(id=id, layer=layer, title=title, default=default, check=check, find_out=find_out,
                strength=strength, boundary=boundary, sources=list(sources), gate=gate, when=when)


PRINCIPLES = [
    # 1 individual
    P("default-option", "individual", "Pre-selected options tend to stick",
      "Expect many people to keep whatever is already chosen for them.",
      "Is the customer who never changes the pre-selected option well served by it?",
      "Compare outcomes for people who kept the default with those who changed it.",
      "moderate", "Average effect is large (d = 0.68) but varies widely between studies; some show none. "
      "Wider nudge effects shrink sharply once publication bias is corrected.",
      ["defaults", "nudge_bias"], gate=True),
    P("intention-gap", "individual", "Meaning to is different from doing",
      "A stated intention predicts less action than teams expect.",
      "Does this shorten the path between a customer's intention and the completed action?",
      "Instrument the funnel and count who says they will and then does.",
      "strong", "Experiments: a medium to large change in intention (d = 0.66) gave a smaller change in behaviour (d = 0.36).",
      ["intention"]),
    P("loss-framing", "individual", "Removing things can cost more goodwill than adding them earns",
      "Treat removals and price rises as riskier than equivalent additions, then test it.",
      "If anything is taken away or made worse, is there a tested plan for the people who relied on it?",
      "Run a holdout on the change and track complaints and departures.",
      "contested", "A meta-analysis puts the loss aversion coefficient near 1.96; critics argue losses do not generally outweigh gains.",
      ["loss_meta", "loss_critique"]),
    P("choice-set", "individual", "The number of options matters less than how they can be compared",
      "Make options easy to compare; do not cut choice on principle.",
      "Can a first-time customer tell the options apart and say which suits them?",
      "Five-person comprehension test: ask each to choose and explain why.",
      "moderate", "Mean choice overload effect across 63 conditions was close to zero, with large variation.",
      ["choice"]),
    P("belonging", "individual", "People look for a place and a part to play",
      "Offer a way to contribute or be useful to others where it is natural.",
      "Does this let customers feel they belong or contribute, where they would want to?",
      "Interview customers about when the product made them feel part of something.",
      "theoretical", "An Adlerian reading (social interest) of Individual Psychology. Offered as a lens; no effect size is claimed."),
    # 2 motivation
    P("autonomy", "motivation", "People want to be the author of their choices",
      "Give real options, reasons, and an exit that is as easy as the entrance.",
      "Can the customer decline, pause or leave as easily as they joined, without pressure or obstruction?",
      "Time the joining and leaving journeys side by side.",
      "strong", "Strong for motivation and wellbeing; transfer to commercial metrics is less established.",
      ["sdt_review", "sdt_support"], gate=True),
    P("competence", "motivation", "People want to feel capable",
      "Show progress, give timely feedback and make errors recoverable.",
      "Does the customer finish feeling more capable, and able to recover from a mistake?",
      "Ask users to explain what just happened and how they would undo it.",
      "strong", "Evidence comes mostly from education, work and health settings.",
      ["sdt_review", "sdt_support"]),
    P("relatedness", "motivation", "People want to be treated as someone who matters",
      "Acknowledge the person's situation and make human help reachable.",
      "When things go wrong, can the customer reach a response that fits their situation?",
      "Review twenty recent failure cases end to end.",
      "moderate", "Usually the weakest of the three needs as a predictor, and easy to fake with warm copy.",
      ["sdt_review", "sdt_support"]),
    # 3 strategic
    P("incentives", "strategic", "Ask who gains when the customer loses",
      "Assume every actor, including your own teams, will follow their incentives over time.",
      "If everyone follows their incentives, does the customer still get a good outcome?",
      "Write each actor's payoff for the best and worst customer outcome.",
      "theoretical", "A modelling discipline. Real people and firms have motives beyond payoffs.", gate=True),
    P("fairness", "strategic", "People pay to refuse what they judge unfair",
      "Expect rejection of terms that split value visibly badly, even at a cost to the person.",
      "Would customers call the split of value fair if they could see all of it?",
      "Show the full economics to a sample of customers and record their reaction.",
      "strong", "Laboratory bargaining: average offers of 40% of the stake, 16% rejected. Field size of effect differs.",
      ["ultimatum"]),
    P("reciprocity", "strategic", "Many people cooperate if others do",
      "Go first with something useful, and show that others are doing their part.",
      "Does the firm deliver value before asking for trust, data or commitment?",
      "Map the order of gives and asks in the first session.",
      "moderate", "Public goods games: conditional cooperation predominates and free-riding is frequent.",
      ["cooperation", "trust"]),
    P("repeated-game", "strategic", "Relationships are played more than once",
      "Weigh trust lost in later rounds against revenue gained in this one.",
      "Would you still make this choice if the customer remembered it at every later decision?",
      "Cohort retention and repeat purchase over at least two cycles.",
      "theoretical", "Matters less where customers cannot leave or cannot tell what happened."),
    # 4 population
    P("uk-literacy", "population", "Plain language is the baseline",
      "In England, 18% of adults aged 16 to 65 scored at Level 1 or below in literacy.",
      "Can someone with low literacy or numeracy understand the decision being asked of them?",
      "Comprehension test that includes low-confidence readers.",
      "strong", "England only, ages 16 to 65, 2022 to 2023 fieldwork.", ["piaac"], gate=True, when="uk"),
    P("uk-disability", "population", "Disability is common",
      "About one in four people in the UK are disabled.",
      "Has it been checked with assistive technology and across access needs?",
      "Accessibility audit plus testing with disabled participants.",
      "strong", "Survey definition of disability; private households only.", ["frs"], gate=True, when="uk"),
    P("uk-vulnerability", "population", "Vulnerability is ordinary",
      "49% of UK adults showed at least one FCA characteristic of vulnerability in May 2024.",
      "Do customers in vulnerable circumstances get outcomes as good as everyone else's?",
      "Split outcome measures by vulnerability characteristics.",
      "strong", "FCA definition, adults only, May 2024.", ["fls", "fls_inclusion"], gate=True, when="uk"),
    P("unknown-population", "population", "Assume your population differs from the research sample",
      "Much behavioural research samples Western, educated, industrialised, rich and democratic people.",
      "Have these defaults been checked with people from your actual market?",
      "Replicate the two or three assumptions that matter most with local customers.",
      "strong", "Applies to every other default here.", ["weird"], when="global"),
    # 5 context: behavioural
    P("first-use", "behavioural", "First use has no habits to lean on",
      "Assume no prior knowledge of your words or structure.",
      "Can a newcomer reach something of value in the first session?",
      "Unmoderated first-run test.", "theoretical", "Practice heuristic.", when="first_use"),
    P("habitual-use", "behavioural", "Habitual users act before they read",
      "Changes to familiar paths will be missed or resented.",
      "Are established routines preserved, or is the change signalled where the action happens?",
      "Watch experienced users on the new path without warning them.", "theoretical", "Practice heuristic.", when="habitual"),
    P("time-pressure", "behavioural", "Hurried people lean on whatever is in front of them",
      "Design so that the fast choice is a safe one.",
      "Is a rushed customer protected from a costly or irreversible mistake?",
      "Test with a time limit and review the errors.", "theoretical", "Practice heuristic.", when="time_pressured"),
    # 5 context: social
    P("public-visibility", "social", "Being seen changes behaviour",
      "Give control over what others can see.",
      "Does the customer control what becomes visible to other people?",
      "Ask users what they believe others can see, then compare with the truth.", "theoretical", "Practice heuristic.", when="public"),
    P("shared-decision", "social", "Many decisions belong to a household",
      "Allow for joint decisions, carers and unequal power.",
      "Is this safe when someone else shares, influences or controls the account or device?",
      "Scenario walk-through with carer and coercion cases.", "theoretical", "Practice heuristic.", when="shared"),
    P("network-effects", "social", "Value depends on who else takes part",
      "Plan for the period when few others have joined.",
      "Is it worth using for the first person, before others arrive?",
      "Test the empty state with real users.", "theoretical", "Standard coordination game reasoning.", when="network"),
    # 5 context: financial
    P("low-resilience", "financial", "Many households have little slack",
      "46% of UK families had under GBP 1,500 in savings (2024 to 2025); 24% of adults had low financial resilience (May 2024).",
      "Is a customer with no spare money unharmed by the timing, fees and failure cases?",
      "Model one missed payment or delayed refund for a household with no buffer.",
      "strong", "Families and adults are different units; do not add the figures together.",
      ["frs", "fls_inclusion"], gate=True, when="low_resilience"),
    P("credit-debt", "financial", "Borrowing moves cost into the future",
      "Show total cost and the cost of going wrong at the moment of commitment.",
      "Does the customer see total cost and consequences before committing, and can they afford them?",
      "Ask customers to state the total cost just before they confirm.",
      "moderate", "Regulatory expectation for FCA firms; other sectors have other rules.", ["duty"], gate=True, when="credit"),
    P("savings-invest", "financial", "Supporting the customer's own financial aim",
      "Help people pursue their objective, which may differ from your product target.",
      "Does this move the customer towards their own financial objective, even where that earns you less?",
      "Capture the objective at the start and measure progress against it.",
      "moderate", "Regulatory expectation for FCA firms.", ["duty"], when="savings"),
    P("subscription", "financial", "Recurring charges outlive attention",
      "People forget what they pay for.",
      "Are customers who no longer get value told, and can they stop easily?",
      "Count paying accounts with no use in ninety days.", "theoretical", "Practice heuristic.", when="subscription"),
]

BY_ID = {p["id"]: p for p in PRINCIPLES}

CONTEXTS = {
    "first_use": "behavioural", "habitual": "behavioural", "time_pressured": "behavioural",
    "public": "social", "shared": "social", "network": "social",
    "low_resilience": "financial", "credit": "financial", "savings": "financial", "subscription": "financial",
}
BOOSTS = {
    "first_use": {"choice-set": 1.3, "competence": 1.3},
    "habitual": {"loss-framing": 1.3},
    "time_pressured": {"default-option": 1.3},
    "credit": {"intention-gap": 0.7},
    "subscription": {"repeated-game": 1.5},
}

Context = Literal["first_use", "habitual", "time_pressured", "public", "shared", "network",
                  "low_resilience", "credit", "savings", "subscription"]
Population = Literal["uk", "global"]


class Answer(BaseModel):
    check_id: str = Field(max_length=60, description="Principle id from humans_get_test")
    verdict: Literal["supports", "neutral", "harms", "unknown", "not_applicable"]
    evidence: Literal["observed", "research", "assumption"] = Field(
        default="assumption",
        description="observed = your own customers; research = published or third party; assumption = belief")
    note: str = Field(default="", max_length=1000, description="The evidence itself. Without it, the answer counts as an assumption")


class RoadmapItem(BaseModel):
    name: str = Field(max_length=200)
    reach: float = Field(gt=0, description="Customers affected per period")
    value: int = Field(ge=1, le=5, description="Value to the customer and business if it works")
    effort: float = Field(gt=0, description="Person-weeks or any consistent unit")
    answers: list[Answer] = Field(default_factory=list, max_length=40)


# ---------------------------------------------------------------- project layer
def load_project() -> dict:
    if PUBLIC or not PROJECT_FILE.exists():
        return {"evidence": []}
    try:
        data = json.loads(PROJECT_FILE.read_text(encoding="utf-8"))
        if not isinstance(data.get("evidence"), list):
            raise ValueError("'evidence' must be a list")
        for entry in data["evidence"]:
            missing = {"principle_id", "effect", "finding", "source", "date"} - set(entry)
            if missing:
                raise ValueError(f"an evidence entry lacks {', '.join(sorted(missing))}")
        return data
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        raise ToolError(f"{PROJECT_FILE} is not valid: {exc}. Fix or remove it, then retry.") from exc


def resolve(population: str, contexts: list[str]) -> list[dict]:
    """Cascade the layers and apply project evidence. Later evidence wins."""
    active = {population, *contexts}
    out = {}
    for p in PRINCIPLES:
        if p["when"] is None or p["when"] in active:
            weight = STRENGTH_WEIGHT[p["strength"]]
            for c in contexts:
                weight *= BOOSTS.get(c, {}).get(p["id"], 1.0)
            out[p["id"]] = dict(p, weight=weight, project=[])
    for e in load_project()["evidence"]:
        p = out.get(e.get("principle_id"))
        if not p:
            continue
        p["project"].append(e)
        if e["effect"] == "confirms":
            p["weight"] = max(p["weight"], 1.0)
        elif e["effect"] == "contradicts" and not p["gate"]:
            p["weight"] = 0.0
        elif e["effect"] == "contradicts":
            p["weight"] = max(p["weight"], STRENGTH_WEIGHT[p["strength"]])
    return list(out.values())


def cite(keys: list[str]) -> str:
    return "; ".join(f"[{SOURCES[k][0]}]({SOURCES[k][1]})" for k in keys)


# ---------------------------------------------------------------- scoring
def normalise(answers: list[Answer], checks: list[dict]) -> tuple[dict, list[str]]:
    ids = {c["id"] for c in checks}
    out, warnings = {}, []
    for a in answers:
        if a.check_id not in ids:
            warnings.append(f"Ignored '{a.check_id}': not an active check. Call humans_get_test with the same settings.")
            continue
        if a.check_id in out:
            warnings.append(f"'{a.check_id}' answered twice; the last answer was used.")
        a = a.model_copy()
        if not a.note.strip() and a.verdict != "unknown":
            if a.verdict == "not_applicable":
                warnings.append(f"'{a.check_id}' marked not applicable without a reason, so it counts as unknown.")
                a.verdict = "unknown"
            a.evidence = "assumption"
        out[a.check_id] = a
    return out, warnings


def assess(checks: list[dict], answers: dict) -> dict:
    total = backed = score = 0.0
    harmed_gates, open_gates, harms, gaps = [], [], [], []
    set_aside = []
    for c in checks:
        a = answers.get(c["id"])
        verdict = a.verdict if a else "unknown"
        if verdict == "not_applicable":
            set_aside.append({"check_id": c["id"], "reason": a.note, "protective": c["gate"]})
            continue
        w = c["weight"]
        total += w
        if verdict == "unknown":
            gaps.append(c)
        else:
            score += w * VALUE[verdict] * EVIDENCE_QUALITY[a.evidence]
            if a.evidence == "assumption":
                gaps.append(c)
            else:
                backed += w
        if verdict == "harms":
            harms.append(c["id"])
            if c["gate"]:
                harmed_gates.append(c["id"])
        elif c["gate"] and (verdict == "unknown" or a.evidence == "assumption"):
            open_gates.append(c["id"])
    fit = score / total if total else 0.0
    coverage = backed / total if total else 0.0
    if harmed_gates:
        outcome, meaning = "stop", "A protective check is harmed. No score elsewhere can offset it."
    elif open_gates:
        outcome, meaning = "find_out_first", "A protective check has no real evidence yet."
    elif fit < 0:
        outcome, meaning = "rethink", "On balance this works against the customer defaults."
    elif coverage < 0.5:
        outcome, meaning = "test_first", "Less than half of the weighted checks rest on evidence."
    elif harms:
        outcome, meaning = "proceed_with_conditions", "Proceed only with an owner and a measure for each harm."
    else:
        outcome, meaning = "proceed", "No known conflict with the defaults. This is no guarantee of success."
    gaps.sort(key=lambda c: (not c["gate"], -c["weight"]))
    return {
        "outcome": outcome, "meaning": meaning,
        "fit": round(fit, 2), "evidence_coverage": round(coverage, 2),
        "stopped_by": harmed_gates, "open_protective_checks": open_gates, "harms": harms,
        "set_aside": set_aside,
        "find_out_next": [{"check_id": c["id"], "question": c["check"], "cheapest_method": c["find_out"],
                           "protective": c["gate"]} for c in gaps[:3]],
    }


# ---------------------------------------------------------------- server
mcp = MCPServer(
    "humans.mcp",
    instructions=(
        "Evidence-graded defaults about customers. Before shaping a product, call humans_get_starting_point. "
        "To test a decision, call humans_get_test, answer each check honestly with evidence (use 'unknown' "
        "rather than guessing, and never invent an observation), then call humans_test_decision. "
        "Use humans_prioritise_roadmap to compare items."),
)
READ_ONLY = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}


@mcp.tool(annotations=READ_ONLY)
def humans_get_starting_point(population: Population = "uk", contexts: list[Context] | None = None) -> str:
    """Layered customer defaults to begin a product or feature from, with strength, limits and sources.

    population: 'uk' or 'global'. contexts: any behavioural, social or financial circumstances that apply.
    """
    contexts = list(contexts or [])
    lines = [f"# Customer starting point ({population}; {', '.join(contexts) or 'no context added'})",
             "These are priors. Your own evidence outranks them."]
    layer = None
    for p in resolve(population, contexts):
        if p["layer"] != layer:
            layer = p["layer"]
            lines.append(f"\n## {layer.capitalize()}")
        tag = f"{p['strength']}{', protective' if p['gate'] else ''}"
        lines.append(f"\n### {p['title']} [{p['id']}]\n{p['default']}\n- Strength: {tag}\n- Limits: {p['boundary']}")
        if p["sources"]:
            lines.append(f"- Sources: {cite(p['sources'])}")
        for e in p["project"]:
            lines.append(f"- Your evidence ({e['date']}, {e['effect']}): {e['finding']} (source: {e['source']})")
    return "\n".join(lines)


@mcp.tool(annotations=READ_ONLY)
def humans_get_test(population: Population = "uk", contexts: list[Context] | None = None) -> dict:
    """The checks to answer before calling humans_test_decision or humans_prioritise_roadmap."""
    return {
        "how_to_answer": "verdict: supports, neutral, harms, unknown or not_applicable. "
                         "evidence: observed, research or assumption. Put the evidence in note.",
        "checks": [{"check_id": c["id"], "layer": c["layer"], "question": c["check"],
                    "protective": c["gate"], "weight": round(c["weight"], 2)}
                   for c in resolve(population, list(contexts or [])) if c["weight"] > 0],
    }


@mcp.tool(annotations=READ_ONLY)
def humans_test_decision(decision: str, answers: list[Answer], population: Population = "uk",
                         contexts: list[Context] | None = None) -> dict:
    """Test one business decision against the customer defaults.

    Returns stop, find_out_first, rethink, test_first, proceed_with_conditions or proceed,
    plus the cheapest research to do next.
    """
    checks = [c for c in resolve(population, list(contexts or [])) if c["weight"] > 0]
    clean, warnings = normalise(answers, checks)
    return {"decision": decision, **assess(checks, clean), "warnings": warnings}


@mcp.tool(annotations=READ_ONLY)
def humans_prioritise_roadmap(items: list[RoadmapItem], population: Population = "uk",
                              contexts: list[Context] | None = None) -> dict:
    """Rank roadmap items by reach x value x customer fit / effort, and show how fragile the ranking is.

    Items that harm a protective check are blocked. The stability figure is the share of 2,000
    simulations, re-drawing weakly evidenced answers, in which an item keeps its rank.
    """
    if not items:
        raise ToolError("Provide at least one roadmap item.")
    if len(items) > MAX_ITEMS:
        raise ToolError(f"Send {MAX_ITEMS} items or fewer; split a longer roadmap by theme.")
    if len({i.name for i in items}) != len(items):
        raise ToolError("Item names must be unique.")
    checks = [c for c in resolve(population, list(contexts or [])) if c["weight"] > 0]

    def priority(item: RoadmapItem, fit: float) -> float:
        return item.reach * item.value * ((1 + fit) / 2) / item.effort

    ranked, blocked, warnings = [], [], []
    for item in items:
        answers, notes = normalise(item.answers, checks)
        warnings += [f"{item.name}: {n}" for n in notes]
        result = assess(checks, answers)
        row = {"name": item.name, **result}
        if result["stopped_by"]:
            blocked.append(row)
        else:
            row["priority"] = round(priority(item, result["fit"]), 1)
            ranked.append((item, answers, row))
    ranked.sort(key=lambda r: -r[2]["priority"])

    rng = random.Random(7)
    runs, held = 2000, [0] * len(ranked)
    for _ in range(runs):
        draws = []
        for index, (item, answers, _row) in enumerate(ranked):
            total = score = 0.0
            for c in checks:
                a = answers.get(c["id"])
                if a and a.verdict == "not_applicable":
                    continue
                if not a or a.verdict == "unknown":
                    value, quality = rng.choice([-1, 0, 1]), EVIDENCE_QUALITY["assumption"]
                else:
                    value, quality = VALUE[a.verdict], EVIDENCE_QUALITY[a.evidence]
                    if rng.random() < FLIP_CHANCE[a.evidence]:
                        value = rng.choice([-1, 0, 1])
                total += c["weight"]
                score += c["weight"] * value * quality
            draws.append((-priority(item, score / total if total else 0), index))
        for position, (_, index) in enumerate(sorted(draws)):
            if position == index:
                held[index] += 1

    rows = []
    for rank, (_item, _answers, row) in enumerate(ranked, 1):
        stability = round(held[rank - 1] / runs, 2)
        rows.append({"rank": rank, "stability": stability,
                     "reading": "firm" if stability >= 0.8 else "fragile: gather evidence before committing", **row})
    return {"ranked": rows, "blocked": blocked, "warnings": warnings}


def humans_record_evidence(principle_id: str, effect: Literal["confirms", "contradicts", "refines"],
                           finding: str, source: str) -> str:
    """Add your own research to this project so it outranks a default. Appends to humans.project.json.

    Do not include names or other personal data. Protective checks can be refined but never switched off.
    """
    if principle_id not in BY_ID:
        raise ToolError(f"Unknown principle. Choose one of: {', '.join(BY_ID)}")
    if not finding.strip() or not source.strip():
        raise ToolError("Both finding and source are required.")
    data = load_project()
    data["evidence"].append({"principle_id": principle_id, "effect": effect, "finding": finding.strip(),
                             "source": source.strip(), "date": date.today().isoformat()})
    PROJECT_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    extra = " This check is protective, so it stays active." if BY_ID[principle_id]["gate"] and effect == "contradicts" else ""
    return f"Recorded in {PROJECT_FILE.resolve()}.{extra}"


if not PUBLIC:
    mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False,
                          "openWorldHint": False})(humans_record_evidence)


@mcp.resource("humans://sources")
def sources() -> str:
    """Every source behind the defaults."""
    return "\n".join(f"- [{title}]({url})" for title, url in SOURCES.values())


@mcp.prompt()
def test_a_decision(decision: str) -> str:
    """Walk through an honest test of one decision."""
    return (f"Test this decision with humans.mcp: {decision}\n"
            "1. Ask me which contexts apply. 2. Call humans_get_test. 3. Answer only what I can evidence; "
            "mark the rest unknown. 4. Call humans_test_decision. 5. Tell me what to find out first.")


if __name__ == "__main__":
    if PUBLIC:
        mcp.run("streamable-http", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")),
                stateless_http=True, json_response=True, max_request_body_size=256 * 1024)
    else:
        mcp.run()
