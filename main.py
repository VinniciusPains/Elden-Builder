from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, Response
from html import escape
from typing import List
import os
import json

from models import Build

app = FastAPI(title="Elden Builder API")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
BUILDS_FILE = os.path.join(DATA_DIR, "builds_salvas.json")


def carregar_json_seguro(nome_arquivo: str):
    """Auxiliar cirúrgico para carregar os arquivos de dados sem quebras."""
    caminho = os.path.join(DATA_DIR, nome_arquivo)
    if not os.path.exists(caminho):
        raise HTTPException(
            status_code=500,
            detail=f"Arquivo de dados {nome_arquivo} não foi localizado no diretório data/."
        )
    with open(caminho, "r", encoding="utf-8") as f:
        return json.load(f)


def build_para_dict(build: Build) -> dict:
    """Converte uma Build Pydantic para dicionário compatível com JSON."""
    return build.model_dump(mode="json")


def carregar_builds_salvas() -> List[Build]:
    """Carrega as builds salvas no arquivo data/builds_salvas.json.

    Se o arquivo ainda não existir, cria um arquivo vazio para manter
    a persistência pronta sem exigir configuração manual.
    """
    os.makedirs(DATA_DIR, exist_ok=True)

    if not os.path.exists(BUILDS_FILE):
        with open(BUILDS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f, ensure_ascii=False, indent=4)
        return []

    try:
        with open(BUILDS_FILE, "r", encoding="utf-8") as f:
            dados = json.load(f)
    except json.JSONDecodeError:
        raise RuntimeError(
            "O arquivo data/builds_salvas.json existe, mas está com JSON inválido. "
            "Corrija o arquivo ou apague-o para a API criar um novo vazio."
        )

    if not isinstance(dados, list):
        raise RuntimeError(
            "O arquivo data/builds_salvas.json precisa conter uma lista de builds."
        )

    builds_validas = []
    for item in dados:
        try:
            builds_validas.append(Build.model_validate(item))
        except Exception as erro:
            print(f"Build ignorada por estar inválida em builds_salvas.json: {erro}")

    return builds_validas


def salvar_builds() -> None:
    """Salva todas as builds atuais no arquivo data/builds_salvas.json."""
    os.makedirs(DATA_DIR, exist_ok=True)

    dados = [build_para_dict(build) for build in banco_builds]
    caminho_temporario = BUILDS_FILE + ".tmp"

    with open(caminho_temporario, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=4)

    os.replace(caminho_temporario, BUILDS_FILE)


def calcular_proximo_id(builds: List[Build]) -> int:
    """Calcula o próximo ID livre com base nas builds já salvas."""
    maior_id = 0
    for build in builds:
        if build.id is not None and build.id > maior_id:
            maior_id = build.id
    return maior_id + 1


def encontrar_build_por_id(build_id: int) -> Build:
    """Localiza uma build pelo ID ou dispara 404 com a mensagem padrão do projeto."""
    for build in banco_builds:
        if build.id == build_id:
            return build
    raise HTTPException(status_code=404, detail="Memória desta Build não foi localizada nas Terras Intermédias.")


def texto_seguro(valor) -> str:
    """Evita quebrar o HTML da página compartilhável com caracteres especiais."""
    if valor is None:
        return ""
    return escape(str(valor))


def renderizar_tags_html(lista) -> str:
    if not lista:
        return '<span class="muted">Nenhum</span>'
    return "".join(f'<span class="tag">{texto_seguro(item)}</span>' for item in lista)


def renderizar_armas_html(lista) -> str:
    if not lista:
        return '<p class="muted">Nenhum armamento equipado.</p>'
    return "".join(
        f"""
        <div class="item-box">
            <strong>{texto_seguro(item.arma)}</strong>
            <small>Cinza/Habilidade: {texto_seguro(item.cinza_de_guerra)}</small>
        </div>
        """
        for item in lista
    )



