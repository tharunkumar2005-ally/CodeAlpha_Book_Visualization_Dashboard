"""Clean the Goodbooks-10k data and export publication-ready chart images."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
BOOKS_FILE = DATA_DIR / "books_dataset.csv"

GENRE_TAG_ALIASES = {
    "Adventure": ("adventure",),
    "Biography": ("biography",),
    "Children": ("children", "childrens"),
    "Chick lit": ("chick-lit",),
    "Classics": ("classics",),
    "Contemporary": ("contemporary",),
    "Crime": ("crime",),
    "Drama": ("drama",),
    "Dystopian": ("dystopian",),
    "Fantasy": ("fantasy",),
    "Fiction": ("fiction",),
    "Graphic novels": ("graphic-novels", "comics"),
    "History": ("history",),
    "Historical fiction": ("historical-fiction",),
    "Horror": ("horror",),
    "Humor": ("humor",),
    "Literary fiction": ("literary-fiction", "literature"),
    "Memoir": ("memoir",),
    "Mystery": ("mystery",),
    "Nonfiction": ("non-fiction", "nonfiction"),
    "Paranormal": ("paranormal",),
    "Philosophy": ("philosophy",),
    "Poetry": ("poetry",),
    "Psychology": ("psychology",),
    "Religion": ("religion",),
    "Romance": ("romance",),
    "Science": ("science",),
    "Science fiction": ("science-fiction", "sci-fi"),
    "Short stories": ("short-stories",),
    "Spirituality": ("spirituality",),
    "Suspense": ("suspense",),
    "Thriller": ("thriller",),
    "Western": ("western",),
    "Young adult": ("young-adult",),
}
TAG_TO_GENRE = {
    alias: genre
    for genre, aliases in GENRE_TAG_ALIASES.items()
    for alias in aliases
}


def clean_books(raw: pd.DataFrame) -> pd.DataFrame:
    """Normalize the metadata columns while retaining useful source fields."""
    required = {"book_id", "goodreads_book_id", "title", "authors"}
    missing_columns = required.difference(raw.columns)
    if missing_columns:
        raise ValueError(
            "The books CSV is missing required columns: "
            + ", ".join(sorted(missing_columns))
        )

    books = raw.copy()
    books = books.drop_duplicates(subset="book_id", keep="first")

    for column in (
        "original_publication_year",
        "average_rating",
        "ratings_count",
        "work_ratings_count",
        "work_text_reviews_count",
    ):
        if column in books.columns:
            books[column] = pd.to_numeric(books[column], errors="coerce")

    for column in ("isbn", "isbn13"):
        if column in books.columns:
            if pd.api.types.is_numeric_dtype(books[column]):
                books[column] = books[column].map(
                    lambda value: (
                        pd.NA
                        if pd.isna(value)
                        else str(int(value))
                        if float(value).is_integer()
                        else str(value)
                    )
                ).astype("string")
            else:
                books[column] = books[column].astype("string").str.strip()

    if "original_publication_year" in books.columns:
        books["original_publication_year"] = (
            books["original_publication_year"].round().astype("Int64")
        )

    for column in ("title", "authors"):
        books[column] = books[column].fillna("").astype("string").str.strip()
    books = books.loc[books["title"].ne("") & books["authors"].ne("")].copy()

    books["author_list"] = books["authors"].map(
        lambda value: [
            author.strip()
            for author in str(value).split(",")
            if author.strip()
        ]
    )
    return books.reset_index(drop=True)


def attach_genre_tags(books: pd.DataFrame, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """Attach selected genre labels from the dataset's real Goodreads shelf tags."""
    books = books.copy()
    books["genres"] = [[] for _ in range(len(books))]
    book_tags_path = data_dir / "book_tags.csv"
    tags_path = data_dir / "tags.csv"
    if not book_tags_path.exists() or not tags_path.exists():
        return books

    book_tags = pd.read_csv(book_tags_path, usecols=["goodreads_book_id", "tag_id"])
    tags = pd.read_csv(tags_path, usecols=["tag_id", "tag_name"])
    tag_mapping = book_tags.merge(tags, on="tag_id", how="inner")
    tag_mapping["genre"] = (
        tag_mapping["tag_name"].astype("string").str.strip().str.lower().map(TAG_TO_GENRE)
    )
    tag_mapping = tag_mapping.dropna(subset=["genre"])
    if tag_mapping.empty:
        return books

    book_genres = (
        tag_mapping.merge(
            books[["book_id", "goodreads_book_id"]],
            on="goodreads_book_id",
            how="inner",
        )
        .groupby("book_id")["genre"]
        .agg(lambda values: sorted(set(values)))
    )
    books["genres"] = books["book_id"].map(book_genres).map(
        lambda value: value if isinstance(value, list) else []
    )
    return books


