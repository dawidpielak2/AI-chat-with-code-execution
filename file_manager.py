import os
import shutil
import tempfile
import atexit
import logging
from dotenv import load_dotenv

load_dotenv(dotenv_path="config.env")
MAX_TEXT_READ_SIZE = os.getenv("MAX_TEXT_READ_SIZE")

USR_FILE_DIR = tempfile.mkdtemp(prefix="ai_sandbox_data_")
max_file_preview = int(os.getenv("MAX_FILE_PREVIEW", 500))

def cleanup_quarantine():
    """Removes the quarantine directory and isolated files when the program stops."""
    if os.path.exists(USR_FILE_DIR):
        shutil.rmtree(USR_FILE_DIR)
        logging.info(f"Quarantine directory removed: {USR_FILE_DIR}")

atexit.register(cleanup_quarantine)

def process_uploaded_file(filepath):
    """
    Validates, copies, and extracts metadata from the user's file.
    Returns a dictionary with file information or an error message.
    """
    if not os.path.isfile(filepath):
        return {"error": "Invalid file path."}
    
    if not filepath.endswith('.txt'):
        return {"error": "Only .txt files are supported."}

    filename = os.path.basename(filepath)
    safe_path = os.path.join(USR_FILE_DIR, filename)
    
    shutil.copy2(filepath, safe_path)
    file_size = os.path.getsize(safe_path)
    
    is_large = file_size > MAX_TEXT_READ_SIZE
    size_label = "LARGE (Requires CODE Agent to analyze)" if is_large else "SMALL (Reporter can read directly)"

    with open(safe_path, 'r', encoding='utf-8') as f:
        preview = f.read(max_file_preview) + ("..." if is_large else "")
        
    return {
        "error": None,
        "name": filename,
        "path": safe_path,
        "size": file_size,
        "size_label": size_label,
        "preview": preview
    }