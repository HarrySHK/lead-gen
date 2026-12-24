from __future__ import annotations

import io
from datetime import UTC, datetime

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from app.models.business_lead import BusinessLead

HEADERS = [
    "Business name",
    "Category",
    "Phone",
    "Emails",
    "Website",
    "Address",
    "City",
    "State",
    "Country",
    "Rating",
    "Review count",
    "Owner name",
    "Owner title",
    "Owner phone",
    "Owner phone source",
    "Owner phone confidence",
    "Owner email",
    "Enrichment status",
    "Source URL",
    "First seen",
    "Last seen",
    "Last enriched",
]


def leads_to_workbook(leads: list[BusinessLead], export_note: str | None = None) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Leads"

    if export_note:
        sheet["A1"] = export_note
        sheet["A1"].font = Font(bold=True)
        start_row = 3
    else:
        start_row = 1

    for col_index, header in enumerate(HEADERS, start=1):
        cell = sheet.cell(row=start_row, column=col_index, value=header)
        cell.font = Font(bold=True)

    for row_index, lead in enumerate(leads, start=start_row + 1):
        sheet.cell(row=row_index, column=1, value=lead.title)
        sheet.cell(row=row_index, column=2, value=lead.category)
        sheet.cell(row=row_index, column=3, value=lead.phone)
        sheet.cell(row=row_index, column=4, value=", ".join(lead.emails or []))
        sheet.cell(row=row_index, column=5, value=lead.website)
        sheet.cell(row=row_index, column=6, value=lead.address)
        sheet.cell(row=row_index, column=7, value=lead.city)
        sheet.cell(row=row_index, column=8, value=lead.state)
        sheet.cell(row=row_index, column=9, value=lead.country)
        sheet.cell(row=row_index, column=10, value=lead.rating)
        sheet.cell(row=row_index, column=11, value=lead.review_count)
        sheet.cell(row=row_index, column=12, value=lead.owner_name)
        sheet.cell(row=row_index, column=13, value=lead.owner_title)
        sheet.cell(row=row_index, column=14, value=lead.owner_phone)
        sheet.cell(row=row_index, column=15, value=lead.owner_phone_source)
        sheet.cell(row=row_index, column=16, value=lead.owner_phone_confidence)
        sheet.cell(row=row_index, column=17, value=lead.owner_email)
        sheet.cell(row=row_index, column=18, value=lead.enrichment_status)
        sheet.cell(row=row_index, column=19, value=lead.source_url)
        sheet.cell(row=row_index, column=20, value=_format_dt(lead.first_seen_at))
        sheet.cell(row=row_index, column=21, value=_format_dt(lead.last_seen_at))
        sheet.cell(row=row_index, column=22, value=_format_dt(lead.last_enriched_at))

    for col_index in range(1, len(HEADERS) + 1):
        letter = get_column_letter(col_index)
        sheet.column_dimensions[letter].width = 18

    meta = workbook.create_sheet("Export info")
    meta["A1"] = "Generated at (UTC)"
    meta["B1"] = datetime.now(tz=UTC).isoformat()
    meta["A2"] = "Row count"
    meta["B2"] = len(leads)

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _format_dt(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S")
