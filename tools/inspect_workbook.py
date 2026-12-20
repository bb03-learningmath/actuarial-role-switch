"""
Dump a workbook's formulas and typed numbers for a reviewer.

    python tools/inspect_workbook.py pricing/A_rate_indication/01_earned_premium/starter.xlsx

Large data sheets are summarised (first 3 rows + the last row's formulas).
"""
import sys
from pathlib import Path

import openpyxl


def main(path):
    wb = openpyxl.load_workbook(path)            # formulas
    wv = openpyxl.load_workbook(path, data_only=True)  # cached values
    print(f"# {path}\n")
    print("## Named cells")
    for nm, dn in wb.defined_names.items():
        for sh, ref in dn.destinations:
            r = ref.replace("$", "").split(":")[0]
            f, v = wb[sh][r].value, wv[sh][r].value
            kind = "FORMULA" if isinstance(f, str) and f.startswith("=") else ("TYPED" if f is not None else "EMPTY")
            print(f"  {nm:<22} {sh}!{r:<6} {kind:<7} value={v!r:.40}  {f if kind == 'FORMULA' else ''}")
    for ws in wb.worksheets:
        print(f"\n## Sheet {ws.title}  ({ws.max_row} rows x {ws.max_column} cols)")
        big = ws.max_row > 300
        rows = [1, 2, 3, 4, ws.max_row] if big else range(1, ws.max_row + 1)
        for r in rows:
            for c in range(1, ws.max_column + 1):
                cell = ws.cell(r, c)
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    print(f"  {cell.coordinate:<8} {cell.value}")
                elif not big and isinstance(cell.value, (int, float)) and ws.title in ("Calcs", "Outputs", "Development", "Ultimates", "GLM", "Checks", "Rater", "Summary"):
                    print(f"  {cell.coordinate:<8} [typed] {cell.value}")
        if big:
            print(f"  ... rows 5-{ws.max_row - 1} omitted")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
