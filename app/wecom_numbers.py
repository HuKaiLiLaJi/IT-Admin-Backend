"""WeCom userid -> employee number.

Early hires have WeCom userids spelled in pinyin; later ones use their employee number. The WeCom
administrator exports the pinyin accounts as a spreadsheet, imported here as a full snapshot.
"""

import argparse
import re
import sqlite3
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from app.database import connect, database_path, initialize_database


EMPLOYEE_NUMBER = re.compile(r"[0-9]{1,32}")
SHEET = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def employee_number_for(connection: sqlite3.Connection, wecom_user_id: str) -> str | None:
    row = connection.execute(
        "SELECT employee_number FROM wecom_employee_numbers WHERE wecom_user_id = ?", (wecom_user_id,),
    ).fetchone()
    if row is not None:
        return row[0]
    return wecom_user_id if EMPLOYEE_NUMBER.fullmatch(wecom_user_id) else None


def read_pairs(path: Path) -> tuple[list[tuple[str, str]], int]:
    """(userid, employee number) from the first two columns of the first sheet, and the rows skipped.

    Header rows, and any row whose second column is not an employee number, are skipped.
    """
    with zipfile.ZipFile(path) as book:
        names = set(book.namelist())
        shared = []
        if "xl/sharedStrings.xml" in names:
            for item in ElementTree.fromstring(book.read("xl/sharedStrings.xml")).iter(SHEET + "si"):
                shared.append("".join(text.text or "" for text in item.iter(SHEET + "t")))
        sheet = ElementTree.fromstring(book.read("xl/worksheets/sheet1.xml"))
    pairs, skipped = [], 0
    for row in sheet.iter(SHEET + "row"):
        values = {}
        for cell in row.iter(SHEET + "c"):
            column = re.match(r"[A-Z]*", cell.get("r", "")).group(0)
            if cell.get("t") == "s":
                text = shared[int(cell.findtext(SHEET + "v", ""))]
            elif cell.get("t") == "inlineStr":
                text = "".join(part.text or "" for part in cell.iter(SHEET + "t"))
            else:
                text = cell.findtext(SHEET + "v", "")
            values[column] = text.strip()
        user_id, number = values.get("A", ""), values.get("B", "")
        if user_id and len(user_id) <= 64 and EMPLOYEE_NUMBER.fullmatch(number):
            pairs.append((user_id, number))
        else:
            skipped += 1
    return pairs, skipped


def replace_numbers(connection: sqlite3.Connection, pairs: list[tuple[str, str]]) -> None:
    """Caller owns the transaction. Each export is complete, so it replaces the previous one."""
    connection.execute("DELETE FROM wecom_employee_numbers")
    connection.executemany(
        "INSERT INTO wecom_employee_numbers (wecom_user_id, employee_number) VALUES (?, ?)", pairs,
    )


def main():
    parser = argparse.ArgumentParser(description="导入企微账号与工号对应表（xlsx，第一列企微账号，第二列工号）")
    parser.add_argument("file", type=Path)
    parser.add_argument("--database", type=Path, help="目标数据库，默认使用 IT_ADMIN_DATABASE 或项目默认库")
    args = parser.parse_args()
    try:
        pairs, skipped = read_pairs(args.file)
    except (OSError, KeyError, ValueError, IndexError, zipfile.BadZipFile, ElementTree.ParseError):
        parser.exit(1, "无法读取对应表，请确认是企微导出的 xlsx 文件。\n")
    if not pairs:
        parser.exit(1, "对应表中没有有效数据，未修改数据库。\n")
    target = args.database.resolve() if args.database else database_path()
    initialize_database(target)
    try:
        with connect(target) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            replace_numbers(connection, pairs)
    except sqlite3.IntegrityError:
        parser.exit(1, "对应表中有重复的企微账号或工号，未修改数据库。\n")
    print(f"已导入 {len(pairs)} 条对应关系，跳过 {skipped} 行（表头或无效行），数据库 {target}")


if __name__ == "__main__":
    main()
