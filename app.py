"""
app.py — Keuka Studios Project Render Gallery
Streamlit web interface for browsing project render thumbnails.

Usage:
    streamlit run app.py
"""

import sqlite3
from pathlib import Path

import streamlit as st
from PIL import Image

# ──────────────────────────────────────────────
# CONFIGURATION — must match scanner.py settings
# ──────────────────────────────────────────────

DB_PATH = "gallery.db"
THUMBNAILS_COLS = 4   # Number of columns in the thumbnail grid

# ──────────────────────────────────────────────
# PAGE SETUP
# ──────────────────────────────────────────────

st.set_page_config(
    page_title="Keuka Studios — Project Gallery",
    page_icon="🏗️",
    layout="wide"
)

st.title("🏗️ Keuka Studios — Project Render Gallery")
st.caption("Browse completed project renderings. Use the search box to filter by project name.")

# ──────────────────────────────────────────────
# DATABASE HELPERS
# ──────────────────────────────────────────────

@st.cache_resource
def get_connection():
    """
    Open a single SQLite connection and reuse it across reruns.
    Using cache_resource so the connection is not re-opened on every interaction.
    """
    return sqlite3.connect(DB_PATH, check_same_thread=False)


@st.cache_data(ttl=60)
def load_projects(search_query=""):
    """
    Load all projects and their images from the database.
    Optionally filter by project name (case-insensitive).

    Returns a dict: { project_name: [list of row dicts] }
    Cached for 60 seconds so a re-scan is reflected quickly.
    """
    conn = get_connection()

    query = """
        SELECT project_name, image_path, thumbnail_path, filename, scanned_at
        FROM images
        WHERE LOWER(project_name) LIKE ?
        ORDER BY project_name ASC, filename ASC
    """
    pattern = f"%{search_query.lower()}%"
    rows = conn.execute(query, (pattern,)).fetchall()

    # Group rows by project name
    projects = {}
    for row in rows:
        project_name, image_path, thumbnail_path, filename, scanned_at = row
        if project_name not in projects:
            projects[project_name] = []
        projects[project_name].append({
            "image_path": image_path,
            "thumbnail_path": thumbnail_path,
            "filename": filename,
            "scanned_at": scanned_at,
        })

    return projects


def count_total_images():
    """Return the total number of indexed images."""
    conn = get_connection()
    row = conn.execute("SELECT COUNT(*) FROM images").fetchone()
    return row[0] if row else 0


# ──────────────────────────────────────────────
# CHECK DATABASE EXISTS
# ──────────────────────────────────────────────

if not Path(DB_PATH).exists():
    st.error(
        f"Database not found: `{DB_PATH}`\n\n"
        "Please run the scanner first:\n```\npython scanner.py\n```"
    )
    st.stop()

# ──────────────────────────────────────────────
# SIDEBAR — controls and stats
# ──────────────────────────────────────────────

with st.sidebar:
    st.header("Controls")

    # Search box
    search = st.text_input(
        "🔍 Search projects",
        placeholder="Type project name...",
        key="search"
    )

    st.divider()

    # Stats
    total = count_total_images()
    st.metric("Total Images Indexed", total)

    st.divider()

    # Refresh button — clears the cache so new scans appear
    if st.button("🔄 Refresh Gallery", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.caption("Run `python scanner.py` to index new projects, then click Refresh.")

# ──────────────────────────────────────────────
# MAIN GALLERY
# ──────────────────────────────────────────────

projects = load_projects(search_query=search)

if not projects:
    if search:
        st.warning(f"No projects found matching **{search}**.")
    else:
        st.info("No images indexed yet. Run `python scanner.py` to scan your projects directory.")
    st.stop()

st.write(f"Showing **{len(projects)}** project(s)")
st.divider()

# Loop through each project and render a thumbnail grid
for project_name, images in projects.items():

    # Collapsible section per project (expanded by default)
    with st.expander(f"📁 {project_name}  ({len(images)} image{'s' if len(images) != 1 else ''})", expanded=True):

        # Build grid columns
        cols = st.columns(THUMBNAILS_COLS)

        for idx, img_data in enumerate(images):
            col = cols[idx % THUMBNAILS_COLS]
            thumbnail_path = img_data["thumbnail_path"]
            filename = img_data["filename"]
            image_path = img_data["image_path"]

            with col:
                # Show thumbnail if it exists on disk
                if Path(thumbnail_path).exists():
                    try:
                        thumb = Image.open(thumbnail_path)
                        st.image(
                            thumb,
                            caption=filename,
                            use_container_width=True
                        )
                    except Exception:
                        st.warning(f"Could not load thumbnail for {filename}")
                else:
                    # Thumbnail missing — show placeholder
                    st.warning(f"Thumbnail missing:\n{filename}")

                # Show full path as a small tooltip on hover via markdown
                st.caption(f"`{Path(image_path).name}`")
