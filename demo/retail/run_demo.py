#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Exchange Protocol project.
"""Walk through the five Wolfpack demo scenes, explaining what each one proves.

    uv sync
    uv run python demo/retail/run_demo.py              # all five scenes
    uv run python demo/retail/run_demo.py --scene 3    # one scene
    uv run python demo/retail/run_demo.py --pause      # wait for Enter between scenes
    uv run python demo/retail/run_demo.py --json       # also print each envelope in full
    uv run python demo/retail/run_demo.py --save-svg out.svg   # keep a coloured copy
"""
import argparse
import asyncio
import json
from contextlib import AsyncExitStack
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "reference" / "python"), str(REPO / "sdk" / "python")]

try:
    from rich import box
    from rich.console import Console, Group
    from rich.markdown import Markdown
    from rich.panel import Panel
    from rich.rule import Rule
    from rich.syntax import Syntax
    from rich.table import Table
    from rich.text import Text
    from rich.tree import Tree
except ImportError:  # pragma: no cover
    sys.exit("This walkthrough needs the 'rich' package. Run `uv sync` from the repository root, then try again.")

from cxp_reference import NotFound, SubGraphRequest  # noqa: E402
from cxp_reference.consumer import Directory, assemble  # noqa: E402
from cxp_reference.demo import caller, load_callers, load_providers  # noqa: E402
from cxp_reference.mcp_server import capability_document  # noqa: E402

NET_REVENUE = "urn:wolfpack:sem:metric:net_revenue"
ORDERS_EU = "urn:wolfpack:lin:dataset:sales.orders_eu"
REVENUE_DAILY = "urn:wolfpack:lin:dataset:finance.revenue_daily"
EU_CLV = "urn:wolfpack:sem:metric:eu_customer_lifetime_value"

console = Console(record=True)
P = load_providers()
SEM, LIN = P["semantic"], P["lineage"]
SHOW_JSON = False

STATUS_STYLE = {
    "applied": "green",
    "partially_applied": "yellow",
    "not_supported": "red",
    "overridden_by_policy": "magenta",
}
VERIFY_STYLE = {
    "verifiedByLineage": "green",
    "declaredDependency": "cyan",
    "unverifiedException": "red",
    "promised": "yellow",
}


# ---------------------------------------------------------------- helpers
def short(entity_id: str) -> str:
    return entity_id.rsplit(":", 1)[-1]


def name_of(env, entity_id):
    sg = env["subGraph"]
    for e in [sg["rootAnchor"], *sg["entities"]]:
        if e["id"] == entity_id:
            return e.get("name", short(entity_id))
    return short(entity_id)


def scene_header(number: int, title: str, proves: str):
    console.print()
    console.print(Rule(f"[bold]Scene {number}: {title}", style="bright_blue"))
    console.print(Panel(Markdown(proves), title="What this proves", title_align="left",
                        border_style="bright_blue", box=box.ROUNDED))


def step(text: str):
    console.print(f"\n[bold bright_white]▶ {text}[/]")


def notice(points):
    body = Markdown("\n".join(f"- {p}" for p in points))
    console.print(Panel(body, title="What to notice", title_align="left", border_style="green", box=box.ROUNDED))


def request_line(who: str, provider, req: SubGraphRequest) -> str:
    parts = [f"anchor [cyan]{short(req.anchorId)}[/]"]
    for k in ("perspective", "maxHops", "asOfTime", "disclosureMode"):
        v = getattr(req, k)
        if v is not None:
            parts.append(f"{k}=[cyan]{v}[/]")
    if req.question:
        parts.append("question=[cyan]…[/]")
    if req.scope:
        parts.append(f"scope=[cyan]{json.dumps(req.scope)}[/]")
    return f"[dim]{who} → {provider.store.provider['name']}:[/] " + ", ".join(parts)


def envelope_tree(env) -> Tree:
    """The sub-graph as a tree: root, then each entity under the hop that reached it."""
    sg = env["subGraph"]
    root = sg["rootAnchor"]
    tree = Tree(f"[bold]{root.get('name', short(root['id']))}[/] [dim]({root['domain']}, anchor)[/]")
    by_hop = {}
    for e in sg["entities"]:
        by_hop.setdefault(e["hopDistance"], []).append(e)
    for hop in sorted(by_hop):
        branch = tree.add(f"[dim]hop {hop}[/]")
        for e in by_hop[hop]:
            branch.add(f"{e.get('name', short(e['id']))} [dim]({e['domain']})[/]")
    for m in sg.get("continuationMarkers", []):
        tree.add(f"[yellow]↪ continues at[/] {short(m['targetStubId'])} "
                 f"[dim]({m['reasonTruncated']}, {m['resolutionUri'].split('/subgraph/')[0]})[/]")
    return tree


