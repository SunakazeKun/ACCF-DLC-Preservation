from pathlib import Path

import re
import json


########################################################################################################################
# Replacements
########################################################################################################################

def make_items_insertion() -> str:
    info = read_json("items/_info.json")

    insertion = ("| Slot ID | Slot name | Tokenized ID | Image | Item name | Binary |\n"
                 "|:-------:|-----------|:------------:|:-----:|-----------|--------|\n")

    for entry in sorted(info, key=lambda e: e["slot_num"]):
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


def read_json(file_path: str | Path) -> list | dict:
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


########################################################################################################################
# Update files
########################################################################################################################

INSERTION_INFO = [
    (make_items_insertion(), re.compile(r'(<!--\s*start_items\s*-->)\s*([\s\S]*?)\s*(<!--\s*end_items\s*-->)'))
]
MARKDOWN_FILES = [
    Path("ITEMS.md"),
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
