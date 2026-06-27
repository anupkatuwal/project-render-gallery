# Keuka Studios — Project Render Gallery

A lightweight tool that crawls your project folders, generates thumbnails, and provides a clean web-based gallery for browsing renders by project.

---

## Requirements

- Python 3.9 or higher
- Works on Windows, macOS, and Linux (including Windows Server)

---

## Installation

1. **Download or copy** the three files into a folder on your machine:
   - `scanner.py`
   - `app.py`
   - `requirements.txt`

2. **Open a terminal / Command Prompt** in that folder.

3. **Install dependencies:**
   ```
   pip install -r requirements.txt
   ```

---

## Configuration

Open `scanner.py` and update the `PROJECTS_DIR` variable at the top to point to your projects root folder:

```python
PROJECTS_DIR = r"C:\Projects"   # ← change this to your actual path
```

Everything else works automatically.

---

## Step 1 — Scan your projects

Run the scanner to crawl your folders, generate thumbnails, and build the database:

```
python scanner.py
```

This will:
- Walk every subfolder inside `PROJECTS_DIR`
- Find images in folders named "renders", "renderings", "images", etc.
- Generate 300×300 JPEG thumbnails in a local `thumbnails/` folder
- Store all records in `gallery.db` (SQLite)

**To scan only new projects** (skips already-indexed images — fast):
```
python scanner.py
```
Re-running the scanner without any flags is safe — it automatically skips images already in the database.

**To wipe and re-index everything from scratch:**
```
python scanner.py --full-rescan
```

---

## Step 2 — Launch the gallery

```
streamlit run app.py
```

Your browser will open automatically at `http://localhost:8501`.

- Browse projects grouped by folder name
- Use the search box in the sidebar to filter by project name
- Click **Refresh Gallery** after running a new scan to see new projects

---

## Folder Structure Expected

```
C:\Projects\
├── ProjectA_Stair_2024\
│   ├── renders\
│   │   ├── render_01.jpg
│   │   └── render_02.png
│   └── drawings\
├── ProjectB_Railing\
│   └── renderings\
│       └── final.jpg
└── ProjectC_Custom\
    └── images\
        └── photo.png
```

The tool automatically detects these subfolder names (case-insensitive):
`renders`, `renderings`, `render`, `rendering`, `images`, `image`, `visualization`, `visualizations`, `output`, `outputs`, `export`, `exports`

Images sitting directly in the project root folder are also picked up.

---

## Files Created

| File | Description |
|------|-------------|
| `gallery.db` | SQLite database with all indexed image records |
| `thumbnails/` | Folder containing all generated thumbnail JPEGs |

Both are created automatically on first scan. You can delete them and re-run `scanner.py` to start fresh.

---

## Troubleshooting

**"Database not found" error in the browser:**
Run `python scanner.py` first before launching the gallery.

**New projects not showing up:**
Run `python scanner.py` again, then click **Refresh Gallery** in the sidebar.

**An image shows "Could not load thumbnail":**
The original image may be corrupted or in an unsupported format. The scanner will log a `[SKIP]` message for it.