def manifest_table(env) -> Table:
    t = Table(box=box.SIMPLE_HEAD, show_edge=False, pad_edge=False)
    t.add_column("Manifest")
    t.add_column("Item")
    t.add_column("Detail", style="dim")
    for i in env["manifest"]["included"]:
        t.add_row("[green]included[/]", short(i["id"]), f"v{i['version']}" if "version" in i else "")
    excluded = env["manifest"]["excluded"]
    for x in excluded:
        what = short(x["id"]) if "id" in x else f"{x.get('count', 1)} item(s)"
        t.add_row("[red]excluded[/]", what, f"{x['reason']} ({x.get('disclosure', 'verbose')})")
    if not excluded:
        t.add_row("[dim]excluded[/]", "[dim]nothing reported[/]", f"disclosureMode={env['constraints']['disclosureMode']}")
    return t


def handling_table(env) -> Table:
    t = Table(box=box.SIMPLE_HEAD, show_edge=False, pad_edge=False)
    t.add_column("Request hint")
    t.add_column("Status")
    t.add_column("Note", style="dim")
    for hint, outcome in env.get("requestHandling", {}).items():
        style = STATUS_STYLE.get(outcome["status"], "white")
        note = outcome.get("note", "")
        if "requested" in outcome:
            note = f"asked for {outcome['requested']}. {note}".strip()
        t.add_row(hint, f"[{style}]{outcome['status']}[/]", note)
    return t


def show_envelope(env, *, title: str, handling=False, manifest=True):
    parts = [envelope_tree(env)]
    cf = env["compiledFor"]
    who = cf["principal"] + (f" via {cf['actor']}" if "actor" in cf else "")
    parts.append(Text.from_markup(
        f"\n[dim]perspective[/] {env['perspective']}   [dim]asOfTime[/] {env['asOfTime']}   "
        f"[dim]compiledFor[/] {who} [dim]({cf['authMethod']})[/]"
        + (f"   [dim]fingerprint[/] {env['fingerprint']['value'][:12]}…" if "fingerprint" in env else "")))
    if manifest:
        parts += [Text(""), manifest_table(env)]
    if handling and env.get("requestHandling"):
        parts += [Text(""), handling_table(env)]
    console.print(Panel(Group(*parts), title=title, title_align="left", border_style="white", box=box.ROUNDED))
    if SHOW_JSON:
        console.print(Syntax(json.dumps(env, indent=2), "json", theme="ansi_dark", word_wrap=True))


def intro():
    console.print(Panel(Markdown(
        "# Wolfpack Outfitters: CXP in five scenes\n\n"
        "Wolfpack is a fictional outdoor-gear retailer selling in the US and the EU. Its context lives "
        "with **two providers that share no database**. An agent asks them for context on behalf of "
        "four different people. Each scene shows one thing CXP adds on top of a plain tool call."),
        border_style="bright_blue", box=box.DOUBLE))
    people = Table(title="Who is asking", box=box.ROUNDED, title_justify="left")
    for col in ("Principal", "Name", "Roles", "Location", "Default perspective"):
        people.add_column(col)
    names = {p["principal"]: p["name"] for p in json.loads((REPO / "demo/retail/principals.json").read_text())["principals"]}
    for c in load_callers().values():
        people.add_row(c.principal, names.get(c.principal, ""), ", ".join(c.roles), c.location or "",
                       c.default_perspective or "")
    provs = Table(title="Who holds the context", box=box.ROUNDED, title_justify="left")
    for col in ("Provider", "Authoritative for", "History", "Holds"):
        provs.add_column(col)
    holds = {"semantic": "metrics, stewards", "lineage": "datasets, jobs, usage policies"}
    for pid, p in P.items():
        doc = capability_document(p)
        provs.add_row(doc["provider"]["name"], ", ".join(doc["authority"]["idPrefixes"]),
                      doc["temporalCompleteness"], holds[pid])
    console.print(people)
    console.print(provs)


