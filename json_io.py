"""
qui tuttte le funzioni per salvare e caricare file JSON in modo sicuro (atomic swap)
"""

import json
from pathlib import Path
from .file_utils import ensure_dir




def save_json(file_path, data):
    """
    Salva un dizionario in un file JSON in modo sicuro (atomic swap).
    Prima salva in un file temporaneo, poi rinomina.
    """
    # Ensure file_path is a Path object
    file_path = Path(file_path)
    
    temp_file_path = f"{file_path}.tmp"
    ensure_dir(file_path.parent)
    with open(temp_file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    # Rinomina il file temporaneo al file finale (atomic swap)
    import os
    os.replace(temp_file_path, file_path)

def load_json(file_path):
    """
    Carica un file JSON in modo sicuro (gestione degli errori).
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        return {"error": str(e)}
