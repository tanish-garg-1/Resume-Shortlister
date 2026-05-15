import io
import re
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from utils.logger import log_export


def _slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s]+", "_", text)
    return text


def build_excel(results: list[dict], company_name: str, job_profile: str) -> tuple[bytes, str]:
    """
    Builds an Excel workbook from results.
    Returns (file_bytes, filename).
    """
    wb = openpyxl.Workbook()

    # --- Sheet 1: Summary ---
    ws1 = wb.active
    ws1.title = "Summary"

    header_fill = PatternFill("solid", fgColor="1A1D2E")
    header_font = Font(bold=True, color="FFFFFF")
    selected_font = Font(color="00C853", bold=True)
    rejected_font = Font(color="FF3D57", bold=True)

    headers = ["Display Name", "Filename", "Score (/100)", "Verdict"]
    for col, h in enumerate(headers, 1):
        cell = ws1.cell(row=1, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for row, r in enumerate(results, 2):
        ws1.cell(row=row, column=1, value=r["display_name"])
        ws1.cell(row=row, column=2, value=r["filename"])
        ws1.cell(row=row, column=3, value=r["score"])
        verdict_cell = ws1.cell(row=row, column=4, value=r["verdict"])
        verdict_cell.font = selected_font if r["verdict"] == "Selected" else rejected_font

    for col in ws1.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws1.column_dimensions[col[0].column_letter].width = max_len + 4

    # --- Sheet 2: Detailed Reasoning ---
    ws2 = wb.create_sheet(title="Detailed Reasoning")

    headers2 = ["Display Name", "Filename", "Verdict", "Plus Points / Why Selected", "Gaps / Why Rejected"]
    for col, h in enumerate(headers2, 1):
        cell = ws2.cell(row=1, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for row, r in enumerate(results, 2):
        ws2.cell(row=row, column=1, value=r["display_name"])
        ws2.cell(row=row, column=2, value=r["filename"])
        verdict_cell = ws2.cell(row=row, column=3, value=r["verdict"])
        verdict_cell.font = selected_font if r["verdict"] == "Selected" else rejected_font

        strengths_text = "\n".join(f"• {s}" for s in r.get("strengths", []))
        strengths_cell = ws2.cell(row=row, column=4, value=strengths_text)
        strengths_cell.alignment = Alignment(wrap_text=True)

        gaps_text = "\n".join(f"• {g}" for g in r.get("gaps", []))
        gaps_cell = ws2.cell(row=row, column=5, value=gaps_text)
        gaps_cell.alignment = Alignment(wrap_text=True)

    ws2.column_dimensions["A"].width = 25
    ws2.column_dimensions["B"].width = 30
    ws2.column_dimensions["C"].width = 12
    ws2.column_dimensions["D"].width = 55
    ws2.column_dimensions["E"].width = 55

    filename = f"shortlist_{_slugify(company_name)}_{_slugify(job_profile)}.xlsx"

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    log_export(filename)
    return buffer.getvalue(), filename
