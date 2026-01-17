"""
Setup script per inizializzare la struttura di progetto base.

Questo script:
1. Crea la struttura directory standard (data/, config/, inputs/, logs/, metrics/)
2. Crea un venv locale
3. Genera un requirements.txt di base con le dipendenze comuni

Uso:
    python setup.py
    
Oppure da qualsiasi punto del progetto:
    python modules/setup.py
"""

import os  # Per accesso al filesystem e variabili d'ambiente
import sys  # Per sys.executable e exit
import subprocess  # Per eseguire comandi (venv, pip)
import json  # Per generare file config di esempio
from pathlib import Path  # Per gestione path cross-platform

# Colori per output nel terminale
class Colors:
    HEADER = '\033[95m'  # Magenta
    OKBLUE = '\033[94m'  # Blu
    OKCYAN = '\033[96m'  # Ciano
    OKGREEN = '\033[92m'  # Verde
    WARNING = '\033[93m'  # Giallo
    FAIL = '\033[91m'    # Rosso
    ENDC = '\033[0m'     # Reset
    BOLD = '\033[1m'     # Bold
    UNDERLINE = '\033[4m'  # Underline


def print_header(text):
    """Stampa un header formattato."""
    print(f"\n{Colors.BOLD}{Colors.HEADER}{'='*60}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}{text}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}{'='*60}{Colors.ENDC}\n")


def print_step(text):
    """Stampa un step."""
    print(f"{Colors.OKBLUE}➜ {text}{Colors.ENDC}")


def print_success(text):
    """Stampa un messaggio di successo."""
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")


def print_warning(text):
    """Stampa un messaggio di warning."""
    print(f"{Colors.WARNING}⚠ {text}{Colors.ENDC}")


def print_error(text):
    """Stampa un messaggio di errore."""
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")


def get_project_root():
    """
    Determina la root del progetto risalendo dalla cartella modules/.
    
    Returns:
        Path object della root del progetto
    """
    # Se eseguito da modules/, risali 1 livello
    current = Path(__file__).resolve().parent
    
    # Risali fino a trovare una root "riconoscibile"
    # (Cerca scripts/, config/, data/, etc.)
    for _ in range(5):
        if (current / "scripts").exists() or (current / ".git").exists():
            return current
        current = current.parent
    
    # Se non trova nulla, usa la cartella corrente
    return Path.cwd()


def create_directory_structure(root: Path):
    """
    Crea la struttura directory standard.
    
    Args:
        root: path della root del progetto
    """
    print_step("Creazione struttura directory...")
    
    # Directory da creare
    dirs = [
        root / "data" / "raw",           # Dati grezzi
        root / "data" / "processed",     # Dati elaborati
        root / "data" / "final",         # Dati finali
        root / "config",                 # File di configurazione
        root / "inputs",                 # File di input
        root / "logs",                   # File di log
        root / "metrics",                # Report metriche
        root / "scripts" / "steps",      # Script dei vari step
        root / "modules",                # Moduli riutilizzabili
    ]
    
    created = 0
    for dir_path in dirs:
        if not dir_path.exists():
            dir_path.mkdir(parents=True, exist_ok=True)
            print_success(f"Creata: {dir_path.relative_to(root)}")
            created += 1
        else:
            print(f"  {dir_path.relative_to(root)} (già esiste)")
    
    print(f"\n{Colors.OKCYAN}Totale directory create: {created}{Colors.ENDC}\n")
    return root


def create_gitkeep_files(root: Path):
    """
    Crea file .gitkeep per tracciare directory vuote in Git.
    
    Args:
        root: path della root del progetto
    """
    print_step("Creazione file .gitkeep per Git tracking...")
    
    gitkeep_dirs = [
        root / "data" / "raw",
        root / "data" / "processed",
        root / "data" / "final",
        root / "inputs",
        root / "logs",
        root / "metrics",
    ]
    
    for dir_path in gitkeep_dirs:
        gitkeep_file = dir_path / ".gitkeep"
        if not gitkeep_file.exists():
            gitkeep_file.touch()
            print_success(f"Creato: {gitkeep_file.relative_to(root)}")
    
    print()


def create_venv(root: Path):
    """
    Crea un virtual environment con venv.
    
    Args:
        root: path della root del progetto
    """
    print_step("Creazione virtual environment...")
    
    venv_path = root / "env"
    
    if venv_path.exists():
        print_warning(f"Virtual environment già esiste: {venv_path}")
        return venv_path
    
    try:
        # Usa l'interprete Python attuale per creare il venv
        subprocess.run(
            [sys.executable, "-m", "venv", str(venv_path)],
            check=True,
            capture_output=True
        )
        print_success(f"Virtual environment creato: {venv_path.relative_to(root)}")
        print(f"\n{Colors.OKCYAN}Per attivare l'ambiente:{Colors.ENDC}")
        print(f"  Windows: .\\env\\Scripts\\Activate.ps1")
        print(f"  Linux/Mac: source env/bin/activate\n")
        
        return venv_path
        
    except subprocess.CalledProcessError as e:
        print_error(f"Errore creazione venv: {e}")
        return None


