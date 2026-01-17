"""
Utility functions per la costruzione e manipolazione di prompt LLM.
"""

import json
from typing import Type, Any, get_origin, get_args, Union
from pydantic import BaseModel
from enum import Enum


def _simplify_field(field_name: str, field_info: Any, model_class: Type[BaseModel]) -> str:
    """
    Converte un singolo campo Pydantic in stringa semplificata.
    
    Returns:
        Stringa tipo: "string (required)" o "VALUE1 | VALUE2 | VALUE3"
    """
    annotation = model_class.__annotations__.get(field_name)
    is_required = field_info.is_required()
    is_optional = False
    
    # Gestisci Optional (Union con None) - Optional[X] è Union[X, None]
    origin = get_origin(annotation)
    if origin is Union:
        args = get_args(annotation)
        # Filtra None per ottenere il tipo reale
        real_types = [a for a in args if a is not type(None)]
        if real_types:
            annotation = real_types[0]
            is_optional = True
    
    # Gestisci Enum - mostra i valori possibili
    if isinstance(annotation, type) and issubclass(annotation, Enum):
        values = " | ".join(e.value for e in annotation)
        suffix = " (required)" if is_required else ""
        return f"{values}{suffix}"
    
    # Gestisci tipi base
    if annotation is str:
        type_str = "string"
    elif annotation is int:
        type_str = "integer"
    elif annotation is float:
        type_str = "number"
    elif annotation is bool:
        type_str = "boolean"
    else:
        type_str = getattr(annotation, "__name__", str(annotation))
    
    if is_optional:
        return f"{type_str} or null"
    elif is_required:
        return f"{type_str} (required)"
    else:
        return f"{type_str} or null"


def _simplify_model(model_class: Type[BaseModel]) -> dict:
    """
    Converte un modello Pydantic in dizionario semplificato.
    """
    result = {}
    
    for field_name, field_info in model_class.model_fields.items():
        annotation = model_class.__annotations__.get(field_name)
        
        # Gestisci list[Model]
        origin = get_origin(annotation)
        if origin is list:
            inner_type = get_args(annotation)[0]
            if isinstance(inner_type, type) and issubclass(inner_type, BaseModel):
                # Lista di modelli nested
                result[field_name] = [_simplify_model(inner_type)]
            else:
                result[field_name] = ["..."]
        
        # Gestisci modelli nested
        elif isinstance(annotation, type) and issubclass(annotation, BaseModel):
            result[field_name] = _simplify_model(annotation)
        
        # Campo semplice
        else:
            result[field_name] = _simplify_field(field_name, field_info, model_class)
    
    return result


def pydantic_to_prompt(model_class: Type[BaseModel]) -> str:
    """
    Converte una classe Pydantic in una stringa JSON semplificata per il prompt.
    
    Genera un output leggibile e compatto, ideale per LLM meno potenti.
    Usa meno token rispetto al JSON Schema completo.
    
    Args:
        model_class: La classe Pydantic da convertire (es. CommentsResponse)
    
    Returns:
        Stringa JSON formattata con lo schema semplificato
    
    Example:
        >>> schema_str = pydantic_to_prompt(CommentsResponse)
        >>> print(schema_str)
        {
          "comments": [
            {
              "text": "string (required)",
              "section": "string (required)",
              "polarity": "POSITIVE | MINOR_SHORTCOMING | SHORTCOMING (required)"
            }
          ]
        }
    """
    simplified = _simplify_model(model_class)
    return json.dumps(simplified, indent=2)


def dict_to_prompt_section(
    items: dict,
    section_title: str,
    item_format: str,
    intro: str = ""
) -> str:
    """
    Converte un dizionario YAML in una sezione di prompt formattata.
    
    Args:
        items: Dizionario di elementi (es. config["sections"], config["tags"])
        section_title: Titolo della sezione (es. "AVAILABLE SECTIONS")
        item_format: Template per ogni elemento. Usa {key} per la chiave e 
                     {field_name} per i campi dell'elemento.
        intro: Testo introduttivo opzionale dopo il titolo
    
    Returns:
        Stringa formattata pronta per il prompt
    
    Example:
        >>> sections = {
        ...     "SEC_1": {"name": "Section One", "description": "First section"},
        ...     "SEC_2": {"name": "Section Two", "description": "Second section"}
        ... }
        >>> result = dict_to_prompt_section(
        ...     items=sections,
        ...     section_title="AVAILABLE SECTIONS",
        ...     item_format="### {key}\\n**{name}**\\n{description}",
        ...     intro="Use these codes:"
        ... )
    """
    lines = [f"## {section_title}"]
    
    if intro:
        lines.append(intro)
    
    lines.append("")  # Riga vuota dopo intro
    
    for key, value in items.items():
        # Sostituisci {key} con la chiave
        formatted = item_format.replace("{key}", key)
        
        # Sostituisci {field_name} con i valori del dizionario
        if isinstance(value, dict):
            for field_name, field_value in value.items():
                placeholder = "{" + field_name + "}"
                if placeholder in formatted:
                    # Se il valore è una lista, formattala
                    if isinstance(field_value, list):
                        field_value = ", ".join(f'"{v}"' if isinstance(v, str) else str(v) for v in field_value)
                    formatted = formatted.replace(placeholder, str(field_value))
        
        lines.append(formatted)
        lines.append("")  # Riga vuota tra elementi
    
    return "\n".join(lines)
