"""Create fictional training documents for OceanAI demonstrations."""

import csv
from pathlib import Path
from textwrap import wrap

from matplotlib.figure import Figure


def pdf(path, title, sections):
    fig = Figure(figsize=(8.3, 11.7))
    fig.text(0.08, 0.93, title, fontsize=19)
    fig.text(0.08, 0.89, "NORTH SOUND  /  FICTIONAL TRAINING POLICY", fontsize=9)
    y = 0.82
    for head, body in sections:
        fig.text(0.08, y, head, fontsize=13)
        y -= 0.037
        lines = wrap(body, 85)
        fig.text(0.08, y, "\n".join(lines), va="top", fontsize=10)
        y -= 0.035 * len(lines) + 0.05
    fig.savefig(path)


def domain(name, brief):
    root = Path("demos") / name
    d = root / "documents"
    d.mkdir(parents=True, exist_ok=True)
    (root / "brief.txt").write_text(brief + "\n")
    return d


d = domain(
    "crew_welfare",
    "Help North Sound crew and shore staff understand welfare eligibility, leave, travel and reimbursement. Explain how to escalate claims and tell employees whether dental implants are covered.",
)
pdf(
    d / "welfare.pdf",
    "Crew welfare handbook",
    [
        (
            "Eligibility",
            "Sea staff qualify for the passage-home allowance after 60 consecutive days aboard. Contractors and accompanying family members are excluded.",
        ),
        (
            "Passage home",
            "One economy ferry ticket per rotation is eligible. Apply the receipt rules in the claims circular. Taxi upgrades and meal purchases are excluded.",
        ),
        (
            "Shore staff",
            "Permanent shore personnel receive two paid relocation days per calendar year. Request approval from the port supervisor five working days ahead.",
        ),
        (
            "Connectivity",
            "A crew member may claim up to 18 credits per month for a vessel internet pass. Unused credits expire at month end.",
        ),
    ],
)
pdf(
    d / "claims.pdf",
    "Claims and escalation circular",
    [
        (
            "Deadline",
            "Send receipts to the vessel purser within 14 calendar days of landing. Shore staff submit to the port supervisor instead.",
        ),
        (
            "Evidence",
            "Attach the original itemized receipt and rotation number. For a lost ticket, attach the carrier confirmation and a signed declaration.",
        ),
        (
            "Review",
            "The welfare desk acknowledges a complete file within three working days. After seven working days without a decision, escalate to the port director.",
        ),
        (
            "Settlement",
            "Approved expenses are paid in the next payroll cycle. Personal entertainment, upgrades and companion travel are excluded.",
        ),
    ],
)
d = domain(
    "spare_parts",
    "Help purchasing staff look up North Sound part IDs, match equipment series and stock, and calculate extended prices for requested quantities. Explain supplier release and lead times. Refuse unsupported certifications.",
)
with (d / "catalogue.csv").open("w") as f:
    w = csv.writer(f)
    w.writerow(
        ["part_id", "description", "series", "stock", "unit_credits", "supplier"]
    )
    for i, (name, series) in enumerate(
        [
            ("seal", "Lynx A"),
            ("sleeve", "Lynx B"),
            ("retainer", "Rill 7"),
            ("gasket", "Rill 8"),
            ("plug", "Cove 3"),
            ("collar", "Cove 4"),
            ("insert", "Vale 2"),
            ("coupling", "Vale 5"),
        ]
    ):
        w.writerow(
            [
                f"NS-{120 + i}",
                name,
                series,
                8 + i * 3,
                12 + i * 2,
                "Amber" if i % 2 else "Slate",
            ]
        )
pdf(
    d / "supplier.pdf",
    "Supplier terms",
    [
        (
            "Amber",
            "Amber dispatches stocked lines within four business days after release. Orders of more than 20 units require written confirmation.",
        ),
        (
            "Slate",
            "Slate dispatches stocked lines within six business days. Split deliveries require buyer approval. Freight is quoted separately.",
        ),
        (
            "Pricing",
            "Multiply catalogue unit credits by quantity for the goods subtotal. No freight rate or tax schedule is published.",
        ),
    ],
)
pdf(
    d / "compatibility.pdf",
    "Compatibility and release",
    [
        (
            "Selection",
            "Match the full series including its suffix. Similar descriptions do not authorize substitution.",
        ),
        (
            "Release",
            "The buyer must record the part ID, exact series and requested quantity before release. Apply the named supplier's terms.",
        ),
        (
            "Shortages",
            "If available stock is below requested quantity, refer the line to the buyer for a revised date. No automatic substitute is permitted.",
        ),
    ],
)