def create_requirements_file(root: Path):
    """
    Crea il file requirements.txt con dipendenze base.
    
    Args:
        root: path della root del progetto
    """
    print_step("Creazione requirements.txt...")
    
    requirements_content = """# Dipendenze per pipeline AI
# ============================

# ===== MODULI BASE =====
# Gestione variabili d'ambiente
python-dotenv>=1.0.0

# Configurazione YAML
pyyaml>=6.0.0

# ===== LLM APIs =====
# Google Gemini
google-generativeai>=0.8.0

# ===== DATA PROCESSING =====
# Lettura Excel
pandas>=2.0.0
openpyxl>=3.1.0

# ===== PDF HANDLING =====
# PyMuPDF (consigliato, più veloce)
pymupdf>=1.24.0

# Alternativa: pdfplumber (opzionale)
# pdfplumber>=0.10.0

# ===== DATA VALIDATION =====
# Modelli strutturati con validazione
pydantic>=2.0.0

# ===== UTILITY =====
# Data processing e calcoli
numpy>=1.24.0

# ===== LOGGING & MONITORING =====
# (Logger e metrics sono già nei moduli)
"""
    
    requirements_file = root / "requirements.txt"
    
    if requirements_file.exists():
        print_warning(f"requirements.txt già esiste")
        return
    
    with open(requirements_file, 'w', encoding='utf-8') as f:
        f.write(requirements_content)
    
    print_success(f"Creato: {requirements_file.relative_to(root)}")
    print(f"\n{Colors.OKCYAN}Per installare le dipendenze:{Colors.ENDC}")
    print(f"  pip install -r requirements.txt\n")


def create_env_template(root: Path):
    """
    Crea un file .env.template come esempio.
    
    Args:
        root: path della root del progetto
    """
    print_step("Creazione .env.template...")
    
    env_template = """# Variabili d'ambiente per il progetto
# =====================================
# Copia questo file a .env e sostituisci i valori reali

# ===== GOOGLE GEMINI API =====
GOOGLE_API_KEY=your_api_key_here

# ===== LOGGING =====
# Livello di log: DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_LEVEL=INFO

# ===== CONFIGURAZIONE PROGETTO =====
# Nome progetto
PROJECT_NAME=estrattore_ai

# Ambiente: dev, test, prod
ENVIRONMENT=dev
"""
    
    env_file = root / ".env.template"
    
    if not env_file.exists():
        with open(env_file, 'w', encoding='utf-8') as f:
            f.write(env_template)
        print_success(f"Creato: {env_file.relative_to(root)}")
        print(f"{Colors.WARNING}Ricorda di copiare .env.template a .env e inserire le credenziali reali!{Colors.ENDC}\n")
    else:
        print_warning(f".env.template già esiste")


def create_gitignore(root: Path):
    """
    Crea un file .gitignore appropriato.
    
    Args:
        root: path della root del progetto
    """
    print_step("Creazione .gitignore...")
    
    gitignore_content = """# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
ENV/
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual environments
.venv
.env
.env.local

# IDE
.vscode/
.idea/
*.swp
*.swo
*~
.DS_Store

# Dati sensibili
.env
.env.local
*.key
*.pem

# Logs
logs/*.log
logs/all_logs.log

# Data (raw e processed, opzionale)
# Decommentare se vuoi escludere i dati da Git
# data/raw/
# data/processed/

# Metrics e output
metrics/
*.json
*.csv

# Temporary files
*.tmp
*.temp
"""
    
    gitignore_file = root / ".gitignore"
    
    if not gitignore_file.exists():
        with open(gitignore_file, 'w', encoding='utf-8') as f:
            f.write(gitignore_content)
        print_success(f"Creato: {gitignore_file.relative_to(root)}")
    else:
        print_warning(f".gitignore già esiste")
    
    print()


