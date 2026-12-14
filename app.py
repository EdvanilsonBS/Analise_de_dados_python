"""
Dashboard interativo · Raio-X do mercado de dados no Brasil
Base: State of Data Brazil 2024/2025 (Data Hackers)

Como rodar (na pasta do projeto):
    streamlit run app.py
"""

import os

import pandas as pd
import plotly.express as px
import streamlit as st

from src import tratamento as tr

PASTA = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(PASTA, "data", "raw")

# Paleta única do projeto (a mesma do notebook, testada para daltonismo)
COR = "#00836F"         # verde-azulado: série única, "atual", "satisfeitos", "usa"
COR_2 = "#E5742B"       # laranja: segunda série, "ideal", "insatisfeitos", "não usa"
PALETA = ["#00836F", "#E5742B", "#3F6FB5", "#B8960C", "#7A5CC7"]   # categorias, sempre nesta ordem
CORES_GENERO = {"Masculino": PALETA[0], "Feminino": PALETA[1]}
CORES_NIVEL = dict(zip(["Júnior", "Pleno", "Sênior", "Gestor"], PALETA))
CORES_REGIAO = dict(zip(["Norte", "Nordeste", "Centro-oeste", "Sul", "Sudeste"], PALETA))
ESCALA = ["#EEF7F5", COR, "#003D33"]   # mapas de calor
MIN_GRUPO = 10          # grupos menores que isso não aparecem nas médias

st.set_page_config(page_title="Raio-X do mercado de dados", page_icon="📊", layout="wide")


# ---------------------------------------------------------------------------
# Dados
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner="Carregando e tratando a base...")
def carregar() -> pd.DataFrame:
    """Lê e trata a base com as mesmas funções do notebook."""
    return tr.tratar_base(tr.carregar_base(RAW_DIR))


def moeda(v: float) -> str:
    return f"R$ {v:,.0f}".replace(",", ".")


def pct(v: float) -> str:
    return f"{v:.1f}%".replace(".", ",")


try:
    df_total = carregar()
except FileNotFoundError:
    st.error("Base não encontrada. Coloque o CSV do Kaggle em `data/raw/` e recarregue a página.")
    st.stop()


# ---------------------------------------------------------------------------
# Filtros (barra lateral)
# ---------------------------------------------------------------------------

st.sidebar.header("Filtros")
st.sidebar.caption("Deixe um filtro vazio para considerar todos.")


def filtro(rotulo: str, coluna: str, opcoes=None) -> list:
    if opcoes is None:
        opcoes = sorted(df_total[coluna].dropna().unique().tolist())
    return st.sidebar.multiselect(rotulo, opcoes, key=coluna, placeholder="Todos")


f_nivel = filtro("Nível", "nivel", tr.ORDEM_NIVEL)
f_genero = filtro("Gênero", "genero")
f_regiao = filtro("Região", "regiao")
cargos_comuns = df_total["cargo"].value_counts().head(12).index.tolist()
f_cargo = filtro("Cargo (12 mais comuns)", "cargo", cargos_comuns)
f_modelo = filtro("Modelo de trabalho atual", "modelo_atual", tr.ORDEM_MODELO)

df = df_total.copy()
for coluna, escolhidos in [("nivel", f_nivel), ("genero", f_genero), ("regiao", f_regiao),
                           ("cargo", f_cargo), ("modelo_atual", f_modelo)]:
    if escolhidos:
        df = df[df[coluna].isin(escolhidos)]

sal = tr.recorte_salario(df)

st.sidebar.divider()
st.sidebar.markdown(f"**{len(df):,}** de {len(df_total):,} respostas selecionadas".replace(",", "."))


# ---------------------------------------------------------------------------
# Cabeçalho e indicadores
# ---------------------------------------------------------------------------

st.title("📊 Raio-X do mercado de dados no Brasil")
st.caption("Análise exploratória da pesquisa State of Data Brazil 2024/2025 (Data Hackers). "
           "Salários estimados pelo ponto médio de cada faixa.")

