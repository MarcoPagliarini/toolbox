# 📦 Modules Cheatsheet

Quick reference per usare i moduli negli step.

---

## 🚀 Import Rapido

```python
from modules import (
    setup_logger,           # Logging
    APILLMMetrics,          # Metriche + LLM tracking
    save_json, load_json,   # I/O JSON
    ensure_dir,             # Crea cartelle
    load_env, load_config,  # Config
)
from modules.gemini_client import GeminiClient  # LLM
```

---

## 📝 Logger

```python
logger = setup_logger("01_nome_step")

logger.info("Messaggio normale")
logger.warning("Attenzione")
logger.error("Errore!")
logger.debug("Debug (solo su file)")
```

Output: `logs/01_nome_step.log` + `logs/all_logs.log` + console

---

## 📊 Metriche

```python
metrics = APILLMMetrics(step_name="01_nome_step", logger=logger)
metrics.start()

# Dopo ogni chiamata LLM
metrics.record_llm_call(
    model=response.model,
    tokens_input=response.tokens_input,
    tokens_output=response.tokens_output,
    latency_sec=response.latency_sec,
)

# Traccia input/output dello step
metrics.set_input(items_received=10, input_format="pdf")
metrics.set_output(items_produced=8, items_filtered_out=2)

# Se errore
metrics.record_error(item_id="doc_1", error_type="ParseError", error_message="...")

metrics.end()
metrics.print_summary()
metrics.save_report()  # → data/metrics/01_nome_step/report_*.json
```

---

## 🤖 GeminiClient

```python
client = GeminiClient(
    model="gemini-2.5-flash",  # o "gemini-2.5-pro"
    temperature=0.2,
    logger=logger,             # Passa il logger dello step
)

# Testo semplice
response = client.generate("Ciao!")

# Con system instruction
response = client.generate(
    prompt="Analizza...",
    system_instructions="Sei un esperto di..."
)

# Forza JSON
response = client.generate(prompt="Estrai entità", force_json=True)

# Con file PDF
response = client.generate(
    prompt="Riassumi questo documento",
    file_path="inputs/documento.pdf"
)

# Risultato
if response.success:
    print(response.text)           # Testo risposta
    print(response.json)           # Dict (se force_json=True)
    print(response.tokens_input)   # Token usati
    print(response.tokens_output)
    print(response.total_tokens)
    print(response.latency_sec)
else:
    print(response.error)
```

---

## 💾 JSON I/O

```python
save_json("data/output.json", {"key": "value"})
data = load_json("data/output.json")
```

---

## 📁 File Utils

```python
ensure_dir("data/processed/step_01")  # Crea cartella (ricorsivo)
```

---

## ⚙️ Config

```python
load_env()  # Carica .env
config = load_config("metrics_config.yaml")  # Da config/
```

---

## 🎯 Template Step Completo

```python
"""Step 01: Descrizione"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from modules import setup_logger, APILLMMetrics, save_json
from modules.gemini_client import GeminiClient

def main():
    # Setup
    logger = setup_logger("01_nome_step")
    metrics = APILLMMetrics(step_name="01_nome_step", logger=logger)
    client = GeminiClient(logger=logger)
    
    metrics.start()
    logger.info("Inizio step...")
    
    # Logica
    response = client.generate(prompt="...", force_json=True)
    
    if response.success:
        metrics.record_llm_call(
            model=response.model,
            tokens_input=response.tokens_input,
            tokens_output=response.tokens_output,
            latency_sec=response.latency_sec,
        )
        save_json("data/processed/output.json", response.json)
    
    # Fine
    metrics.end()
    metrics.print_summary()
    metrics.save_report()

if __name__ == "__main__":
    main()
```
