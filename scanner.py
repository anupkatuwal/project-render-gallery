"""
scanner.py — Keuka Studios Project Render Gallery
Crawls the main projects directory, generates thumbnails, and stores
everything in a local SQLite database.

Usage:
    python scanner.py                  # Full scan (skips already-indexed images)
    python scanner.py --full-rescan    # Wipe DB and re-index everything
"""

import os
import sqlite3
import argparse
from pathlib import Path
from datetime import datetime

from PIL import Image, UnidentifiedImageError

# ──────────────────────────────────────────────
# CONFIGURATION — edit these to match your setup
# ──────────────────────────────────────────────

# Root folder that contains all your project subfolders
PROJECTS_DIR = "/Users/anupkatuwal/Library/Application Support/Claude/local-agent-mode-sessions/a286bc5f-6b70-4be7-80ad-3f7b43c1bcad/6eb6e81a-cbee-4733-a209-1cd243bdf81b/local_37938fb6-9c39-47a8-8218-15a891f00a05/outputs/DemoProjects"

# Where thumbnails will be saved (created automatically if missing)
THUMBNAILS_DIR = "thumbnails"

# SQLite database file
DB_PATH = "gallery.db"

# Thumbnail dimensions (width x height in pixels)
THUMBNAIL_SIZE = (300, 300)

# Subfolder names (case-insensitive) that contain render images
RENDER_FOLDER_NAMES = {
    "renders", "renderings", "render", "rendering",
    "images", "image", "visualization", "visualize",
    "visualizations", "output", "outputs", "export", "exports"
}

# Accepted image file extensions
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}

# ──────────────────────────────────────────────
# DATABASE SETUP
# ──────────────────────────────────────────────

def init_db(conn):
    """Create the images table if it doesn't already exist."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS images (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            project_name  TEXT NOT NULL,       -- Top-level project folder name
            image_path    TEXT NOT NULL UNIQUE, -- Full path to the original image
            thumbnail_path TEXT NOT NULL,       -- Full path to the generated thumbnail
            filename      TEXT NOT NULL,        -- Just the image filename
            scanned_at    TEXT NOT NULL         -- ISO timestamp of when it was indexed
        )
    """)
    conn.commit()


def image_already_indexed(conn, image_path):
    """Return True if this image path is already in the database."""
    row = conn.execute(
        "SELECT id FROM images WHERE image_path = ?", (image_path,)
    ).fetchone()
    return row is not None


# ──────────────────────────────────────────────
# THUMBNAIL GENERATION
# ──────────────────────────────────────────────

def generate_thumbnail(image_path, thumbnail_path):
    """
    Open an image, resize it to THUMBNAIL_SIZE (preserving aspect ratio),
    and save it as a JPEG thumbnail.

    Returns True on success, False if the file couldn't be processed.
    """
    try:
        with Image.open(image_path) as img:
            # Convert to RGB so we can always save as JPEG
            # (PNGs with transparency would fail otherwise)
            img = img.convert("RGB")
            img.thumbnail(THUMBNAIL_SIZE, Image.LANCZOS)
            img.save(thumbnail_path, "JPEG", quality=85)
        return True
    except (UnidentifiedImageError, OSError) as e:
        print(f"  [SKIP] Could not process {image_path}: {e}")
        return False


# ──────────────────────────────────────────────
# DIRECTORY CRAWLER
# ──────────────────────────────────────────────

def is_render_folder(folder_name):
    """
    Return True if a folder name matches one of the known render folder names.
    Comparison is case-insensitive so 'Renders', 'RENDERS', 'renders' all match.
    """
    return folder_name.lower() in RENDER_FOLDER_NAMES


def scan_projects(projects_dir, conn, full_rescan=False):
    """
    Walk the projects directory, find render images, generate thumbnails,
    and store records in the database.

    - projects_dir: root folder containing all project subfolders
    - conn: open SQLite connection
    - full_rescan: if True, re-process images even if already indexed
    """

    projects_dir = Path(projects_dir)
    thumbnails_dir = Path(THUMBNAILS_DIR)
    thumbnails_dir.mkdir(exist_ok=True)

    if not projects_dir.exists():
        print(f"ERROR: Projects directory not found: {projects_dir}")
        return

    total_found = 0
    total_new = 0
    total_skipped = 0

    # Each direct child of projects_dir is treated as one project
    for project_folder in sorted(projects_dir.iterdir()):
        if not project_folder.is_dir():
            continue

        project_name = project_folder.name
        project_images = []

        # Walk everything inside this project folder
        for root, dirs, files in os.walk(project_folder):
            root_path = Path(root)

            # Check if we're inside a recognized render subfolder
            # We check the current folder AND any parent up to the project root
            relative = root_path.relative_to(project_folder)
            parts = relative.parts

            # Accept images that are either:
            #   a) directly in a render subfolder (e.g. ProjectA/renders/img.jpg)
            #   b) one level deeper (e.g. ProjectA/renders/highres/img.jpg)
            in_render_folder = any(is_render_folder(p) for p in parts)

            # Also accept images sitting directly in the project root
            in_project_root = (len(parts) == 0)

            if not (in_render_folder or in_project_root):
                continue

            for filename in files:
                ext = Path(filename).suffix.lower()
                if ext not in IMAGE_EXTENSIONS:
                    continue

                image_path = str(root_path / filename)
                total_found += 1

                # Skip if already indexed and not doing a full rescan
                if not full_rescan and image_already_indexed(conn, image_path):
                    total_skipped += 1
                    continue

                # Build a unique thumbnail filename using a hash of the path
                path_hash = str(abs(hash(image_path)))[:8]
                thumb_filename = f"{project_name}_{path_hash}_{filename}.jpg"
                thumb_filename = thumb_filename.replace(" ", "_")
                thumbnail_path = str(thumbnails_dir / thumb_filename)

                print(f"  Processing: {image_path}")

                success = generate_thumbnail(image_path, thumbnail_path)
                if not success:
                    continue

                # Store in database (INSERT OR REPLACE handles re-scans)
                conn.execute("""
                    INSERT OR REPLACE INTO images
                        (project_name, image_path, thumbnail_path, filename, scanned_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    project_name,
                    image_path,
                    thumbnail_path,
                    filename,
                    datetime.now().isoformat()
                ))
                total_new += 1
                project_images.append(filename)

        if project_images:
            print(f"[{project_name}] Added {len(project_images)} image(s)")

    conn.commit()

    print("\n── Scan Complete ──────────────────────────")
    print(f"  Images found   : {total_found}")
    print(f"  New / updated  : {total_new}")
    print(f"  Skipped (cached): {total_skipped}")
    print(f"  Database        : {DB_PATH}")
    print(f"  Thumbnails      : {THUMBNAILS_DIR}/")
    print("───────────────────────────────────────────\n")


# ──────────────────────────────────────────────
# ENTRY POINT
# ──────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scan project renders and build gallery database.")
    parser.add_argument(
        "--full-rescan",
        action="store_true",
        help="Re-process all images even if already indexed"
    )
    args = parser.parse_args()

    print(f"Scanning: {PROJECTS_DIR}")
    print(f"Full rescan: {args.full_rescan}\n")

    with sqlite3.connect(DB_PATH) as conn:
        init_db(conn)
        scan_projects(PROJECTS_DIR, conn, full_rescan=args.full_rescan)
