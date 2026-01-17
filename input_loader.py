import os
from pathlib import Path
from dotenv import load_dotenv

"""
modulo per caricare tuti gli input che possono servire allo step quindi
- variabili di ambiente da .env
- file di configurazione YAML da config/

per favore commenta sempre le righe con i commenti in linea

"""

def load_env(env_path=None):
    """
    Carica le variabili d'ambiente dal file .env nella root del progetto.
    Se env_path non è specificato, cerca .env nella directory corrente.
    """
    if env_path is None:
        env_path = Path(".env")
    load_dotenv(dotenv_path=env_path)
    return dict(os.environ)

def load_config(config_filename):
    """
    Carica file di configurazione YAML dalla cartella config/ (root del progetto)
    
    Args:
        config_filename: nome del file di configurazione (es. "scrape_reddit.yaml")
    
    Returns:
        dict con il contenuto del file YAML
    """
    import yaml  # Importa qui per evitare dipendenze globali se non usate altrove
    
    # Cerca config/ nella root del progetto (1 livello sopra modules/)
    # modules/ -> root/
    config_dir = Path(__file__).parent.parent / "config"
    config_path = config_dir / config_filename
    
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)