# ---------------------------------------------------------------- scenes
def scene1():
    scene_header(1, "Grounding plus policy", (
        "An agent asking about **Net Revenue** gets the *governed* definition: the current version, why it "
        "changed, who owns it, and where its data comes from. It does not get physical details a business "
        "reader should not see. A plain catalog tool returns a description; it cannot say which version is "
        "current or what this caller may see."))
    req = SubGraphRequest(NET_REVENUE)
    step("Ana's finance copilot asks the Metrics & Glossary provider about Net Revenue.")
    console.print(request_line("Ana (via copilot)", SEM, req))
    env = SEM.get_subgraph(req, caller("user:ana", "agent:finance-copilot"))
    show_envelope(env, title="Envelope for Ana")
    m = env["subGraph"]["rootAnchor"]["facets"]["ossie.metric.v1"]
    console.print("  [dim]The anchor's ossie.metric.v1 facet is an Apache Ossie Metric object:[/]")
    console.print(Syntax(json.dumps({k: m[k] for k in ("name", "expression", "datatype", "ai_context") if k in m}, indent=2),
                         "json", theme="ansi_dark", word_wrap=True))
    for r in env["subGraph"]["relationships"]:
        if r["predicate"] == "hasMeaning":
            term = next(e for e in env["subGraph"]["entities"] if e["id"] == r["targetId"])
            console.print(f"  [dim]Context about the context:[/] net_revenue [cyan]hasMeaning[/] → glossary term "
                          f"[bold]{term.get('name')}[/]: {term.get('description', '')}")

    step("The same table, asked for by a business reader and by a data engineer.")
    biz = LIN.get_subgraph(SubGraphRequest(REVENUE_DAILY, perspective="BusinessConsumer"), caller("user:ana"))
    eng = LIN.get_subgraph(SubGraphRequest(REVENUE_DAILY, perspective="TechnicalBuilder"), caller("user:dev"))
    t = Table(box=box.SIMPLE_HEAD)
    t.add_column("Caller")
    t.add_column("Perspective")
    t.add_column("connectionString in finance.revenue_daily?")
    for who, e in (("Ana", biz), ("Devon", eng)):
        has = "connectionString" in e["subGraph"]["rootAnchor"]["facets"]
        t.add_row(who, e["perspective"], "[yellow]yes[/]" if has else "[green]removed[/]")
    console.print(t)
    notice([
        "The definition is **v2**, after the Q3 restatement. It travels as a real **Apache Ossie Metric** (`expression.sql`, `ai_context`), not a CXP-specific format.",
        "The metric links to the **glossary term** behind it with the standard `hasMeaning` predicate, so the agent gets the business meaning as well as the formula.",
        "The physical table belongs to the other provider, so the envelope **points to it** with a continuation marker instead of guessing.",
        "`compiledFor` records who the envelope was built for (Ana, through her copilot). It carries identity, never a token.",
        "The `BusinessConsumer` perspective strips connection strings and raw SQL; `TechnicalBuilder` keeps them.",
    ])


def scene2():
    scene_header(2, "Different callers, honest exclusions", (
        "The **same request** returns what each caller may see, and each envelope says what was left out, "
        "in as much detail as policy allows. A protected item never leaks through an error message."))
    req = SubGraphRequest(ORDERS_EU, maxHops=1)
    step("Ana (US analyst) and Marta (EU analyst, cleared for EU personal data) ask about EU orders.")
    console.print(request_line("Ana, then Marta", LIN, req))
    show_envelope(LIN.get_subgraph(req, caller("user:ana")), title="Envelope for Ana")
    show_envelope(LIN.get_subgraph(req, caller("user:marta")), title="Envelope for Marta")

    step("Ana again, under the two stricter disclosure modes.")
    t = Table(box=box.SIMPLE_HEAD)
    t.add_column("disclosureMode")
    t.add_column("What Ana's manifest says about the excluded item")
    t.add_row("verbose", "[red]crm.customers_eu[/], excluded_by_policy")
    for mode in ("count_only", "opaque_filtered"):
        e = LIN.get_subgraph(SubGraphRequest(ORDERS_EU, maxHops=1, disclosureMode=mode), caller("user:ana"))
        x = e["manifest"]["excluded"]
        t.add_row(mode, f"{x[0]['count']} item(s), {x[0]['reason']}" if x else "[dim]nothing at all[/]")
    console.print(t)

    step("Ana asks for a protected metric, then for one that does not exist.")
    for anchor in (EU_CLV, "urn:wolfpack:sem:metric:no_such_metric"):
        try:
            SEM.get_subgraph(SubGraphRequest(anchor), caller("user:ana"))
            outcome = "[yellow]returned[/]"
        except NotFound:
            outcome = "[red]not found[/]"
        console.print(f"  {short(anchor):32} → {outcome}")
    notice([
        "One usage policy lets Marta see EU customer data and keeps it from Ana. Ana is **told** something was excluded and why, so her agent does not read the gap as 'nothing there'.",
        "Three disclosure levels: `verbose` names the item, `count_only` gives a count, `opaque_filtered` says nothing (for when even a count is sensitive).",
        "Policy is checked **first**: a protected item is never counted, ranked, budgeted or pointed to by a marker.",
        "A protected anchor and a missing anchor get the **same** answer, so errors leak nothing.",
    ])


