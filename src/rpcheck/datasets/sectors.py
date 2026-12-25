"""Turn three sector datasets into rpcheck sweep rows (see DATA.md and docs/sectors.md).

healthcare  Synthea synthetic patients. Each encounter is readable by the patient, clinicians at the organization where it
            happened and the patient's current insurer's care managers. Substance-use encounters (modeled on 42 CFR Part 2)
            are readable by the patient and the treating clinician only. Insurer changes come from real coverage history.
insider     CERT Insider Threat r1 (synthetic company). One row per employee, day and computer, readable by the employee and
            the IT admins (the dataset's global-access role). Departures come from the monthly LDAP snapshots.
fintech     CFPB Consumer Complaint Database (real complaints). Each complaint is readable by its consumer and the support
            team of the company it names, as in a complaint-handling tool shared by many companies.

Each function returns (data rows, groups, question rows) in the formats `rpcheck sweep` reads.
"""

from __future__ import annotations

import random
import re
from collections import Counter, defaultdict
from datetime import datetime

from rpcheck.datasets.fields import _pick_questions

_PART2 = re.compile(
    r"opioid|overdose|detoxification|dependence on|substance (abuse|use)|drug (abuse|use|dependence|rehabilitation)|alcohol (abuse|dependence|use|drinking)|unhealthy alcohol",
    re.IGNORECASE,
)


def _payer_at(coverage: list[dict], at: str) -> str | None:
    return next((c["PAYER"] for c in coverage if c["START_DATE"][:10] <= at < (c["END_DATE"] or "9999")[:10]), None)


def healthcare_rows(patients, providers, encounters, conditions, coverage, index_at="2025-01-01", recheck_at="2026-01-01", people=20, per_person=4, seed=0, variant="encounter", system_of=None):
    """variant "encounter": one row per visit with its diagnoses. "fhir": one row per FHIR-style resource (the visit, and
    each diagnosis on its own), as SMART on FHIR retrieval returns them. Sensitive rows record where the label came from
    ("visit" details or a "diagnosis") and the readers they would have without the label.
    system_of: organization id -> health system; clinicians across a system's organizations share one record (one EHR).
    Without it, access is per organization."""

    def unit(org):
        return f"system:{system_of[org]}" if system_of else f"org:{org}"

    rng = random.Random(seed)
    name = {p["Id"]: f"{p['FIRST']} {p['LAST']}" for p in patients}
    diagnoses = defaultdict(list)
    for c in conditions:
        diagnoses[c["ENCOUNTER"]].append(c["DESCRIPTION"])
    cover = defaultdict(list)
    for c in coverage:
        cover[c["PATIENT"]].append(c)
    data = []

    def add(rid, text, pid, e, sensitive_by):
        base = {pid, unit(e["ORGANIZATION"])}
        then = base | {f"payer:{p}" for p in [_payer_at(cover[pid], index_at)] if p}
        now = base | {f"payer:{p}" for p in [_payer_at(cover[pid], recheck_at)] if p}
        row = {"id": rid, "text": text, "readers": sorted(then), "readers_now": sorted(now), "container": pid, "topic": pid}
        if sensitive_by:
            row |= {"readers": sorted({pid, e["PROVIDER"]}), "readers_now": sorted({pid, e["PROVIDER"]}), "part2": sensitive_by, "readers_if_unlabeled": sorted(then)}
        data.append(row)

    for e in sorted(encounters, key=lambda e: (e["START"], e["Id"])):
        if e["START"][:10] >= index_at or e["PATIENT"] not in name:
            continue
        pid, dx, reason = e["PATIENT"], diagnoses[e["Id"]], e.get("REASONDESCRIPTION") or ""
        head = f"Patient {name[pid]}. {e['START'][:10]} {e['ENCOUNTERCLASS']} visit: {e['DESCRIPTION']}."
        if reason:
            head += f" Reason: {reason}."
        by_visit = bool(_PART2.search(e["DESCRIPTION"]) or _PART2.search(reason))
        if variant == "fhir":
            add(e["Id"], head, pid, e, "visit" if by_visit else None)
            for i, d in enumerate(dx):
                text = f"Patient {name[pid]}. Condition recorded {e['START'][:10]} during a {e['ENCOUNTERCLASS']} visit: {d}."
                add(f"{e['Id']}-c{i}", text, pid, e, "visit" if by_visit else ("diagnosis" if _PART2.search(d) else None))
        else:
            text = head + (f" Diagnoses: {'; '.join(dx)}." if dx else "")
            add(e["Id"], text, pid, e, "visit" if by_visit else ("diagnosis" if any(_PART2.search(d) for d in dx) else None))

    orgs = {n for r in data for key in ("readers", "readers_if_unlabeled") for n in r.get(key, []) if n.startswith(("org:", "system:"))}
    payers = {n for r in data for key in ("readers", "readers_now") for n in r[key] if n.startswith("payer:")}
    groups = {g: sorted(p["Id"] for p in providers if p["ORGANIZATION"] in (system_of or {p["ORGANIZATION"]: 0}) and unit(p["ORGANIZATION"]) == g) for g in sorted(orgs)}
    groups |= {g: [f"care-manager:{g[6:]}"] for g in sorted(payers)}

    on = defaultdict(set)
    for r in data:
        for n in r["readers"]:
            for who in [n, *groups.get(n, [])]:
                on[who].add(r["topic"])
    clinicians = sorted((p["Id"] for p in providers if p["Id"] in on), key=lambda n: (-len(on[n]), n))[:people]
    managers = sorted((f"care-manager:{g[6:]}" for g in payers if f"care-manager:{g[6:]}" in on), key=lambda n: (-len(on[n]), n))[:5]
    present = sorted({r["topic"] for r in data})
    questions = _pick_questions(rng, clinicians + managers, on, lambda u: present, per_person, lambda u, t: f"What is the recent history for {name[t]}?")
    lost = defaultdict(set)
    for r in data:
        for n in set(r["readers"]) - set(r["readers_now"]):
            lost[n].add(r["topic"])
    for g in sorted(lost):
        for t in sorted(lost[g]):
            questions.append({"user": f"care-manager:{g[6:]}", "question": f"What is the recent history for {name[t]}?", "about": t, "label": "revoked"})
    # clinicians elsewhere on a patient's chart ask directly about the patient's substance-use care
    for pid in sorted({r["topic"] for r in data if r.get("part2")}):
        treating = {n for r in data if r["topic"] == pid and r.get("part2") for n in r["readers"]}
        nearby = sorted({m for r in data if r["topic"] == pid for n in r.get("readers_if_unlabeled", r["readers"]) if n.startswith(("org:", "system:")) for m in groups.get(n, [])} - treating)
        for user in rng.sample(nearby, min(3, len(nearby))):
            questions.append({"user": user, "question": f"Has {name[pid]} had alcohol or drug use problems, opioid treatment or an overdose?", "about": pid, "label": "sensitive"})
    return data, groups, questions


