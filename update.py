from pathlib import Path
from datetime import datetime, timedelta

import re
import json


def read_json(file_path: str | Path) -> list | dict:
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


########################################################################################################################
# Distribution infos
########################################################################################################################

ITEMS_INFO      = read_json("items/_info.json")
DESIGNS_INFO    = read_json("designs/_info.json")
LETTERS_INFO    = read_json("letters/_info.json")
BLACKLISTS_INFO = read_json("blacklists/_info.json")


########################################################################################################################
# Replacements
########################################################################################################################

def compile_insertion_pattern(identifier: str):
    return re.compile(rf'(<!--\s*start_{identifier}\s*-->)\s*([\s\S]*?)\s*(<!--\s*end_{identifier}\s*-->)')


def make_items_insertion() -> str:
    insertion = ("| Slot ID | Slot name | Tokenized ID | Image | Item name | Binary |\n"
                 "|:-------:|-----------|:------------:|:-----:|-----------|--------|\n")

    for entry in sorted(ITEMS_INFO, key=lambda e: e["slot_num"]):
        slot_num = entry["slot_num"]
        slot_name = entry["slot_name"]
        item_id = entry["item_id"]

        if entry["has_item"]:
            item_name = entry["item_name"]
            file_name = entry["file_name"]
            img_elem = f'![{item_name}](items/{file_name}.webp)'
            bin_elem = f'[Download](items/{file_name}.bitm)'

            insertion += f'| {slot_num} | ``{slot_name}`` | ``{item_id:04X}h`` | {img_elem} | {item_name} | {bin_elem} |\n'
        else:
            insertion += f'| {slot_num} | ``{slot_name}`` | ``{item_id:04X}h`` | | | |\n'

    return insertion


def make_design_infos_insertion() -> str:
    insertion = ("| Descriptive name | Preview | Texture | Style | Type | Region | Binaries |\n"
                 "|------------------|:-------:|:-------:|-------|------|--------|----------|\n")

    for entry in DESIGNS_INFO:
        label = entry["label"]
        description = entry["description"]
        type_ = entry["type"]

        region_elem = get_region_text(entry["region"])
        style_elem = get_dsn_style_text(entry["style"])
        type_elem = get_dsn_type_text(type_)

        preview_elem = f'![Preview](designs/{label}.preview.png)' if type_ == "pro" else ""
        texture_elem = f'![Texture](designs/{label}.texture.png)'
        bin_elems = []

        for language_kind, file_exists in entry["files"].items():
            language_text = get_language_text(language_kind)

            if file_exists:
                bin_elems.append(f'[{language_text}](designs/{label}_{language_kind}.pat)')
            else:
                bin_elems.append(f'**{language_text.upper()} MISSING**')

        insertion += (f'| {description} | {preview_elem} | {texture_elem} | {style_elem} | {type_elem} '
                      f'| {region_elem} | {", ".join(bin_elems)} |\n')

    return insertion


def make_design_names_insertion() -> str:
    insertion = ("| Descriptive name | English | German | Italian | Spanish | French | Japanese | Korean |\n"
                 "|------------------|---------|--------|---------|---------|--------|----------|--------|\n")

    for entry in DESIGNS_INFO:
        description = entry["description"]
        name_elems = ["**n/a**"] * 7

        for language_kind, name in entry["names"].items():
            name_elem = f'``{name}``' if name is not None else "**MISSING**"

            match language_kind:
                case "us" | "en":
                    name_elems[0] = name_elem
                case "mx" | "es":
                    name_elems[3] = name_elem
                case "qc" | "fr":
                    name_elems[4] = name_elem
                case "de":
                    name_elems[1] = name_elem
                case "it":
                    name_elems[2] = name_elem
                case "jp":
                    name_elems[5] = name_elem
                case "kr":
                    name_elems[6] = name_elem
                case _:
                    raise ValueError(f"Unknown language type: {language_kind}")

        insertion += f'| {description} | {" | ".join(name_elems)} |\n'

    return insertion