def scene3():
    scene_header(3, "As-of replay, caching, fingerprints and budgets", (
        "You can reproduce what an agent was told **before** a definition changed. Caching is safe because "
        "callers with different rights never share a cached answer, and a fingerprint shows when two answers "
        "carry the same content. Budgets state their unit. A source that cannot replay says so."))
    step("Ana asks for Net Revenue as of 30 September (before the restatement), then as of now.")
    t = Table(box=box.SIMPLE_HEAD)
    t.add_column("As of")
    t.add_column("Version")
    t.add_column("Ossie expression.sql")
    for as_of in ("2026-09-30T00:00:00Z", None):
        env = SEM.get_subgraph(SubGraphRequest(NET_REVENUE, asOfTime=as_of), caller("user:ana"))
        v = next(i for i in env["manifest"]["included"] if i["id"] == NET_REVENUE)["version"]
        f = env["subGraph"]["rootAnchor"]["facets"]["ossie.metric.v1"]["expression"]["sql"]
        t.add_row(as_of or "now", f"v{v}", f.replace("+ SUM(giftcard_breakage)", "[yellow]+ SUM(giftcard_breakage)[/]"))
    console.print(t)

    step("The same 30 September request again, and the same request from Marta.")
    sept = SubGraphRequest(NET_REVENUE, asOfTime="2026-09-30T00:00:00Z")

    def cached(who):
        hits = SEM.cache_hits
        env = SEM.get_subgraph(sept, caller(who))
        return env, SEM.cache_hits > hits

    first, _ = cached("user:ana")
    again, hit = cached("user:ana")
    _, marta_hit = cached("user:marta")
    yes, no = "[green]yes[/]", "[yellow]no[/]"
    console.print(f"  Ana, repeated:        served from cache {yes if hit else no}, identical envelope "
                  f"{yes if first == again else no}")
    marta_env, _ = cached("user:marta")
    console.print(f"  Marta, same request:  served from cache {yes if marta_hit else no} "
                  "[dim](her rights differ, so she gets her own entry)[/]")
    same = marta_env["fingerprint"]["value"] == first["fingerprint"]["value"]
    console.print(f"  Same content for both? fingerprint {first['fingerprint']['value'][:12]}… vs "
                  f"{marta_env['fingerprint']['value'][:12]}… → {yes if same else no}")

    step("A budget in a stated unit: Devon's agent can take 1,800 characters of the Data Platform's graph.")
    env = LIN.get_subgraph(SubGraphRequest(REVENUE_DAILY, maxHops=2, budget={"ceiling": 1800, "unit": "characters"}),
                           caller("user:dev"))
    used = env["manifest"]["budgetUsed"]
    dropped = [short(x["id"]) for x in env["manifest"]["excluded"] if x.get("reason") == "dropped_by_budget"]
    console.print(f"  used [bold]{used['amount']}[/] of 1800 {used['unit']} ({used['method']}), "
                  f"dropped by budget: [yellow]{', '.join(dropped) or 'nothing'}[/]")

    step("Ana asks the Data Platform for a table as of 30 September.")
    env = LIN.get_subgraph(SubGraphRequest(REVENUE_DAILY, asOfTime="2026-09-30T00:00:00Z"), caller("user:ana"))
    show_envelope(env, title="Envelope from a current-state-only source", handling=True, manifest=False)
    notice([
        "As of 30 September the agent gets **v1**, the definition in force then, and the manifest records the version used.",
        "A repeated request is a cache hit and returns an **identical** envelope: replay is deterministic.",
        "The cache key includes the caller's roles and location, so callers with different rights never share an entry.",
        "The **fingerprint** (SHA-256 over the canonical JSON of the content) is the same for Ana and Marta because they were told the same thing. It identifies content, not the caller or the time, so agents and caches can tell whether two answers really differ.",
        "A **budget** names its unit (tokens, characters or bytes). The envelope reports how much it used and what it dropped; characters and bytes are exact and can be re-checked.",
        "The Data Platform keeps no history. It **says so** (`asOfTime: not_supported`) and answers as of now, so the agent knows it is not a replay.",
    ])


