from xml.sax.saxutils import escape

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def write_report(path, title, summary, profile):
    styles = getSampleStyleSheet()
    story = [
        Paragraph("DataPilot AI | Business report", styles["Title"]),
        Paragraph(escape(title), styles["Heading2"]),
        Paragraph(
            f"Rows: {profile['rows']} | Missing cells: {profile['missing']} | Duplicate rows: {profile['duplicates']}",
            styles["Normal"],
        ),
        Spacer(1, 16),
    ]
    for line in summary.splitlines():
        if line.strip():
            story.append(Paragraph(escape(line), styles["BodyText"]))
    SimpleDocTemplate(str(path)).build(story)
