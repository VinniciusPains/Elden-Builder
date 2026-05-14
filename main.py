from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from models import Build
from typing import List
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Elden Builder Pro - Ultimate Edition")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

builds_db = []

@app.get("/", response_class=HTMLResponse)
async def home():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.post("/builds/", response_model=Build)
def criar_build(build: Build):
    build.id = len(builds_db) + 1
    builds_db.append(build)
    return build

@app.get("/builds/", response_model=List[Build])
def listar_builds():
    return builds_db

@app.put("/builds/{build_id}", response_model=Build)
def editar_build(build_id: int, build_atualizada: Build):
    for i, b in enumerate(builds_db):
        if b.id == build_id:
            build_atualizada.id = build_id
            builds_db[i] = build_atualizada
            return build_atualizada
    raise HTTPException(status_code=404, detail="Build não encontrada")

@app.delete("/builds/{build_id}")
def deletar_build(build_id: int):
    for i, b in enumerate(builds_db):
        if b.id == build_id:
            builds_db.pop(i)
            return {"detail": "Removido"}
    raise HTTPException(status_code=404, detail="Build não encontrada")