if len(df) == 0:
    st.warning("Nenhuma resposta com esses filtros. Remova algum filtro na barra lateral.")
    st.stop()
if len(df) < 30:
    st.info("Poucas respostas com esses filtros: os números podem variar muito.")

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Respondentes", f"{len(df):,}".replace(",", "."))
k2.metric("Salário médio", moeda(sal["salario"].mean()) if len(sal) else "–")
remoto = (df["modelo_atual"] == "Remoto").sum() / df["modelo_atual"].notna().sum() * 100 if df["modelo_atual"].notna().any() else None
k3.metric("Trabalham 100% remoto", pct(remoto) if remoto is not None else "–")
satisf = df["satisfeito"].dropna()
k4.metric("Satisfeitos com a empresa", pct(satisf.mean() * 100) if len(satisf) else "–")
ia = df[["ia_gratuita", "ia_paga_propria", "ia_paga_empresa", "ia_copilot"]].dropna()
k5.metric("Usam IA generativa", pct((ia.sum(axis=1) > 0).mean() * 100) if len(ia) else "–")


def media_por(dados: pd.DataFrame, grupo, minimo: int = MIN_GRUPO) -> pd.DataFrame:
    """Salário médio e contagem por grupo, ignorando grupos pequenos demais."""
    r = (dados.groupby(grupo, observed=True)["salario"]
         .agg(media="mean", pessoas="count").reset_index())
    return r[r["pessoas"] >= minimo]


def layout(fig, altura=420):
    fig.update_layout(height=altura, margin=dict(l=10, r=10, t=50, b=10),
                      legend_title_text="", plot_bgcolor="white")
    fig.update_yaxes(gridcolor="#E5E7EB")
    fig.update_traces(textangle=0, selector=dict(type="bar"))
    return fig


aba1, aba2, aba3, aba4 = st.tabs(["💰 Salário", "⚖️ Equidade", "🏠 Modelo de trabalho", "🎓 Formação e IA"])

# ---------------------------------------------------------------------------
# Aba 1: salário por senioridade e cargo (P1)
# ---------------------------------------------------------------------------
with aba1:
    c1, c2 = st.columns(2)

    r = media_por(sal, "nivel")
    fig = px.bar(r, x="nivel", y="media", text=r["media"].map(moeda), color="nivel",
                 color_discrete_map=CORES_NIVEL,
                 hover_data={"pessoas": True}, category_orders={"nivel": tr.ORDEM_NIVEL},
                 labels={"nivel": "Nível", "media": "Salário médio (R$)", "pessoas": "Pessoas"},
                 title="Salário médio por nível de senioridade")
    fig.update_layout(showlegend=False)
    c1.plotly_chart(layout(fig), width="stretch")
    c1.caption("Cada degrau de senioridade aumenta o salário; o salto Júnior → Pleno quase dobra a renda.")

    principais = sal["cargo"].value_counts()
    principais = principais[principais >= MIN_GRUPO].head(8).index
    r = media_por(sal[sal["cargo"].isin(principais)], ["cargo", "nivel"], minimo=5)
    r = r[r["nivel"] != "Gestor"]
    if len(r):
        pv = r.pivot(index="cargo", columns="nivel", values="media")
        pv = pv[[n for n in ["Júnior", "Pleno", "Sênior"] if n in pv.columns]]
        fig = px.imshow((pv / 1000).round(1), text_auto=True, aspect="auto", color_continuous_scale=ESCALA,
                        labels={"x": "Nível", "y": "Cargo", "color": "R$ mil"},
                        title="Salário médio (R$ mil) por cargo e nível")
        c2.plotly_chart(layout(fig), width="stretch")
        c2.caption("Células com menos de 5 pessoas ficam em branco.")
    else:
        c2.info("Poucos dados para o cruzamento cargo × nível com esses filtros.")

