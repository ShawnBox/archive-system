# Archive Management System (Portable)

A lightweight, portable archive management software with WebDAV sync support.

## Features
- **Portable**: Runs from USB, single file database.
- **Smart Sync**: Bi-directional sync with Nutstore (WebDAV) with intelligent merge logic.
- **Data Management**: Manage student archives, tracking multiple stages (Bachelor, Master, PhD) and logistics.
- **Excel Support**: Import and Export data easily.
- **Secure**: Encrypted configuration storage.

## Requirements
- Python 3.x
- Dependencies: See `requirements.txt`

## Running
Run `python run.py`

## Building (Portable .exe)
To create a standalone executable for USB deployment:
1. Install dependencies: `pip install -r requirements.txt`
2. Run the build script: `python build_app.py`
3. The executable `ArchiveManager.exe` (Windows) or `ArchiveManager` (Linux) will be in the `dist/` folder.
