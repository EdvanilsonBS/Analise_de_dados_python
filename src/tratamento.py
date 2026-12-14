"""
Funções de extração e tratamento da base State of Data Brazil 2024/2025.

Usadas pelo notebook (notebooks/analise_exploratoria.ipynb) e pelo
dashboard (app.py), para que os dois partam exatamente da mesma base tratada.

Uso rápido:
    from src.tratamento import carregar_base, tratar_base
    df_raw = carregar_base("data/raw")
    df = tratar_base(df_raw)
"""

import glob
import os

import pandas as pd

# ---------------------------------------------------------------------------
# Constantes: decisões de tratamento em um só lugar
# ---------------------------------------------------------------------------

KAGGLE_DATASET = "datahackers/state-of-data-brazil-20242025"

MAPA_COLUNAS = {
    "0.a_token": "id",
    "1.a_idade": "idade",
    "1.a.1_faixa_idade": "faixa_idade",
    "1.b_genero": "genero",
    "1.c_cor/raca/etnia": "raca_cor",
    "1.i.2_regiao_onde_mora": "regiao",
    "1.l_nivel_de_ensino": "escolaridade",
    "1.m_área_de_formação": "area_formacao",
    "2.a_situação_de_trabalho": "situacao_trabalho",
    "2.b_setor": "setor",
    "2.d_atua_como_gestor": "gestor",
    "2.f_cargo_atual": "cargo",
    "2.g_nivel": "nivel",
    "2.h_faixa_salarial": "faixa_salarial",
    "2.i_tempo_de_experiencia_em_dados": "exp_dados",
    "2.k_satisfeito_atualmente": "satisfeito",
    "2.n_planos_de_mudar_de_emprego_6m": "plano_mudar",
    "2.r_modelo_de_trabalho_atual": "modelo_atual",
    "2.s_modelo_de_trabalho_ideal": "modelo_ideal",
    "4.a.1_atuacao_em_dados": "atuacao",
    "4.e_linguagem_mais_usada": "linguagem",
    "4.m.1 Não uso soluções de AI Generativa com foco em produtividade": "ia_nao_usa",
    "4.m.2 Uso soluções gratuitas de AI Generativa com foco em produtividade": "ia_gratuita",
    "4.m.3 Uso e pago pelas soluções de AI Generativa com foco em produtividade": "ia_paga_propria",
    "4.m.4 A empresa que trabalho paga pelas soluções de AI Generativa com foco em produtividade": "ia_paga_empresa",
    "4.m.5 Uso soluções do tipo Copilot": "ia_copilot",
}

# Ponto médio de cada faixa salarial; a faixa aberta "acima de 40 mil" vira 45 mil
PONTO_MEDIO_SALARIO = {
    "Menos de R$ 1.000/mês": 500,
    "de R$ 1.001/mês a R$ 2.000/mês": 1_500,
    "de R$ 2.001/mês a R$ 3.000/mês": 2_500,
    "de R$ 3.001/mês a R$ 4.000/mês": 3_500,
    "de R$ 4.001/mês a R$ 6.000/mês": 5_000,
    "de R$ 6.001/mês a R$ 8.000/mês": 7_000,
    "de R$ 8.001/mês a R$ 12.000/mês": 10_000,
    "de R$ 12.001/mês a R$ 16.000/mês": 14_000,
    "de R$ 16.001/mês a R$ 20.000/mês": 18_000,
    "de R$ 20.001/mês a R$ 25.000/mês": 22_500,
    "de R$ 25.001/mês a R$ 30.000/mês": 27_500,
    "de R$ 30.001/mês a R$ 40.000/mês": 35_000,
    "Acima de R$ 40.001/mês": 45_000,
}

RENOMEAR_MODELO = {
    "Modelo 100% remoto": "Remoto",
    "Modelo híbrido flexível (o funcionário tem liberdade para escolher quando estar no escritório presencialmente)": "Híbrido flexível",
    "Modelo híbrido com dias fixos de trabalho presencial": "Híbrido fixo",
    "Modelo 100% presencial": "Presencial",
}

RENOMEAR_CARGO = {
    "Analista de Dados/Data Analyst": "Analista de Dados",
    "Cientista de Dados/Data Scientist": "Cientista de Dados",
    "Engenheiro de Dados/Data Engineer/Data Architect": "Engenheiro de Dados",
    "Analista de BI/BI Analyst": "Analista de BI",
    "Analista de Negócios/Business Analyst": "Analista de Negócios",
    "Desenvolvedor/ Engenheiro de Software/ Analista de Sistemas": "Dev / Eng. Software",
    "Engenheiro de Machine Learning/ML Engineer/AI Engineer": "Engenheiro de ML/IA",
    "Data Product Manager/ Product Manager (PM/APM/DPM/GPM/PO)": "Product Manager",
    "Analista de Suporte/Analista Técnico": "Analista de Suporte",
    "Arquiteto de Dados/Data Architect": "Arquiteto de Dados",
    "Outras Engenharias (não inclui dev)": "Outras Engenharias",
}