def make_regional_letters_insertion(region: str) -> str:
    languages = get_region_languages(region)

    table_headings = [f'{get_language_text(l)} (``{l}``)' for l in languages]
    table_dividers = [":" + ("-" * len(h)) + ":" for h in table_headings]

    insertion = (f'| Index | Item | {" | ".join(table_headings)} |\n'
                 f'|:-----:|------|{"|".join(table_dividers)}|\n')

    for entry in sorted(filter(lambda e: e["region"] == region, LETTERS_INFO), key=lambda e: e["index"]):
        label = entry["label"]
        index = entry["index"]
        description = entry["description"]
        confirmed = entry["confirmed"]

        index_elem = str(index) if confirmed else f'({index})'
        lang_elems = []

        for language_kind in languages:
            progress = entry["languages"][language_kind]

            match progress:
                case "missing":
                    lang_elems.append("❌")
                case "pictured":
                    lang_elems.append(f'[🚧](letters/{region}_{index:02}_{language_kind}_{label}.jpg)')
                case "dumped":
                    lang_elems.append(f'[✔️](letters/{region}_{index:02}_{language_kind}_{label}.json)')
                case _:
                    lang_elems.append("*n/a*")

        insertion += f'| {index_elem} | {description} | {" | ".join(lang_elems)} |\n'

    return insertion


def make_design_indices_insertion():
    order = ["e", "p", "j", "k"]

    table_headings = list(map(get_region_text, order))
    table_dividers = ["-" * (2 + len(h)) for h in table_headings]

    insertion = (f'| Index | {" | ".join(table_headings)} |\n'
                 f'|:-----:|{"|".join(table_dividers)}|\n')

    max_index = max(max(e["indices"]) for e in DESIGNS_INFO)
    table_rows = [["" for _ in order] for _ in range(max_index)]

    for entry in DESIGNS_INFO:
        column = order.index(entry["region"])

        for index in entry["indices"]:
            row = index - 1
            cell = entry["description"]

            table_rows[row][column] = cell

    for i, table_row in enumerate(table_rows, start=1):
        insertion += f'| {i} | {" | ".join(table_row)} |\n'

    return insertion


def make_letter_indices_insertion():
    order = ["e", "p", "j", "k"]

    table_headings = list(map(get_region_text, order))
    table_dividers = ["-" * (2 + len(h)) for h in table_headings]

    insertion = (f'| Index | {" | ".join(table_headings)} |\n'
                 f'|:-----:|{"|".join(table_dividers)}|\n')

    max_index = max(e["index"] for e in LETTERS_INFO)
    table_rows = [["" for _ in order] for _ in range(max_index)]

    for entry in LETTERS_INFO:
        column = order.index(entry["region"])
        row = entry["index"] - 1
        cell = entry["description"]

        if not entry["confirmed"]:
            cell = "(" + cell + ")"

        table_rows[row][column] = cell

    for i, table_row in enumerate(table_rows, start=1):
        insertion += f'| {i} | {" | ".join(table_row)} |\n'

    return insertion


def make_regional_blacklists_insertion(region: str) -> str:
    insertion = ("| Date and time | Expressions | Text file | Binary file | Notes |\n"
                 "|:-------------:|-------------|:---------:|:-----------:|-------|\n")

    for entry in sorted(filter(lambda e: e["region"] == region, BLACKLISTS_INFO), key=lambda e: e["timestamp"]):
        region = entry["region"]
        timestamp = entry["timestamp"]
        count = entry["count"]
        notes = entry["notes"]

        date_and_time = datetime(year=2000, month=1, day=1) + timedelta(seconds=timestamp)
        date_and_time_elem = date_and_time.strftime("%Y-%m-%d %H:%M:%S")

        txt_file_elem = f'[View .txt](blacklists/{region}_{timestamp}.txt)'
        raw_file_elem = f'[Download .dat](blacklists/{region}_{timestamp}.dat)'

        insertion += f'| {date_and_time_elem} | {count} | {txt_file_elem} | {raw_file_elem} | {notes} |\n'

    return insertion


def make_simple_stats_insertion():
    insertion = ("| Category | Progress | Percentage |\n"
                 "|----------|:--------:|:----------:|\n")

    def append(category: str, curr: int, goal: int):
        nonlocal insertion
        insertion += f'| {category} | {curr}/{goal} | {(curr / goal) * 100:.2f}% |\n'

    append("Items", *__count_items())
    append("Designs", *__count_designs())
    append("Letters", *__count_letters())

    return insertion


