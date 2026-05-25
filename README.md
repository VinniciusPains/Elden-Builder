**API Build - Elden Ring**

Projeto desenvolvido em *Python com FastAPI* para criação, edição, visualização, compartilhamento e exportação de builds do jogo *Elden Ring*.

A proposta do sistema é centralizar a montagem de builds em uma interface simples, permitindo configurar atributos, armas, armaduras, talismãs, elixir magnífico, magias, encantamentos e consumíveis.

**Sobre o projeto**

O **API Build - Elden Ring** é uma aplicação web simples que funciona como um planejador de builds.
Com ele, o usuário pode montar uma build personalizada de Elden Ring, salvar essa build localmente, editar, excluir, abrir uma página compartilhável e também exportar a build em formato SVG.
O projeto foi criado com foco acadêmico, usando uma estrutura simples e fácil de entender.

**Tecnologias utilizadas**

- Python
- FastAPI
- Pydantic
- HTML
- CSS
- JavaScript
- JSON

**Funcionalidades**

O sistema permite:

- Criar builds de Elden Ring
- Editar builds já criadas
- Excluir builds salvas
- Visualizar builds registradas
- Compartilhar uma build por link
- Exportar uma build em SVG
- Usar dados reais do jogo base
- Configurar atributos do personagem
- Selecionar armas, escudos, cinzas de guerra, armaduras, talismãs, lágrimas cristalinas, magias e consumíveis

**Dados utilizados no projeto**

O projeto possui catálogos em JSON com dados do jogo base (e alguns a mais) de Elden Ring, incluindo:

- 261 armas
- 89 escudos
- 145 cinzas de guerra
- 162 armaduras
- 92 talismãs
- 36 lágrimas cristalinas
- 143 magias e encantamentos
- 114 consumíveis

*(Valores podem conter erros de contagem)*

Esses dados são carregados automaticamente pela API e usados para alimentar o formulário da interface.

**Estrutura do projeto**

```text
API Build - Elden Ring/
│
├── main.py
├── models.py
│
├── data/
│   ├── armas.json
│   ├── escudos.json
│   ├── cinzas.json
│   ├── armaduras_parte1.json
│   ├── armaduras_parte2.json
│   ├── talismas.json
│   ├── lagrimas_cristalinas.json
│   ├── magias.json
│   ├── consumiveis.json
│   └── builds_salvas.json
│
└── templates/
    └── index.html
