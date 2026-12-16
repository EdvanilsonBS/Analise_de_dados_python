"""
Dashboard interativo · Raio-X do mercado de dados no Brasil 2024/25
Base: State of Data Brazil 2024/2025 (Data Hackers)

Como rodar (na pasta do projeto):
    streamlit run app.py
"""

import glob
import os

import pandas as pd
import plotly.express as px
import streamlit as st

from src import tratamento as tr

PASTA = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(PASTA, "data", "raw")
# Versão leve da base (só as 26 colunas usadas), para o dashboard funcionar online
BASE_LEVE = os.path.join(PASTA, "data", "dashboard", "base_dashboard.csv")

# Paleta única do projeto (a mesma do notebook, testada para daltonismo)
COR = "#00836F"         # verde-azulado: série única, "atual", "satisfeitos", "usa"
COR_2 = "#E5742B"       # laranja: segunda série, "ideal", "insatisfeitos", "não usa"
PALETA = ["#00836F", "#E5742B", "#3F6FB5", "#B8960C", "#7A5CC7"]   # categorias, sempre nesta ordem
CORES_GENERO = {"Masculino": PALETA[0], "Feminino": PALETA[1]}
CORES_NIVEL = dict(zip(["Júnior", "Pleno", "Sênior", "Gestor"], PALETA))
CORES_REGIAO = dict(zip(["Norte", "Nordeste", "Centro-oeste", "Sul", "Sudeste"], PALETA))
ESCALA = ["#EEF7F5", COR, "#003D33"]   # mapas de calor
MIN_GRUPO = 10          # grupos menores que isso não aparecem nas médias

st.set_page_config(page_title="Raio-X do mercado de dados 2024/25", page_icon="📊", layout="wide")

# Gráficos sem a barra de ferramentas (câmera, lupa, setas)
CONFIG_GRAFICO = {"displayModeBar": False}


# ---------------------------------------------------------------------------
# Dados
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner="Carregando e tratando a base...")
def carregar() -> pd.DataFrame:
    """Lê e trata a base com as mesmas funções do notebook.

    No computador, usa o CSV completo de data/raw/. Online, onde esse arquivo
    não existe, usa a versão leve de data/dashboard/ e aplica o mesmo tratamento.
    """
    if glob.glob(os.path.join(RAW_DIR, "*.csv")):
        return tr.tratar_base(tr.carregar_base(RAW_DIR))
    df = pd.read_csv(BASE_LEVE, low_memory=False)
    df = tr.remover_duplicados(df)
    df = tr.tratar_nulos(df)
    df = tr.converter_salario(df)
    df = tr.padronizar_categorias(df)
    return df


def moeda(v: float) -> str:
    return f"R$ {v:,.0f}".replace(",", ".")


def pct(v: float) -> str:
    """Porcentagem com uma casa decimal e vírgula, como no notebook: 53,7%."""
    if pd.isna(v):
        return ""
    return f"{v:.1f}%".replace(".", ",")


try:
    df_total = carregar()
except FileNotFoundError:
    st.error("Base não encontrada. Coloque o CSV do Kaggle em `data/raw/` e recarregue a página.")
    st.stop()


# ---------------------------------------------------------------------------
# Filtros (barra lateral)
# ---------------------------------------------------------------------------

CHAVES_FILTRO = ["nivel", "genero", "regiao", "cargo", "modelo_atual"]


def limpar_filtros():
    for chave in CHAVES_FILTRO:
        st.session_state[chave] = []


st.sidebar.header("Filtros")
st.sidebar.caption("Deixe um filtro vazio para considerar todos.")
st.sidebar.button("Limpar todos os filtros", on_click=limpar_filtros, width="stretch")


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

NOMES_FILTRO = {"nivel": "Nível", "genero": "Gênero", "regiao": "Região",
                "cargo": "Cargo", "modelo_atual": "Modelo de trabalho"}
ATIVOS = {NOMES_FILTRO[c]: v for c, v in [("nivel", f_nivel), ("genero", f_genero), ("regiao", f_regiao),
                                          ("cargo", f_cargo), ("modelo_atual", f_modelo)] if v}

st.sidebar.divider()
st.sidebar.markdown(f"**{len(df):,}** de {len(df_total):,} respostas selecionadas".replace(",", "."))

