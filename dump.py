from struct import Struct, unpack_from
from pathlib import Path
from hashlib import md5

import json


########################################################################################################################

SAVE_FILES_PATH = Path(".private/saves")
DUMP_LETTERS_PATH = Path(".private/letters")
DUMP_DESIGNS_PATH = Path(".private/designs")
DUMP_BLACKLISTS_PATH = Path(".private/blacklists")


def analyze_rvforest_file(save_file: Path):
    save_data = save_file.read_bytes()

    player_letters_path = DUMP_LETTERS_PATH / save_file.parent.name
    player_letters_path.mkdir(parents=True, exist_ok=True)

    extract_player_letters_to_files(save_data, player_letters_path)
    try_extract_dlc_letter_to_file(save_data, DUMP_LETTERS_PATH)
    try_extract_dlc_design_to_file(save_data, DUMP_DESIGNS_PATH)
    try_extract_dlc_blacklist_to_file(save_data, DUMP_BLACKLISTS_PATH)


def analyze_all_rvforest_files():
    for save_folder in SAVE_FILES_PATH.iterdir():
        if not save_folder.is_dir():
            continue

        save_file = save_folder / "rvforest.dat"

        if not save_file.is_file():
            continue

        analyze_rvforest_file(save_file)


# ======================================================================================================================
# Data dumping
# ======================================================================================================================

SAVE_OFFSET_REGION_INFO = 0x735C2
SAVE_OFFSET_DLC_DESIGN = 0xFC0E0
SAVE_OFFSET_DLC_LETTER = 0xFC980
SAVE_OFFSET_DLC_BLACKLIST = 0xFDF40

SAVE_OFFSETS_PLAYER_PACKED_LETTERS = [0x056EA, 0x0DDAA, 0x1646A, 0x1EB2A]
SAVE_OFFSETS_PLAYER_STORED_LETTERS = [0x164838, 0x188238, 0x1ABC38, 0x1CF638]

REGION_LABELS = ["j", "e", "p", "k"]
LANGUAGE_LABELS = ["jp", "us", "mx", "qc", "en", "es", "fr", "it", "de", "kr"]

IGNORE_LETTER_SENDERS = [
    "conanac",
    "RiiConnect24",
    "WiiLink"
]
PAPER_NAMES = [
    "BUTTERFLY_PAPER", "AIRMAIL_PAPER", "NEW_YEARS_CARDS", "LACY_PAPER", "CLOUDY_PAPER", "PETAL_PAPER", "SNOWY_PAPER",
    "MAPLE_LEAF_PAPER", "LINED_PAPER", "NOTEBOOK_PAPER", "FLOWERY_PAPER", "POLKA_DOT_PAPER", "WEATHERED_PAPER",
    "RIBBON_PAPER", "SPARKLY_PAPER", "VINE_PAPER", "FORMAL_PAPER", "SNOWMAN_PAPER", "CARD_PAPER", "LEOPARD_PAPER",
    "COW_PAPER", "CAMOUFLAGE_PAPER", "HAMBURGER_PAPER", "PIANO_PAPER", "NOOK_PAPER", "INVITE_CARD", "BIRTHDAY_CARD",
    "FOUR_LEAF_PAPER", "TOWN_HALL_PAPER", "TORTIMER_PAPER", "INSURANCE_PAPER", "ACADEMY_PAPER", "LOVELY_PAPER",
    "RAINBOW_PAPER", "EGYPTIAN_PAPER", "LOTUS_PAPER", "TILE_PAPER", "MOSAIC_PAPER", "ELEGANT_PAPER", "TOWN_VIEW_PAPER",
    "CHINESE_PAPER", "OCEAN_PAPER", "INDUSTRIAL_PAPER", "FIREWORKS_PAPER", "FLORAL_PAPER", "MUSHROOM_PAPER",
    "STAR_PAPER", "COMPOSER_PAPER", "BATHTUB_PAPER", "SMB3_PAPER", "COOL_PAPER", "FOREST_PAPER", "BUBBLE_PAPER",
    "BUTTERCUP_PAPER", "TARTAN_PAPER", "PLAID_PAPER", "LEMON_LIME_PAPER", "CRATER_PAPER", "BEJEWELED_PAPER",
    "GEOMETRIC_PAPER", "SOUTHWEST_PAPER", "NIGHT_SKY_PAPER", "CHIC_PAPER", "GOLDFISH_PAPER", "HALLOWEEN_PAPER",
    "LANTERN_PAPER", "AUCTION_PAPER", "BULLETIN_PAPER",
]

