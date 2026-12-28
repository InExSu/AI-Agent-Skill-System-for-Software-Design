#!/usr/bin/env python3
"""Small deterministic HTML generator; no executable markup in UI JSON."""
import argparse
from html import escape
import json
from pathlib import Path, PurePosixPath
import re
import sys

TAGS = {"main", "header", "footer", "section", "article", "nav", "div", "span",
        "h1", "h2", "h3", "p", "button", "label", "input", "select", "option",
        "canvas", "output", "fieldset", "legend", "ul", "li", "strong", "small"}
ATTRS = {"id", "class", "role", "hidden", "disabled", "type", "name", "for",
         "value", "min", "max", "step", "width", "height", "tabindex",
         "data-event", "data-view", "aria-label", "aria-live", "aria-describedby"}
TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9_-]*\Z")

def local(base, value, extension):
    p = PurePosixPath(value)
    if p.is_absolute() or not p.parts or ".." in p.parts or "\\" in value or ":" in value or p.suffix not in extension:
        raise ValueError(f"Invalid local asset: {value}")
    f = base / p
    if not f.resolve().is_relative_to(base.resolve()) or not f.is_file():
        raise ValueError(f"Missing or external file: {value}")
    return f

def render(manifest, output):
    manifest, output = Path(manifest).resolve(), Path(output).resolve()
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if set(data) != {"title", "lang", "styles", "script", "components"}:
        raise ValueError("Unexpected page keys")
    if not re.fullmatch(r"[a-z]{2}(?:-[A-Z]{2})?", data["lang"]):
        raise ValueError("Unsupported language tag")
    if not data["components"]:
        raise ValueError("Empty page")
    ids = set()
    def node(obj, depth=0):
        if depth > 32 or not isinstance(obj, dict) or set(obj) - {"tag", "attrs", "text", "children"}:
            raise ValueError("Invalid UI node or nesting too deep")
        tag = obj["tag"]
        if tag not in TAGS:
            raise ValueError(f"Unsupported tag {tag}")
        attrs = []
        for k, v in sorted(obj.get("attrs", {}).items()):
            if k not in ATTRS or not isinstance(v, (str, bool, int)):
                raise ValueError(f"Invalid attribute {k}")
            if k in {"id", "data-event", "data-view"} and (not isinstance(v, str) or not TOKEN.fullmatch(v)):
                raise ValueError(f"Invalid token {k}")
            if k == "id":
                if v in ids:
                    raise ValueError(f"Duplicate id: {v}")
                ids.add(v)
            if isinstance(v, bool):
                if k not in {"hidden", "disabled"}:
                    raise ValueError(f"Unexpected boolean attribute {k}")
                if v:
                    attrs.append(k)
            else:
                if k in {"hidden", "disabled"}:
                    raise ValueError(f"{k} must be boolean")
                attrs.append(f'{k}="{escape(str(v), quote=True)}"')
        if tag == "button" and obj.get("attrs", {}).get("type") != "button":
            raise ValueError("Button must declare type=button")
        prefix = "  " * depth + "<" + tag + (" " + " ".join(attrs) if attrs else "") + ">"
        if tag == "input":
            if "text" in obj or "children" in obj:
                raise ValueError("Input is void")
            return prefix
        text = escape(obj.get("text", ""))
        children = obj.get("children", [])
        if not isinstance(children, list):
            raise ValueError("Children must be a list")
        if children:
            return prefix + text + "\n" + "\n".join(node(c, depth+1) for c in children) + "\n" + "  "*depth + f"</{tag}>"
        return prefix + text + f"</{tag}>"
    styles = []
    for style in data["styles"]:
        local(output.parent, style, {".css"})
        styles.append(f'<link rel="stylesheet" href="./{escape(style, quote=True)}">')
    script = data["script"]
    local(output.parent, script, {".js", ".mjs"})
    components = [node(json.loads(local(manifest.parent, c, {".json"}).read_text(encoding="utf-8")))
                  for c in data["components"]]
    return "\n".join(["<!doctype html>", f'<html lang="{data["lang"]}">', "<head>", '<meta charset="utf-8">',
                       '<meta name="viewport" content="width=device-width, initial-scale=1">',
                       "<!-- Generated from UI components; do not edit. -->",
                       f"<title>{escape(data['title'])}</title>", *styles, "</head>", "<body>",
                       *components, f'<script type="module" src="./{escape(script, quote=True)}"></script>',
                       "</body>", "</html>", ""])

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    try:
        html = render(a.manifest, a.output).encode("utf-8")
        if a.check:
            if not a.output.is_file() or a.output.read_bytes() != html:
                print("DRIFT " + str(a.output), file=sys.stderr)
                return 1
        else:
            a.output.write_bytes(html)
        print("OK UI " + str(a.output))
        return 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
