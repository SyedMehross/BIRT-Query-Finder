#!/usr/bin/env python3
"""
find_birt_query_improved.py

Robust scanner to find a search string inside BIRT .rptdesign query text elements.
- Handles XML namespaces by using the local tag name.
- Uses case-insensitive substring matching on attribute 'name' (e.g. contains 'querytext').
- Validates BASE_DIR exists.
- Loads search query from search_query.txt or HARDCODED_QUERY variable.
"""

import os
import xml.etree.ElementTree as ET
import csv
import sys

# ---------------- CONFIG ----------------
BASE_DIR = "/home/bahl/Documents/birt-report-design/birt-report-design"            # <-- change this
SEARCH_QUERY_FILE = "search_query.txt"       # optional; if exists, its content will be used
HARDCODED_QUERY = ""                         # fallback if search file not present
OUTPUT_FILE = "matched_birt_reports.csv"
# ----------------------------------------

def load_search_query():
    if os.path.exists(SEARCH_QUERY_FILE):
        with open(SEARCH_QUERY_FILE, "r", encoding="utf-8") as f:
            q = f.read().strip()
            if q:
                print(f"🔍 Loaded search query from file: {q[:120]}")
                return q.lower()
    if HARDCODED_QUERY:
        print(f"🔍 Using hardcoded search query: {HARDCODED_QUERY[:120]}")
        return HARDCODED_QUERY.lower()
    raise RuntimeError("No search query provided. Create search_query.txt or set HARDCODED_QUERY.")

def local_tag(tag):
    """Return the local part of a possibly namespaced tag, e.g. '{ns}property' -> 'property'."""
    if tag is None:
        return ""
    return tag.split('}')[-1] if '}' in tag else tag

def extract_queries_from_rptdesign(path):
    """
    Extract candidate query texts from a .rptdesign file.
    Returns list of strings (may be empty).
    """
    queries = []
    try:
        tree = ET.parse(path)
        root = tree.getroot()
    except ET.ParseError as e:
        # Malformed XML: skip but report
        print(f"⚠️  XML parse error in {path}: {e}")
        return queries
    except Exception as e:
        print(f"⚠️  Error opening {path}: {e}")
        return queries

    # Look for elements that could contain query text. We are liberal:
    # - local tag endswith 'property' or 'text-property' or is 'query' or contains 'query'
    # - attribute 'name' contains 'querytext' or 'query' or 'sql'
    for elem in root.iter():
        t = local_tag(elem.tag).lower()
        # candidate tags: property, text-property, query, text, anything with 'query' or 'sql' in tag
        if ("property" in t) or ("query" in t) or ("sql" in t) or ("text" in t and "property" in t):
            name_attr = (elem.attrib.get("name") or elem.attrib.get("Name") or "").strip().lower()
            # name could be 'queryText', 'querytext', 'sqlText', or may include extra text -> use contains
            if name_attr:
                if ("querytext" in name_attr) or ("query" in name_attr) or ("sql" in name_attr):
                    # element text may contain the query or the query might be in CDATA-like text
                    if elem.text and elem.text.strip():
                        queries.append(elem.text.strip())
            else:
                # No name attribute — still consider tag containing 'query' or 'sql'
                if ("query" in t) or ("sql" in t):
                    if elem.text and elem.text.strip():
                        queries.append(elem.text.strip())

    # As additional fallback, find text inside <data-set> or <data> nodes that mention SQL
    # (some designs have <data-set> -> <property name="queryText">... )
    # Already covered by above generic iteration.
    return queries

def search_in_reports(base_dir, search_text):
    matches = []
    total_files = 0
    processed_files = 0
    for root_dir, _, files in os.walk(base_dir):
        for fname in files:
            if fname.lower().endswith(".rptdesign"):
                total_files += 1
                full_path = os.path.join(root_dir, fname)
                queries = extract_queries_from_rptdesign(full_path)
                processed_files += 1
                found = False
                for q in queries:
                    if search_text in q.lower():
                        matches.append((full_path, q))
                        found = True
                        break  # one match is enough per file
                # optional: you can print progress lines here for large runs
                if processed_files % 100 == 0:
                    print(f"⏱️  Processed {processed_files} .rptdesign files...")
    return matches, total_files

def save_results_csv(results, out_file):
    with open(out_file, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["file_path", "matched_query_snippet"])
        for path, q in results:
            snippet = " ".join(q.splitlines())[:1000]  # keep a reasonable snippet
            writer.writerow([path, snippet])

def main():
    try:
        search_text = load_search_query()
    except Exception as e:
        print(f"❌ {e}")
        sys.exit(1)

    if not os.path.exists(BASE_DIR):
        print(f"\n❗ ERROR: BASE_DIR does not exist: {BASE_DIR}\nPlease fix the path and run again.")
        sys.exit(2)

    print(f"\n🚀 Starting search under: {BASE_DIR}\nLooking for text containing: {search_text[:120]}\n")
    matches, total = search_in_reports(BASE_DIR, search_text)
    print(f"\n✅ Search finished. Scanned .rptdesign files found: {total}")
    print(f"🔎 Matches found: {len(matches)}")

    save_results_csv(matches, OUTPUT_FILE)
    print(f"📂 Results saved to: {OUTPUT_FILE}")

    if len(matches) > 0:
        print("\nTop matches (file : snippet):")
        for path, q in matches[:10]:
            one_line = " ".join(q.splitlines())
            print(f"- {path} -> {one_line[:200]}{'...' if len(one_line)>200 else ''}")

if __name__ == "__main__":
    main()