ORDEM_NIVEL = ["Júnior", "Pleno", "Sênior", "Gestor"]
ORDEM_ESCOLARIDADE = [
    "Estudante de Graduação", "Não tenho graduação formal", "Graduação/Bacharelado",
    "Pós-graduação", "Mestrado", "Doutorado ou Phd",
]
ORDEM_MODELO = ["Presencial", "Híbrido fixo", "Híbrido flexível", "Remoto"]


# ---------------------------------------------------------------------------
# Extração
# ---------------------------------------------------------------------------

def carregar_base(raw_dir: str) -> pd.DataFrame:
    """Lê o CSV da pasta raw_dir. Se a pasta estiver vazia, baixa a base pelo kagglehub."""
    arquivos = glob.glob(os.path.join(raw_dir, "*.csv"))
    if not arquivos:
        import shutil
        import kagglehub
        caminho = kagglehub.dataset_download(KAGGLE_DATASET)
        for f in glob.glob(os.path.join(caminho, "*.csv")):
            shutil.copy(f, raw_dir)
        arquivos = glob.glob(os.path.join(raw_dir, "*.csv"))
    if not arquivos:
        raise FileNotFoundError(f"Nenhum CSV encontrado em {raw_dir}.")
    return pd.read_csv(arquivos[0], low_memory=False)


# ---------------------------------------------------------------------------
# Tratamento: uma função por decisão
# ---------------------------------------------------------------------------

def selecionar_e_renomear(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Mantém só as colunas da análise e troca os nomes por nomes curtos em snake_case."""
    return df_raw[list(MAPA_COLUNAS)].rename(columns=MAPA_COLUNAS).copy()


def remover_duplicados(df: pd.DataFrame) -> pd.DataFrame:
    """Remove linhas 100% idênticas, mantendo a primeira ocorrência de cada uma."""
    return df.drop_duplicates(keep="first")


def resumo_nulos(df: pd.DataFrame) -> pd.DataFrame:
    """Tabela com a quantidade e o % de nulos das colunas que têm algum nulo."""
    nulos = df.isna().sum().to_frame("nulos")
    nulos["%"] = (nulos["nulos"] / len(df) * 100).round(1)
    return nulos[nulos["nulos"] > 0].sort_values("nulos", ascending=False)


def tratar_nulos(df: pd.DataFrame) -> pd.DataFrame:
    """
    Trata os nulos conforme o fluxo do questionário:
    - gestores não respondem nível técnico -> nível "Gestor";
    - quem mora fora do Brasil não tem região -> "Exterior".
    Os demais nulos (desempregados, perguntas condicionais) são mantidos.
    """
    df = df.copy()
    df.loc[df["gestor"].isin([True, "True"]), "nivel"] = "Gestor"
    df["regiao"] = df["regiao"].fillna("Exterior")
    return df


def converter_salario(df: pd.DataFrame) -> pd.DataFrame:
    """Cria a coluna numérica 'salario' com o ponto médio da faixa salarial."""
    df = df.copy()
    df["salario"] = df["faixa_salarial"].map(PONTO_MEDIO_SALARIO)
    sem_mapa = df.loc[df["faixa_salarial"].notna() & df["salario"].isna(), "faixa_salarial"].unique()
    if len(sem_mapa):
        raise ValueError(f"Faixas salariais sem mapeamento: {list(sem_mapa)}")
    return df


def padronizar_categorias(df: pd.DataFrame) -> pd.DataFrame:
    """Encurta rótulos, ajusta tipos booleanos e ordena as categorias."""
    df = df.copy()
    df["modelo_atual"] = df["modelo_atual"].replace(RENOMEAR_MODELO)
    df["modelo_ideal"] = df["modelo_ideal"].replace(RENOMEAR_MODELO)
    df["cargo"] = df["cargo"].replace(RENOMEAR_CARGO)
    for col in ["satisfeito", "gestor"]:
        # "boolean" é o tipo booleano do pandas que aceita nulo
        df[col] = df[col].map({True: True, False: False, "True": True, "False": False}).astype("boolean")
    df["nivel"] = pd.Categorical(df["nivel"], categories=ORDEM_NIVEL, ordered=True)
    df["escolaridade"] = pd.Categorical(df["escolaridade"], categories=ORDEM_ESCOLARIDADE, ordered=True)
    return df


def tratar_base(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Aplica todo o tratamento, na ordem do notebook, e devolve a base tratada."""
    df = selecionar_e_renomear(df_raw)
    df = remover_duplicados(df)
    df = tratar_nulos(df)
    df = converter_salario(df)
    df = padronizar_categorias(df)
    return df


def recorte_salario(df: pd.DataFrame) -> pd.DataFrame:
    """Só quem informou faixa salarial: o recorte usado nas análises de salário."""
    return df.dropna(subset=["salario"]).copy()