st.sidebar.divider()
st.sidebar.subheader("Sobre o projeto")
st.sidebar.markdown(
    "Análise exploratória da pesquisa **State of Data Brazil 2024/2025**, da Data Hackers, "
    "feita no Desafio do Módulo 3 (Python).\n\n"
    "- [Código no GitHub](https://github.com/EdvanilsonBS/analise-mercado-dados-brasil-2024-25)\n"
    "- [Edvanilson Bezerra no LinkedIn](https://www.linkedin.com/in/edivanilson-bezerra/)\n"
    "- [Base no Kaggle](https://www.kaggle.com/datasets/datahackers/state-of-data-brazil-20242025)"
)


# ---------------------------------------------------------------------------
# Cabeçalho e indicadores
# ---------------------------------------------------------------------------

st.title("Raio-X do mercado de dados no Brasil 2024/25")
st.caption("Análise exploratória da pesquisa State of Data Brazil 2024/2025 (Data Hackers). "
           "Salários estimados pelo ponto médio de cada faixa.")

if ATIVOS:
    resumo = " · ".join(f"**{nome}:** {', '.join(map(str, valores))}" for nome, valores in ATIVOS.items())
    st.info(f"🔎 Filtros ativos: {resumo}  \nTodos os números e gráficos abaixo mostram só essas respostas.")

if len(df) == 0:
    st.warning("Nenhuma resposta com esses filtros. Remova algum filtro na barra lateral.")
    st.stop()
if len(df) < 30:
    st.info("Poucas respostas com esses filtros: os números podem variar muito.")

def indicadores(dados: pd.DataFrame) -> dict:
    """Os 4 indicadores principais de um grupo de respostas (None quando não há dados)."""
    salarios = tr.recorte_salario(dados)["salario"]
    modelo = dados["modelo_atual"].dropna()
    satisf = dados["satisfeito"].dropna()
    ia = dados[["ia_gratuita", "ia_paga_propria", "ia_paga_empresa", "ia_copilot"]].dropna()
    return {
        "Salário médio": salarios.mean() if len(salarios) else None,
        "Trabalham 100% remoto": (modelo == "Remoto").mean() * 100 if len(modelo) else None,
        "Satisfeitos com a empresa": satisf.astype(float).mean() * 100 if len(satisf) else None,
        "Usam IA generativa": (ia.sum(axis=1) > 0).mean() * 100 if len(ia) else None,
    }


ind = indicadores(df)
ind_geral = indicadores(df_total)


def diferenca(nome: str):
    """Texto da diferença em relação à base completa (só aparece com filtro ativo)."""
    atual, geral = ind[nome], ind_geral[nome]
    if not ATIVOS or atual is None or geral is None:
        return None
    if nome == "Salário médio":
        return f"{(atual / geral - 1) * 100:+.1f}%".replace(".", ",")
    return f"{atual - geral:+.1f}".replace(".", ",") + " pontos"


# Cartões lado a lado que quebram de linha quando a tela é estreita (como flex-wrap no CSS)
with st.container(horizontal=True, wrap=True, gap="small"):
    st.metric("Respondentes", f"{len(df):,}".replace(",", "."), border=True, width="stretch")
    for nome in ind:
        valor = ind[nome]
        texto = "–" if valor is None else (moeda(valor) if nome == "Salário médio" else pct(valor))
        st.metric(nome, texto, delta=diferenca(nome), border=True, width="stretch",
                  delta_description="em relação ao total" if diferenca(nome) else None)
if ATIVOS:
    st.caption("O total é a pesquisa inteira, sem filtros. Nas porcentagens, a diferença é em pontos: "
               "de 45,7% para 40,7% são 5 pontos a menos.")


def media_por(dados: pd.DataFrame, grupo, minimo: int = MIN_GRUPO) -> pd.DataFrame:
    """Salário médio e contagem por grupo, ignorando grupos pequenos demais."""
    r = (dados.groupby(grupo, observed=True)["salario"]
         .agg(media="mean", pessoas="count").reset_index())
    return r[r["pessoas"] >= minimo]


def rotulo(r: pd.DataFrame) -> pd.Series:
    """Texto da barra: salário médio e quantas pessoas entraram na conta."""
    if r.empty:
        return pd.Series(dtype=str)
    return r["media"].map(moeda).astype(str) + "<br>" + r["pessoas"].map(lambda n: f"{n:,} pessoas".replace(",", ".")).astype(str)