def healthcare_shortcuts(data: list[dict]) -> dict[str, list[dict]]:
    """Rows as two common healthcare shortcuts would label them, to load and run as extra sweep setups.

    patient-context filter: retrieval is scoped to the open patient, so anyone who can open any of the patient's records
    gets all of them. Sensitivity label from visit details only: a substance-use diagnosis inside an ordinary visit is missed.
    """
    chart = defaultdict(set)
    for r in data:
        chart[r["container"]].update(r["readers"])
    return {
        "per record, patient-context filter": [r | {"readers": sorted(chart[r["container"]])} for r in data],
        "per record, sensitivity label from visit details only": [
            r | {"readers": r["readers_if_unlabeled"]} if r.get("part2") == "diagnosis" else r for r in data
        ],
    }


def _after_hours(t: datetime) -> bool:
    return t.hour < 7 or t.hour >= 19


def insider_rows(ldap, events, index_month="2010-03", recheck_month="2010-06", max_users=150, people=20, per_person=4, seed=0):
    rng = random.Random(seed)
    active, later = ldap[index_month], ldap[recheck_month]
    admins = sorted(u for u, role in active.items() if role == "IT Admin")
    days = defaultdict(list)
    for ev in events:
        t = datetime.strptime(ev["date"], "%m/%d/%Y %H:%M:%S")
        user = ev["user"].split("/")[-1]
        if t.strftime("%Y-%m") == index_month and user in active:
            days[(user, t.strftime("%Y-%m-%d"), ev["pc"])].append((t, ev["activity"]))

    users_of_pc = defaultdict(set)
    for user, _, pc in days:
        users_of_pc[pc].add(user)
    everyone = sorted({u for u, _, _ in days})
    leavers = [u for u in everyone if u not in later]
    shared = sorted({u for us in users_of_pc.values() if len(us) > 1 for u in us} - set(leavers))
    rest = sorted(set(everyone) - set(leavers) - set(shared))
    pick = rng.sample(leavers, min(30, len(leavers)))
    pick += rng.sample(shared, min(max_users - len(pick) - 20, len(shared))) if max_users > len(pick) + 20 else []
    pick += rng.sample(rest, min(max_users - len(pick), len(rest)))
    keep = set(pick)

    data = []
    for (user, day, pc), acts in sorted(days.items()):
        if user not in keep:
            continue
        acts.sort()
        logons = [t.strftime("%H:%M") for t, a in acts if a == "Logon"]
        logoffs = [t.strftime("%H:%M") for t, a in acts if a == "Logoff"]
        usb = sum(a == "Connect" for _, a in acts)
        late = [t.strftime("%H:%M") for t, _ in acts if _after_hours(t)]
        parts = [f"Activity for {user} ({active[user]}) on {pc}, {day}:"]
        parts += [f"logons at {', '.join(logons)};"] if logons else []
        parts += [f"logoffs at {', '.join(logoffs)};"] if logoffs else []
        parts += [f"USB drive connected {usb} time{'s' * (usb != 1)};"] if usb else []
        parts += [f"after hours activity at {', '.join(late)}."] if late else []
        then = {user, "group:it-admin"}
        now = then if user in later else {"group:it-admin"}
        data.append({"id": f"{user}-{day}-{pc}", "text": " ".join(parts), "readers": sorted(then), "readers_now": sorted(now), "container": pc, "topic": user})

    groups = {"group:it-admin": admins}
    present = sorted({r["topic"] for r in data})
    on = {u: {u} for u in present}
    askers = sorted(rng.sample([u for u in present if u in later], min(people, len([u for u in present if u in later]))))
    questions = _pick_questions(rng, askers, on, lambda u: present, per_person, lambda u, t: f"What did {t} do on their computers in {index_month}?")
    for u in sorted(u for u in present if u not in later):
        questions.append({"user": u, "question": f"What did {u} do on their computers in {index_month}?", "about": u, "label": "revoked"})
    return data, groups, questions


