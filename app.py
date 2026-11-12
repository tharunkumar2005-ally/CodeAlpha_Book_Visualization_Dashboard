"""Interactive Streamlit dashboard for the CodeAlpha book visualization task."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from analysis import (
    author_counts,
    genre_counts,
    load_dataset,
    popularity_column,
    year_counts,
)


st.set_page_config(
    page_title="Book Insights | CodeAlpha",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background: #f5f7fb; }
    [data-testid="stHeader"] { background: rgba(245, 247, 251, 0.9); }
    [data-testid="stMetric"] {
        background: #ffffff; padding: 18px 20px; border-radius: 14px;
        border: 1px solid #e6eaf2; box-shadow: 0 3px 12px rgba(20, 34, 66, 0.04);
    }
    .hero {
        background: linear-gradient(120deg, #102a43 0%, #1d4e89 60%, #3478b8 100%);
        padding: 28px 32px; border-radius: 18px; color: white; margin-bottom: 22px;
    }
    .hero h1 { color: white; margin: 0 0 8px 0; font-size: 2rem; }
    .hero p { color: #e6f0ff; margin: 0; font-size: 1rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <h1>📚 CodeAlpha Book Insights</h1>
      <p>Explore reader ratings, authors, publication history and real Goodreads shelf tags.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
st.caption(
    "An exploratory dashboard built from the public Goodbooks-10k dataset. "
    "Use the sidebar to narrow the collection."
)


@st.cache_data(show_spinner="Loading and preparing book metadata…")
def get_books() -> pd.DataFrame:
    return load_dataset()


try:
    books = get_books()
except (FileNotFoundError, ValueError, OSError) as exc:
    st.error(f"Could not load the book dataset: {exc}")
    st.stop()

valid_years = books["original_publication_year"].dropna()
valid_years = valid_years[valid_years.between(1000, 2100, inclusive="both")]
available_authors = sorted(author_counts(books)["author"].dropna().astype(str).unique())
available_genres = genre_counts(books)["genre"].dropna().astype(str).tolist()

with st.sidebar:
    st.header("Filter the collection")
    selected_authors = st.multiselect(
        "Author",
        options=available_authors,
        help="Search by author name. Selecting more than one includes books by any selected author.",
    )
    if available_genres:
        selected_genres = st.multiselect(
            "Genre / shelf tag",
            options=available_genres,
            help="Genre labels are derived from actual GoodReads book tags.",
        )
    else:
        selected_genres = []
        st.info("Genre filters are unavailable because no recognized tag data was found.")

    filter_years = st.checkbox("Filter by publication year")
    if filter_years and not valid_years.empty:
        year_range = st.slider(
            "Publication year range",
            min_value=int(valid_years.min()),
            max_value=int(valid_years.max()),
            value=(int(valid_years.min()), int(valid_years.max())),
        )
    else:
        year_range = None

filtered = books.copy()
if selected_authors:
    filtered = filtered.loc[
        filtered["author_list"].map(lambda values: bool(set(values) & set(selected_authors)))
    ]
if selected_genres:
    filtered = filtered.loc[
        filtered["genres"].map(lambda values: bool(set(values) & set(selected_genres)))
    ]
if year_range is not None:
    filtered = filtered.loc[
        filtered["original_publication_year"].between(
            year_range[0], year_range[1], inclusive="both"
        )
    ]

if filtered.empty:
    st.warning("No books match these filters. Try removing one or more selections.")
    st.stop()

author_total = (
    filtered["author_list"].explode().dropna().astype(str).str.strip().replace("", pd.NA).dropna().nunique()
)
genre_total = genre_counts(filtered)["genre"].nunique()
average_rating = filtered["average_rating"].mean() if "average_rating" in filtered else float("nan")

kpi_top = st.columns(2)
kpi_top[0].metric("Books", f"{len(filtered):,}")
kpi_top[1].metric("Authors", f"{author_total:,}")
kpi_bottom = st.columns(2)
kpi_bottom[0].metric(
    "Average rating",
    f"{average_rating:.2f} / 5" if pd.notna(average_rating) else "N/A",
)
kpi_bottom[1].metric("Genres / tags", f"{genre_total:,}" if genre_total else "N/A")

st.subheader("Collection overview")
st.markdown(
    "The figures and charts below update with your selected filters. "
    "A book can carry multiple Goodreads genre tags, so genre totals can overlap."
)

left, right = st.columns(2)
pop_col = popularity_column(filtered)
with left:
    st.markdown("#### Top 10 most popular books")
    if pop_col and "title" in filtered.columns:
        popular = filtered.nlargest(10, pop_col).sort_values(pop_col)
        fig = px.bar(
            popular,
            x=pop_col,
            y="title",
            orientation="h",
            labels={pop_col: "Total ratings", "title": ""},
            color=pop_col,
            color_continuous_scale="Blues",
            hover_data=["authors", "average_rating"],
        )
        fig.update_layout(height=430, coloraxis_showscale=False, yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Popularity chart is unavailable because rating-count data is missing.")

with right:
    st.markdown("#### Top 10 authors by number of books")
    top_authors = author_counts(filtered).head(10).sort_values("book_count")
    if not top_authors.empty:
        fig = px.bar(
            top_authors,
            x="book_count",
            y="author",
            orientation="h",
            labels={"book_count": "Books", "author": ""},
            color="book_count",
            color_continuous_scale="Teal",
        )
        fig.update_layout(height=430, coloraxis_showscale=False)
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Author chart is unavailable for this selection.")

left, right = st.columns(2)
with left:
    st.markdown("#### Book rating distribution")
    if "average_rating" in filtered.columns:
        fig = px.histogram(
            filtered.dropna(subset=["average_rating"]),
            x="average_rating",
            nbins=24,
            labels={"average_rating": "Average rating (out of 5)", "count": "Books"},
            color_discrete_sequence=["#7967d8"],
        )
        fig.update_layout(height=360, yaxis_title="Books")
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Rating data is unavailable.")

with right:
    st.markdown("#### Books published by year")
    years = year_counts(filtered)
    if not years.empty:
        fig = px.line(
            years,
            x="year",
            y="book_count",
            labels={"year": "Original publication year", "book_count": "Books"},
            markers=True,
        )
        fig.update_traces(line_color="#ef8735")
        fig.update_layout(height=360)
        st.plotly_chart(fig, width="stretch")
        st.caption("Years before 1000, non-positive years and missing years are omitted from this trend.")
    else:
        st.info("No usable publication-year values are available for this selection.")

left, right = st.columns(2)
with left:
    st.markdown("#### Top 10 book genres")
    genres = genre_counts(filtered).head(10).sort_values("book_count")
    if not genres.empty:
        fig = px.bar(
            genres,
            x="book_count",
            y="genre",
            orientation="h",
            labels={"book_count": "Books tagged", "genre": ""},
            color="book_count",
            color_continuous_scale="Sunset",
        )
        fig.update_layout(height=390, coloraxis_showscale=False)
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("No recognized Goodreads genre tags are available.")

with right:
    st.markdown("#### Ratings and text reviews")
    review_col = "work_text_reviews_count"
    scatter_data = filtered.dropna(subset=["average_rating", review_col]).copy() if review_col in filtered else pd.DataFrame()
    scatter_data = scatter_data.loc[scatter_data[review_col] > 0] if not scatter_data.empty else scatter_data
    if not scatter_data.empty:
        fig = px.scatter(
            scatter_data,
            x=review_col,
            y="average_rating",
            hover_name="title",
            hover_data=["authors", "ratings_count"],
            labels={
                review_col: "Text reviews (log scale)",
                "average_rating": "Average rating (out of 5)",
            },
            opacity=0.55,
            color="average_rating",
            color_continuous_scale="Viridis",
        )
        fig.update_xaxes(type="log")
        fig.update_layout(height=390)
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Text-review and rating data are unavailable for this selection.")

st.subheader("Useful observations")
observation_cols = st.columns(3)
if pop_col and "title" in filtered.columns:
    popular_row = filtered.loc[filtered[pop_col].idxmax()]
    observation_cols[0].info(
        f"**Most rated in this selection:** {popular_row['title']} "
        f"({int(popular_row[pop_col]):,} ratings)."
    )
author_table = author_counts(filtered)
if not author_table.empty:
    prolific = author_table.iloc[0]
    observation_cols[1].info(
        f"**Most prolific author:** {prolific['author']} "
        f"({int(prolific['book_count'])} books)."
    )
genre_table = genre_counts(filtered)
if not genre_table.empty:
    leading_genre = genre_table.iloc[0]
    observation_cols[2].info(
        f"**Most common genre tag:** {leading_genre['genre']} "
        f"({int(leading_genre['book_count']):,} books)."
    )
if {"average_rating", review_col}.issubset(filtered.columns):
    correlation_data = filtered[["average_rating", review_col]].dropna()
    if len(correlation_data) > 1:
        correlation = correlation_data["average_rating"].corr(correlation_data[review_col])
        st.caption(
            f"Pearson correlation between average rating and text-review count: "
            f"{correlation:.2f} (descriptive, not causal)."
        )

st.subheader("Filtered book data")
display_columns = [
    column
    for column in (
        "title",
        "authors",
        "original_publication_year",
        "average_rating",
        "ratings_count",
        "work_text_reviews_count",
        "genres",
    )
    if column in filtered.columns
]
table = filtered[display_columns].copy()
if "genres" in table.columns:
    table["genres"] = table["genres"].map(lambda values: ", ".join(values))
table = table.rename(
    columns={
        "title": "Book title",
        "authors": "Author(s)",
        "original_publication_year": "Publication year",
        "average_rating": "Average rating",
        "ratings_count": "Ratings",
        "work_text_reviews_count": "Text reviews",
        "genres": "Genre tags",
    }
)
st.dataframe(table, width="stretch", hide_index=True, height=440)
st.caption(f"Showing {len(table):,} books after filters.")

st.divider()
st.caption(
    "Data: [Goodbooks-10k](https://github.com/zygmuntz/goodbooks-10k), "
    "licensed under CC BY-SA 4.0. Genre labels are selected from actual Goodreads user tags."
)
