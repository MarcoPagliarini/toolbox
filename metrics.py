"""
Metriche per tracciare step in una pipeline
"""

from datetime import datetime, timezone
from pathlib import Path

from .input_loader import load_config
from .json_io import save_json


class StepMetrics:
    """Base class - metriche comuni a TUTTI gli step"""

    def __init__(self, step_name: str, logger=None):
        self.step_name = step_name
        self.save_dir = Path(f"data/metrics/{step_name}")
        self.config = load_config("metrics_config.yaml") 
        self.logger = logger    

        # Timing
        self.start_time = None
        self.end_time = None

        # Data flow
        self.input_data = {
            'items_received': 0,
            'format': '',
            'size_mb': 0.0
        }

        self.output_data = {
            'items_produced': 0,
            'items_filtered_out': 0,
            'quality_metrics': {}
        }

        # Errors
        self.errors = []
    
    def start(self) -> None:
        """Inizio timing dello step"""
        self.start_time = datetime.now(timezone.utc)
    
    def end(self) -> None:
        """Fine timing dello step"""
        self.end_time = datetime.now(timezone.utc)
    
    def set_input(self, items_received: int, input_format: str = "", input_size_mb: float = 0.0) -> None:
        """Traccia input dello step"""
        self.input_data = {
            'items_received': items_received,
            'format': input_format,
            'size_mb': input_size_mb
        }
    
    def set_output(self, items_produced: int, items_filtered_out: int = 0, quality_metrics: dict = None) -> None:
        """Traccia output dello step"""
        self.output_data = {
            'items_produced': items_produced,
            'items_filtered_out': items_filtered_out,
            'quality_metrics': quality_metrics or {}
        }
    
    def record_error(self, item_id: str, error_type: str, error_message: str) -> None:
        """Traccia un errore durante il processing"""
        self.errors.append({
            'item_id': item_id,
            'error_type': error_type,
            'error_message': error_message,
            'timestamp': datetime.now(timezone.utc).isoformat()
        })
    
    def get_report(self) -> dict:
        """Ritorna il report come dizionario"""
        duration = None
        if self.start_time and self.end_time:
            duration = (self.end_time - self.start_time).total_seconds()
        
        report = {
            'step_name': self.step_name,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'timing': {
                'start_time': self.start_time.isoformat() if self.start_time else None,
                'end_time': self.end_time.isoformat() if self.end_time else None,
                'duration_sec': duration,
                'duration_min': duration / 60 if duration else None
            },
            'data_flow': {
                'input': self.input_data,
                'output': self.output_data
            },
            'errors': {
                'total_errors': len(self.errors),
                'error_details': self.errors
            }
        }
        return report
    
    def save_report(self) -> None:
        """Salva il report in JSON"""
        report = self.get_report()
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        save_json(self.save_dir / f"report_{timestamp}.json", report)

    def print_summary(self) -> None:
        """Stampa un riassunto delle metriche"""
        if not self.logger:
            return  # Esci silenziosamente se non c'è logger
        
        report = self.get_report()
        self.logger.info(f"\n{'='*50}")
        self.logger.info(f"Step: {report['step_name']}")
        self.logger.info(f"Duration: {report['timing']['duration_sec']} sec")
        self.logger.info(f"Items: {report['data_flow']['output']['items_produced']} produced")
        self.logger.info(f"Errors: {report['errors']['total_errors']}")
        self.logger.info(f"{'='*50}\n")


class APILLMMetrics(StepMetrics):
    """Classe unica per tracciare API calls e LLM calls"""

    def __init__(self, step_name: str, logger=None):
        super().__init__(step_name, logger=logger)
        # API tracking
        self.api_calls = []
        # LLM tracking
        self.llm_calls = []
        self.model_name = None
        self.pricing_config = self._load_pricing_config()
    
    def _load_pricing_config(self) -> dict:
        """Carica pricing da config"""
        if not self.config:
            return {}
        return self.config.get('llm_costs', {})
    
    # ==================== API METHODS ====================
    
    def record_api_call(self, endpoint: str, method: str = "GET", status_code: int = 200, 
                       response_time_sec: float = 0.0, response_size_bytes: int = 0) -> None:
        """Traccia una singola API call"""
        self.api_calls.append({
            'endpoint': endpoint,
            'method': method,
            'status_code': status_code,
            'response_time_sec': response_time_sec,
            'response_size_bytes': response_size_bytes,
            'timestamp': datetime.now(timezone.utc).isoformat()
        })
    
    # ==================== LLM METHODS ====================
    
    def record_llm_call(self, model: str, tokens_input: int, tokens_output: int, latency_sec: float = 0.0) -> None:
        """Traccia una singola LLM call con calcolo costo"""
        self.model_name = model
        
        cost = self._calculate_cost(model, tokens_input, tokens_output)
        
        self.llm_calls.append({
            'call_id': f'llm_{len(self.llm_calls) + 1:03d}',
            'model': model,
            'tokens_input': tokens_input,
            'tokens_output': tokens_output,
            'latency_sec': latency_sec,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'cost': cost
        })
    
    def _calculate_cost(self, model: str, tokens_input: int, tokens_output: int) -> dict:
        """Calcola costo in $ da token e config"""
        pricing = self.pricing_config.get(model, {})
        
        input_cost_per_m = pricing.get('input_cost_per_million', 0)
        output_cost_per_m = pricing.get('output_cost_per_million', 0)
        
        input_cost = (tokens_input / 1_000_000) * input_cost_per_m
        output_cost = (tokens_output / 1_000_000) * output_cost_per_m
        
        return {
            'input_cost': input_cost,
            'output_cost': output_cost,
            'total_cost': input_cost + output_cost
        }
    
    # ==================== REPORT ====================
    
    def get_report(self) -> dict:
        """Ritorna il report completo con API e LLM (solo se usati)"""
        report = super().get_report()
        
        # Aggiungi sezione API solo se ci sono chiamate
        if self.api_calls:
            total_response_size_mb = sum(call['response_size_bytes'] for call in self.api_calls) / (1024 * 1024)
            avg_response_time = sum(call['response_time_sec'] for call in self.api_calls) / len(self.api_calls)
            
            report['api'] = {
                'total_calls': len(self.api_calls),
                'avg_response_time_sec': avg_response_time,
                'total_response_size_mb': total_response_size_mb,
                'calls': self.api_calls
            }
        
        # Aggiungi sezione LLM solo se ci sono chiamate
        if self.llm_calls:
            total_tokens_input = sum(call['tokens_input'] for call in self.llm_calls)
            total_tokens_output = sum(call['tokens_output'] for call in self.llm_calls)
            total_cost = sum(call['cost']['total_cost'] for call in self.llm_calls)
            
            report['llm'] = {
                'model_name': self.model_name,
                'total_calls': len(self.llm_calls),
                'tokens': {
                    'input': total_tokens_input,
                    'output': total_tokens_output
                },
                'cost': {
                    'total': total_cost,
                    'input': sum(call['cost']['input_cost'] for call in self.llm_calls),
                    'output': sum(call['cost']['output_cost'] for call in self.llm_calls)
                },
                'calls': self.llm_calls
            }
        
        return report