__LETTER_STRUCT = Struct(">194s194s66s386s66s4BH")


# ----------------------------------------------------------------------------------------------------------------------

def extract_player_letters_to_files(save_data: bytes | bytearray, out_folder: Path):
    for player_num, offset in enumerate(SAVE_OFFSETS_PLAYER_PACKED_LETTERS, start=1):
        for letter_idx in range(10):
            dump = unpack_letter(save_data, offset + letter_idx * __LETTER_STRUCT.size)

            if dump is None:
                continue

            write_json(out_folder / f'player_{player_num}_packed_{letter_idx + 1}.json', dump)

    for player_num, offset in enumerate(SAVE_OFFSETS_PLAYER_STORED_LETTERS, start=1):
        for letter_idx in range(160):
            dump = unpack_letter(save_data, offset + letter_idx * __LETTER_STRUCT.size)

            if dump is None:
                continue

            write_json(out_folder / f'player_{player_num}_stored_{letter_idx + 1}.json', dump)


def try_extract_dlc_letter_to_file(save_data: bytes | bytearray, out_folder: Path) -> bool:
    index = get_u32(save_data, SAVE_OFFSET_DLC_LETTER + 0x00)

    if index == 0:
        return False

    region, language = get_save_data_region_language(save_data)
    dump = unpack_letter(save_data, SAVE_OFFSET_DLC_LETTER + 0x04)

    if dump is None:
        raise ValueError("DLC letter data is incomplete!")

    dump["index"] = index

    file_path = out_folder / f'{region}_{index:02}_{language}.json'
    write_json(file_path, dump)

    return True


def try_extract_dlc_design_to_file(save_data: bytes | bytearray, out_folder: Path) -> bool:
    index = get_u32(save_data, SAVE_OFFSET_DLC_DESIGN + 0x00)

    if index == 0:
        return False

    design = get_bytes(save_data, SAVE_OFFSET_DLC_DESIGN + 0x20, 0x880)
    region, _ = get_save_data_region_language(save_data)

    name = get_string16(design, 0x84C, 16)
    crc = md5(design).hexdigest()

    file_path = out_folder / f'{region}_{index:02}_{crc} {name}.pat'
    file_path.write_bytes(design)

    return True


def try_extract_dlc_blacklist_to_file(save_data: bytes | bytearray, out_folder: Path) -> bool:
    size = get_u32(save_data, SAVE_OFFSET_DLC_BLACKLIST + 0x00)

    if size == 0:
        return False

    buffer = get_bytes(save_data, SAVE_OFFSET_DLC_BLACKLIST + 0x04, size)
    region, _ = get_save_data_region_language(save_data)

    extract_blacklist_to_file(buffer, out_folder, region)

    return True


def extract_blacklist_to_file(blacklist_data: bytes | bytearray, out_folder: Path, region: str):
    timestamp = get_u32(blacklist_data, 0x04)
    text = decompress_lz10(blacklist_data, 0x20).decode("utf-16")

    txt_file_path = out_folder / f'{region}_{timestamp}.txt'
    dat_file_path = out_folder / f'{region}_{timestamp}.dat'

    txt_file_path.write_text(text, encoding="utf-8", newline='\n')
    dat_file_path.write_bytes(blacklist_data)