# ---------------------------------------------------------------------------
# Aba 2: gênero, raça/cor e região (P2)
# ---------------------------------------------------------------------------
with aba2:
    c1, c2 = st.columns(2)

    mf = sal[sal["genero"].isin(["Masculino", "Feminino"])]
    r = media_por(mf, ["nivel", "genero"])
    fig = px.bar(r, x="nivel", y="media", color="genero", barmode="group", text=r["media"].map(lambda v: f"{v/1000:.1f}k"),
                 color_discrete_map=CORES_GENERO, hover_data={"pessoas": True},
                 category_orders={"nivel": tr.ORDEM_NIVEL, "genero": ["Feminino", "Masculino"]},
                 labels={"nivel": "Nível", "media": "Salário médio (R$)", "genero": "Gênero", "pessoas": "Pessoas"},
                 title="Salário médio por gênero em cada nível")
    c1.plotly_chart(layout(fig), width="stretch")
    c1.caption("Iguais no início da carreira; a diferença cresce no Sênior e no Gestor.")

    ordem_raca = ["Branca", "Parda", "Preta", "Amarela"]
    r = media_por(sal[sal["raca_cor"].isin(ordem_raca)], "raca_cor")
    fig = px.bar(r, x="raca_cor", y="media", text=r["media"].map(moeda), color="raca_cor",
                 color_discrete_sequence=PALETA,
                 category_orders={"raca_cor": ordem_raca}, hover_data={"pessoas": True},
                 labels={"raca_cor": "Raça/cor", "media": "Salário médio (R$)", "pessoas": "Pessoas"},
                 title="Salário médio por raça/cor")
    fig.update_layout(showlegend=False)
    c2.plotly_chart(layout(fig), width="stretch")
    c2.caption("Indígena, Outra e “Prefiro não informar” ficam de fora por terem poucas respostas.")

    r = media_por(sal[sal["regiao"] != "Exterior"], "regiao").sort_values("media")
    fig = px.bar(r, x="media", y="regiao", orientation="h", text=r["media"].map(moeda), color="regiao",
                 color_discrete_map=CORES_REGIAO, hover_data={"pessoas": True},
                 labels={"regiao": "Região", "media": "Salário médio (R$)", "pessoas": "Pessoas"},
                 title="Salário médio por região")
    fig.update_layout(showlegend=False)
    st.plotly_chart(layout(fig, 360), width="stretch")
    st.caption("Diferenças mostram associação, não causa: cargo, setor e experiência não foram controlados.")

