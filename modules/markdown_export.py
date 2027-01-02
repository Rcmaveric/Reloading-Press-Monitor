"""Joplin-ready Markdown export formatters (zero UI or database imports)."""

# =============================================================================
# REPORT & SUMMARY MARKDOWN BUILDERS
# =============================================================================


def build_joplin_report_md(rows_and_shots):
    """Export one or more (row, shots) pairs in Shot_Test_Template.md Joplin format.

    Multiple selected loads are stacked into a single Markdown report file
    (matching example_complete_report.md).
    """
    sections = []
    for row, shots in rows_and_shots:
        title = f"Test Group {row.get('load_id') or row['id']}"
        if row.get("cartridge"):
            title += f" — {row['cartridge']}"
        shot_rows = "\n".join(
            f"<tr><td>{shot['shot_num']}</td><td>{shot['fps']:g}</td>"
            f"<td>{shot['ft_lbs']:g}</td><td>{shot['power_factor']:g}</td></tr>"
            for shot in shots
        ) or "<tr><td colspan='4'>No individual shots recorded</td></tr>"
        photo_line = (
            f"![Target group](:/YOUR-JOPLIN-ID-FOR-{row['group_photo']})"
            if row.get("group_photo")
            else "*(No photo attached)*"
        )
        sections.append(f"""# <span style="color: #00FFFF;">{title}</span>
## <span style="color: #FFD700;">Load Details</span>

| ID | Bullet Dia | Bullet Weight | Mold | Style | Pwd Gr | Type | Brass | COL | Primer |
|---|---|---:|---|---|---:|---|---|---:|---|
| {row.get('load_id','')} | {row.get('bullet_diameter','')} | {row.get('bullet_weight','')} | {row.get('bullet_mfg','')} | {row.get('bullet_type','')} | {row.get('powder_weight','')} | {row.get('powder_type','')} | {row.get('brass_mfg','')} | {row.get('overall_length','')} | {row.get('primer','')} |

## <span style="color: #FFD700;">Test Information</span>

| Date | Weapon | BC | Temp | BP | Altitude |
|---|---|---:|---:|---:|---:|
| {row.get('date_fired','')} | {row.get('weapon','')} | {row.get('ballistic_coeff','')} | {row.get('temp','')} | {row.get('bp','')} | {row.get('altitude','')} |

## <span style="color: #FFD700;">Velocity Statistics</span>

| Shots | AVG | StdDev | Min | Max | Spread | TrueMV | FT-LBS | PF | Group (in) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| {row.get('chrono_rounds','')} | {row.get('average_velocity','')} | {row.get('standard_deviation','')} | {row.get('low_velocity','')} | {row.get('high_velocity','')} | {row.get('extreme_spread','')} | {row.get('true_mv','')} | {row.get('muzzle_energy','')} | {row.get('power_factor','')} | {row.get('group_size','')} |

## <span style="color: #BA55D3;">Individual Shots and Target</span>

<table>
<tr>
<td width="50%" valign="top">

<strong>Individual shot data</strong>

<table>
<thead>
<tr><th>#</th><th>FPS</th><th>FT-LBS</th><th>PF</th></tr>
</thead>
<tbody>
{shot_rows}
</tbody>
</table>

</td>
<td width="50%" valign="top">

<strong>Target photo</strong>

{photo_line}

</td>
</tr>
</table>

### <span style="color: #32CD32;">Notes and Observations</span>

- **Reloading Comments:** {row.get('comments','')}
- **Range Comments:** {row.get('range_comments','')}
- **Future follow-up:**
- **Questions to revisit:**
""")
    return "\n---\n\n".join(sections).encode("utf-8")


def rows_to_markdown(rows, title):
    """Export one or more rows as clean Joplin-ready Markdown summary tables."""
    lines = [f"# {title}", ""]
    for row in rows:
        star = "★ " if row.get("is_favorite") else ""
        head_parts = [
            part for part in (
                row.get("cartridge", ""),
                row.get("bullet_weight", "") and f"{row['bullet_weight']}gr",
                row.get("bullet_type", ""),
                row.get("powder_weight", "") and f"{row['powder_weight']}gr",
                row.get("powder_type", ""),
            ) if part
        ]
        heading = " | ".join(head_parts) or f"Batch #{row['id']}"
        lines.append(f"## {star}{heading} *(Row #{row['id']})*")
        lines.append("")
        lines.append("| Field | Value |")
        lines.append("| :--- | :--- |")
        for field, label in (
            ("load_id", "ID / Group"),
            ("bullet_diameter", "Bullet Diameter"),
            ("bullet_mfg", "Bullet Mfg"),
            ("brass_mfg", "Brass"),
            ("case_length", "Case Length"),
            ("overall_length", "OAL"),
            ("primer", "Primer"),
            ("date_loaded", "Date Loaded"),
            ("rounds_loaded", "Rounds Loaded"),
            ("date_fired", "Date Fired"),
            ("weapon", "Weapon"),
            ("ballistic_coeff", "BC"),
            ("temp", "Temp"),
            ("bp", "BP"),
            ("altitude", "Altitude"),
            ("chrono_rounds", "Shots (Trip)"),
            ("high_velocity", "High Velocity"),
            ("low_velocity", "Low Velocity"),
            ("average_velocity", "Avg Velocity"),
            ("extreme_spread", "Extreme Spread (ES)"),
            ("standard_deviation", "Std Deviation (SD)"),
            ("true_mv", "TrueMV"),
            ("group_size", "Group Size (in)"),
            ("muzzle_energy", "Muzzle Energy (FT-LBS)"),
            ("power_factor", "Power Factor (PF)"),
            ("group_photo", "Group Photo"),
            ("comments", "Reloading Comments"),
            ("range_comments", "Range Comments"),
        ):
            val = (row.get(field) or "").strip()
            if val:
                lines.append(f"| {label} | {val} |")
        lines.append("")
    return "\n".join(lines).encode("utf-8")
