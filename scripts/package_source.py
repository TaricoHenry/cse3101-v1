### Tarico Henry
### SOURCE ZIP PACKAGING SCRIP FOR THE COURSEWORK HAND IN
## WALK THE PROJECT FILES AND LEAVE OUT LOCAL DB DATA , ENV SECRETS AND EDITOR FILES
## KEEP THE RELATIVE FOLDERS SO EVERONE CAN FIND THE SAME APPS AFTER EXTRACTING IT
## THIS PACKAGES THE SOURCE AS IT IS , IT DOESNT RUN MIGRATIONS OR CHANGE THE APP
## COMMNETED END 2 END SO WE CAN EXPLAIN WHAT GOES INTO OUR SUBMISSION ZIP

"""Make a coursework source ZIP without local secrets or database files."""
# Path handles the project root, file checks and relative archive paths below.
# Resolving from this script avoids accidentally packaging the terminal's current folder.
from pathlib import Path
# Use Python's built-in ZIP support so we dont need another packaging dependency.
# ZIP_DEFLATED enables compression and ZipFile is the object that writes archive entries.
from zipfile import ZIP_DEFLATED, ZipFile

# Go from this file to scripts and then up to the project root. That is the only
# directory we walk; the seperate CSE2201 checkout isnt part of this source package.
project_directory = Path(__file__).resolve().parent.parent
# Put generated hand-in files under the ignored .local/exports directory.
# That keeps generated output seperate from the source files we actually maintain in Git.
output_directory = project_directory / ".local" / "exports"
# Make the output folder and any missing parent folder. exist_ok allows a later rerun
# to use the same directory instead of failing just because it already exists.
output_directory.mkdir(parents=True, exist_ok=True)
# Use the same archive name each run so the group knows which file is the current package.
# Opening it in write mode below replaces any older ZIP with this name in the export folder.
archive_path = output_directory / "ug-events-portal-v2-source.zip"

# These names identify local runtime folders, Git history and machine-specific editor files.
# We check every part of a relative path, so a matching folder is excluded at any depth.
# Excluding .local also stops the new source ZIP from including itself while we package.
excluded_folders = {".git", ".venv", ".local", "__pycache__", "staticfiles", ".idea", ".vscode"}
# Open the compressed output archive in write mode. The with block closes it properly
# after the loop, including when an error interrupts writing; it doesnt roll back a partial ZIP.
with ZipFile(archive_path, "w", ZIP_DEFLATED) as archive:
    # rglob visits the paths recursively and sorted gives a predictable entry order.
    # We still visit excluded paths here; the checks below stop them being written to the ZIP.
    for path in sorted(project_directory.rglob("*")):
        # Remove the machine-specific absolute prefix to get a path such as events/models.py.
        # This relative path is used both for folder exclusions and the layout inside the ZIP.
        relative = path.relative_to(project_directory)
        # Only package files, then reject any path containing a folder name from the set above.
        # We add individual files with their relative paths, so a seperate directory entry isnt needed.
        if not path.is_file() or any(part in excluded_folders for part in relative.parts):
            # continue skips just this path and moves to the next item in our sorted list.
            continue
        # Skip .env and other .env-prefixed files, except the shared .env.example template.
        # The example should contain setup placeholders; each person's real credentials stay local.
        if path.name.startswith(".env") and path.name != ".env.example":
            # Dont write an excluded environment file into the archive at all.
            continue
        # Bytecode and logs are generated runtime output, and .DS_Store is Mac folder metadata.
        # These add noise or local details rather than explaining the submitted application source.
        if path.suffix in {".pyc", ".pyo", ".log"} or path.name == ".DS_Store":
            # Leave that generated file out and keep considering the remaining source paths.
            continue
        # Copy this allowed file into one top-level ug-events-portal-v2 folder in the ZIP.
        # Keeping its relative path preserves our apps/templates/scripts layout after extraction.
        # These checks filter paths and names, not file contents; dont put secrets or private
        # guest links inside an otherwise allowed source file and expect the scrip to detect them.
        archive.write(path, Path("ug-events-portal-v2") / relative)
# Print where the finished archive was written, without dumping its source contents or env values.
# This message appears after the with block has closed the ZIP successfully.
print(f"Source ZIP created: {archive_path}")
