import os
import re

def first_line_matches_from_text(text: str, regex: re.Pattern, max_hits: int = 3):
    matches = []
    for i, line in enumerate(text.splitlines(), start=1):
        if regex.search(line):
            matches.append((i, line))
            if len(matches) >= max_hits:
                break
    return matches


def snippet_around_line(text: str, line_no: int, context: int = 25):
    lines = text.splitlines()
    start = max(1, line_no - context)
    end = min(len(lines), line_no + context)
    out = []
    for ln in range(start, end + 1):
        prefix = ">" if ln == line_no else " "
        out.append(f"{prefix}{ln:5d}: {lines[ln - 1]}")
    return out

if __name__ == "__main__":
    root = r"c:\odoo v18\server\odoo\addons"
    queries = {
        "compute_tax_totals": r"\bdef\s+_compute_tax_totals\b",
        "field_tax_totals": r"\btax_totals\b",
        "field_tax_totals_json": r"\btax_totals_json\b",
        "convert_to_tax_base_line": r"\bdef\s+_convert_to_tax_base_line_dict\b",
        "get_tax_base_line": r"\bdef\s+_get_tax_base_line_dict\b",
        "uses_tax_base_line_dict": r"tax_base_line_dict",
        "uses_convert_to_tax_base_line_dict": r"_convert_to_tax_base_line_dict",
        "uses_get_tax_base_line_dict": r"_get_tax_base_line_dict",
    }

    compiled = {name: re.compile(regex) for name, regex in queries.items()}
    hits_by_query = {name: [] for name in queries}
    text_cache = {}

    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            if not fn.endswith(".py"):
                continue
            path = os.path.join(dirpath, fn)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    text = f.read()
            except Exception:
                continue
            text_cache[path] = text
            for name, regex in compiled.items():
                if regex.search(text):
                    hits_by_query[name].append(path)

    out_lines = []
    out_lines.append("Scanning: " + root)
    for name, regex in queries.items():
        hits = sorted(hits_by_query.get(name, []))
        out_lines.append(f"\n=== {name}: {len(hits)} files (showing up to 50) ===")
        for p in sorted(hits)[:50]:
            out_lines.append(p)

        # Add a couple of line-level hints for the most important queries.
        if name in {"compute_tax_totals", "convert_to_tax_base_line", "get_tax_base_line"}:
            out_lines.append(f"\n--- {name}: first line matches (up to 15 files) ---")
            for p in sorted(hits)[:15]:
                text = text_cache.get(p, "")
                lm = first_line_matches_from_text(text, compiled[name], max_hits=3)
                for ln, txt in lm:
                    out_lines.append(f"{p}:{ln}: {txt}")

    # Extra: include snippets for the core sale order tax totals computation.
    out_lines.append("\n=== snippets: sale.order _compute_tax_totals ===")
    snippet_targets = [
        r"c:\odoo v18\server\odoo\addons\sale\models\sale_order.py",
        r"c:\odoo v18\server\odoo\addons\sale_external_tax\models\sale_order.py",
    ]
    for target in snippet_targets:
        text = text_cache.get(target)
        if not text:
            out_lines.append(f"\n-- {target} (not found/readable)")
            continue
        m = compiled["compute_tax_totals"].search(text)
        if not m:
            out_lines.append(f"\n-- {target} (no match)")
            continue
        line_no = text[: m.start()].count("\n") + 1
        out_lines.append(f"\n-- {target} around line {line_no}")
        out_lines.extend(snippet_around_line(text, line_no, context=40))

    out_path = os.path.join(os.path.dirname(__file__), "scan_tax_totals_sources.out.txt")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out_lines))
    print(out_path)
