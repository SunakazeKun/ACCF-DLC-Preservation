from pathlib import Path

import re
import json


def read_json(file_path: str | Path) -> list | dict:
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


########################################################################################################################
# Distribution infos
########################################################################################################################

ITEMS_INFO   = read_json("items/_info.json")
DESIGNS_INFO = read_json("designs/_info.json")
LETTERS_INFO = read_json("letters/_info.json")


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
]
MARKDOWN_FILES = [
    Path("ITEMS.md"),
    Path("DESIGNS.md"),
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
