"""Make a coursework source ZIP without local secrets or database files."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

# Always package from the project root, even when called from another folder.
project_directory = Path(__file__).resolve().parent.parent
output_directory = project_directory / ".local" / "exports"
output_directory.mkdir(parents=True, exist_ok=True)
archive_path = output_directory / "ug-events-portal-v2-source.zip"

# These folders are machine-specific or contain private runtime data.
excluded_folders = {".git", ".venv", ".local", "__pycache__", "staticfiles", ".idea", ".vscode"}
with ZipFile(archive_path, "w", ZIP_DEFLATED) as archive:
    for path in sorted(project_directory.rglob("*")):
        relative = path.relative_to(project_directory)
        if not path.is_file() or any(part in excluded_folders for part in relative.parts):
            continue
        if path.name.startswith(".env") and path.name != ".env.example":
            continue
        if path.suffix in {".pyc", ".pyo", ".log"} or path.name == ".DS_Store":
            continue
        archive.write(path, Path("ug-events-portal-v2") / relative)
print(f"Source ZIP created: {archive_path}")