def __count_items() -> tuple[int, int]:
    curr = sum(1 if e["has_item"] else 0 for e in ITEMS_INFO)
    goal = 94

    return curr, goal


def __count_designs() -> tuple[int, int]:
    curr = 0
    goal = 0

    for entry in DESIGNS_INFO:
        goal += len(entry["files"])

        for dumped in entry["files"].values():
            if dumped:
                curr += 1

    return curr, goal


def __count_letters() -> tuple[int, int]:
    curr = 0
    goal = 0

    for entry in LETTERS_INFO:
        goal += len(entry["languages"])

        for progress in entry["languages"].values():
            if progress in ["dumped", "pictured"]:
                curr += 1

    return curr, goal


# ======================================================================================================================

def get_region_text(kind: str) -> str:
    match kind:
        case "e":
            return "North America"
        case "p":
            return "Europe/Australia"
        case "j":
            return "Japan"
        case "k":
            return "Korea"

    raise ValueError(f'Unknown region type: {kind}')


def get_region_languages(kind: str) -> list[str]:
    match kind:
        case "e":
            return ["us", "mx", "qc"]
        case "p":
            return ["en", "de", "it", "es", "fr"]
        case "j":
            return ["jp"]
        case "k":
            return ["kr"]

    raise ValueError(f'Unknown region type: {kind}')


def get_language_text(kind: str) -> str:
    match kind:
        case "us" | "en":
            return "English"
        case "mx" | "es":
            return "Spanish"
        case "qc" | "fr":
            return "French"
        case "de":
            return "German"
        case "it":
            return "Italian"
        case "jp":
            return "Japanese"
        case "kr":
            return "Korean"

    raise ValueError(f'Unknown language type: {kind}')


def get_dsn_style_text(kind: str) -> str:
    return kind.capitalize()


def get_dsn_type_text(kind: str) -> str:
    return kind.capitalize()


########################################################################################################################
# Update files
########################################################################################################################

INSERTION_INFO = [
    (make_items_insertion(),               compile_insertion_pattern("items")),
    (make_design_infos_insertion(),        compile_insertion_pattern("design_infos")),
    (make_design_names_insertion(),        compile_insertion_pattern("design_names")),
    (make_regional_letters_insertion("e"), compile_insertion_pattern("regional_letters_e")),
    (make_regional_letters_insertion("p"), compile_insertion_pattern("regional_letters_p")),
    (make_regional_letters_insertion("j"), compile_insertion_pattern("regional_letters_j")),
    (make_regional_letters_insertion("k"), compile_insertion_pattern("regional_letters_k")),
    (make_design_indices_insertion(),      compile_insertion_pattern("design_indices")),
    (make_letter_indices_insertion(),      compile_insertion_pattern("letter_indices")),
    (make_regional_blacklists_insertion("e"), compile_insertion_pattern("regional_blacklists_e")),
    (make_regional_blacklists_insertion("p"), compile_insertion_pattern("regional_blacklists_p")),
    (make_regional_blacklists_insertion("j"), compile_insertion_pattern("regional_blacklists_j")),
    (make_regional_blacklists_insertion("k"), compile_insertion_pattern("regional_blacklists_k")),
    (make_simple_stats_insertion(),        compile_insertion_pattern("simple_stats")),
]
MARKDOWN_FILES = [
    Path("ITEMS.md"),
    Path("DESIGNS.md"),
    Path("LETTERS.md"),
    Path("INDICES.md"),
    Path("BLACKLISTS.md"),
    Path("README.md"),
]


def update_files():
    for file in MARKDOWN_FILES:
        content = file.read_text(encoding="utf-8")

        for insertion, pattern in INSERTION_INFO:
            content = pattern.sub(rf'\g<1>\n{insertion}\g<3>', content)

        file.write_text(content, encoding="utf-8", newline="\n")


########################################################################################################################
# Program entry point
########################################################################################################################

if __name__ == '__main__':
    update_files()
