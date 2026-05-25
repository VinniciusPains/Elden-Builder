from pydantic import BaseModel, Field, field_validator
from typing import List, Optional

class Atributos(BaseModel):
    nivel: int = Field(default=1, ge=1, le=713)
    vigor: int = Field(default=10, ge=1, le=99)
    mente: int = Field(default=10, ge=1, le=99)
    tenacidade: int = Field(default=10, ge=1, le=99)
    forca: int = Field(default=10, ge=1, le=99)
    destreza: int = Field(default=10, ge=1, le=99)
    inteligencia: int = Field(default=10, ge=1, le=99)
    fe: int = Field(default=10, ge=1, le=99)
    arcano: int = Field(default=10, ge=1, le=99)

class SlotArma(BaseModel):
    arma: str = Field(default="Vazio")
    cinza_de_guerra: Optional[str] = "Nenhuma"

class EquipamentoMaos(BaseModel):
    mao_direita: List[SlotArma] = Field(default_factory=list, max_length=3)
    mao_esquerda: List[SlotArma] = Field(default_factory=list, max_length=3)

class Armadura(BaseModel):
    cabeca: Optional[str] = "Nenhum"
    peito: Optional[str] = "Nenhum"
    maos: Optional[str] = "Nenhum"
    pernas: Optional[str] = "Nenhum"

class ElixirMagnifico(BaseModel):
    lagrima_cristalina_1: Optional[str] = "Nenhum"
    lagrima_cristalina_2: Optional[str] = "Nenhum"

class SlotMagia(BaseModel):
    nome: str
    slots_ocupados: int = Field(default=1, ge=1, le=3)

class Build(BaseModel):
    id: Optional[int] = None
    titulo: str = Field(..., min_length=1)
    autor: str = "Maculado"
    descricao: Optional[str] = ""
    atributos: Atributos
    armamento: EquipamentoMaos
    armadura: Armadura
    talismas: List[str] = Field(default_factory=list, max_length=4)
    elixir_magnifico: ElixirMagnifico
    feiticos_e_encantamentos: List[SlotMagia] = Field(default_factory=list, max_length=12)
    itens_consumiveis: List[str] = Field(default_factory=list, max_length=10)

    @field_validator('talismas')
    @classmethod
    def verificar_talismas_duplicados(cls, v: List[str]) -> List[str]:
        filtrados = [t for t in v if t and t.lower() not in ["vazio", "nenhum"]]
        if len(filtrados) != len(set(filtrados)):
            raise ValueError("Não é possível alocar dois talismãs idênticos.")
        return v

    @field_validator('feiticos_e_encantamentos')
    @classmethod
    def verificar_limite_slots_memoria(cls, v: List[SlotMagia]) -> List[SlotMagia]:
        total_slots = sum(m.slots_ocupados for m in v if m.nome and m.nome.lower() not in ["vazio", "nenhum"])
        if total_slots > 12:
            raise ValueError("Espaços de Slots de Memória insuficientes (Máx 12).")
        return v