def limitar_texto_svg(texto: str, limite: int = 62) -> list[str]:
    """Quebra textos longos em linhas para caberem no cartão SVG exportado."""
    texto = str(texto or "").strip()
    if not texto:
        return ["Nenhum"]

    palavras = texto.split()
    linhas = []
    linha_atual = ""

    for palavra in palavras:
        tentativa = f"{linha_atual} {palavra}".strip()
        if len(tentativa) <= limite:
            linha_atual = tentativa
        else:
            if linha_atual:
                linhas.append(linha_atual)
            linha_atual = palavra

    if linha_atual:
        linhas.append(linha_atual)

    return linhas or ["Nenhum"]


def renderizar_build_svg(build: Build) -> str:
    """Gera uma imagem SVG da build, funcionando como um print/exportação direta."""
    largura = 1200
    margem = 54
    y = 70
    linhas = []

    def esc(valor) -> str:
        return texto_seguro(valor)

    def texto(x: int, y_pos: int, conteudo: str, tamanho: int = 26, cor: str = "#dbdbdb", peso: str = "400"):
        linhas.append(
            f'<text x="{x}" y="{y_pos}" fill="{cor}" font-size="{tamanho}" font-weight="{peso}" '
            f'font-family="Georgia, Garamond, serif">{esc(conteudo)}</text>'
        )

    def retangulo(x: int, y_pos: int, w: int, h: int, fill: str = "#151412", stroke: str = "#3a362d"):
        linhas.append(f'<rect x="{x}" y="{y_pos}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}"/>')

    def secao(titulo: str, itens: list[str], colunas: int = 1):
        nonlocal y
        if not itens:
            itens = ["Nenhum"]

        linhas_por_item = []
        for item in itens:
            quebradas = limitar_texto_svg(item, 46 if colunas == 2 else 85)
            linhas_por_item.append(quebradas)

        if colunas == 2:
            esquerda = linhas_por_item[0::2]
            direita = linhas_por_item[1::2]
            total_linhas = max(sum(len(i) for i in esquerda), sum(len(i) for i in direita), 1)
            altura = 72 + total_linhas * 24 + 20
        else:
            total_linhas = sum(len(i) for i in linhas_por_item)
            altura = 72 + max(total_linhas, 1) * 24 + 16

        retangulo(margem, y, largura - margem * 2, altura)
        texto(margem + 22, y + 38, titulo.upper(), 24, "#d4b76a", "700")

        if colunas == 2:
            x1 = margem + 22
            x2 = margem + 575
            y1 = y + 76
            y2 = y + 76
            for idx, item_linhas in enumerate(linhas_por_item):
                x_atual = x1 if idx % 2 == 0 else x2
                y_atual = y1 if idx % 2 == 0 else y2
                for linha in item_linhas:
                    texto(x_atual, y_atual, f"• {linha}", 20)
                    y_atual += 24
                y_atual += 8
                if idx % 2 == 0:
                    y1 = y_atual
                else:
                    y2 = y_atual
        else:
            y_texto = y + 76
            for item_linhas in linhas_por_item:
                for i, linha in enumerate(item_linhas):
                    prefixo = "• " if i == 0 else "  "
                    texto(margem + 22, y_texto, f"{prefixo}{linha}", 20)
                    y_texto += 24
                y_texto += 8

        y += altura + 20

    atributos = build.atributos
    armadura = build.armadura
    armamento = build.armamento
    elixir = build.elixir_magnifico

    descricao_linhas = limitar_texto_svg(build.descricao or "Sem descrição.", 92)
    altura_header = 180 + len(descricao_linhas) * 24
    retangulo(margem, y, largura - margem * 2, altura_header, "#191713", "#d4b76a")
    texto(margem + 24, y + 42, "ELDEN BUILDER · BUILD EXPORTADA", 20, "#8a8375", "700")
    texto(margem + 24, y + 88, build.titulo or "Build sem título", 42, "#d4b76a", "700")
    texto(margem + 24, y + 124, f"Autor: {build.autor or 'Maculado'}", 22, "#dbdbdb")
    y_desc = y + 160
    for linha in descricao_linhas:
        texto(margem + 24, y_desc, linha, 20, "#b9b2a5")
        y_desc += 24
    y += altura_header + 22

    secao("Atributos", [
        f"Nível: {atributos.nivel}",
        f"Vigor: {atributos.vigor}",
        f"Mente: {atributos.mente}",
        f"Tenacidade: {atributos.tenacidade}",
        f"Força: {atributos.forca}",
        f"Destreza: {atributos.destreza}",
        f"Inteligência: {atributos.inteligencia}",
        f"Fé: {atributos.fe}",
        f"Arcano: {atributos.arcano}",
    ], colunas=2)

    secao("Armadura", [
        f"Elmo: {armadura.cabeca}",
        f"Armadura: {armadura.peito}",
        f"Manoplas: {armadura.maos}",
        f"Grevas: {armadura.pernas}",
    ], colunas=2)

    armas_dir = [f"Mão direita: {a.arma} · Cinza/Habilidade: {a.cinza_de_guerra}" for a in armamento.mao_direita]
    armas_esq = [f"Mão esquerda: {a.arma} · Cinza/Habilidade: {a.cinza_de_guerra}" for a in armamento.mao_esquerda]
    secao("Armamentos Equipados", armas_dir + armas_esq)

    secao("Talismãs", list(build.talismas), colunas=2)
    secao("Elixir Magnífico", [elixir.lagrima_cristalina_1, elixir.lagrima_cristalina_2], colunas=2)
    secao("Feitiços e Encantamentos", [f"{m.nome} · Slots: {m.slots_ocupados}" for m in build.feiticos_e_encantamentos])
    secao("Itens Consumíveis", list(build.itens_consumiveis), colunas=2)

    altura_total = y + 40
    fundo = f"""
    <defs>
        <linearGradient id="fundo" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#0b0b0a"/>
            <stop offset="55%" stop-color="#12100d"/>
            <stop offset="100%" stop-color="#050505"/>
        </linearGradient>
        <radialGradient id="aura" cx="50%" cy="0%" r="75%">
            <stop offset="0%" stop-color="#5a4520" stop-opacity="0.34"/>
            <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
        </radialGradient>
    </defs>
    <rect width="100%" height="100%" fill="url(#fundo)"/>
    <rect width="100%" height="100%" fill="url(#aura)"/>
    <rect x="24" y="24" width="{largura - 48}" height="{altura_total - 48}" fill="none" stroke="#3a362d" stroke-width="2"/>
    <rect x="34" y="34" width="{largura - 68}" height="{altura_total - 68}" fill="none" stroke="#1f1c17" stroke-width="2"/>
    """

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura_total}" viewBox="0 0 {largura} {altura_total}">
    {fundo}
    {''.join(linhas)}