def scene4():
    scene_header(4, "Federation across two providers", (
        "Context that lives in two systems is assembled into one picture. Each provider stays authoritative "
        "for its own items and applies its own policy. Most organisations keep definitions in one place and "
        "lineage in another, so a protocol that assumes a single source fails at the first real deployment."))
    step("Devon asks where Net Revenue comes from. The consumer starts at the provider that owns it.")
    directory = Directory.in_process(list(P.values()), capability_document)
    result = assemble(directory, NET_REVENUE, caller("user:dev"))
    for env in result.envelopes:
        console.print(f"  [dim]envelope from[/] {env['sourceCapabilities']['sourceTier']:14} "
                      f"[dim]anchor[/] {short(env['subGraph']['rootAnchor']['id'])}")
    graph = Tree("[bold]Assembled graph[/]")
    for rel in result.relationships:
        style = VERIFY_STYLE.get(rel["verificationState"], "white")
        graph.add(f"{short(rel['sourceId'])} [dim]─{rel['predicate']}→[/] {short(rel['targetId'])}  "
                  f"[{style}]{rel['verificationState']}[/]")
    console.print(Panel(graph, border_style="white", box=box.ROUNDED))
    notice([
        "The Metrics provider stops where its authority ends and emits a marker (`external_authority`) whose URI names the Data Platform.",
        "The consumer follows the marker and merges the graphs, keeping **both** envelopes so each source's manifest stays visible.",
        "Edge labels show how far to trust each link: the metric→table link is only *declared*, while the pipeline links are *verified by lineage*.",
        "Policy is applied by the provider that owns each item, not by whoever started the walk.",
    ])


def scene5():
    scene_header(5, "Discovery over MCP", (
        "A consumer that has never seen these providers learns what each one can do from the "
        "**capability document** the provider publishes, reads every name in it through the shared "
        "**CXP vocabulary**, routes the request, and can tell exactly which parts of it were honoured."))
    asyncio.run(_scene5())