def mil(v: float) -> str:
    """Valor em milhares, como nos rótulos do notebook: 4,1 mil."""
    return f"{v / 1000:.1f} mil".replace(".", ",")


def cor_do_texto(cor: str) -> str:
    """Texto branco sobre cores escuras e quase preto sobre cores claras (igual ao notebook)."""
    r, g, b = (int(cor[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return "white" if 0.2126 * r + 0.7152 * g + 0.0722 * b < 0.45 else "#1A1A1A"


def texto_dentro(fig):
    """Rótulos no meio das barras, com a cor de texto certa para cada cor de barra."""
    fig.update_traces(textposition="inside", insidetextanchor="middle", textangle=0,
                      selector=dict(type="bar"))
    for trace in fig.data:
        if trace.type == "bar" and isinstance(trace.marker.color, str):
            trace.textfont = dict(color=cor_do_texto(trace.marker.color))
    return fig


def sem_dados(container, r: pd.DataFrame) -> bool:
    """Quando os filtros deixam poucos dados, mostra um aviso no lugar do gráfico."""
    if r.empty:
        container.info(f"Poucas respostas para este gráfico com esses filtros "
                       f"(cada grupo precisa de pelo menos {MIN_GRUPO} pessoas).")
        return True
    return False


def legenda(container, texto: str):
    """As frases de leitura valem para a base completa; com filtro, isso fica avisado."""
    if ATIVOS:
        container.caption(f"Na base completa (sem filtros): {texto}")
    else:
        container.caption(texto)


def layout(fig, altura=420, fora=True):
    """Ajustes comuns a todos os gráficos. Funciona no tema claro e no escuro."""
    fig.update_layout(height=altura, margin=dict(l=10, r=40, t=70, b=10),
                      legend_title_text="", separators=",.")   # números no padrão brasileiro
    if fora:
        fig.update_traces(textangle=0, textposition="outside", cliponaxis=False, selector=dict(type="bar"))
    else:
        fig.update_traces(textangle=0, selector=dict(type="bar"))
    # Texto ao passar o mouse: sem "text=", com ":" e números arredondados
    for trace in fig.data:
        if trace.type != "bar" or not trace.hovertemplate:
            continue
        dica = trace.hovertemplate.replace("<br>text=%{text}", "").replace("=", ": ")
        valor = "%{x}" if trace.orientation == "h" else "%{y}"
        formato = ",.0f" if "Salário" in dica else ".1f"
        sufixo = "%" if "% d" in dica else ""
        trace.hovertemplate = dica.replace(valor, valor[:-1] + ":" + formato + "}" + sufixo)
    return fig


aba1, aba2, aba3, aba4, aba5 = st.tabs(["Salário", "Equidade", "Modelo de trabalho", "Formação e IA",
                                         "Comparar grupos"])

# ---------------------------------------------------------------------------
# Aba 1: salário por senioridade e cargo (P1)
# ---------------------------------------------------------------------------
with aba1:
    st.markdown("#### P1 · Quanto o cargo e a senioridade pesam no salário?")
    c1, c2 = st.columns(2)

    r = media_por(sal, "nivel")
    if not sem_dados(c1, r):
        # Como o Gráfico 3 do notebook: caixas (boxplot) e a média marcada com losangos
        niveis = [n for n in tr.ORDEM_NIVEL if n in set(r["nivel"].astype(str))]
        base = sal[sal["nivel"].astype(str).isin(niveis)].copy()
        base["nivel"] = base["nivel"].astype(str)
        fig = px.box(base, x="nivel", y="salario", color="nivel", points="outliers",
                     color_discrete_map=CORES_NIVEL, category_orders={"nivel": niveis},
                     labels={"nivel": "Nível", "salario": "Salário mensal estimado (R$)"},
                     title="Salário mensal estimado por nível de senioridade")
        for trace in fig.data:
            trace.fillcolor = trace.marker.color
            trace.line.color = "#333333"
            trace.marker.opacity = 0          # esconde os casos fora do padrão, como showfliers=False
        medias = r.assign(nivel=r["nivel"].astype(str)).set_index("nivel").loc[niveis, "media"]
        fig.add_scatter(x=niveis, y=medias.values, name="Média", mode="lines+markers",
                        line=dict(color="#555555", dash="dash"),
                        marker=dict(symbol="diamond", size=10, color="#555555"),
                        hovertemplate="Média: R$ %{y:,.0f}<extra></extra>")
        for nivel, valor in medias.items():
            fig.add_annotation(x=nivel, y=valor, text=f"Média<br>{moeda(valor)}", showarrow=False,
                               xshift=-42, yshift=18, font=dict(size=11, color="#1A1A1A"),
                               bgcolor="rgba(255,255,255,0.9)")
        c1.plotly_chart(layout(fig), width="stretch", config=CONFIG_GRAFICO)
        legenda(c1, "Cada degrau de senioridade aumenta o salário; o salto Júnior → Pleno quase dobra a renda. "
                    "A linha no meio de cada caixa é a mediana; o losango, a média.")

    principais = ["Analista de BI", "Analista de Dados", "Analista de Negócios", "Analytics Engineer",
                  "Cientista de Dados", "Engenheiro de Dados", "Engenheiro de ML/IA"]   # os mesmos do notebook
    r = media_por(sal[sal["cargo"].isin(principais)], ["cargo", "nivel"], minimo=5)
    r = r[r["nivel"] != "Gestor"]
    if len(r):
        pv = r.pivot(index="cargo", columns="nivel", values="media")
        pv = pv[[n for n in ["Júnior", "Pleno", "Sênior"] if n in pv.columns]]
        if "Sênior" in pv.columns:
            pv = pv.sort_values("Sênior")
        fig = px.imshow((pv / 1000).round(1), text_auto=".1f", aspect="auto", color_continuous_scale=ESCALA,
                        labels={"x": "Nível", "y": "Cargo", "color": "R$ mil"},
                        title="Salário médio (R$ mil) por cargo e nível")
        c2.plotly_chart(layout(fig), width="stretch", config=CONFIG_GRAFICO)
        c2.caption("Células com menos de 5 pessoas ficam em branco.")
    else:
        c2.info("Poucos dados para o cruzamento cargo × nível com esses filtros.")

# ---------------------------------------------------------------------------
# Aba 2: gênero, raça/cor e região (P2)
# ---------------------------------------------------------------------------
with aba2:
    st.markdown("#### P2 · O salário é igual para todos? Diferenças por gênero, raça/cor e região")
    c1, c2 = st.columns(2)

    mf = sal[sal["genero"].isin(["Masculino", "Feminino"])]
    r = media_por(mf, ["nivel", "genero"])
    if not sem_dados(c1, r):
        fig = px.bar(r, x="nivel", y="media", color="genero", barmode="group", text=r["media"].map(mil),
                     color_discrete_map=CORES_GENERO, hover_data={"pessoas": True},
                     category_orders={"nivel": tr.ORDEM_NIVEL, "genero": ["Masculino", "Feminino"]},
                     labels={"nivel": "Nível", "media": "Salário médio (R$)", "genero": "Gênero", "pessoas": "Pessoas"},
                     title="Salário médio por gênero em cada nível")
        c1.plotly_chart(layout(fig), width="stretch", config=CONFIG_GRAFICO)
        legenda(c1, "Iguais no início da carreira; a diferença cresce no Sênior e no Gestor.")

    ordem_raca = ["Branca", "Parda", "Preta", "Amarela"]
    r = media_por(sal[sal["raca_cor"].isin(ordem_raca)], "raca_cor")
    if not sem_dados(c2, r):
        texto = "R$ " + r["media"].map(mil) + "<br>(n=" + r["pessoas"].astype(str) + ")"
        fig = px.bar(r, x="raca_cor", y="media", text=texto, color="raca_cor",
                     color_discrete_map=dict(zip(ordem_raca, PALETA)),
                     category_orders={"raca_cor": ordem_raca}, hover_data={"pessoas": True},
                     labels={"raca_cor": "Raça/cor (autodeclarada)", "media": "Salário médio (R$)", "pessoas": "Pessoas"},
                     title="Salário médio por raça/cor")
        media_raca = sal[sal["raca_cor"].isin(ordem_raca)]["salario"].mean()
        fig.add_hline(y=media_raca, line_dash="dash", line_color="#555555")
        fig.add_annotation(xref="paper", yref="paper", x=0.01, y=0.99, showarrow=False, xanchor="left",
                           text=f"- - -  Média geral: {moeda(media_raca)}", font=dict(size=12, color="#1A1A1A"),
                           bgcolor="rgba(255,255,255,0.9)")
        fig.update_yaxes(range=[0, r["media"].max() * 1.3])
        fig.update_layout(showlegend=False)
        c2.plotly_chart(texto_dentro(layout(fig, fora=False)), width="stretch", config=CONFIG_GRAFICO)
        c2.caption("Indígena, Outra e “Prefiro não informar” ficam de fora por terem poucas respostas.")

    r = media_por(sal[sal["regiao"] != "Exterior"], "regiao").sort_values("media", ascending=False)
    if not sem_dados(st, r):
        texto = r["media"].map(moeda) + "  (n=" + r["pessoas"].astype(str) + ")"
        fig = px.bar(r, x="media", y="regiao", orientation="h", text=texto, color="regiao",
                     color_discrete_map=CORES_REGIAO, hover_data={"pessoas": True},
                     labels={"regiao": "Região", "media": "Salário médio estimado (R$)", "pessoas": "Pessoas"},
                     title="Salário médio por região")
        media_brasil = sal["salario"].mean()
        fig.add_vline(x=media_brasil, line_dash="dash", line_color="#555555",
                      annotation_text=f"Média Brasil: {moeda(media_brasil)}", annotation_position="top")
        fig.update_layout(showlegend=False)
        st.plotly_chart(texto_dentro(layout(fig, 360, fora=False)), width="stretch", config=CONFIG_GRAFICO)
        st.caption("Diferenças mostram associação, não causa: cargo, setor e experiência não foram controlados.")

# ---------------------------------------------------------------------------
# Aba 3: modelo de trabalho e satisfação (P3)
# ---------------------------------------------------------------------------
with aba3:
    st.markdown("#### P3 · Qual modelo de trabalho as pessoas têm, qual preferem e como isso se liga à satisfação?")
    c1, c2 = st.columns(2)

    atual = df["modelo_atual"].value_counts(normalize=True).reindex(tr.ORDEM_MODELO) * 100
    ideal = df["modelo_ideal"].value_counts(normalize=True).reindex(tr.ORDEM_MODELO) * 100
    comp = pd.DataFrame({"Atual": atual, "Ideal": ideal}).reset_index(names="modelo") \
             .melt(id_vars="modelo", var_name="Cenário", value_name="pct")
    fig = px.bar(comp, x="modelo", y="pct", color="Cenário", barmode="group",
                 text=comp["pct"].map(pct), color_discrete_sequence=[COR, COR_2],
                 labels={"modelo": "Modelo de trabalho", "pct": "% dos respondentes"},
                 title="Como é hoje x como gostariam que fosse")
    c1.plotly_chart(layout(fig), width="stretch", config=CONFIG_GRAFICO)
    legenda(c1, "Quase ninguém quer o presencial; o híbrido flexível é o maior desejo não atendido.")

    sat = pd.crosstab(df["modelo_atual"], df["satisfeito"], normalize="index").reindex(tr.ORDEM_MODELO) * 100
    if True in sat.columns and False in sat.columns:
        s = sat.rename(columns={True: "Satisfeitos", False: "Insatisfeitos"}).reset_index(names="modelo") \
               .melt(id_vars="modelo", value_vars=["Satisfeitos", "Insatisfeitos"], var_name="Situação", value_name="pct")
        fig = px.bar(s, x="modelo", y="pct", color="Situação", text=s["pct"].map(lambda v: f"{v:.0f}%"),
                     color_discrete_map={"Satisfeitos": COR, "Insatisfeitos": COR_2},
                     labels={"modelo": "Modelo de trabalho atual", "pct": "% dos respondentes"},
                     title="Satisfação com a empresa por modelo de trabalho")
        fig = texto_dentro(layout(fig, fora=False))
        fig.update_layout(legend=dict(orientation="h", y=-0.25, x=0.5, xanchor="center"))
        c2.plotly_chart(fig, width="stretch", config=CONFIG_GRAFICO)
        legenda(c2, "Quanto mais flexível o modelo, maior a satisfação.")

    mf = df[df["genero"].isin(["Masculino", "Feminino"])].dropna(subset=["modelo_ideal"])
    if len(mf):
        g = pd.crosstab(mf["genero"], mf["modelo_ideal"], normalize="index").reindex(columns=tr.ORDEM_MODELO) * 100
        g = g.reset_index().melt(id_vars="genero", var_name="modelo", value_name="pct")
        fig = px.bar(g, x="modelo", y="pct", color="genero", barmode="group", text=g["pct"].map(pct),
                     color_discrete_map=CORES_GENERO,
                     labels={"modelo": "Modelo de trabalho ideal", "pct": "% dentro de cada gênero", "genero": "Gênero"},
                     title="Modelo de trabalho ideal por gênero")
        st.plotly_chart(layout(fig, 380), width="stretch", config=CONFIG_GRAFICO)
        legenda(st, "Mulheres preferem mais o remoto; homens, o híbrido flexível.")

# ---------------------------------------------------------------------------
# Aba 4: formação (P4) e IA generativa (P5)
# ---------------------------------------------------------------------------
with aba4:
    c1, c2 = st.columns(2)
    c1.markdown("#### P4 · Vale a pena investir em formação acadêmica?")
    c2.markdown("#### P5 · Como a IA é usada, e quem paga?")

    r = media_por(sal, "escolaridade")
    if not sem_dados(c1, r):
        fig = px.bar(r, x="media", y="escolaridade", orientation="h", text="R$ " + r["media"].map(mil),
                     color_discrete_sequence=[COR], hover_data={"pessoas": True},
                     category_orders={"escolaridade": tr.ORDEM_ESCOLARIDADE},
                     labels={"escolaridade": "Nível de ensino", "media": "Salário médio (R$)", "pessoas": "Pessoas"},
                     title="Salário médio por nível de ensino")
        fig.update_xaxes(range=[0, r["media"].max() * 1.25])
        c1.plotly_chart(layout(fig), width="stretch", config=CONFIG_GRAFICO)
        legenda(c1, "O mestrado é o nível de ensino com a maior média salarial.")

    nomes_ia = {"ia_gratuita": "Usa versões gratuitas", "ia_copilot": "Usa ferramentas tipo Copilot",
                "ia_paga_empresa": "Empresa paga a ferramenta", "ia_paga_propria": "Paga do próprio bolso",
                "ia_nao_usa": "Não usa IA generativa"}
    ia = df[list(nomes_ia)].dropna()
    if len(ia):
        uso = (ia.mean() * 100).rename(index=nomes_ia).sort_values().reset_index()
        uso.columns = ["uso", "pct"]
        uso["tipo"] = uso["uso"].map(lambda u: "Não usa" if u.startswith("Não") else "Usa")
        fig = px.bar(uso, x="pct", y="uso", orientation="h", color="tipo", text=uso["pct"].map(pct),
                     color_discrete_map={"Usa": COR, "Não usa": COR_2},
                     labels={"uso": "Tipo de uso", "pct": "% dos respondentes", "tipo": ""},
                     title=f"Uso de IA generativa no trabalho (n={len(ia):,})".replace(",", "."))
        fig.update_xaxes(range=[0, uso["pct"].max() * 1.15])
        c2.plotly_chart(layout(fig), width="stretch", config=CONFIG_GRAFICO)
        c2.caption("Múltipla escolha: a soma passa de 100%.")
        legenda(c2, "Poucas empresas pagam pela ferramenta.")

# ---------------------------------------------------------------------------
# Aba 5: comparar grupos lado a lado
# ---------------------------------------------------------------------------
with aba5:
    st.markdown("#### Compare grupos lado a lado")
    st.markdown("Escolha **o que comparar** e **quais grupos**. Os filtros da barra lateral continuam valendo.")
    dimensoes = {"Região": "regiao", "Gênero": "genero", "Nível": "nivel", "Cargo": "cargo",
                 "Modelo de trabalho atual": "modelo_atual", "Raça/cor": "raca_cor",
                 "Nível de ensino": "escolaridade"}
    c1, c2 = st.columns([1, 2])
    nome_dim = c1.selectbox("Comparar por", list(dimensoes))
    coluna = dimensoes[nome_dim]

    contagem = df[coluna].dropna().astype(str).value_counts()
    disponiveis = contagem[contagem >= MIN_GRUPO].index.tolist()
    if isinstance(df[coluna].dtype, pd.CategoricalDtype):   # nível, ensino e modelo: ordem natural
        disponiveis = [str(c) for c in df[coluna].cat.categories if str(c) in disponiveis]
    grupos = c2.multiselect("Grupos (de 2 a 4)", disponiveis, default=disponiveis[:2],
                            max_selections=4, placeholder="Escolha os grupos",
                            key=f"comparar_{coluna}_{'|'.join(disponiveis)}")   # recomeça se a lista mudar

    if len(grupos) < 2:
        st.info("Escolha pelo menos 2 grupos para comparar.")
    else:
        dados = df[df[coluna].astype(str).isin(grupos)].copy()
        dados["grupo"] = dados[coluna].astype(str)
        cores_grupo = dict(zip(grupos, PALETA))

        # Tabela: um grupo por linha
        linhas = []
        for g in grupos:
            parte = dados[dados["grupo"] == g]
            i = indicadores(parte)
            linhas.append({"Grupo": g, "Respondentes": f"{len(parte):,}".replace(",", "."),
                           "Salário médio": moeda(i["Salário médio"]) if i["Salário médio"] else "–",
                           "100% remoto": pct(i["Trabalham 100% remoto"]) if i["Trabalham 100% remoto"] is not None else "–",
                           "Satisfeitos": pct(i["Satisfeitos com a empresa"]) if i["Satisfeitos com a empresa"] is not None else "–",
                           "Usam IA": pct(i["Usam IA generativa"]) if i["Usam IA generativa"] is not None else "–"})
        st.dataframe(pd.DataFrame(linhas), hide_index=True, width="stretch")

        g1, g2 = st.columns(2)

        # Salário médio por nível, um grupo ao lado do outro
        if coluna != "nivel":
            r = media_por(tr.recorte_salario(dados), ["nivel", "grupo"])
            titulo = "Salário médio por nível"
            eixo_x = "nivel"
        else:
            r = media_por(tr.recorte_salario(dados), ["grupo"])
            titulo = "Salário médio"
            eixo_x = "grupo"
        if len(r):
            texto = r["media"].map(lambda v: f"{v / 1000:.1f} mil".replace(".", ","))
            fig = px.bar(r, x=eixo_x, y="media", color="grupo", barmode="group", text=texto,
                         color_discrete_map=cores_grupo, hover_data={"pessoas": True},
                         category_orders={"nivel": tr.ORDEM_NIVEL, "grupo": grupos},
                         labels={"nivel": "Nível", "grupo": nome_dim, "media": "Salário médio (R$)", "pessoas": "Pessoas"},
                         title=titulo)
            fig.update_yaxes(range=[0, r["media"].max() * 1.25])
            g1.plotly_chart(layout(fig), width="stretch", config=CONFIG_GRAFICO)
            g1.caption(f"Passe o mouse na barra para ver quantas pessoas entraram na conta. "
                       f"Grupos com menos de {MIN_GRUPO} pessoas em um nível não aparecem.")

        # Modelo de trabalho ideal dentro de cada grupo
        mi = dados.dropna(subset=["modelo_ideal"])
        if len(mi):
            t = pd.crosstab(mi["grupo"], mi["modelo_ideal"], normalize="index").reindex(columns=tr.ORDEM_MODELO) * 100
            t = t.reset_index().melt(id_vars="grupo", var_name="modelo", value_name="pct")
            fig = px.bar(t, x="modelo", y="pct", color="grupo", barmode="group",
                         text=t["pct"].map(pct), color_discrete_map=cores_grupo,
                         category_orders={"grupo": grupos},
                         labels={"modelo": "Modelo de trabalho ideal", "pct": "% dentro de cada grupo", "grupo": nome_dim},
                         title="Modelo de trabalho que gostariam de ter")
            g2.plotly_chart(layout(fig), width="stretch", config=CONFIG_GRAFICO)
            g2.caption("Cada grupo soma 100%.")

        if coluna in [c for c, v in [("nivel", f_nivel), ("genero", f_genero), ("regiao", f_regiao),
                                     ("cargo", f_cargo), ("modelo_atual", f_modelo)] if v]:
            st.warning(f"O filtro de {nome_dim} na barra lateral limita os grupos disponíveis aqui. "
                       "Para comparar todos, deixe esse filtro vazio.")

st.divider()
st.caption("Fonte: State of Data Brazil 2024/2025 · Data Hackers (Kaggle). Amostra voluntária; "
           f"médias só para grupos com pelo menos {MIN_GRUPO} pessoas. Projeto: Desafio Módulo 3 · Python.")