def get_save_data_region_language(save_data: bytes | bytearray) -> tuple[str, str]:
    token = get_u8(save_data, SAVE_OFFSET_REGION_INFO)

    region = REGION_LABELS[token & 0xF]
    language = LANGUAGE_LABELS[token >> 4]

    return region, language


def unpack_letter(save_data: bytes | bytearray, offset: int) -> dict | None:
    (raw_to, raw_from, raw_header, raw_body, raw_footer, name_pos, paper_type, flags, sender_kind, present) \
        = __LETTER_STRUCT.unpack_from(save_data, offset)

    # Skip empty and written letters
    if flags & 0x1F not in [1, 2]:
        return None

    # Sender needs to be free-text
    if raw_from[0xC0] != 7:
        return None

    sender = get_string16(raw_from, 0, 95)
    header = get_string16(raw_header, 0, 32)
    body   = get_string16(raw_body, 0, 192)
    footer = get_string16(raw_footer, 0, 32)

    # Discard non-Nintendo DLC letters
    if sender in IGNORE_LETTER_SENDERS:
        return None

    if name_pos != 255:
        header = header[:name_pos] + '\n' + header[name_pos:]

    dump = {
        "index": None,
        "gift": None,
        "paper": PAPER_NAMES[paper_type],
        "sender": sender,
        "header": header,
        "body": body.split('\n'),
        "footer": footer,
    }

    if flags & 0xC0 != 0:
        dump["gift"] = present

    return dump


# ======================================================================================================================
# LZ10 compression
# ======================================================================================================================

def decompress_lz10(data: bytes, offset: int) -> bytes:
    len_out = unpack_from("<I", data, offset)[0]

    if len_out & 0xFF != 0x10:
        raise TypeError("Buffer doesn't contain LZ10-compressed data")

    len_out >>= 8
    out = bytearray(len_out)

    off_in = offset + 4
    off_out = 0
    block = 0
    counter = 0

    while off_out < len_out:
        if counter == 0:
            block = data[off_in]
            off_in += 1
            counter = 8

        b0 = data[off_in]
        off_in += 1

        if block & 0x80 != 0:
            b1 = data[off_in]
            off_in += 1

            dist = ((b0 & 0xF) << 8) | b1
            off_copy = off_out - dist - 1
            len_copy = (b0 >> 4) + 3

            for i in range(len_copy):
                out[off_out] = out[off_copy + i]
                off_out += 1
        else:
            out[off_out] = b0
            off_out += 1

        block <<= 1
        counter -= 1

    return bytes(out)


# ======================================================================================================================
# Utility
# ======================================================================================================================

def get_u8(data: bytes | bytearray, offset: int) -> int:
    return data[offset]


def get_u16(data: bytes | bytearray, offset: int) -> int:
    return unpack_from(">H", data, offset)[0]


def get_u32(data: bytes | bytearray, offset: int) -> int:
    return unpack_from(">I", data, offset)[0]


def get_bytes(data: bytes | bytearray, offset: int, size: int) -> bytes | bytearray:
    return data[offset:offset + size]


def get_string16(data: bytes | bytearray, offset: int, length: int) -> str:
    string = data[offset:offset + length * 2].decode("utf-16-be")
    end = min(length, string.find('\u0000'))
    return string[:end]


def write_json(file_path: str | Path, json_data: list | dict):
    with open(file_path, "w", encoding="utf-8", newline='\n') as f:
        json.dump(json_data, f, indent=2, ensure_ascii=False)


# ======================================================================================================================
# Program entry point
# ======================================================================================================================

def __main():
    DUMP_DESIGNS_PATH.mkdir(parents=True, exist_ok=True)
    DUMP_LETTERS_PATH.mkdir(parents=True, exist_ok=True)
    DUMP_BLACKLISTS_PATH.mkdir(parents=True, exist_ok=True)

    analyze_all_rvforest_files()


if __name__ == '__main__':
    __main()
