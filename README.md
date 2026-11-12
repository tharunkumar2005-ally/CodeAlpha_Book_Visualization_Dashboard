# CodeAlpha Book Visualization Dashboard

A Python data visualization project for exploring the public Goodbooks-10k book metadata collection. The Streamlit dashboard provides interactive filters, key collection statistics, and charts for popularity, authors, ratings, publication years, Goodreads genre tags, and text reviews.

## Dataset and source

The project uses the **Goodbooks-10k** public dataset by Zygmunt (repository: [zygmuntz/goodbooks-10k](https://github.com/zygmuntz/goodbooks-10k)). The upstream project describes 10,000 popular books, Goodreads book metadata, six million ratings, and reader-assigned shelf tags. The local `books_dataset.csv` was verified byte-for-byte against the [upstream `books.csv`](https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/books.csv) on November 12, 2026 (SHA-256: `4d21d0e0433128657c752e3a3d0405ac0ec11675d6c70c64cb0abf4ab1acb76a`). This project downloads:

- `data/books_dataset.csv` — renamed copy of upstream `books.csv`
- `data/book_tags.csv` — Goodreads book-to-tag assignments
- `data/tags.csv` — tag ID/name lookup

The upstream repository states the data is licensed under [Creative Commons Attribution-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/). The data metadata was extracted from Goodreads XML as described by the upstream project. This is a third-party dataset; this project is not affiliated with Goodreads.

The 10,000 rows and book IDs 1–10,000 are from the upstream CSV, not generated records. The dashboard's 5,841-author figure counts distinct author names parsed from the real `authors` column. Its 34 genre labels are a selected, normalized grouping of actual Goodreads shelf tags joined through `book_tags.csv` and `tags.csv`; they are derived categories, not an official Goodreads genre taxonomy.

## Objectives

- Inspect, clean and prepare real book data with Pandas.
- Explore which books and authors are most represented and rated.
- Visualize ratings, publication history, genre tags, and text-review counts.
- Provide an accessible interactive dashboard for filtered exploration.

## Technologies

- Python
- Pandas for loading, cleaning, and aggregating data
- Matplotlib and Seaborn for saved chart images
- Plotly for interactive charts
- Streamlit for the dashboard

## Features

- KPI cards for book count, unique authors, average rating, and recognized genre tags
- Searchable author and genre-tag filters plus an optional publication-year range
- Interactive charts: top 10 popular books, top 10 authors, rating distribution, books by year, top genre tags, and ratings versus text reviews
- Dynamic observations and a filtered data table
- A data-cleaning script that checks missing values and duplicate book IDs, normalizes numeric/year fields, and exports six PNG charts to `output/`

### Charts and data notes

`python analysis.py` saves these charts in `output/`:

1. `top_10_popular_books.png` — books ranked by total Goodreads work ratings.
2. `top_10_authors.png` — author book counts; books with multiple authors count for each listed author.
3. `ratings_distribution.png` — distribution of average Goodreads ratings.
4. `books_by_year.png` — books per original publication year.
5. `top_10_genres.png` — distinct books with the most common recognized genre/shelf tags.
6. `ratings_vs_reviews.png` — average rating versus text-review count (log-scaled review axis).

Genre labels are drawn from a documented selection of actual Goodreads user-assigned tags, not an official publisher taxonomy. Books may have multiple genre tags, so genre totals overlap. The cleaning step preserves missing values, converts publication year to a nullable integer type, and treats ISBN identifiers as strings. The source has 21 missing publication years and a small set of non-positive or pre-1000 year values; those entries remain in the collection but are omitted from the year trend and year filter. Missing optional tag files result in the genre visualizations being gracefully unavailable.

## Project structure

```text
CodeAlpha_Book_Visualization_Dashboard/
├── app.py
├── analysis.py
├── requirements.txt
├── README.md
├── .gitignore
├── data/
│   ├── books_dataset.csv
│   ├── book_tags.csv
│   └── tags.csv
└── output/
    ├── top_10_popular_books.png
    ├── top_10_authors.png
    ├── ratings_distribution.png
    ├── books_by_year.png
    ├── top_10_genres.png
    └── ratings_vs_reviews.png
```

## Installation

Use **Python 3.10 or newer**. Run these commands in a terminal opened at the project folder. A virtual environment is recommended so the project dependencies stay separate from other Python projects.

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, use the venv interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Run the project

First regenerate the cleaned-data report and static chart images:

```powershell
python analysis.py
```

Then start the interactive dashboard:

```powershell
python -m streamlit run app.py
```

Open the local address printed by Streamlit (normally `http://localhost:8501`) in a browser. On macOS/Linux, use the same commands with the active virtual environment.

## Reproducibility and GitHub

The CSV source files are included so the project works offline after setup. To refresh them, download the upstream `books.csv`, `book_tags.csv`, and `tags.csv` from the linked Goodbooks-10k repository and keep the metadata file named `books_dataset.csv`. Do not replace missing values with fabricated records. Before publishing, keep the upstream attribution and CC BY-SA 4.0 notice with the dataset.
