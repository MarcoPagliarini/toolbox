"""
Qui abbiamo la classe dei logger dove per ogni step possiamo creare un logger dedicato che scrive su file separati
tutti salvati in logs/"nome dello step".log

per favore tutte le volte che tu AI generi codice commenta  di fianco ad ogni riga o quasi cosa fa quella riga e perchè. 
es. 
import logging  # importa il modulo logging per la gestione dei log
logger = logging.getLogger(name)  # crea un logger con il nome specificato
"""

import logging
import sys

# qui creiamo una funzioone che chiede il nome del logger e appunto sa che dovrà scrivere in logs/{name}.log
from pathlib import Path
def setup_logger(name: str = None):
    if name is None:
        # prendi il nome del file che sta chiamando questa funzione
        frame = sys._getframe(1)
        name = Path(frame.f_code.co_filename).stem
    
    Logger = logging.getLogger(name)  # crea un logger con il nome specificato (getLogger è idempotente: stesso nome = stesso oggetto)
    Logger.setLevel(logging.DEBUG)  # imposta livello base del logger (minimo che può passare)
    
    # IDEMPOTENZA: se il logger ha già handler, ritorna subito (evita duplicati)
    if Logger.handlers:
        return Logger
    
    # Crea la directory logs/ se non esiste già
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    # Definisce il percorso del file di log per questo step
    log_file = log_dir / f"{name}.log"

    # Crea un handler che scrive su file (append mode = 'a')
    file_handler = logging.FileHandler(log_file, mode='a', encoding='utf-8')

    # Crea un handler che scrive su file globale (all_logs.log) però prima controlla che ci sia il file all_logs.log altrimenti lo crea
    global_log_file = log_dir / "all_logs.log"
    global_log_file.touch(exist_ok=True)  # crea il file se non esiste
    global_handler = logging.FileHandler(global_log_file, mode='a', encoding='utf-8')

    # Crea un handler che scrive su console (stdout)
    console_handler = logging.StreamHandler(sys.stdout)

    # Definisce il formato dei log con timestamp, livello e messaggio
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Assegna lo stesso formato a entrambi gli handler
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    global_handler.setFormatter(formatter)

    # Imposta il livello minimo di log per il file (DEBUG = tutto)
    file_handler.setLevel(logging.DEBUG)

    # Imposta il livello minimo di log per la console (INFO = più leggibile)
    console_handler.setLevel(logging.INFO)

    # Aggiunge entrambi gli handler al logger
    Logger.addHandler(file_handler)
    Logger.addHandler(console_handler)
    Logger.addHandler(global_handler)

    # Imposta il livello minimo del logger stesso
    Logger.setLevel(logging.DEBUG)

    # Restituisce il logger configurato
    return Logger

        
        