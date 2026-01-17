import os
import json
import time
import random
import logging
import re
from pathlib import Path
from typing import Optional, Union, List, Type
from dataclasses import dataclass  

import google.generativeai as genai
from google.api_core import exceptions as google_exceptions
from dotenv import load_dotenv


def _extract_json_from_response(text: str) -> str:
    """
    Estrae il JSON pulito da una risposta che potrebbe contenere markdown code blocks.
    
    Gestisce casi come:
    - ```json { ... } ```
    - ```{ ... }```
    - { ... } (già pulito)
    
    Args:
        text: Testo della risposta dal LLM
        
    Returns:
        Stringa JSON pulita pronta per json.loads()
    """
    if not text:
        return text
    
    # Pattern per estrarre JSON da code blocks markdown
    # Cerca ```json ... ``` o ``` ... ```
    patterns = [
        r'```json\s*([\s\S]*?)\s*```',  # ```json ... ```
        r'```\s*([\s\S]*?)\s*```',       # ``` ... ```
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    
    # Se non c'è code block, ritorna il testo pulito
    return text.strip()


@dataclass
class GeminiResponse:
    """Rappresenta la risposta di un modello Gemini"""

    success: bool                     # Indica se la richiesta è andata a buon fine
    text: str                         # Testo generato dal modello
    json: Optional[dict]              # Risposta JSON (se richiesta)
    tokens_input: int                 # Numero di token in input
    tokens_output: int                # Numero di token in output
    latency_sec: float                # Tempo di latenza in secondi
    model: str                        # Nome del modello usato
    error: Optional[str] = None         # Messaggio di errore (se fallito)

    @property
    def total_tokens(self) -> int:
        """Ritorna il totale dei token (input + output)"""
        return self.tokens_input + self.tokens_output


# Errori che possono essere recuperati con retry
RETRYABLE_EXCEPTIONS: List[Type[Exception]] = [
    google_exceptions.InternalServerError,
    google_exceptions.ServiceUnavailable,
    google_exceptions.DeadlineExceeded,
    google_exceptions.TooManyRequests,
    google_exceptions.ResourceExhausted,
    ConnectionError,
    TimeoutError,       
]
NON_RETRYABLE_EXCEPTIONS: List[Type[Exception]] = [
    google_exceptions.InvalidArgument,
    google_exceptions.PermissionDenied,
    google_exceptions.NotFound,
]

class GeminiClient:
    """Client per interagire con modelli Gemini di Google 
        Gestisce:
    - Configurazione automatica del modello
    - Caricamento API key da .env
    - Tracking token e costi
    - Upload file per analisi documenti
    
    Esempio d'uso:
        client = GeminiClient(model="gemini-2.5-pro")
        response = client.generate("Ciao, come stai?")
        print(response.text)
        print(f"Token usati: {response.total_tokens}")
    """
    def __init__(
        self,
        model_name: str = "gemini-2.5-flash",
        api_key: Optional[str] = None,
        temperature: float = 0.2,
        logger: Optional[logging.Logger] = None,
        max_retries: int = 5,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        jitter: bool = True,
    ):
        
        self.model_name = model_name                          # Salva il nome del modello
        self.temperature = temperature                    # Salva la temperatura
        self.max_retries = max_retries                    # Numero massimo di retry

        # retry params
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter

        # chiave API
        self.api_key = api_key or self._load_api_key()

        self._configure_model()

        self._last_response: Optional[GeminiResponse] = None
        self._uploaded_files: dict = {}

        self._logger = logger or logging.getLogger(__name__)

    def _load_api_key(self) -> str:
        """
        Carica la chiave API da variabili d'ambiente o .env file.
        
        Returns:
            La chiave API come stringa
            
        Raises:
            ValueError: Se la chiave non è trovata
        """
        # Prima carica il file .env (se esiste)
        load_dotenv()  # Cerca .env nella directory corrente e parent
        
        # Prova a leggere la variabile d'ambiente
        api_key = os.environ.get("GOOGLE_API_KEY")
        
        # Se non trovata, errore
        if not api_key:
            raise ValueError(
                "GOOGLE_API_KEY non trovata!\n"
                "Opzioni:\n"
                "1. Crea un file .env con: GOOGLE_API_KEY=la_tua_chiave\n"
                "2. Passa api_key al costruttore: GeminiClient(api_key='...')\n"
                "3. Imposta variabile d'ambiente: export GOOGLE_API_KEY=..."
            )
        
        return api_key
    
    def _calculate_retry_delay(self, attempt: int) -> float:
            """
            Calcola il delay prima del prossimo retry usando backoff esponenziale.
            
            Formula: min(max_delay, base_delay * (exponential_base ** attempt))
            Con jitter opzionale per evitare "thundering herd problem".
            
            Args:
                attempt: Numero del tentativo corrente (0-indexed)
                
            Returns:
                Delay in secondi
            """
            # calcolo delay esponenziale
            delay = self.base_delay * (self.exponential_base ** attempt)

            # non superare max_delay
            delay = min(self.max_delay, delay)

            # aggiugni jitter se abilitato
            if self.jitter:
                delay = delay * random.uniform(0.5, 1.0)

            return delay
    
    def _is_retryable_error(self, error: Exception) -> bool:
            """
            Determina se l'errore è recuperabile con un retry.
            
            Errori recuperabili:
            - Rate limit (429)
            - Server errors (500, 503)
            - Timeout
            - Errori di rete
            
            Errori NON recuperabili:
            - API key invalida
            - Prompt invalido
            - Modello non trovato
            
            Args:
                exception: L'eccezione catturata
                
            Returns:
                True se l'errore è recuperabile, False altrimenti
            """
            # controlla se è esplicitamente non recuperabile
            for exc_type in NON_RETRYABLE_EXCEPTIONS:
                if isinstance(error, exc_type):
                    return False
                
            # controlla se è recuperabile
            for exc_type in RETRYABLE_EXCEPTIONS:
                if isinstance(error, exc_type):
                    return True
                
            # controlla il messaggio di errore per casi comuni
            error_msg = str(error).lower()
            retryable_keywords = [
                         "rate limit", "quota", "resource exhausted",
                        "timeout", "timed out", "deadline exceeded",
                        "503", "500", "502", "504",
                        "service unavailable", "internal server error",
                        "connection", "network"
                        ]
            
            return any(keyword in error_msg for keyword in retryable_keywords)
    

    def _configure_model(self):
        """
        Configura l'SDK di Gemini con la chiave API e crea l'istanza del modello.
        """
        genai.configure(api_key=self.api_key)

        # configurazione di generazione
        self.generation_config = genai.GenerationConfig(
             temperature=self.temperature,
        )

        # crea istanza del modello 
        self.model = genai.GenerativeModel(
             model_name=self.model_name,
             generation_config=self.generation_config,
        )

    def generate(
        self,
        prompt: str,
        system_instructions: Optional[str] = None,
        file_path: Optional[str] = None,
        force_json: bool = False,
    ) -> GeminiResponse:
        """
        Genera una risposta dal modello Gemini (metodo universale).
        
        Include retry automatico con backoff esponenziale per errori recuperabili
        (rate limit, timeout, errori server).
        
        Gestisce automaticamente:
        - Testo semplice
        - Output JSON forzato
        - Analisi di file (PDF, immagini, etc.)
        - Combinazioni di tutti i precedenti
        - Retry su errori recuperabili
        
        Args:
            prompt: Il testo del prompt
            system_instruction: Istruzioni di sistema (opzionale)
            file_path: Path al file da analizzare (opzionale, es: PDF, immagine)
            force_json: Se True, forza output JSON (default: False)
            
        Returns:
            GeminiResponse con testo, token, latenza, etc.
        """
        total_start_time = time.time()
        last_exception: Optional[Exception] = None

        # Retry loop
        for attempt in range(self.max_retries + 1): # +1 per includere il primo tentativo
            attempt_start_time = time.time()

            try:
                # step 1 prepare il system prompt completo
                full_system_instruction = system_instructions or ""

                # se force_json, aggiungi istruzioni per output JSON
                if force_json:
                    json_instruction = (
                    "IMPORTANT: You must respond with ONLY valid JSON. "
                    "No markdown code blocks, no explanations, no extra text. "
                    "Just the raw JSON."
                    )
                    if full_system_instruction:
                        full_system_instruction = f"{full_system_instruction}\n\n{json_instruction}"
                    else:
                        full_system_instruction = json_instruction

                # step 2 prepare ilmodello con ul syste,_instruction
                if full_system_instruction:
                    model = genai.GenerativeModel(
                        model_name=self.model_name,
                        generation_config=self.generation_config,
                        system_instruction=full_system_instruction,     
                    )
                else:
                    model = self.model # Usa il modello già configurato

                # STEP 3: prepare il contenuto della richeista
                if file_path:
                    # Caso con file: upload automatico se necessario
                    path = Path(file_path)
                    if path.name not in self._uploaded_files:
                        self.upload_file(file_path)
                    
                    uploaded_file = self._uploaded_files.get(path.name)
                    
                    if not uploaded_file:
                        raise FileNotFoundError(f"Impossibile caricare il file: {file_path}")
                    
                    # Contenuto = file + prompt
                    content = [uploaded_file, prompt]
                else:
                    # Caso senza file: solo il prompt
                    content = prompt

                # STEP 4: genera la risposta
                response = model.generate_content(content)

                attempt_latency = time.time() - attempt_start_time

                # step 4b: parse json se richiesto
                response_json = None
                if force_json:
                    try:
                        # Pulisci da eventuali markdown code blocks
                        clean_text = _extract_json_from_response(response.text)
                        response_json = json.loads(clean_text)
                    except json.JSONDecodeError:
                        raise ValueError(
                            "La risposta non è un JSON valido come richiesto.\n"
                            "Risposta ricevuta:\n"
                            f"{response.text}"
                    )
                
                                
                # STEP 5: Estrai i token usati
                tokens_input = 0
                tokens_output = 0

                if hasattr(response, 'usage_metadata'):
                    usage = response.usage_metadata
                    tokens_input = getattr(usage, 'prompt_token_count', 0)
                    tokens_output = getattr(usage, 'candidates_token_count', 0)
                
                # STEP 6: Costruisci e ritorna la risposta
                total_latency = time.time() - total_start_time

                result = GeminiResponse(
                    success=True,
                    text=response.text,
                    json=response_json,
                    tokens_input=tokens_input,
                    tokens_output=tokens_output,
                    latency_sec=total_latency,
                    model=self.model_name,
                )
                # Log se ci sono stati retry
                if attempt > 0:
                    self._logger.info(
                        f"Chiamata riuscita al tentativo {attempt + 1}/{self.max_retries + 1}"
                    )
                
                # Salva come ultima risposta
                self._last_response = result
                
                return result
        
            except Exception as e:
                last_exception = e
                
                # Controlla se l'errore è recuperabile
                if not self._is_retryable_error(e):
                    self._logger.error(f"Errore non recuperabile: {type(e).__name__}: {e}")
                    break  # Esci dal retry loop
                
                # Se abbiamo ancora tentativi
                if attempt < self.max_retries:
                    delay = self._calculate_retry_delay(attempt)
                    self._logger.warning(
                        f"Tentativo {attempt + 1}/{self.max_retries + 1} fallito: "
                        f"{type(e).__name__}: {e}. "
                        f"Retry tra {delay:.2f}s..."
                    )
                    time.sleep(delay)
                else:
                    self._logger.error(
                        f"Tutti i {self.max_retries + 1} tentativi falliti. "
                        f"Ultimo errore: {type(e).__name__}: {e}"
                    )
        # Se arriviamo qui, tutti i retry sono falliti
        total_latency = time.time() - total_start_time
        
        result = GeminiResponse(
            success=False,
            text=None,
            json=None,
            tokens_input=0,
            tokens_output=0,
            latency_sec=total_latency,
            model=self.model_name,
            error=f"Fallito dopo {self.max_retries + 1} tentativi: {str(last_exception)}",
        )
        
        self._last_response = result
        return result

    

    def upload_file(
        self, 
        file_path: str,
        display_name: Optional[str] = None,
        ) -> Optional[str]:
        """
            Carica un file sui server di Gemini per l'analisi.
            Usato internamente da generate() quando file_path è specificato.
            
            Args:
                file_path: Path al file locale
                display_name: Nome da mostrare (opzionale)
                
            Returns:
                URI del file caricato (o None se errore)
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File non trovato: {file_path}")
        
        # Nome di default = nome del file
        name = display_name or path.name
        
        try:
            # Carica il file su Gemini
            uploaded_file = genai.upload_file(
                path=str(path),
                display_name=name,
            )
            
            # Salva il riferimento per uso futuro (cache)
            self._uploaded_files[name] = uploaded_file
            
            return uploaded_file.uri
            
        except Exception as e:
            raise Exception(f"Errore upload file '{file_path}': {e}")
        

    def get_last_usage(self) -> dict:
        """
        Ritorna i dettagli dell'ultima chiamata.
        
        Returns:
            Dict con tokens_input, tokens_output, total_tokens, latency_sec, model
        """
        if not self._last_response:
            return {
                "tokens_input": 0,
                "tokens_output": 0,
                "total_tokens": 0,
                "latency_sec": 0,
                "model": self.model_name,
            }
        
        return {
            "tokens_input": self._last_response.tokens_input,
            "tokens_output": self._last_response.tokens_output,
            "total_tokens": self._last_response.total_tokens,
            "latency_sec": self._last_response.latency_sec,
            "model": self._last_response.model,
        }


