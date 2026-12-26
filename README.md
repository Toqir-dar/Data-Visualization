# Bike Sharing Demand & Mobility Analytics

**Course:** Data Visualization (Assignment 02)  
**Group:** 02  

## Group members

| Name | Roll number |
| --- | --- |
| Toqir Dar | 2024-DS-34 |
| Abdullah Amjad | 2024-DS-55 |
| Essam Bhatti | 2024-DS-10 |
| Huzaifa Muzammil | 2024-DS-47 |

## Repository layout

```text
Group_02_Bike_Sharing_Demand_Analytics/
├── data/
│   ├── raw/              # Official UCI day.csv / hour.csv (never edit)
│   ├── processed/        # Cleaned Part B outputs
│   └── enhanced/         # Synthetic trips + stations + renters
├── notebooks/
│   ├── Project_Analysis.ipynb              # Part A
│   └── Part_B_Data_Preparation_EDA.ipynb   # Part B / Module 2
├── report/
│   ├── md/               # Markdown reports
│   ├── pdf/              # PDF study guides / progress
│   └── figures/          # 25 EDA charts (13, 14, 24, 25 synthetic)
├── scripts/              # Generators, runners, PDF builders
├── sql/                  # Part C: SQLite database, SQL and result CSVs
├── powerbi/              # Part D: Power BI project
├── streamlit_app/        # Part E (placeholder)
├── presentation/         # Slides (placeholder)
└── docs/                 # Assignment brief
```

## Status

| Part | Status | Location |
| --- | --- | --- |
| A — Dataset understanding | Done | `notebooks/Project_Analysis.ipynb`, `report/md/` |
| B — Python / NumPy / Pandas EDA | Done | `notebooks/Part_B_Data_Preparation_EDA.ipynb` |
| C — SQL | Done | [Schema, database and queries](sql/README.md) · [Findings](report/md/Part_C_Findings.md) |
| D — Power BI | Report built and saved as `.pbix`; PDF export to be added | [Dashboard guide](powerbi/README.md) |
| E — Streamlit | Not started | `streamlit_app/` |

## Quick commands (from repo root)

```bash
# Regenerate enhanced trip/location dataset
py -3 scripts/generate_enhanced_dataset.py

# Re-run Part B analysis + figures
py -3 scripts/run_part_b.py

# Rebuild SQLite, compare with Pandas and export Part C results
py -3 scripts/run_part_c.py

# Rebuild the Power BI project (replaces edits made to it)
py -3 scripts/build_powerbi_project.py --force
```

## Notes

- Keep `data/raw/` unchanged.
- Enhanced trips are **synthetic** (supervisor redesign for locations / renter IDs).
- Assignment brief: `docs/Assignment_02_Bike_Sharing.docx`