</svg>"""

def renderizar_build_compartilhada(build: Build) -> str:
    """Monta uma página HTML independente para compartilhar/printar a build."""
    atributos = build.atributos
    armadura = build.armadura
    armamento = build.armamento
    elixir = build.elixir_magnifico

    total_armas = len(armamento.mao_direita) + len(armamento.mao_esquerda)
    total_talismas = len(build.talismas)
    slots_usados = sum(int(m.slots_ocupados or 0) for m in build.feiticos_e_encantamentos)
    total_consumiveis = len(build.itens_consumiveis)

    stats_html = "".join([
        f'<div class="stat destaque"><span>Nível</span><strong>{texto_seguro(atributos.nivel)}</strong></div>',
        f'<div class="stat"><span>Vigor</span><strong>{texto_seguro(atributos.vigor)}</strong></div>',
        f'<div class="stat"><span>Mente</span><strong>{texto_seguro(atributos.mente)}</strong></div>',
        f'<div class="stat"><span>Tenacidade</span><strong>{texto_seguro(atributos.tenacidade)}</strong></div>',
        f'<div class="stat"><span>Força</span><strong>{texto_seguro(atributos.forca)}</strong></div>',
        f'<div class="stat"><span>Destreza</span><strong>{texto_seguro(atributos.destreza)}</strong></div>',
        f'<div class="stat"><span>Inteligência</span><strong>{texto_seguro(atributos.inteligencia)}</strong></div>',
        f'<div class="stat"><span>Fé</span><strong>{texto_seguro(atributos.fe)}</strong></div>',
        f'<div class="stat"><span>Arcano</span><strong>{texto_seguro(atributos.arcano)}</strong></div>',
    ])

    magias_html = "".join(
        f'<div class="item-box"><strong>{texto_seguro(m.nome)}</strong><small>Slots ocupados: {texto_seguro(m.slots_ocupados)}</small></div>'
        for m in build.feiticos_e_encantamentos
    ) or '<p class="muted">Nenhuma magia ou encantamento alocado.</p>'

    descricao_html = texto_seguro(build.descricao) or '<span class="muted">Sem descrição registrada.</span>'

    return f"""<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{texto_seguro(build.titulo)} | Elden Builder</title>
    <style>
        :root {{
            --gold:#d7b86e;
            --gold-strong:#f0d28c;
            --gold-soft:rgba(215,184,110,0.14);
            --bg:#090908;
            --panel:rgba(17,16,14,0.94);
            --card:rgba(21,20,18,0.96);
            --border:rgba(215,184,110,0.22);
            --border-strong:rgba(215,184,110,0.52);
            --text:#e9e1d2;
            --text-soft:#b9b0a1;
            --shadow:0 18px 40px rgba(0,0,0,0.45);
            --success:#1e8f50;
        }}
        * {{ box-sizing:border-box; }}
        body {{
            margin:0;
            color:var(--text);
            font-family:Georgia, Garamond, serif;
            background:
                radial-gradient(circle at top left, rgba(215,184,110,0.12), transparent 28%),
                radial-gradient(circle at bottom center, rgba(67,55,28,0.26), transparent 34%),
                linear-gradient(180deg, rgba(7,7,7,0.94), rgba(7,7,7,0.98)),
                linear-gradient(135deg, #0b0b0a 0%, #14110d 48%, #090908 100%);
            min-height:100vh;
            padding:24px;
        }}
        body::before {{
            content:"";
            position:fixed;
            inset:0;
            pointer-events:none;
            background:
                linear-gradient(90deg, rgba(255,255,255,0.02) 1px, transparent 1px),
                linear-gradient(rgba(255,255,255,0.02) 1px, transparent 1px);
            background-size:64px 64px;
            opacity:.08;
        }}
        .page {{ position:relative; z-index:1; max-width:1180px; margin:0 auto; }}
        .actions {{ display:flex; gap:10px; margin-bottom:18px; flex-wrap:wrap; }}
        .botao, button {{
            border:1px solid var(--border-strong);
            border-radius:14px;
            background:linear-gradient(180deg,var(--gold-strong),var(--gold));
            color:#17120d;
            padding:12px 16px;
            cursor:pointer;
            text-decoration:none;
            font-weight:bold;
            font-family:inherit;
            letter-spacing:.8px;
            text-transform:uppercase;
            transition:.22s ease;
        }}
        .botao:hover, button:hover {{ transform:translateY(-1px); filter:brightness(1.06); }}
        .botao.secundario, button.secundario {{ background:transparent; color:var(--gold-strong); }}
        .botao.print {{ background:linear-gradient(180deg,#413015,#261b0d); color:var(--gold-strong); }}
        .hero {{
            border:1px solid var(--border);
            border-radius:24px;
            background:
                radial-gradient(circle at top right, rgba(215,184,110,.15), transparent 26%),
                linear-gradient(180deg, rgba(24,21,18,.98), rgba(12,11,10,.97));
            padding:28px;
            margin-bottom:18px;
            box-shadow:var(--shadow);
            overflow:hidden;
            position:relative;
        }}
        .hero::after {{
            content:"";
            position:absolute;
            right:-80px;
            top:-80px;
            width:250px;
            height:250px;
            border-radius:50%;
            border:1px solid rgba(215,184,110,.14);
            box-shadow:inset 0 0 0 24px rgba(215,184,110,.03), inset 0 0 0 52px rgba(215,184,110,.02);
        }}
        .crest {{
            display:inline-flex;
            padding:7px 13px;
            border-radius:999px;
            border:1px solid var(--border);
            background:rgba(215,184,110,.08);
            color:var(--gold-strong);
            font-size:.78rem;
            letter-spacing:1.6px;
            text-transform:uppercase;
            margin-bottom:12px;
        }}
        h1 {{ color:var(--gold-strong); margin:0 0 8px; font-weight:normal; letter-spacing:2px; font-size:clamp(2rem,4vw,3.4rem); }}
        h2 {{ color:var(--gold-strong); margin:0 0 12px; font-weight:normal; letter-spacing:1.2px; font-size:1rem; text-transform:uppercase; }}
        h3 {{ color:var(--gold-strong); margin:0 0 10px; font-weight:normal; letter-spacing:1px; }}
        p {{ line-height:1.55; }}
        .muted {{ color:var(--text-soft); }}
        .description {{ max-width:850px; color:var(--text); margin:14px 0 0; }}
        .metrics {{ display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:12px; margin:18px 0; }}
        .metric {{
            border:1px solid rgba(255,255,255,.055);
            background:rgba(255,255,255,.03);
            border-radius:16px;
            padding:14px;
        }}
        .metric strong {{ display:block; color:var(--gold-strong); font-size:1.25rem; font-weight:normal; }}
        .metric span {{ color:var(--text-soft); font-size:.74rem; text-transform:uppercase; letter-spacing:1px; }}
        .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; }}
        .card {{
            border:1px solid var(--border);
            border-radius:22px;
            background:linear-gradient(180deg,rgba(24,21,18,.97),rgba(14,13,11,.96));
            padding:20px;
            margin-bottom:18px;
            box-shadow:var(--shadow);
        }}
        .stats {{ display:grid; grid-template-columns:repeat(2,1fr); gap:8px; }}
        .stat {{ display:flex; justify-content:space-between; border:1px solid rgba(255,255,255,.055); background:rgba(8,8,8,.55); padding:10px 12px; border-radius:13px; }}
        .stat.destaque {{ color:var(--gold-strong); grid-column:1 / -1; border-color:var(--border); background:rgba(215,184,110,.07); }}
        .item-box {{ border:1px solid rgba(255,255,255,.055); background:rgba(8,8,8,.58); border-radius:14px; padding:12px; margin-bottom:9px; }}
        .item-box strong {{ display:block; color:#fff; margin-bottom:4px; font-weight:normal; }}
        .item-box small {{ color:var(--gold-strong); }}
        .tag {{ display:inline-block; border:1px solid rgba(215,184,110,.24); background:rgba(215,184,110,.07); color:var(--text); padding:7px 11px; margin:4px; border-radius:999px; font-size:.9rem; }}
        .section-kicker {{ color:var(--text-soft); font-size:.76rem; text-transform:uppercase; letter-spacing:1.2px; margin-bottom:8px; }}
        footer {{ text-align:center; color:var(--text-soft); margin:24px 0 6px; }}
        @media print {{
            body {{ padding:0; background:#090908; }}
            .actions {{ display:none; }}
            .card, .hero {{ break-inside:avoid; box-shadow:none; }}
        }}
        @media (max-width:900px) {{
            body {{ padding:14px; }}
            .grid, .metrics {{ grid-template-columns:1fr; }}
            .stats {{ grid-template-columns:1fr; }}
            .actions .botao, .actions button {{ width:100%; text-align:center; }}
        }}
    </style>
</head>
<body>
    <div class="page">
        <div class="actions">
            <button onclick="window.print()">Imprimir / salvar PDF</button>
            <a class="botao print" href="/exportar/{texto_seguro(build.id)}.svg" download>Baixar print SVG</a>
            <a class="botao secundario" href="/">Voltar ao builder</a>
        </div>

        <header class="hero">
            <div class="crest">Memória compartilhada</div>
            <h1>{texto_seguro(build.titulo)}</h1>
            <p class="muted" style="margin:0;">Autor: {texto_seguro(build.autor or 'Maculado')} · ID da memória #{texto_seguro(build.id)}</p>
            <p class="description">{descricao_html}</p>
        </header>

        <section class="metrics">
            <div class="metric"><strong>{texto_seguro(atributos.nivel)}</strong><span>Nível</span></div>
            <div class="metric"><strong>{texto_seguro(total_armas)}</strong><span>Armamentos</span></div>
            <div class="metric"><strong>{texto_seguro(total_talismas)}</strong><span>Talismãs</span></div>
            <div class="metric"><strong>{texto_seguro(slots_usados)}/12</strong><span>Slots usados</span></div>
            <div class="metric"><strong>{texto_seguro(total_consumiveis)}</strong><span>Consumíveis</span></div>
        </section>

        <div class="grid">
            <section class="card">
                <div class="section-kicker">Ficha do Maculado</div>
                <h2>Atributos</h2>
                <div class="stats">{stats_html}</div>
            </section>

            <section class="card">
                <div class="section-kicker">Equipamento defensivo</div>
                <h2>Peças de Armadura</h2>
                <div class="item-box"><strong>Elmo</strong><small>{texto_seguro(armadura.cabeca)}</small></div>
                <div class="item-box"><strong>Armadura</strong><small>{texto_seguro(armadura.peito)}</small></div>
                <div class="item-box"><strong>Manoplas</strong><small>{texto_seguro(armadura.maos)}</small></div>
                <div class="item-box"><strong>Grevas</strong><small>{texto_seguro(armadura.pernas)}</small></div>
            </section>
        </div>

        <section class="card">
            <div class="section-kicker">Equipamento ofensivo e utilitário</div>
            <h2>Armamentos Equipados</h2>
            <div class="grid">
                <div>
                    <h3>Mão Direita</h3>
                    {renderizar_armas_html(armamento.mao_direita)}
                </div>
                <div>
                    <h3>Mão Esquerda</h3>
                    {renderizar_armas_html(armamento.mao_esquerda)}
                </div>
            </div>
        </section>

        <div class="grid">
            <section class="card">
                <div class="section-kicker">Bônus equipados</div>
                <h2>Talismãs</h2>
                {renderizar_tags_html(build.talismas)}
            </section>

            <section class="card">
                <div class="section-kicker">Frasco do Elixir Magnífico</div>
                <h2>Lágrimas Cristalinas</h2>
                <span class="tag">{texto_seguro(elixir.lagrima_cristalina_1)}</span>
                <span class="tag">{texto_seguro(elixir.lagrima_cristalina_2)}</span>
            </section>
        </div>

        <section class="card">
            <div class="section-kicker">Memória mágica</div>
            <h2>Feitiços e Encantamentos</h2>
            {magias_html}
        </section>

        <section class="card">
            <div class="section-kicker">Itens rápidos</div>
            <h2>Consumíveis Equipados</h2>
            {renderizar_tags_html(build.itens_consumiveis)}
        </section>

        <footer>Elden Builder · Build exportável e compartilhável</footer>
    </div>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
async def ler_index():
    caminho_html = os.path.join(BASE_DIR, "templates", "index.html")
    if not os.path.exists(caminho_html):
        caminho_html_raiz = os.path.join(BASE_DIR, "index.html")
        if os.path.exists(caminho_html_raiz):
            caminho_html = caminho_html_raiz
        else:
            raise HTTPException(status_code=500, detail="index.html não foi encontrado na Tábua da Graça.")
    with open(caminho_html, "r", encoding="utf-8") as f:
        return f.read()


# ==========================================
# ROTAS DO BANCO DE DADOS AUTOMÁTICO (JSON)
# ==========================================

@app.get("/api/data/armas")
async def obter_armas():
    return carregar_json_seguro("armas.json")


@app.get("/api/data/escudos")
async def obter_escudos():
    return carregar_json_seguro("escudos.json")


@app.get("/api/data/cinzas")
async def obter_cinzas():
    return carregar_json_seguro("cinzas.json")


@app.get("/api/data/armaduras_parte1")
async def obter_armaduras_p1():
    return carregar_json_seguro("armaduras_parte1.json")


@app.get("/api/data/armaduras_parte2")
async def obter_armaduras_p2():
    return carregar_json_seguro("armaduras_parte2.json")


@app.get("/api/data/talismas")
async def obter_talismas():
    return carregar_json_seguro("talismas.json")


@app.get("/api/data/lagrimas")
async def obter_lagrimas():
    return carregar_json_seguro("lagrimas_cristalinas.json")


@app.get("/api/data/consumiveis")
async def obter_consumiveis():
    return carregar_json_seguro("consumiveis.json")


@app.get("/api/data/magias")
async def obter_magias():
    return carregar_json_seguro("magias.json")


# ==========================================
# GERENCIAMENTO DE BUILDS (PERSISTÊNCIA JSON)
# ==========================================

banco_builds: List[Build] = carregar_builds_salvas()
id_counter = calcular_proximo_id(banco_builds)


@app.get("/builds/", response_model=List[Build])
async def listar_builds():
    return banco_builds


@app.get("/builds/{build_id}", response_model=Build)
async def obter_build(build_id: int):
    return encontrar_build_por_id(build_id)


@app.get("/compartilhar/{build_id}", response_class=HTMLResponse)
async def compartilhar_build(build_id: int):
    build = encontrar_build_por_id(build_id)
    return renderizar_build_compartilhada(build)


@app.get("/exportar/{build_id}.svg")
async def exportar_build_svg(build_id: int):
    build = encontrar_build_por_id(build_id)
    nome_arquivo = f"elden_builder_build_{build_id}.svg"
    return Response(
        content=renderizar_build_svg(build),
        media_type="image/svg+xml",
        headers={"Content-Disposition": f'attachment; filename="{nome_arquivo}"'}
    )


@app.post("/builds/", response_model=Build)
async def criar_build(build: Build):
    global id_counter
    build.id = id_counter
    banco_builds.append(build)
    id_counter += 1
    salvar_builds()
    return build


@app.put("/builds/{build_id}", response_model=Build)
async def atualizar_build(build_id: int, build_atualizada: Build):
    for idx, b in enumerate(banco_builds):
        if b.id == build_id:
            build_atualizada.id = build_id
            banco_builds[idx] = build_atualizada
            salvar_builds()
            return build_atualizada
    raise HTTPException(status_code=404, detail="Memória desta Build não foi localizada nas Terras Intermédias.")


@app.delete("/builds/{build_id}")
async def deletar_build(build_id: int):
    for idx, b in enumerate(banco_builds):
        if b.id == build_id:
            banco_builds.pop(idx)
            salvar_builds()
            return {"detail": "Build desfeita e perdida na Névoa."}
    raise HTTPException(status_code=404, detail="Memória desta Build não foi localizada nas Terras Intermédias.")
