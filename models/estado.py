from pydantic import BaseModel, Field


class Estado(BaseModel):
    nome_usuario: str = ""
    tem_plano_global: bool = False
    dados_usuario: dict = Field(default_factory=dict)
    plano_global: str = ""
    feedback_diario: dict = Field(default_factory=dict)
    plano_diario: str = ""
    evidencias_cientificas: str = "" 