def create_readme(root: Path):
    """
    Crea un README.md base.
    
    Args:
        root: path della root del progetto
    """
    print_step("Creazione README.md...")
    
    readme_content = """# Estrattore AI - Pipeline di Automazione

Progetto per l'estrazione e analisi strutturata di valutazioni Horizon Europe usando Gemini API.

## Struttura del Progetto

```
.
|-- modules/          # Moduli riutilizzabili (logger, metrics, etc.)
|-- scripts/
|   `-- steps/            # Script per i vari step della pipeline
|-- config/               # File di configurazione (YAML)
|-- data/
|   |-- raw/              # Dati grezzi
|   |-- processed/        # Dati elaborati
|   `-- final/            # Output finali
|-- inputs/               # File di input
|-- logs/                 # File di log
|-- metrics/              # Report metriche
|-- requirements.txt      # Dipendenze Python
`-- env/                  # Virtual environment
```

## Setup Iniziale

### 1. Attiva il Virtual Environment

**Windows (PowerShell):**
```powershell
.\\env\\Scripts\\Activate.ps1
```

**Linux/Mac:**
```bash
source env/bin/activate
```

### 2. Installa le Dipendenze

```bash
pip install -r requirements.txt
```

### 3. Configura le Variabili d'Ambiente

```bash
# Copia il template
cp .env.template .env

# Modifica .env con i tuoi valori reali (es. GOOGLE_API_KEY)
```

## Step della Pipeline

### Step 1: Estrazione Commenti Excellence

```bash
python scripts/steps/01_extract_comments.py \\
  --guidelines "inputs/Linee guida per prova automazione.xlsx" \\
  --esr "inputs/101104240_JUST STREETS_ESR.pdf"
```

**Output:**
- JSON: `data/processed/excellence_comments.json`
- CSV: `data/processed/excellence_comments.csv`
- Log: `logs/01_extract_comments.log`
- Metriche: `metrics/01_extract_comments/report_*.json`

## Moduli Disponibili

### `logger.py`
Sistema di logging con file separati per step + log globale.

```python
from modules import setup_logger

logger = setup_logger()  # Nome automatico dal nome del file
logger.info("Messaggio di info")
logger.error("Messaggio di errore")
```

### `metrics.py`
Tracciamento metriche: timing, data flow, LLM costs.

```python
from modules import APILLMMetrics

metrics = APILLMMetrics(step_name="mio_step", logger=logger)
metrics.start()
# ... esecuzione ...
metrics.end()
metrics.save_report()
```

### `json_io.py`
Salvataggio sicuro (atomic swap) di file JSON.

```python
from modules import save_json, load_json

save_json("output.json", {"key": "value"})
data = load_json("output.json")
```

### `input_loader.py`
Caricamento variabili d'ambiente e file YAML.

```python
from modules import load_env, load_config

load_env()  # Carica .env
config = load_config("metrics_config.yaml")
```

### `file_utils.py`
Utility per gestione filesystem.

```python
from modules import ensure_dir

ensure_dir("data/output")  # Crea se non esiste
```

## Configurazione

Vedi `config/metrics_config.yaml` per configurare i costi delle API LLM.

## Logging

- **Per step:** `logs/{step_name}.log`
- **Globale:** `logs/all_logs.log`
- **Console:** Output in tempo reale

## Metriche

Ogni step genera un report JSON in `metrics/{step_name}/report_*.json` con:
- Timing (start, end, durata)
- Data flow (input, output, filtri)
- API calls (se usate)
- LLM calls (token, costi)
- Errori

## Sviluppo

### Aggiungere un nuovo step

1. Crea `scripts/steps/02_new_step.py`
2. Importa i moduli base:
   ```python
   from modules import setup_logger, APILLMMetrics, save_json
   ```
3. Usa il logger e le metriche come negli step esistenti

### Aggiungere un nuovo modulo

1. Crea il file in `modules/new_module.py`
2. Aggiungi l'export in `modules/__init__.py`
3. Importa da qualunque step:
   ```python
   from modules import new_module
   ```

## Troubleshooting

### Python non trovato
Disabilita lo stub di Microsoft Store: Settings > Apps > App execution aliases

### ImportError per moduli
Assicurati di essere nel venv attivo:
```bash
which python  # Dovrebbe mostrare il path del venv
```

## License

Progetto interno per Tesi Vittoria Fusi.
"""
    
    readme_file = root / "README.md"
    
    if not readme_file.exists():
        with open(readme_file, 'w', encoding='utf-8') as f:
            f.write(readme_content)
        print_success(f"Creato: {readme_file.relative_to(root)}")
    else:
        print_warning(f"README.md già esiste")
    
    print()


def main():
    """Funzione principale di setup."""
    
    print_header("SETUP PROGETTO - Estrattore AI")
    
    # Determina la root del progetto
    root = get_project_root()
    print_success(f"Root progetto: {root}\n")
    
    try:
        # Step 1: Crea directory
        create_directory_structure(root)
        
        # Step 2: Crea .gitkeep
        create_gitkeep_files(root)
        
        # Step 3: Crea venv
        create_venv(root)
        
        # Step 4: Crea requirements.txt
        create_requirements_file(root)
        
        # Step 5: Crea .env.template
        create_env_template(root)
        
        # Step 6: Crea .gitignore
        create_gitignore(root)
        
        # Step 7: Crea README.md
        create_readme(root)
        
        # Riassunto finale
        print_header("SETUP COMPLETATO!")
        print(f"{Colors.OKGREEN}Struttura progetto inizializzata con successo!{Colors.ENDC}\n")
        
        print(f"{Colors.BOLD}Prossimi step:{Colors.ENDC}")
        print(f"1. Attiva il venv:")
        print(f"   .\\env\\Scripts\\Activate.ps1  (Windows PowerShell)")
        print(f"   source env/bin/activate        (Linux/Mac)")
        print()
        print(f"2. Installa dipendenze:")
        print(f"   pip install -r requirements.txt")
        print()
        print(f"3. Configura variabili d'ambiente:")
        print(f"   cp .env.template .env")
        print(f"   # Modifica .env con i valori reali")
        print()
        print(f"4. Esegui il primo step:")
        print(f"   python scripts/steps/01_extract_comments.py \\")
        print(f"     --guidelines inputs/Linee_guida.xlsx \\")
        print(f"     --esr inputs/ESR.pdf")
        print()
        
    except Exception as e:
        print_error(f"Errore durante il setup: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
