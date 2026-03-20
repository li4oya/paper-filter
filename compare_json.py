import json
import os

files = [
    'final_result_sigcom25.json',
    'final_result_test1.json',
    'final_result.json'
]
output_file = 'comparison_result.txt'

data_map = {}
for f_name in files:
    try:
        with open(f_name, 'r', encoding='utf-8') as f:
            data_map[f_name] = json.load(f)
    except FileNotFoundError:
        print(f"Error: File {f_name} not found.")
        data_map[f_name] = []

titles_map = {}
for f_name, data in data_map.items():
    titles_map[f_name] = {item['title'] for item in data}

all_titles = set()
for t_set in titles_map.values():
    all_titles.update(t_set)

with open(output_file, 'w', encoding='utf-8') as out:
    def log(msg):
        print(msg)
        out.write(msg + '\n')

    # Log counts
    log("Paper Counts:")
    for f_name in files:
        log(f"  {f_name}: {len(titles_map[f_name])}")

    # Log matrix
    log("\nComparisons:")
    
    # 1. Unique to each file
    for f_name in files:
        other_files = [f for f in files if f != f_name]
        unique = titles_map[f_name].copy()
        for other in other_files:
            unique -= titles_map[other]
        
        if unique:
            log(f"\n[Unique to {f_name}]: {len(unique)}")
            for t in unique:
                log(f"- {t}")

    # 2. Present in all files
    common_all = set.intersection(*titles_map.values())
    log(f"\n[Common to ALL files]: {len(common_all)}")
    
    # 3. Present in some but not all (if necessary, or just skip to keep it simple as requested)
    # The user mainly wants to know the "difference", which usually implies what includes what.
    
    # Let's do a Pairwise difference check for completeness if requested, but "Unique" covers the most important part.
    # User asked for "Compare the distinction between the titles of these three files".
    # showing what is in A but not B/C, B but not A/C is the most direct answer.
    
    # Let's also check if any file is a subset of another?
    for f1 in files:
        for f2 in files:
            if f1 == f2: continue
            if titles_map[f1].issubset(titles_map[f2]):
                 log(f"\nNOTE: {f1} is a SUBSET of {f2}")