async def _scene5():
    from mcp.client.client import Client

    from cxp_reference.discovery import call_subgraph, discover, explain_hints, fetch_vocabulary_extensions, load_json
    from cxp_reference.mcp_server import build_server

    caps_schema = load_json(REPO / "spec" / "cxp-v0.2-capabilities.schema.json")
    vocabulary = load_json(REPO / "spec" / "cxp-v0.2-vocabulary.json")
    callers = load_callers()
    # In process, the server cannot see a real token, so the demo tells it who the
    # transport authenticated. Over HTTP this comes from MCP authorization.
    servers = {pid: build_server(p, callers, identify=lambda: caller("user:marta")) for pid, p in P.items()}

    async with AsyncExitStack() as stack:
        sessions = {pid: await stack.enter_async_context(Client(srv)) for pid, srv in servers.items()}

        step("Each provider is responsible for its own capability document. It serves it as the MCP "
             "resource cxp://capabilities. The consumer connects and reads it from every provider.")
        directory = await discover(sessions, schema=caps_schema)
        lin_doc = directory.documents()[1]
        console.print(Panel(Syntax(json.dumps(lin_doc, indent=2), "json", theme="ansi_dark", word_wrap=True),
                            title="cxp://capabilities from the Data Platform (read over MCP)",
                            title_align="left", border_style="white", box=box.ROUNDED))
        console.print("  [green]✓[/] both documents match [bold]spec/cxp-v0.2-capabilities.schema.json[/]")

        step("The lists are not free text. Every name comes from the CXP vocabulary "
             "(spec/VOCABULARY.md), so the consumer knows what each one means.")
        t = Table(box=box.ROUNDED, title="Request hints the Data Platform honours, read through the vocabulary",
                  title_justify="left")
        t.add_column("Hint", style="bold")
        t.add_column("Meaning")
        for term in explain_hints(lin_doc, vocabulary):
            t.add_row(term.name, term.meaning if term.known else f"[red]{term.meaning}[/]")
        console.print(t)
        tc = lin_doc["temporalCompleteness"]
        console.print(f"  temporalCompleteness [bold]{tc}[/]: {vocabulary['temporalCompleteness'][tc]}")

        step("A provider can also publish its own dictionary. The Metrics provider's document links to one "
             "(vocabularyExtensions → cxp://vocabulary): its entity types, and where its business glossary is.")
        sem_doc = directory.documents()[0]
        ext = (await fetch_vocabulary_extensions(sessions["semantic"], sem_doc,
                                                 load_json(REPO / "spec" / "cxp-v0.2-vocabulary-extension.schema.json")))[0]
        et = Table(box=box.ROUNDED, title="cxp://vocabulary from Metrics & Glossary", title_justify="left")
        for col in ("Entity type", "Domain", "Meaning"):
            et.add_column(col)
        for name, d in ext["entityTypes"].items():
            et.add_row(name, d["domain"], d["meaning"])
        console.print(et)
        console.print(f"  Glossary terms live under [bold]{ext['glossary']['idPrefix']}[/]; metrics point to them "
                      f"with [cyan]hasMeaning[/]: {vocabulary['predicates']['hasMeaning']}")

        step("Routing uses only the documents: an item goes to the provider whose authority covers its id.")
        r = Table(box=box.ROUNDED)
        for col in ("Item", "Routed to", "Because its id starts with"):
            r.add_column(col)
        for item in (NET_REVENUE, REVENUE_DAILY, "urn:other:thing"):
            entry = directory.entry_for_anchor(item)
            if entry is None:
                r.add_row(short(item), "[red]nobody[/]", "no provider claims it")
            else:
                doc = entry[0]
                r.add_row(short(item), doc["provider"]["name"],
                          next(px for px in doc["authority"]["idPrefixes"] if item.startswith(px)))
        console.print(r)

        step("Marta's agent calls the tool over MCP with an unknown perspective, a question, a scope the "
             "provider only partly supports, and a past date the document already said it cannot answer.")
        req = SubGraphRequest(
            REVENUE_DAILY,
            perspective="urn:example:perspective:ClinicalReviewer",
            question={"text": "Is EU revenue complete for Q3?"},
            scope={"locations": ["EU"], "organizations": ["Finance"]},
            asOfTime="2026-09-30T00:00:00Z",
        )
        console.print(request_line("Marta", LIN, req))
        _, session = directory.entry_for_anchor(REVENUE_DAILY)
        env = await call_subgraph(session, REVENUE_DAILY, perspective=req.perspective, question=req.question,
                                  scope=req.scope, asOfTime=req.asOfTime)
        show_envelope(env, title="Envelope for Marta (over MCP)", handling=True, manifest=False)

    notice([
        "**Where documents come from:** each provider publishes its own, at cxp://capabilities over MCP or as "
        "the CXP extension in an A2A Agent Card. No CXP-specific registry is needed.",
        "**How to read them:** every list is drawn from the CXP vocabulary. A name that is not in it must start "
        "with x_, so a consumer can always tell a standard term from an extension. The conformance suite checks "
        "this (CT-14).",
        "**Context about the context:** a provider can link its own dictionary and glossary, so a consumer can look up "
        "any provider-specific type or x_ name, and follow hasMeaning to the business definition of an item.",
        "The document predicted the answer: the Data Platform said current_only, and the envelope reports "
        "asOfTime as not_supported rather than quietly answering for today.",
        "An unknown perspective falls back to a known one, and each hint is reported as applied, partially "
        "applied or not supported (CT-11).",
    ])


SCENES = [scene1, scene2, scene3, scene4, scene5]


def main():
    global SHOW_JSON
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scene", type=int, choices=range(1, 6), help="run one scene only")
    ap.add_argument("--pause", action="store_true", help="wait for Enter between scenes")
    ap.add_argument("--json", action="store_true", help="also print each envelope in full")
    ap.add_argument("--save-svg", metavar="PATH", help="also save the coloured output as an SVG image")
    args = ap.parse_args()
    SHOW_JSON = args.json
    intro()
    chosen = [SCENES[args.scene - 1]] if args.scene else SCENES
    for i, scene in enumerate(chosen):
        scene()
        if args.pause and i < len(chosen) - 1:
            console.input("\n[dim]Press Enter for the next scene…[/]")
    console.print()
    console.print(Rule("[dim]See demo/README.md for diagrams of each scene, and reference/python/tests for the same scenes as tests"))
    if args.save_svg:
        console.save_svg(args.save_svg, title="CXP demo: Wolfpack Outfitters")


if __name__ == "__main__":
    main()
