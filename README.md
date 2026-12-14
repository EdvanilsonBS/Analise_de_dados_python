# 📊 Raio-X do Mercado de Dados no Brasil 2024/25

Análise exploratória (EDA) da pesquisa **State of Data Brazil 2024/2025**, com 5.215 respostas válidas de profissionais de dados. Investiguei como salário, senioridade, gênero, região, formação, modelo de trabalho e uso de IA se relacionam. Os principais achados: **um Sênior ganha ~3,5x o que ganha um Júnior**, **mulheres sênior recebem ~17% menos que homens no mesmo nível**, **pessoas pretas ganham ~22% menos que pessoas brancas** e **94% já usam IA generativa no trabalho, mas só 19% com ferramenta paga pela empresa**.

---

## 🧭 Contexto

O [State of Data Brazil](https://www.kaggle.com/datasets/datahackers/state-of-data-brazil-20242025) é a maior pesquisa sobre o perfil dos profissionais de dados no país, conduzida pela comunidade **Data Hackers**. Ela cobre quem são esses profissionais, onde trabalham, quanto ganham, quais ferramentas usam e como enxergam a carreira.

Entender esse cenário ajuda quem está entrando na área a planejar a carreira, ajuda empresas a atrair e reter talentos e mostra os desafios de diversidade e equidade (de gênero e raça) do setor.

## ❓ Perguntas de negócio

| # | Pergunta | Por que importa |
|---|---|---|
| **P1** | Quanto o **cargo** e a **senioridade** pesam no salário de quem trabalha com dados? | Planejar a carreira e montar faixas salariais |
| **P2** | O salário é igual para todos? Existem diferenças por **gênero**, **raça/cor** e **região**? | Equidade e diversidade no setor |
| **P3** | Qual **modelo de trabalho** as pessoas têm, qual **preferem**, isso **muda entre homens e mulheres** e como se relaciona com a **satisfação**? | Atração e retenção de talentos |
| **P4** | Vale a pena investir em **formação acadêmica**? Como ela se relaciona com o salário? | Decisões de carreira (pós, mestrado, doutorado) |
| **P5** | Como a **IA generativa** está sendo usada no trabalho e **quem paga** por ela? | Nível de adoção e investimento das empresas |

## 🛠️ Ferramentas

- **Python 3**
- **pandas** e **numpy**: tratamento e manipulação
- **scipy**: teste estatístico (qui-quadrado)
- **matplotlib** e **seaborn**: visualizações
- **Jupyter Notebook**
- **kagglehub**: download da base
- **Streamlit** e **Plotly**: dashboard interativo

## 🧹 Tratamento dos dados

- **Seleção de 26 das 403 colunas** relevantes para as perguntas, renomeadas para nomes curtos em `snake_case` (ex.: `2.h_faixa_salarial` → `faixa_salarial`).
- **Remoção de 2 respostas duplicadas.**
- **Nulos tratados conforme a lógica do questionário:** quem está desempregado não responde sobre salário, então essas pessoas ficam de fora só das análises de salário. Gestores não respondem nível técnico, então criei o nível **"Gestor"** e recuperei 1.045 pessoas.
- **Faixa salarial convertida em número** pelo ponto médio de cada faixa (ex.: R$ 8.001–12.000 → R$ 10.000). A faixa "acima de R$ 40 mil" ficou em R$ 45 mil.
- **Padronização** de rótulos longos (cargos e modelos de trabalho) e conversão de nível e escolaridade em **categorias ordenadas**.

Todas as decisões estão justificadas no notebook. O código do tratamento fica em funções reutilizáveis no arquivo [`src/tratamento.py`](src/tratamento.py), usadas tanto pelo notebook quanto pelo dashboard, então os dois partem exatamente da mesma base tratada.

## 📊 Dashboard interativo

Além do notebook, o projeto tem um dashboard em **Streamlit** para explorar os dados sem mexer no código:

- **5 filtros** na barra lateral (nível, gênero, região, cargo e modelo de trabalho), com aviso de quais estão ativos e um botão para limpar todos.
- **Indicadores no topo** (salário médio, % remoto, satisfação e uso de IA) que mostram a diferença em relação ao total da pesquisa quando há filtro.
- **5 abas**: Salário, Equidade, Modelo de trabalho, Formação e IA, e **Comparar grupos**, que coloca de 2 a 4 grupos lado a lado (ex.: Sudeste x Nordeste).
- Cada barra mostra quantas pessoas entraram na conta; grupos com menos de 10 pessoas ficam de fora.

![Dashboard](images/dashboard.png)

## 💡 Principais insights

### P1 · Cargo e senioridade

**1. Senioridade é o principal motor do salário.** O salário quase dobra de Júnior para Pleno, e um Sênior ganha em média **~3,5x** o que ganha um Júnior (R$ 14,6 mil x R$ 4,2 mil).

![Salário por nível](images/03_salario_nivel.png)

**2. Especialização técnica paga mais.** No mesmo nível, **Engenheiros de ML/IA e de Dados** estão no topo: um Engenheiro de ML Sênior ganha em média R$ 20,4 mil, o dobro de um Analista de BI Sênior (R$ 10,3 mil).

![Heatmap cargo x nível](images/04_heatmap_cargo_nivel.png)

### P2 · Equidade: gênero, raça/cor e região

**3. O gap de gênero aparece com a senioridade.** Os salários são iguais no nível Júnior, mas **mulheres Sênior ganham ~17% menos** e **gestoras ~13% menos** que os homens. Além disso, só 23,5% dos respondentes são mulheres.

![Salário por gênero](images/05_salario_genero.png)

**4. Também há desigualdade racial.** Pessoas **pretas** ganham em média **~22% menos** que pessoas brancas (R$ 9,8 mil x R$ 12,5 mil), e pessoas **pardas**, ~14% menos. Entre **gestores**, a diferença para pessoas pretas continua em ~21%.

![Salário por raça/cor](images/07_salario_raca.png)

**5. Onde você mora importa.** O **Sudeste** paga ~46% a mais que o **Norte** (R$ 12,7 mil x R$ 8,7 mil).

![Salário por região](images/06_salario_regiao.png)

### P3 · Modelo de trabalho e satisfação

**6. O presencial é rejeitado; o híbrido flexível é desejo reprimido.** 16,3% trabalham presencialmente, mas **só 1,9% querem isso**. O híbrido flexível é o modelo de 20,5%, mas o desejado por **43,2%**.

![Modelo de trabalho](images/08_modelo_trabalho.png)

**7. Mulheres preferem o remoto; homens, o híbrido flexível.** **53,5% das mulheres** querem trabalhar 100% remoto, contra **43,6% dos homens**, que preferem o **híbrido flexível** (45,0%). A diferença é estatisticamente significativa (teste qui-quadrado, p < 0,001).

![Modelo ideal por gênero](images/09_modelo_ideal_genero.png)

**8. Flexibilidade anda junto com satisfação.** **75%** dos remotos estão satisfeitos com a empresa, contra **50%** dos presenciais.

![Satisfação por modelo](images/10_satisfacao_modelo.png)

### P4 · Formação acadêmica

**9. Pós-graduação compensa, principalmente o mestrado.** Quem tem mestrado ganha em média **R$ 16,4 mil**, ~54% a mais que quem tem só graduação (R$ 10,6 mil). O doutorado não supera o mestrado.

![Salário por escolaridade](images/11_salario_escolaridade.png)

### P5 · IA generativa

**10. A IA generativa já é padrão, mas por conta própria.** **94%** usam alguma solução de IA generativa, a maioria em versões gratuitas (54%). Só **19%** têm a ferramenta paga pela empresa.

![Uso de IA](images/12_uso_ia.png)

## 📁 Estrutura do projeto

```
analise-mercado-dados-brasil-2024-25/
├── data/
│   ├── raw/            # base original (não versionada)
│   └── processed/      # base tratada (gerada pelo notebook)
├── notebooks/
│   └── analise_exploratoria.ipynb
├── images/             # gráficos usados neste README
├── src/
│   └── tratamento.py   # funções de extração e tratamento
├── app.py              # dashboard interativo (Streamlit)
├── requirements.txt
├── .gitignore
└── README.md
```

## ▶️ Como executar

```bash
# 1. Clone o repositório
git clone https://github.com/EdvanilsonBS/analise-mercado-dados-brasil-2024-25.git
cd analise-mercado-dados-brasil-2024-25

# 2. (Opcional) crie um ambiente virtual
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/Mac: source .venv/bin/activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Abra o notebook
jupyter notebook notebooks/analise_exploratoria.ipynb

# 5. Rode o dashboard (abre no navegador)
python -m streamlit run app.py
```

**Sobre a base:** o arquivo (~16 MB) não está no repositório. Você pode:
- baixar manualmente no [Kaggle](https://www.kaggle.com/datasets/datahackers/state-of-data-brazil-20242025) e colocar o `.csv` em `data/raw/`; **ou**
- só rodar o notebook. Se a pasta estiver vazia, ele baixa a base sozinho via `kagglehub`, o que pode exigir login no Kaggle.

## 🚀 Próximos passos

- Comparar com as edições anteriores (2021–2023) para identificar tendências.
- Controlar os gaps de gênero e raça por cargo, setor e experiência (regressão).
- Investigar *por que* a preferência de modelo de trabalho muda entre gêneros.
- Analisar linguagens e ferramentas (SQL, Python, cloud, BI) por área de atuação.
- Publicar o dashboard online no Streamlit Community Cloud.

## ⚠️ Limitações

- A amostra é voluntária (comunidade Data Hackers) e não representa todo o mercado.
- O salário vem em faixas; o ponto médio é uma aproximação.
- As análises mostram associações, não causalidade (os gaps de gênero e raça não foram controlados por cargo, setor e experiência).
- A pesquisa é anônima: só foi possível remover duplicados idênticos.

## 👤 Autor

**Edvanilson**
- LinkedIn: [Edvanilson Bezerra](https://www.linkedin.com/in/edivanilson-bezerra/)
- GitHub: [EdvanilsonBS](https://github.com/EdvanilsonBS)

Projeto desenvolvido no Desafio do Módulo 3 (Python), da Turma Live da Digital College.
