#!/usr/bin/env python3

import argparse
import json
import os


def load_state(path, owner):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return {"version": 1, "owner": owner, "topics": [], "assignments": {}}


def normalize_topics(topics):
    return sorted(set(topics))


def merge_repos(state, repos_raw, owner):
    assignments = dict(state.get("assignments", {}))
    topics = list(state.get("topics", []))

    repos = []
    for repo in repos_raw:
        name = repo["name"]
        github_topics = [t["name"] for t in (repo.get("repositoryTopics") or [])]
        if name not in assignments:
            assignments[name] = github_topics
        repos.append(
            {
                "name": name,
                "description": repo.get("description") or "",
                "private": bool(repo.get("isPrivate", False)),
                "fork": bool(repo.get("isFork", False)),
                "lang": ((repo.get("primaryLanguage") or {}).get("name") or ""),
                "url": repo.get("url") or f"https://github.com/{owner}/{name}",
                "topics": assignments.get(name, []),
            }
        )

    all_topics = normalize_topics(list(topics) + [t for ts in assignments.values() for t in ts])
    new_state = {
        "version": 1,
        "owner": owner,
        "topics": all_topics,
        "assignments": assignments,
    }
    return new_state, repos


def build_html(template, payload):
    data_js = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return template.replace("__DATA__", data_js)


def write_json(path, data):
    with open(path, "w") as f:
        f.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def write_text(path, text):
    with open(path, "w") as f:
        f.write(text)


def refresh(topics_path, template_path, out_path, owner, repos_raw):
    state = load_state(topics_path, owner)
    new_state, repos = merge_repos(state, repos_raw, owner)
    write_json(topics_path, new_state)

    payload = {"topics": new_state["topics"], "repos": repos}
    with open(template_path) as f:
        template = f.read()
    html = build_html(template, payload)
    write_text(out_path, html)
    return {"repos": len(repos), "topics": len(new_state["topics"])}


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Merge repo metadata and rebuild index.html.")
    parser.add_argument("--repos-json", required=True, help="Path to JSON repo list from gh")
    parser.add_argument("--topics", required=True, help="Path to topics.json")
    parser.add_argument("--template", required=True, help="Path to index.template.html")
    parser.add_argument("--output", required=True, help="Path to output index.html")
    parser.add_argument("--owner", default="hpcsc")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    with open(args.repos_json) as f:
        repos_raw = json.load(f)
    summary = refresh(args.topics, args.template, args.output, args.owner, repos_raw)
    print(f"Repos: {summary['repos']}  Topics: {summary['topics']}")
    print(f"Updated: {args.topics}")
    print(f"Updated: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
