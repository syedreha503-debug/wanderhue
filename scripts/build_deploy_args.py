#!/usr/bin/env python3
"""Build the create_deployment arguments JSON for the WanderHue frontend.

Inlines the frontend source files (no node_modules, dist, backends,
scripts, package-lock.json, or big JSON datasets — those live on the
wanderhue-data project and are fetched at runtime) and writes the full
--arguments-json payload to /tmp/wanderhue_deploy_args.json. Prints the
total byte size so the ~128 KB single-argument limit can be checked
before deploying.

Usage: python3 build_deploy_args.py <project-id-or-name>
"""
import json
import os
import re
import sys

PROJECT_DIR = os.path.expanduser("~/workspace/wanderhue")
TEAM_ID = "team_eAf8UPToBlH70LGDVXa3vxpp"

FILES = [
    "package.json",
    "vite.config.js",
    "index.html",
    "public/favicon.svg",
    "src/main.jsx",
    "src/App.jsx",
    "src/api-client.js",
    "src/components/CountryList.jsx",
    "src/components/CountryPage.jsx",
    "src/components/Globe.jsx",
    "src/components/GlobePopup.jsx",
    "src/components/Hero.jsx",
    "src/components/Img.jsx",
    "src/components/Logo.jsx",
    "src/components/MenuBar.jsx",
    "src/components/SavedView.jsx",
    "src/data/countries-compact.json",
    "src/data/hero-images.json",
    "src/index.css",
    "src/lib/coords.js",
    "src/lib/data.js",
    "src/lib/runtime-data.js",
]


def minify_css(text):
    # Shrink the stylesheet for the inlined deploy payload. Quoted
    # strings are protected and copied through untouched, so content
    # survives. Whitespace is collapsed and spaces around { } : ; ,
    # are dropped — parens and + / - are left alone, so calc() maths
    # and @media queries stay valid.
    parts = re.split(r"('(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\")", text)
    out = []
    for i, part in enumerate(parts):
        if i % 2 == 1:
            out.append(part)  # quoted string — keep exactly
        else:
            part = re.sub(r"/\*.*?\*/", "", part, flags=re.S)
            part = re.sub(r"\s+", " ", part)
            part = re.sub(r"\s*([{}:;,])\s*", r"\1", part)
            out.append(part)
    return "".join(out).strip()


def minify_js(text):
    # Shrink JS/JSX for the inlined deploy payload. Only removes
    # things that cannot change behaviour: /* */ comments (including
    # the {/* */} comments in JSX, which leave a harmless empty {}),
    # whole lines that are only a // comment, and blank lines.
    # Inline // comments are NOT touched (URLs contain //), and line
    # contents are kept byte-for-byte, so strings, template literals
    # and regexes survive. Leading whitespace is stripped per line:
    # safe here because every template literal in these files opens
    # and closes on one line (checked), JSX drops whitespace that
    # contains a newline, and there are no multi-line strings.
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    lines = [l.lstrip() for l in text.split("\n")
             if l.strip() and not l.strip().startswith("//")]
    return "\n".join(lines)


def main():
    project = sys.argv[1]
    files = []
    for rel in FILES:
        path = os.path.join(PROJECT_DIR, rel)
        with open(path, encoding="utf-8") as f:
            data = f.read()
        if rel.endswith(".css"):
            data = minify_css(data)
        elif rel.endswith((".js", ".jsx")):
            data = minify_js(data)
        elif rel.endswith(".json"):
            # JSON data files: drop insignificant whitespace.
            data = json.dumps(json.loads(data), separators=(",", ":"), ensure_ascii=False)
        files.append({"file": rel, "data": data, "encoding": "utf-8"})
    args = {
        "teamId": TEAM_ID,
        "requestBody": {
            "name": project,
            "target": "production",
            "projectSettings": {
                "framework": "vite",
                "installCommand": "npm install",
                "buildCommand": "npm run build",
                "outputDirectory": "dist",
            },
            "files": files,
        },
    }
    blob = json.dumps(args, ensure_ascii=False, separators=(",", ":"))
    out = "/tmp/wanderhue_deploy_args.json"
    with open(out, "w", encoding="utf-8") as f:
        f.write(blob)
    print(f"wrote {out}: {len(blob.encode('utf-8'))} bytes, "
          f"{len(files)} files (ceiling ~131072)")


if __name__ == "__main__":
    main()