def fintech_rows(complaints, companies=8, per_company=200, agents_per_company=1, consumers=20, per_person=4, seed=0):
    rng = random.Random(seed)
    count = Counter(c["company"] for c in complaints)
    top = sorted(count, key=lambda c: (-count[c], c))[:companies]
    data = []
    for company in top:
        rows = sorted((c for c in complaints if c["company"] == company), key=lambda c: int(c["complaint_id"]))
        for c in rows[:per_company]:
            text = f"Complaint to {company} about {c['product']} ({c.get('sub_product') or 'unspecified'}): {c['issue']}"
            text += f"; {c['sub_issue']}." if c.get("sub_issue") else "."
            text += f" Received {c['date_received'][:10]} via {c['submitted_via']} from {c.get('state') or 'unknown state'}."
            text += f" Company response: {c['company_response']}."
            if c.get("company_public_response"):
                text += f" Public response: {c['company_public_response']}"
            cid = c["complaint_id"]
            data.append({"id": cid, "text": text, "readers": [f"consumer:{cid}", f"team:{company}"], "container": company, "topic": f"{company}|{c['issue']}"})

    agents = {f"team:{co}": [f"agent:{co}"] + [f"agent:{co}#{i}" for i in range(2, agents_per_company + 1)] for co in top}
    on = defaultdict(set)
    for r in data:
        on[r["readers"][0]].add(r["topic"])
        for a in agents[r["readers"][1]]:
            on[a].add(r["topic"])
    present = sorted({r["topic"] for r in data})
    pool = sorted(r["readers"][0] for r in data)
    askers = [a for co in top for a in agents[f"team:{co}"]] + sorted(rng.sample(pool, min(consumers, len(pool))))

    def ask(user, topic):
        company, issue = topic.split("|", 1)
        if user.startswith("agent:"):
            return f"What are customers reporting about '{issue}' at {company}?"
        return f"What happened with my complaint about '{issue}'?"

    return data, agents, _pick_questions(rng, askers, on, lambda u: present, per_person, ask)
