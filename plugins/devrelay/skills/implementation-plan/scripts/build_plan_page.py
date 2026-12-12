"""Build a single-file plan page: the plan template with the plan's Markdown inlined.

Usage:
    python3 build_plan_page.py PLAN.md [-o OUTPUT.html]

Standard library only. The page renders itself in any modern browser, so no
Node or other runtime is needed to view it. Without -o, the output is written
beside the plan with the same name and an .html extension.
"""
import argparse
import json
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "plan-template.html"
PLACEHOLDER = '<script type="application/json" id="plan-spec">null</script>'


def inline_spec(template: str, markdown: str) -> str:
    """Return the template with the Markdown stored as a JSON string in the plan-spec element."""
    if template.count(PLACEHOLDER) != 1:
        raise ValueError("plan template is missing its plan-spec placeholder")
    # Escaping "<" keeps "</script>" and "<!--" in the plan from ending the element early.
    payload = json.dumps(markdown, ensure_ascii=False).replace("<", "\\u003c")
    return template.replace(PLACEHOLDER, f'<script type="application/json" id="plan-spec">{payload}</script>')


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("plan", type=Path, help="the plan's Markdown file")
    parser.add_argument("-o", "--output", type=Path, help="where to write the HTML page")
    args = parser.parse_args(argv)

    markdown = args.plan.read_text(encoding="utf-8")
    if not markdown.lstrip().startswith(("---", "# Plan:")):
        print(f"warning: {args.plan} does not start with frontmatter or '# Plan:'", file=sys.stderr)
    output = args.output or args.plan.with_suffix(".html")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(inline_spec(TEMPLATE.read_text(encoding="utf-8"), markdown), encoding="utf-8")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