def load_dataset(
    data_dir: Path = DATA_DIR, raw_books: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Load, clean, and enrich book metadata using available source tag files."""
    books_path = data_dir / "books_dataset.csv"
    if raw_books is None:
        if not books_path.exists():
            raise FileNotFoundError(
                f"Dataset not found at {books_path}. Add books_dataset.csv to data/."
            )
        raw_books = pd.read_csv(books_path, encoding="utf-8")
    return attach_genre_tags(clean_books(raw_books), data_dir)


def author_counts(books: pd.DataFrame) -> pd.DataFrame:
    """Count distinct books for every listed author."""
    authors = books[["book_id", "author_list"]].explode("author_list")
    authors = authors.rename(columns={"author_list": "author"})
    authors["author"] = authors["author"].astype("string").str.strip()
    authors = authors.loc[authors["author"].notna() & authors["author"].ne("")]
    return (
        authors.groupby("author", as_index=False)["book_id"]
        .nunique()
        .rename(columns={"book_id": "book_count"})
        .sort_values(["book_count", "author"], ascending=[False, True])
    )


def genre_counts(books: pd.DataFrame) -> pd.DataFrame:
    """Count distinct books for each genre tag, including multi-tagged books."""
    if "genres" not in books.columns or books.empty:
        return pd.DataFrame(columns=["genre", "book_count"])
    genres = books[["book_id", "genres"]].explode("genres")
    genres = genres.dropna(subset=["genres"])
    if genres.empty:
        return pd.DataFrame(columns=["genre", "book_count"])
    return (
        genres.groupby("genres", as_index=False)["book_id"]
        .nunique()
        .rename(columns={"genres": "genre", "book_id": "book_count"})
        .sort_values(["book_count", "genre"], ascending=[False, True])
    )


def popularity_column(books: pd.DataFrame) -> str | None:
    """Choose the dataset's most complete total-ratings measure."""
    for column in ("work_ratings_count", "ratings_count"):
        if column in books.columns:
            return column
    return None


def year_counts(books: pd.DataFrame) -> pd.DataFrame:
    """Count books by plausible positive publication year (1000 or later)."""
    if "original_publication_year" not in books.columns:
        return pd.DataFrame(columns=["year", "book_count"])
    years = books.loc[
        books["original_publication_year"].between(1000, 2100, inclusive="both")
    ]
    if years.empty:
        return pd.DataFrame(columns=["year", "book_count"])
    return (
        years.groupby("original_publication_year", as_index=False)["book_id"]
        .nunique()
        .rename(
            columns={
                "original_publication_year": "year",
                "book_id": "book_count",
            }
        )
        .sort_values("year")
    )


def create_static_charts(books: pd.DataFrame, output_dir: Path = OUTPUT_DIR) -> list[Path]:
    """Save six PNG charts using Matplotlib and Seaborn."""
    output_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", palette="deep")
    saved: list[Path] = []

    def save(fig: Any, filename: str) -> None:
        fig.tight_layout()
        path = output_dir / filename
        fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        saved.append(path)

    popularity = popularity_column(books)
    if popularity and {"title", popularity}.issubset(books.columns):
        top = books.nlargest(10, popularity).sort_values(popularity)
        labels = top["title"].astype(str).str.slice(0, 52)
        fig, ax = plt.subplots(figsize=(11, 6))
        sns.barplot(x=top[popularity], y=labels, color="#3B82F6", ax=ax)
        ax.set(title="Top 10 Most Popular Books", xlabel="Total ratings", ylabel="")
        save(fig, "top_10_popular_books.png")

    authors = author_counts(books).head(10).sort_values("book_count")
    if not authors.empty:
        fig, ax = plt.subplots(figsize=(10, 5))
        sns.barplot(data=authors, x="book_count", y="author", color="#14B8A6", ax=ax)
        ax.set(title="Top 10 Authors by Number of Books", xlabel="Books", ylabel="")
        save(fig, "top_10_authors.png")

    if "average_rating" in books.columns:
        ratings = books["average_rating"].dropna()
        if not ratings.empty:
            fig, ax = plt.subplots(figsize=(9, 5))
            sns.histplot(ratings, bins=24, color="#8B5CF6", edgecolor="white", ax=ax)
            ax.set(
                title="Distribution of Book Ratings",
                xlabel="Average Goodreads rating (out of 5)",
                ylabel="Number of books",
            )
            save(fig, "ratings_distribution.png")

    years = year_counts(books)
    if not years.empty:
        fig, ax = plt.subplots(figsize=(11, 5))
        sns.lineplot(data=years, x="year", y="book_count", color="#F97316", ax=ax)
        ax.set(
            title="Books Published by Year",
            xlabel="Original publication year",
            ylabel="Number of books",
        )
        save(fig, "books_by_year.png")

    genres = genre_counts(books).head(10).sort_values("book_count")
    if not genres.empty:
        fig, ax = plt.subplots(figsize=(9, 5))
        sns.barplot(data=genres, x="book_count", y="genre", color="#0EA5E9", ax=ax)
        ax.set(title="Top 10 Book Genres", xlabel="Books tagged", ylabel="")
        save(fig, "top_10_genres.png")

    review_col = "work_text_reviews_count"
    rating_col = "average_rating"
    if {review_col, rating_col}.issubset(books.columns):
        scatter = books[[review_col, rating_col]].dropna()
        scatter = scatter.loc[scatter[review_col] > 0]
        if not scatter.empty:
            fig, ax = plt.subplots(figsize=(9, 5))
            sns.scatterplot(
                data=scatter,
                x=review_col,
                y=rating_col,
                alpha=0.4,
                s=24,
                color="#EF4444",
                ax=ax,
            )
            ax.set_xscale("log")
            ax.set(
                title="Book Rating vs. Number of Text Reviews",
                xlabel="Text reviews (log scale)",
                ylabel="Average rating (out of 5)",
            )
            save(fig, "ratings_vs_reviews.png")

    return saved


def main() -> None:
    raw_books = pd.read_csv(BOOKS_FILE, encoding="utf-8")
    print(f"Raw dataset shape: {raw_books.shape[0]:,} rows x {raw_books.shape[1]} columns")
    print(f"Columns: {', '.join(raw_books.columns)}")
    print("Missing values before cleaning:")
    print(raw_books.isna().sum().sort_values(ascending=False).to_string())
    print(f"Duplicate rows before cleaning: {int(raw_books.duplicated().sum()):,}")
    if "book_id" in raw_books.columns:
        print(f"Duplicate book IDs before cleaning: {int(raw_books['book_id'].duplicated().sum()):,}")

    books = load_dataset(raw_books=raw_books)
    print(f"\nCleaned books: {len(books):,}")
    print(f"Unique authors: {author_counts(books)['author'].nunique():,}")
    print(f"Books with recognized genre tags: {int(books['genres'].map(bool).sum()):,}")
    print(f"Missing publication years after cleaning: {int(books['original_publication_year'].isna().sum()):,}")
    print("Charts saved:")
    for chart in create_static_charts(books):
        print(f"  {chart.relative_to(BASE_DIR)}")


if __name__ == "__main__":
    main()
