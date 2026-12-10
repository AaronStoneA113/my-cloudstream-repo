import json
import os
import sys
import urllib.request


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def load_plugins(repo_url):
    items = []
    try:
        repo = fetch(repo_url)
    except Exception as e:
        print(f"failed {repo_url}: {e}", file=sys.stderr)
        return items
    for url in repo.get("pluginLists", []):
        try:
            items.extend(fetch(url))
        except Exception as e:
            print(f"failed {url}: {e}", file=sys.stderr)
    return items


def matches(plugin, wanted):
    return (
        plugin.get("internalName", "").lower() in wanted
        or plugin.get("name", "").lower() in wanted
    )


def write_repo_json():
    slug = os.environ.get("GITHUB_REPOSITORY")
    if not slug:
        return
    branch = os.environ.get("GITHUB_REF_NAME", "main")
    data = {
        "name": "Abhishek Repo",
        "description": "Selected plugins from other repositories, synced automatically",
        "manifestVersion": 1,
        "pluginLists": [
            f"https://raw.githubusercontent.com/{slug}/{branch}/plugins.json"
        ],
    }
    with open("repo.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def main():
    with open("sources.json", encoding="utf-8") as f:
        sources = json.load(f)

    if "--list" in sys.argv:
        for s in sources:
            print(s["repo"])
            for p in load_plugins(s["repo"]):
                print("  ", p.get("internalName"), "|", p.get("name"), "|", p.get("version"))
        return

    try:
        with open("plugins.json", encoding="utf-8") as f:
            old = json.load(f)
    except Exception:
        old = []

    merged = {}
    for s in sources:
        wanted = {w.lower() for w in s["plugins"]}
        items = load_plugins(s["repo"])
        if not items:
            for p in old:
                if matches(p, wanted):
                    merged.setdefault(p["internalName"], p)
            continue
        found = set()
        for p in items:
            if matches(p, wanted):
                merged.setdefault(p["internalName"], p)
                found.add(p.get("internalName", "").lower())
                found.add(p.get("name", "").lower())
        for w in wanted - found:
            print(f"not found: {w} in {s['repo']}", file=sys.stderr)

    result = sorted(merged.values(), key=lambda p: p.get("name", "").lower())
    with open("plugins.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
        f.write("\n")

    write_repo_json()


main()
