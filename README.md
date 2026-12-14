# Duka Electronics: Sales Growth and Customer Value

**Capstone 6A | Track A: Retail and E-commerce Performance**

> The data in this project is **synthetic**. Findings describe this data set, not a real market.

## Business problem

Duka Electronics is a Kenyan electronics retailer with five branches (Nairobi, Mombasa, Kisumu, Nakuru, Eldoret)
selling in-store, online and by phone. The Head of Commercial has to decide **where to spend the next promotion
and retention budget**: which customers, branches, channels and products. This project answers five questions:
growth, mix, customer value, customers at risk, and whether online orders differ in value.

## Key findings

<img width="1362" height="900" alt="Screenshot 2026-12-13 234157" src="https://github.com/user-attachments/assets/efd30523-0e54-4545-9ab8-f5cb623bcb11" />


- **Revenue grew 54%** (KES 99.0M to KES 152.1M, January to June 2026 against 2025), with a strong November-December peak (27% of 2025 sales).
- **All of the growth came from customers who joined in 2025 or later.** Customers who joined earlier spent about 10% less.
- **Revenue is concentrated:** the top quarter of customers produces 67% of revenue; Champions and Loyal customers (RFM segments) are 37% of customers and 75% of revenue.
- **214 frequent customers have gone quiet** (4 or more orders, nothing for over 180 days); they spent KES 46.9M.
- **Mombasa (+84%) and Kisumu (+70%) grow fastest; Eldoret (+13%) has stalled.**
- **Online orders are worth 22% more** (KES 42,225 against KES 34,492; 95% CI of the difference KES 6,015 to 9,451), but mostly because 44% of online orders include a laptop, tablet or TV against 31% in-store.
- **Recommendations:** protect Champions and Loyal customers, win back the 214, diagnose Eldoret, pilot online high-ticket bundles in Mombasa and Kisumu. See `reports/executive_summary.pdf`.

## Dashboard

- Live dashboard: **https://datastudio.google.com/reporting/9d4627d6-625e-4804-a13e-071208a16c5d**
- Static version: `reports/visual_report.pdf`

## Tools

Python (pandas, numpy, matplotlib, seaborn, scipy, openpyxl), SQL (SQLite), Jupyter or Google Colab, Looker Studio, Excel.

## Repository structure

```text
plp-capstone-a-firstname-lastname/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── README.md                  source, grain of each table, Ethics and Privacy Statement
│   └── raw/                       the four raw CSV files made by the generator
├── src/
│   ├── generate_duka_extended.py  the data generator (seed 2027)
│   ├── cleaning.py                audit, cleaning function with log, SQLite loader
│   └── make_visual_report.py      builds reports/visual_report.pdf
├── notebooks/
│   ├── 01_cleaning.ipynb          six-dimension audit, cleaning, load into SQLite
│   ├── 02_eda.ipynb               structured EDA with charts
│   └── 03_analysis.ipynb          SQL, KPI scorecard, RFM, statistical test, exports
├── sql/
│   └── queries.sql                eight commented queries
├── reports/
│   ├── executive_summary.pdf      (and .md)
│   ├── visual_report.pdf
│   ├── slides.pdf
│   ├── stakeholder_summary.xlsx
│   ├── dashboard_data.csv
│   └── figures/                   charts saved by the notebooks
└── docs/
    ├── project_brief.md
    └── dashboard_build_guide.md
```

## How to run

**On your computer**

```sh
git clone https://github.com/LAJSol/plp-capstone-track-a-leah-atieno-.git
cd plp-capstone-track-a-leah-atieno-
pip install -r requirements.txt
cd notebooks
jupyter notebook          # run 01_cleaning, 02_eda and 03_analysis in that order (Restart and Run All)
```

**In Google Colab:** open each notebook from the GitHub tab (File, Open notebook, GitHub), edit the two names in
the first code cell and choose Run all. Each notebook starts on a fresh computer, so notebooks 02 and 03 rebuild
the database from `data/raw/` if it is missing.

Run notebooks from inside `notebooks/` (they use paths such as `../data/raw`). The database `data/duka.db` is not
committed; notebook 01 creates it from scratch. To regenerate the raw data: create `data/raw/` if needed and run
`python src/generate_duka_extended.py` from the repository root.

## Data and ethics

See `data/README.md` for the source, the grain of each table, the fields used and the Ethics and Privacy Statement.
Names and phone numbers are removed in cleaning, and `customer_id` is a salted hash.

## Author

Leah Atieno J. | 1 Million Devs Cohort | Contact: leaaatieno@outlook.com or LinkedIn:linkedin.com/in/leahati
