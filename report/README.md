# Reports & figures

| Folder | Contents |
| --- | --- |
| `md/` | Written reports (Part A, Part B findings, [Part C SQL findings](md/Part_C_Findings.md), redesign notes) |
| `pdf/` | Study guides and progress PDFs |
| `Final_Project_Report.pdf` | Final report covering all parts |
| `docx/` | Word versions of the final report and the Power BI module report |
| `figures/` | Part B EDA charts (`fig01` … `fig25`; 13, 14, 24 and 25 use synthetic trips); `powerbi/` and `streamlit/` hold screenshots |

Rebuild PDFs from repo root:

```bash
py -3 scripts/build_a4_a5_a6_pdf.py
py -3 scripts/build_progress_pdf.py
py -3 scripts/build_dataset_redesign_pdf.py
py -3 scripts/build_powerbi_report_pdf.py
py -3 scripts/build_final_report.py
```