# ---------------------------------------------------------------------------
# Aba 3: modelo de trabalho e satisfação (P3)
# ---------------------------------------------------------------------------
with aba3:
    c1, c2 = st.columns(2)

    atual = df["modelo_atual"].value_counts(normalize=True).reindex(tr.ORDEM_MODELO) * 100
    ideal = df["modelo_ideal"].value_counts(normalize=True).reindex(tr.ORDEM_MODELO) * 100
    comp = pd.DataFrame({"Atual": atual, "Ideal": ideal}).reset_index(names="modelo") \
             .melt(id_vars="modelo", var_name="Cenário", value_name="pct")
    fig = px.bar(comp, x="modelo", y="pct", color="Cenário", barmode="group",
                 text=comp["pct"].map(lambda v: f"{v:.0f}%"), color_discrete_sequence=[COR, COR_2],
                 labels={"modelo": "Modelo de trabalho", "pct": "% dos respondentes"},
                 title="Como é hoje x como gostariam que fosse")
    c1.plotly_chart(layout(fig), width="stretch")
    c1.caption("Quase ninguém quer o presencial; o híbrido flexível é o maior desejo não atendido.")

    sat = pd.crosstab(df["modelo_atual"], df["satisfeito"], normalize="index").reindex(tr.ORDEM_MODELO) * 100
    if True in sat.columns and False in sat.columns:
        s = sat.rename(columns={True: "Satisfeitos", False: "Insatisfeitos"}).reset_index(names="modelo") \
               .melt(id_vars="modelo", value_vars=["Satisfeitos", "Insatisfeitos"], var_name="Situação", value_name="pct")
        fig = px.bar(s, x="modelo", y="pct", color="Situação", text=s["pct"].map(lambda v: f"{v:.0f}%"),
                     color_discrete_map={"Satisfeitos": COR, "Insatisfeitos": COR_2},
                     labels={"modelo": "Modelo de trabalho atual", "pct": "% dos respondentes"},
                     title="Satisfação com a empresa por modelo de trabalho")
        c2.plotly_chart(layout(fig), width="stretch")
        c2.caption("Quanto mais flexível o modelo, maior a satisfação.")

    mf = df[df["genero"].isin(["Masculino", "Feminino"])].dropna(subset=["modelo_ideal"])
    if len(mf):
        g = pd.crosstab(mf["genero"], mf["modelo_ideal"], normalize="index").reindex(columns=tr.ORDEM_MODELO) * 100
        g = g.reset_index().melt(id_vars="genero", var_name="modelo", value_name="pct")
        fig = px.bar(g, x="modelo", y="pct", color="genero", barmode="group", text=g["pct"].map(lambda v: f"{v:.0f}%"),
                     color_discrete_map=CORES_GENERO,
                     labels={"modelo": "Modelo de trabalho ideal", "pct": "% dentro de cada gênero", "genero": "Gênero"},
                     title="Modelo de trabalho ideal por gênero")
        st.plotly_chart(layout(fig, 380), width="stretch")
        st.caption("Mulheres preferem mais o remoto; homens, o híbrido flexível.")

# ---------------------------------------------------------------------------
# Aba 4: formação (P4) e IA generativa (P5)
# ---------------------------------------------------------------------------
with aba4:
    c1, c2 = st.columns(2)

    r = media_por(sal, "escolaridade")
    fig = px.bar(r, x="media", y="escolaridade", orientation="h", text=r["media"].map(moeda),
                 color_discrete_sequence=[COR], hover_data={"pessoas": True},
                 category_orders={"escolaridade": tr.ORDEM_ESCOLARIDADE},
                 labels={"escolaridade": "Nível de ensino", "media": "Salário médio (R$)", "pessoas": "Pessoas"},
                 title="Salário médio por nível de ensino")
    c1.plotly_chart(layout(fig), width="stretch")
    c1.caption("O mestrado é o nível de ensino com a maior média salarial.")

    nomes_ia = {"ia_gratuita": "Usa versões gratuitas", "ia_copilot": "Usa ferramentas tipo Copilot",
                "ia_paga_empresa": "Empresa paga a ferramenta", "ia_paga_propria": "Paga do próprio bolso",
                "ia_nao_usa": "Não usa IA generativa"}
    ia = df[list(nomes_ia)].dropna()
    if len(ia):
        uso = (ia.mean() * 100).rename(index=nomes_ia).sort_values().reset_index()
        uso.columns = ["uso", "pct"]
        uso["tipo"] = uso["uso"].map(lambda u: "Não usa" if u.startswith("Não") else "Usa")
        fig = px.bar(uso, x="pct", y="uso", orientation="h", color="tipo", text=uso["pct"].map(lambda v: f"{v:.0f}%"),
                     color_discrete_map={"Usa": COR, "Não usa": COR_2},
                     labels={"uso": "Tipo de uso", "pct": "% dos respondentes", "tipo": ""},
                     title=f"Uso de IA generativa no trabalho (n={len(ia):,})".replace(",", "."))
        c2.plotly_chart(layout(fig), width="stretch")
        c2.caption("Múltipla escolha: a soma passa de 100%. Poucas empresas pagam pela ferramenta.")

st.divider()
st.caption("Fonte: State of Data Brazil 2024/2025 · Data Hackers (Kaggle). Amostra voluntária; "
           f"médias só para grupos com pelo menos {MIN_GRUPO} pessoas. Projeto: Desafio Módulo 3 · Python.")
