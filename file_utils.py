"""
Utility per la gestione del file system
"""
import os
from pathlib import Path


def ensure_dir(path):
    """
    Crea directory se non esiste (ricorsivo)
    
    Args:
        path: Path string o Path object
    
    Returns:
        Path object della directory creata
    """
    path_obj = Path(path)
    path_obj.mkdir(parents=True, exist_ok=True)
    return path_obj