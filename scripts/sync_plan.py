#!/usr/bin/env python3

import argparse
import json
import os
import sys


def load_assignments(path):
    with open(path) as f:
        data = json.load(f)
    owner = data.get("owner", "hpcsc")
    assignments = data.get("assignments", {})
    return owner, assignments


def normalize_topics(topics):
    return sorted(set(topics))


def plan_sync(assignments, current_by_repo, only=None):
    changes = []
    errors = []
    unchanged = 0
    for name, wanted in sorted(assignments.items()):
        if only and name != only:
            continue
        wanted = normalize_topics(wanted)
        current = current_by_repo.get(name)
        if current is None:
            errors.append({"name": name, "error": "missing current topics"})
            continue
        current = normalize_topics(current)
        if current == wanted:
            unchanged += 1
            continue
        changes.append({"name": name, "current": current, "wanted": wanted})
    return {"changes": changes, "unchanged": unchanged, "errors": errors}


def list_repos(assignments, only=None):
    names = []
    for name in sorted(assignments.keys()):
        if only and name != only:
            continue
        names.append(name)
    return names


def record_current(path, repo, names_value):
    data = {}
    if os.path.exists(path) and os.path.getsize(path) > 0:
        with open(path) as f:
            data = json.load(f)
    if names_value == "__ERROR__":
        data[repo] = None
    elif names_value == "":
        data[repo] = []
    else:
        data[repo] = [n for n in names_value.split(",") if n]
    with open(path, "w") as f:
        json.dump(data, f)
    return data


def render_plan(plan):
    lines = []
    for err in plan.get("errors", []):
        lines.append(f"ERROR {err['name']}: {err['error']}")
    for c in plan.get("changes", []):
        lines.append(c["name"])
        lines.append(f"  current: {c['current']}")
        lines.append(f"  wanted:  {c['wanted']}")
    if not plan.get("changes") and not plan.get("errors"):
        lines.append("no changes")
    elif not plan.get("changes"):
        lines.append("")
        lines.append("no topic changes (errors above)")
    else:
        lines.append("")
        lines.append(f"{len(plan['changes'])} repo(s) would change.")
    return "\n".join(lines)


def apply_list(plan):
    lines = []
    for c in plan.get("changes", []):
        lines.append(c["name"] + "\t" + ",".join(c["wanted"]))
    return lines


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Topic sync planning helpers (no GitHub API calls).")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_owner = sub.add_parser("owner", help="Print owner from topics.json")
    p_owner.add_argument("--topics", required=True)

    p_list = sub.add_parser("list-repos", help="List repos to consider")
    p_list.add_argument("--topics", required=True)
    p_list.add_argument("--repo")

    p_record = sub.add_parser("record-current", help="Record current topics for a repo into a JSON map")
    p_record.add_argument("--file", required=True)
    p_record.add_argument("--repo", required=True)
    p_record.add_argument("--names", required=True, help='Comma-separated names, empty string, or __ERROR__')

    p_plan = sub.add_parser("plan", help="Calculate sync plan JSON")
    p_plan.add_argument("--topics", required=True)
    p_plan.add_argument("--current", required=True)
    p_plan.add_argument("--repo")

    p_render = sub.add_parser("render", help="Render plan JSON as text")
    p_render.add_argument("--plan", required=True)

    p_apply = sub.add_parser("apply-list", help="Emit repo<TAB>topics lines for changed repos")
    p_apply.add_argument("--plan", required=True)

    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)

    if args.cmd == "owner":
        owner, _ = load_assignments(args.topics)
        sys.stdout.write(owner + "\n")
        return 0

    if args.cmd == "list-repos":
        _, assignments = load_assignments(args.topics)
        for name in list_repos(assignments, only=args.repo):
            sys.stdout.write(name + "\n")
        return 0

    if args.cmd == "record-current":
        record_current(args.file, args.repo, args.names)
        return 0

    if args.cmd == "plan":
        _, assignments = load_assignments(args.topics)
        with open(args.current) as f:
            current_by_repo = json.load(f)
        result = plan_sync(assignments, current_by_repo, only=args.repo)
        json.dump(result, sys.stdout, ensure_ascii=False)
        return 0

    if args.cmd == "render":
        with open(args.plan) as f:
            plan = json.load(f)
        sys.stdout.write(render_plan(plan) + "\n")
        return 0

    if args.cmd == "apply-list":
        with open(args.plan) as f:
            plan = json.load(f)
        for line in apply_list(plan):
            sys.stdout.write(line + "\n")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
