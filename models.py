from pydantic import BaseModel
from typing import List, Optional

class Atributos(BaseModel):
    nivel: int
    vigor: int
    mente: int
    tenacidade: int
    forca: int
    destreza: int
    inteligencia: int
    fe: int
    arcano: int

class ArmasEquipadas(BaseModel):
    mao_direita: str
    cinza_direita: Optional[str] = "Nenhuma"
    mao_esquerda: str
    cinza_esquerda: Optional[str] = "Nenhuma"

class Armadura(BaseModel):
    cabeca: str
    peito: str
    maos: str
    pernas: str

class Elixir(BaseModel):
    cristal_1: str
    cristal_2: str

class Build(BaseModel):
    id: Optional[int] = None
    titulo: str
    autor: str
    descricao: str
    atributos: Atributos
    armas: ArmasEquipadas  # Separado por mãos e cinzas
    armadura: Armadura     # Separado por peças
    talismas: List[str]
    elixir: Elixir
    feiticos: List[str] = []
    consumiveis: List[str] = []