import json
import sys

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib import colors


def build_styles():
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="NameHeader", fontName="Helvetica-Bold", fontSize=16,
        leading=19, spaceAfter=0,
    ))
    styles.add(ParagraphStyle(
        name="ContactLine", fontName="Helvetica", fontSize=9,
        leading=12, spaceAfter=0,
    ))
    styles.add(ParagraphStyle(
        name="ContactRight", fontName="Helvetica", fontSize=9,
        leading=12, alignment=2,  # right align
    ))
    styles.add(ParagraphStyle(
        name="SectionHeader", fontName="Helvetica-Bold", fontSize=10,
        leading=12, spaceBefore=14, spaceAfter=1, textColor=colors.black,
    ))
    styles.add(ParagraphStyle(
        name="BodyText9", fontName="Helvetica", fontSize=9, leading=11,
        spaceAfter=1.5, alignment=TA_LEFT,
    ))
    styles.add(ParagraphStyle(
        name="CVBullet", fontName="Helvetica", fontSize=9, leading=12,
        leftIndent=5.65, firstLineIndent=-5.65, spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        name="CVLabelLine", fontName="Helvetica", fontSize=9, leading=12,
        spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        name="RoleLine", fontName="Helvetica-Bold", fontSize=9.5,
        leading=11, spaceAfter=0,
    ))
    styles.add(ParagraphStyle(
        name="RoleLineRight", fontName="Helvetica", fontSize=9.5,
        leading=11, alignment=2,
    ))
    styles.add(ParagraphStyle(
        name="ItalicSub", fontName="Helvetica-Oblique", fontSize=9.5,
        leading=11, spaceAfter=1.5,
    ))
    return styles


def section_header(text, styles):
    return [
        Paragraph(text.upper(), styles["SectionHeader"]),
        HRFlowable(width="100%", thickness=0.75, color=colors.black, spaceAfter=4),
    ]


def two_col_row(left_text, right_text, left_style, right_style):
    t = Table(
        [[Paragraph(left_text, left_style), Paragraph(right_text, right_style)]],
        colWidths=[110 * mm, 60 * mm],
    )
    t.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return t


def render_cv(tailored_path, cv_data_path, output_path):
    with open(tailored_path) as f:
        payload = json.load(f)
    with open(cv_data_path) as f:
        cv = json.load(f)

    tailored = payload["tailored"]
    styles = build_styles()
    story = []

    # --- Header: name + contact ---
    contact = cv["contact"]
    story.append(two_col_row(
        f"<b>{contact['name']}</b>",
        f"Email: {contact['email']}",
        styles["NameHeader"], styles["ContactRight"],
    ))
    story.append(two_col_row(
        f"Github: {contact['github']}",
        f"Mobile: {contact['phone']}",
        styles["ContactLine"], styles["ContactRight"],
    ))
    story.append(two_col_row(
        f"LinkedIn: {contact['linkedin']}", "",
        styles["ContactLine"], styles["ContactRight"],
    ))
    story.append(Spacer(1, 6))

    # --- About ---
    story += section_header("About", styles)
    story.append(Paragraph(tailored["about"], styles["BodyText9"]))

    # --- Education ---
    story += section_header("Education", styles)
    for edu in cv["education"]:
        story.append(two_col_row(
            f"<b>{edu['institution']}</b>", edu["location"],
            styles["RoleLine"], styles["RoleLineRight"],
        ))
        story.append(two_col_row(
            f"<i>{edu['degree']}</i>", edu["dates"],
            styles["ItalicSub"], styles["RoleLineRight"],
        ))
        for b in edu["bullets"]:
            story.append(Paragraph(f"\u2022 {b['text']}", styles["CVBullet"]))

    # --- Key Skills ---
    story += section_header("Key Skills", styles)
    for category, items in cv["skills"].items():
        if category == "Soft Skills":
            continue
        story.append(Paragraph(
            f"<b>{category}</b>: {', '.join(items)}", styles["CVLabelLine"]
        ))
    for name, desc in cv["skills"]["Soft Skills"].items():
        story.append(Paragraph(f"<b>{name}:</b> {desc}", styles["CVLabelLine"]))

    # --- Experience ---
    story += section_header("Experience", styles)
    exp_by_id = {e["id"]: e for e in cv["experience"]}
    exp_order = tailored.get("experience_order") or list(exp_by_id.keys())
    for exp_id in exp_order:
        exp = exp_by_id.get(exp_id)
        if not exp:
            continue
        story.append(two_col_row(
            f"<b>{exp['company']}</b>", exp["location"],
            styles["RoleLine"], styles["RoleLineRight"],
        ))
        story.append(two_col_row(
            f"<i>{exp['role']}</i>", exp["dates"],
            styles["ItalicSub"], styles["RoleLineRight"],
        ))
        bullets = tailored.get("experience_bullets", {}).get(
            exp_id, [b["text"] for b in exp["bullets"]]
        )
        for b in bullets:
            story.append(Paragraph(f"\u2022 {b}", styles["CVBullet"]))

    # --- Projects ---
    story += section_header("Projects", styles)
    proj_by_id = {p["id"]: p for p in cv["projects"]}
    proj_order = tailored.get("project_order") or list(proj_by_id.keys())
    for proj_id in proj_order:
        proj = proj_by_id.get(proj_id)
        if not proj:
            continue
        text = tailored.get("project_text", {}).get(proj_id, proj["text"])
        story.append(Paragraph(
            f"\u2022 <b>{proj['name']}, {proj['year']}</b>: {text}",
            styles["CVBullet"],
        ))

    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        leftMargin=16 * mm, rightMargin=16 * mm,
        topMargin=10 * mm, bottomMargin=10 * mm,
    )
    doc.build(story)
    print(f"Wrote {output_path}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python render_cv.py tailored_output.json cv_data.json output.pdf")
        sys.exit(1)
    render_cv(sys.argv[1], sys.argv[2], sys.argv[3])
