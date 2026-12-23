import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import os
import json
import math
import base64
import html
import unicodedata
import re

# --- 1. CONFIGURAÇÃO DE CAMINHOS (DINÂMICO) ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANILHA_TORNEIOS_XIII = os.path.join(BASE_DIR, "torneiosalpha.xlsx")
PLANILHA_TORNEIOS_9S = os.path.join(BASE_DIR, "torneiosnines.xlsx")
PLANILHA_CLUBES = os.path.join(BASE_DIR, "clubes.xlsx")
PLANILHA_ESTRANGEIROS = os.path.join(BASE_DIR, "clubes_estrangeiros.xlsx")
ASSETS_COMP = os.path.join(BASE_DIR, "assets", "assets_competicoes")
ESCUDOS_DIR = os.path.join(BASE_DIR, "assets", "assets_escudos")
MAPAS_DIR = os.path.join(BASE_DIR, "assets", "assets_mapas")
TROFEUS_DIR = os.path.join(BASE_DIR, "assets", "assets_trofeus")


def normalizar_chave(texto):
    if not texto or pd.isna(texto):
        return ""
    sem_acento = unicodedata.normalize("NFKD", str(texto)).encode("ASCII", "ignore").decode("utf-8")
    return re.sub(r"[^a-zA-Z0-9]+", "_", sem_acento.lower()).strip("_")


@st.cache_data(show_spinner=False)
def get_trofeu_b64(nome_competicao):
    if not nome_competicao:
        return None

    nome_limpo = str(nome_competicao).strip()
    candidatos = [
        f"{nome_limpo}.png",
        f"{nome_limpo.replace('/', '-')}.png",
        f"{nome_limpo.replace(':', ' -')}.png",
    ]

    for pasta in [TROFEUS_DIR, ASSETS_COMP]:
        if not os.path.exists(pasta):
            continue
        for arq in candidatos:
            caminho = os.path.join(pasta, arq)
            if os.path.exists(caminho):
                with open(caminho, "rb") as f:
                    return base64.b64encode(f.read()).decode("utf-8")

        alvo_norm = normalizar_chave(nome_limpo)
        for arq in os.listdir(pasta):
            if arq.lower().endswith(".png"):
                base_arq = os.path.splitext(arq)[0]
                if base_arq.lower() == nome_limpo.lower() or normalizar_chave(base_arq) == alvo_norm:
                    with open(os.path.join(pasta, arq), "rb") as f:
                        return base64.b64encode(f.read()).decode("utf-8")

    return None


# --- 2. RECUPERAÇÃO DA COMPETIÇÃO E MODALIDADE SELECIONADAS ---
if "competicao_foco" not in st.session_state:
    st.error("Nenhuma competição selecionada.")
    if st.button("Voltar para Competições"):
        st.switch_page("pages/comp.py")
    st.stop()

nome_comp_foco = st.session_state["competicao_foco"]
modalidade_foco = st.session_state.get("modalidade_comp_foco", "XIII")
planilha_ativa = PLANILHA_TORNEIOS_9S if modalidade_foco == "9s" else PLANILHA_TORNEIOS_XIII
label_modalidade = "Rugby Nines" if modalidade_foco == "9s" else "Rugby XIII"

# --- 3. ESTILO CSS RESPONSIVO ---
st.markdown(
    """
    <style>
        /* Container principal padronizado com folga para a barra superior do Streamlit */
        .block-container {
            max-width: 1240px !important;
            padding-top: clamp(3.75rem, 6vw, 4.5rem) !important;
            padding-left: clamp(0.75rem, 3vw, 2.2rem) !important;
            padding-right: clamp(0.75rem, 3vw, 2.2rem) !important;
            padding-bottom: 2.5rem !important;
        }

        h2 {
            font-size: clamp(1.2rem, 3vw, 1.75rem) !important;
            line-height: 1.2 !important;
        }
        h3 {
            font-size: clamp(1.02rem, 2.2vw, 1.32rem) !important;
            line-height: 1.25 !important;
        }

        /* ---- HERO DA COMPETIÇÃO ---- */
        .comp-hero {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: clamp(0.9rem, 2.5vw, 1.6rem);
            padding: clamp(0.9rem, 2.2vw, 1.4rem);
            border-radius: 14px;
            background: rgba(128, 128, 128, 0.07);
            border: 1px solid rgba(128, 128, 128, 0.18);
            margin-bottom: 1rem;
        }
        .comp-trofeu-wrap {
            flex: 0 0 auto;
            width: clamp(74px, 16vw, 120px);
            height: clamp(74px, 16vw, 120px);
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .comp-trofeu-img {
            max-width: 100%;
            max-height: 100%;
            width: auto;
            height: auto;
            object-fit: contain;
            display: block;
        }
        .comp-info {
            flex: 1 1 240px;
            min-width: 0;
        }
        .comp-tags {
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
            margin-bottom: 0.45rem;
        }
        .tag-categoria {
            background-color: rgba(128, 128, 128, 0.16);
            color: var(--text-color);
            padding: 3px 10px;
            border-radius: 999px;
            font-size: clamp(0.7rem, 1.6vw, 0.8rem);
            font-weight: 600;
            display: inline-block;
        }
        .tag-modalidade {
            background-color: #1b4d3e;
            color: #ffffff;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: clamp(0.7rem, 1.6vw, 0.8rem);
            font-weight: 600;
            display: inline-block;
        }
        .comp-title {
            font-size: clamp(1.3rem, 3.6vw, 2.05rem);
            font-weight: 800;
            line-height: 1.15;
            margin: 0 0 0.4rem 0;
            word-break: break-word;
        }
        .comp-meta {
            display: flex;
            flex-wrap: wrap;
            gap: 0.35rem 1.1rem;
            font-size: clamp(0.78rem, 1.8vw, 0.92rem);
            opacity: 0.85;
        }

        /* Wrapper com rolagem horizontal suave para tabelas em telas pequenas */
        .table-scroll {
            width: 100%;
            overflow-x: auto;
            -webkit-overflow-scrolling: touch;
            margin-top: 0.5rem;
            margin-bottom: 1.25rem;
            border-radius: 10px;
            border: 1px solid rgba(128, 128, 128, 0.16);
            background: rgba(128, 128, 128, 0.03);
        }
        .tabela-sem-borda {
            width: 100%;
            border-collapse: collapse;
            font-size: clamp(0.76rem, 1.65vw, 0.88rem);
            color: var(--text-color);
        }
        .tabela-sumario {
            min-width: 640px;
        }
        .tabela-hist {
            min-width: 420px;
        }
        .tabela-top2 {
            min-width: 320px;
        }
        .tabela-sem-borda th {
            border: none;
            padding: clamp(6px, 1.2vw, 9px) clamp(6px, 1.2vw, 10px);
            text-align: left;
            font-weight: 700;
            opacity: 0.78;
            border-bottom: 1px solid rgba(128, 128, 128, 0.22);
            white-space: nowrap;
        }
        .tabela-sem-borda td {
            border: none;
            padding: clamp(5px, 1vw, 7px) clamp(6px, 1.2vw, 10px);
            vertical-align: middle;
            border-bottom: 1px solid rgba(128, 128, 128, 0.08);
        }
        .tabela-sem-borda tr:last-child td {
            border-bottom: none;
        }
        .tabela-sem-borda tr:hover {
            background-color: rgba(128, 128, 128, 0.07);
        }
        .escudo-tab {
            width: clamp(20px, 3vw, 24px);
            height: clamp(20px, 3vw, 24px);
            object-fit: contain;
            vertical-align: middle;
            display: block;
            margin: 0 auto;
        }
        .col-ano {
            font-weight: 700;
            width: 62px;
            white-space: nowrap;
        }
        .col-qtd {
            font-weight: 700;
            text-align: center;
            width: 46px;
            white-space: nowrap;
        }
        .col-anos-lista {
            opacity: 0.76;
            font-size: clamp(0.72rem, 1.5vw, 0.84rem);
        }
        .divisoria-vertical {
            border-left: 1px solid rgba(128, 128, 128, 0.22) !important;
        }

        .card-curiosidade {
            background-color: rgba(128, 128, 128, 0.07);
            border-left: 3px solid #009c3b;
            padding: clamp(0.75rem, 1.8vw, 1rem) clamp(0.85rem, 2vw, 1.1rem);
            border-radius: 8px;
            margin-bottom: 0.85rem;
            font-size: clamp(0.82rem, 1.8vw, 0.93rem);
            line-height: 1.5;
        }

        @media (max-width: 640px) {
            [data-testid="stVerticalBlock"] {
                gap: 0.65rem !important;
            }
            .comp-hero {
                justify-content: center;
            }
            .comp-tags, .comp-meta {
                justify-content: center;
            }
            .comp-title {
                text-align: center;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# --- 4. FUNÇÕES AUXILIARES (ESCUDOS) ---
@st.cache_data(show_spinner=False)
def get_escudo_b64(nome_clube):
    if not nome_clube or nome_clube == "—":
        return None
    caminho = os.path.join(ESCUDOS_DIR, f"{nome_clube}.png")
    if os.path.exists(caminho):
        try:
            with open(caminho, "rb") as f:
                return base64.b64encode(f.read()).decode()
        except Exception:
            return None
    return None


def get_escudo_img_tag(nome_clube):
    b64 = get_escudo_b64(nome_clube)
    if b64:
        return f'<img class="escudo-tab" src="data:image/png;base64,{b64}" alt="{html.escape(str(nome_clube))}">'
    return ""


# --- 5. PROCESSAMENTO DOS DADOS DA COMPETIÇÃO ---
def agrupar_campeoes_e_vices(historico_lista):
    camp_dict = {}
    vice_dict = {}

    for item in historico_lista:
        ano_str = str(item["ano"])
        c = item["campeao"]
        v = item["vice"]
        if c and c != "—":
            camp_dict.setdefault(c, []).append(ano_str)
        if v and v != "—":
            vice_dict.setdefault(v, []).append(ano_str)

    lista_campeoes = sorted(
        [{"clube": k, "qtd": len(v), "anos": ", ".join(v) + "."} for k, v in camp_dict.items()],
        key=lambda x: x["qtd"],
        reverse=True,
    )
    lista_vices = sorted(
        [{"clube": k, "qtd": len(v), "anos": ", ".join(v) + "."} for k, v in vice_dict.items()],
        key=lambda x: x["qtd"],
        reverse=True,
    )
    return lista_campeoes, lista_vices


@st.cache_data(show_spinner=False)
def carregar_dados_competicao(nome_comp, caminho_planilha, mtime):
    df = pd.read_excel(caminho_planilha, header=None)

    cols = []
    for c in range(1, df.shape[1]):
        nome_cel = df.iloc[2, c]
        pos_cel = str(df.iloc[3, c]).strip().upper() if pd.notna(df.iloc[3, c]) else ""
        if pd.isna(nome_cel) and "VICE" in pos_cel and c > 1:
            nome_cel = df.iloc[2, c - 1]
        if pd.notna(nome_cel) and str(nome_cel).strip() == nome_comp:
            cols.append(c)

    if not cols:
        return None

    linha_0_ffill = df.iloc[0, 1:].ffill()
    linha_1_ffill = df.iloc[1, 1:].ffill()

    natureza = linha_0_ffill.iloc[cols[0] - 1]
    estado_val = linha_1_ffill.iloc[cols[0] - 1]
    estado = str(estado_val).strip() if pd.notna(estado_val) and str(estado_val).strip() != "ESTADO" else None

    col_campeao = None
    col_vice = None

    for c in cols:
        pos = str(df.iloc[3, c]).strip().upper()
        if "CAMPEÃO" in pos and "VICE" not in pos:
            col_campeao = c
        elif "VICE" in pos:
            col_vice = c

    historico_anos = []
    if df.shape[0] > 5:
        anos = df.iloc[5:, 0].values
        vals_camp = df.iloc[5:, col_campeao].values if col_campeao is not None else [None] * len(anos)
        vals_vice = df.iloc[5:, col_vice].values if col_vice is not None else [None] * len(anos)

        for ano, camp, vice in zip(anos, vals_camp, vals_vice):
            camp_str = str(camp).strip().replace("\xa0", "") if pd.notna(camp) and str(camp).strip() != "" else None
            vice_str = str(vice).strip().replace("\xa0", "") if pd.notna(vice) and str(vice).strip() != "" else None

            if camp_str or vice_str:
                ano_str = str(ano).strip()
                if ano_str.endswith(".0"):
                    ano_str = ano_str[:-2]
                ano_val = int(ano_str) if ano_str.isdigit() else ano_str
                match_ano = re.search(r"\d{4}", str(ano_val))
                ano_num = int(match_ano.group(0)) if match_ano else None

                historico_anos.append({
                    "ano": ano_val,
                    "ano_num": ano_num,
                    "campeao": camp_str if camp_str else "—",
                    "vice": vice_str if vice_str else "—",
                })

    lista_campeoes, lista_vices = agrupar_campeoes_e_vices(historico_anos)

    return {
        "nome": nome_comp,
        "natureza": str(natureza).strip().title() if pd.notna(natureza) else "Geral",
        "estado": estado.title() if estado else None,
        "campeoes": lista_campeoes,
        "vices": lista_vices,
        "historico": historico_anos,
    }


def renderizar_tabela_sumario(camps, vices):
    max_linhas = max(len(camps), len(vices))
    if max_linhas == 0:
        st.info("Nenhum registro de campeão ou vice disponível para este recorte.")
        return

    linhas_html = []
    for idx in range(max_linhas):
        c = camps[idx] if idx < len(camps) else None
        v = vices[idx] if idx < len(vices) else None

        escudo_c = get_escudo_img_tag(c["clube"]) if c else ""
        nome_c = f"<b>{html.escape(c['clube'])}</b>" if c else ""
        qtd_c = str(c["qtd"]) if c else ""
        anos_c = html.escape(c["anos"]) if c else ""

        escudo_v = get_escudo_img_tag(v["clube"]) if v else ""
        nome_v = f"<b>{html.escape(v['clube'])}</b>" if v else ""
        qtd_v = str(v["qtd"]) if v else ""
        anos_v = html.escape(v["anos"]) if v else ""

        linhas_html.append(
            f"<tr>"
            f'<td style="width:32px; text-align:center;">{escudo_c}</td>'
            f"<td>{nome_c}</td>"
            f'<td class="col-qtd">{qtd_c}</td>'
            f'<td class="col-anos-lista">{anos_c}</td>'
            f'<td class="divisoria-vertical" style="width:32px; text-align:center;">{escudo_v}</td>'
            f"<td>{nome_v}</td>"
            f'<td class="col-qtd">{qtd_v}</td>'
            f'<td class="col-anos-lista">{anos_v}</td>'
            f"</tr>"
        )

    corpo_tabela = "".join(linhas_html)
    html_sumario = (
        '<div class="table-scroll">'
        '<table class="tabela-sem-borda tabela-sumario">'
        "<thead><tr>"
        '<th style="width:32px;"></th>'
        "<th>Clube</th>"
        '<th style="text-align:center;">Títulos</th>'
        "<th>Anos</th>"
        '<th class="divisoria-vertical" style="width:32px;"></th>'
        "<th>Clube</th>"
        '<th style="text-align:center;">Vices</th>'
        "<th>Anos</th>"
        "</tr></thead>"
        f"<tbody>{corpo_tabela}</tbody>"
        "</table></div>"
    )
    st.html(html_sumario)


# --- 6. GRÁFICO DE EVOLUÇÃO HISTÓRICA COM ESCUDOS ---
def renderizar_grafico_evolucao(dados):
    historico = dados["historico"]
    camps = dados["campeoes"]
    if not historico or not camps:
        return

    st.markdown("---")
    st.subheader("Evolução Histórica de Títulos")

    todos_campeoes = [c["clube"] for c in camps]
    padrao_selecao = todos_campeoes[:6]

    clubes_selecionados = st.multiselect(
        "Selecione os clubes para comparar a trajetória:",
        options=todos_campeoes,
        default=padrao_selecao,
        key=f"ms_evolucao_{modalidade_foco}_{dados['nome']}",
    )

    if not clubes_selecionados:
        st.info("Selecione ao menos um clube acima para visualizar a linha do tempo.")
        return

    registros_validos = [
        {"ano_num": item["ano_num"], "campeao": item["campeao"]}
        for item in historico if item["ano_num"] is not None
    ]
    if not registros_validos:
        return

    anos_unicos = sorted({r["ano_num"] for r in registros_validos})
    matriz = pd.DataFrame(0, index=anos_unicos, columns=clubes_selecionados)

    for reg in registros_validos:
        if reg["campeao"] in clubes_selecionados:
            matriz.loc[reg["ano_num"], reg["campeao"]] += 1

    matriz_acumulada = matriz.cumsum()

    cores_clubes = {}
    paleta_extra = ["#38BDF8", "#F59E0B", "#10B981", "#A855F7", "#EC4899", "#F97316", "#14B8A6"]

    fig = go.Figure()
    imagens_escudos = []

    ano_inicial = anos_unicos[0]
    ano_final = anos_unicos[-1]
    span_anos = max(1, ano_final - ano_inicial)
    max_titulos = max(1, int(matriz_acumulada.max().max()))
    teto_y = max_titulos * 1.25

    largura_escudo = span_anos * 0.065
    altura_escudo = teto_y * 0.095

    contagem_empatados_y = {}
    max_empates = 1

    for idx, clube in enumerate(clubes_selecionados):
        cor = cores_clubes.get(clube, paleta_extra[idx % len(paleta_extra)])
        serie = matriz_acumulada[clube]
        valor_final = int(serie.loc[ano_final])

        ordem_empate = contagem_empatados_y.get(valor_final, 0)
        contagem_empatados_y[valor_final] = ordem_empate + 1
        max_empates = max(max_empates, ordem_empate + 1)

        fig.add_trace(go.Scatter(
            x=anos_unicos,
            y=serie.values,
            mode="lines+markers",
            marker=dict(size=6, color=cor),
            name=f"{clube} ({valor_final})",
            line=dict(color=cor, width=3, shape="hv"),
            hovertemplate=f"<b>{clube}</b><br>Ano: %{{x}}<br>Títulos acumulados: %{{y}}<extra></extra>",
        ))

        b64 = get_escudo_b64(clube)
        if b64:
            pos_x = ano_final + (span_anos * 0.025) + (ordem_empate * largura_escudo * 0.85)
            imagens_escudos.append(dict(
                source=f"data:image/png;base64,{b64}",
                xref="x",
                yref="y",
                x=pos_x,
                y=valor_final,
                sizex=largura_escudo,
                sizey=altura_escudo,
                xanchor="left",
                yanchor="middle",
                layer="above",
            ))

    margem_direita = (span_anos * 0.05) + (max_empates * largura_escudo * 0.95)
    margem_esquerda = span_anos * 0.04
    passo_y = max(1, math.ceil(max_titulos / 8))

    if len(anos_unicos) <= 15:
        config_xaxis = dict(
            title="Ano",
            showgrid=True,
            gridcolor="rgba(128, 128, 128, 0.15)",
            tickmode="array",
            tickvals=anos_unicos,
            tickformat="d",
            range=[ano_inicial - margem_esquerda, ano_final + margem_direita],
        )
    else:
        config_xaxis = dict(
            title="Ano",
            showgrid=True,
            gridcolor="rgba(128, 128, 128, 0.15)",
            tickformat="d",
            dtick=max(1, round(span_anos / 10)),
            range=[ano_inicial - margem_esquerda, ano_final + margem_direita],
        )

    fig.update_layout(
        xaxis=config_xaxis,
        yaxis=dict(
            title="Títulos Acumulados",
            showgrid=True,
            gridcolor="rgba(128, 128, 128, 0.15)",
            range=[-0.08 * max_titulos, teto_y],
            dtick=passo_y,
            tickformat="d",
        ),
        images=imagens_escudos,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
        height=440,
        margin=dict(l=10, r=20, t=30, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )

    st.plotly_chart(fig, use_container_width=True, config={"responsive": True})


# --- 7. CURIOSIDADES HISTÓRICAS & TOP 2 ---
def calcular_curiosidades_e_top2(historico):
    hist_cron = sorted(
        [h for h in historico if h["ano_num"] is not None],
        key=lambda x: x["ano_num"],
    )

    anos_campeoes = {}
    for h in hist_cron:
        if h["campeao"] != "—":
            anos_campeoes.setdefault(h["ano_num"], []).append(h["campeao"])

    anos_ordenados = sorted(anos_campeoes.keys())

    melhor_seq = {"clube": None, "inicio": None, "fim": None, "qtd": 0}
    todos_clubes_camp = {c for lista in anos_campeoes.values() for c in lista}

    for clube in todos_clubes_camp:
        seq_atual = 0
        inicio_atual = None
        for ano in anos_ordenados:
            if clube in anos_campeoes[ano]:
                if seq_atual == 0:
                    inicio_atual = ano
                seq_atual += 1
                if seq_atual > melhor_seq["qtd"]:
                    melhor_seq = {
                        "clube": clube,
                        "inicio": inicio_atual,
                        "fim": ano,
                        "qtd": seq_atual,
                    }
            else:
                seq_atual = 0
                inicio_atual = None

    melhor_jejum = {"clube": None, "ano_ant": None, "ano_ret": None, "anos": 0}
    titulos_por_clube = {}
    for ano in anos_ordenados:
        for clube in anos_campeoes[ano]:
            titulos_por_clube.setdefault(clube, []).append(ano)

    for clube, lista_anos in titulos_por_clube.items():
        lista_unicos = sorted(set(lista_anos))
        for i in range(1, len(lista_unicos)):
            diff = lista_unicos[i] - lista_unicos[i - 1]
            if diff > melhor_jejum["anos"]:
                melhor_jejum = {
                    "clube": clube,
                    "ano_ant": lista_unicos[i - 1],
                    "ano_ret": lista_unicos[i],
                    "anos": diff,
                }

    top2_stats = {}
    for h in historico:
        c = h["campeao"]
        v = h["vice"]
        if c and c != "—":
            top2_stats.setdefault(c, {"clube": c, "titulos": 0, "vices": 0, "total": 0})
            top2_stats[c]["titulos"] += 1
            top2_stats[c]["total"] += 1
        if v and v != "—":
            top2_stats.setdefault(v, {"clube": v, "titulos": 0, "vices": 0, "total": 0})
            top2_stats[v]["vices"] += 1
            top2_stats[v]["total"] += 1

    ranking_top2 = sorted(
        top2_stats.values(),
        key=lambda x: (x["total"], x["titulos"]),
        reverse=True,
    )[:6]

    return melhor_seq, melhor_jejum, ranking_top2


def renderizar_curiosidades_e_filtro_era(dados):
    historico = dados["historico"]
    if not historico:
        return

    st.markdown("---")
    col_cur, col_top2 = st.columns([1.15, 1], gap="medium")

    melhor_seq, melhor_jejum, ranking_top2 = calcular_curiosidades_e_top2(historico)

    with col_cur:
        st.subheader("Curiosidades Históricas")

        if melhor_seq["clube"] and melhor_seq["qtd"] >= 2:
            st.markdown(
                f'<div class="card-curiosidade">'
                f'A maior sequência de títulos da competição foi do <b>{html.escape(melhor_seq["clube"])}</b>, '
                f'que no período entre <b>{melhor_seq["inicio"]}</b> e <b>{melhor_seq["fim"]}</b> '
                f'venceu <b>{melhor_seq["qtd"]}</b> vezes seguidas.'
                f"</div>",
                unsafe_allow_html=True,
            )
        elif melhor_seq["clube"]:
            st.markdown(
                '<div class="card-curiosidade">'
                "Até o momento, nenhum clube conquistou títulos consecutivos nesta competição."
                "</div>",
                unsafe_allow_html=True,
            )

        if melhor_jejum["clube"] and melhor_jejum["anos"] > 1:
            st.markdown(
                f'<div class="card-curiosidade">'
                f'O maior jejum de títulos da competição foi do <b>{html.escape(melhor_jejum["clube"])}</b>, '
                f'que só voltou a conquistar de novo o título em <b>{melhor_jejum["ano_ret"]}</b> '
                f'(após a conquista de {melhor_jejum["ano_ant"]}), encerrando um intervalo de '
                f'<b>{melhor_jejum["anos"]}</b> anos.'
                f"</div>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="card-curiosidade">'
                "Ainda não há clubes com múltiplas conquistas espaçadas para cálculo de jejum."
                "</div>",
                unsafe_allow_html=True,
            )

    with col_top2:
        st.subheader("Top 6 — Frequência no Top 2")
        if ranking_top2:
            linhas_t2 = []
            for pos, item in enumerate(ranking_top2, start=1):
                esc = get_escudo_img_tag(item["clube"])
                linhas_t2.append(
                    f"<tr>"
                    f'<td style="width:28px; opacity:0.7; font-weight:600;">{pos}º</td>'
                    f'<td style="width:32px; text-align:center;">{esc}</td>'
                    f'<td><b>{html.escape(item["clube"])}</b></td>'
                    f'<td class="col-qtd">{item["titulos"]}</td>'
                    f'<td class="col-qtd" style="opacity:0.75;">{item["vices"]}</td>'
                    f'<td class="col-qtd" style="background:rgba(128,128,128,0.1); border-radius:4px;">{item["total"]}</td>'
                    f"</tr>"
                )
            html_t2 = (
                '<div class="table-scroll">'
                '<table class="tabela-sem-borda tabela-top2">'
                "<thead><tr>"
                "<th>#</th>"
                "<th></th>"
                "<th>Clube</th>"
                '<th style="text-align:center;">1º</th>'
                '<th style="text-align:center;">2º</th>'
                '<th style="text-align:center;">Top 2</th>'
                "</tr></thead>"
                f'<tbody>{"".join(linhas_t2)}</tbody>'
                "</table></div>"
            )
            st.html(html_t2)

    anos_validos = sorted({h["ano_num"] for h in historico if h["ano_num"] is not None})
    if len(anos_validos) >= 2:
        st.markdown("---")
        st.subheader("Recorte por Era ou Período")

        min_ano, max_ano = anos_validos[0], anos_validos[-1]

        opcoes_eras = ["Período Personalizado"]
        if min_ano < 1960:
            opcoes_eras.append("Pré-1960")
        if min_ano <= 1999 and max_ano >= 1960:
            opcoes_eras.append("1960 – 1999")
        if max_ano >= 2000:
            opcoes_eras.append("Século XXI (2000+)")

        era_escolhida = st.segmented_control(
            "Atalhos de Era:",
            options=opcoes_eras,
            default="Período Personalizado",
            key=f"era_{modalidade_foco}_{dados['nome']}",
        )

        if era_escolhida == "Pré-1960":
            default_range = (min_ano, min(1959, max_ano))
        elif era_escolhida == "1960 – 1999":
            default_range = (max(1960, min_ano), min(1999, max_ano))
        elif era_escolhida == "Século XXI (2000+)":
            default_range = (max(2000, min_ano), max_ano)
        else:
            default_range = (min_ano, max_ano)

        ano_ini_sel, ano_fim_sel = st.slider(
            "Ajuste a janela de anos:",
            min_value=min_ano,
            max_value=max_ano,
            value=default_range,
            key=f"slider_era_{modalidade_foco}_{dados['nome']}",
        )

        hist_filtrado = [
            h for h in historico
            if h["ano_num"] is not None and ano_ini_sel <= h["ano_num"] <= ano_fim_sel
        ]

        st.caption(f"Exibindo **{len(hist_filtrado)}** edições registradas entre **{ano_ini_sel}** e **{ano_fim_sel}**:")
        camps_era, vices_era = agrupar_campeoes_e_vices(hist_filtrado)
        renderizar_tabela_sumario(camps_era, vices_era)


# --- 8. MAPA GEOGRÁFICO OFFLINE DOS CAMPEÕES ---
SIGLAS_UF = {
    "ac": "acre", "al": "alagoas", "ap": "amapa", "am": "amazonas",
    "ba": "bahia", "ce": "ceara", "df": "distrito_federal", "es": "espirito_santo",
    "go": "goias", "ma": "maranhao", "mt": "mato_grosso", "ms": "mato_grosso_do_sul",
    "mg": "minas_gerais", "pa": "para", "pb": "paraiba", "pr": "parana",
    "pe": "pernambuco", "pi": "piaui", "rj": "rio_de_janeiro", "rn": "rio_grande_do_norte",
    "rs": "rio_grande_do_sul", "ro": "rondonia", "rr": "roraima", "sc": "santa_catarina",
    "sp": "sao_paulo", "se": "sergipe", "to": "tocantins",
}

COORDENADAS_CIDADES_ESTRANGEIRAS = {
    ("buenos_aires", "argentina"): (-34.6037, -58.3816),
    ("cordoba", "argentina"): (-31.4201, -64.1888),
    ("rosario", "argentina"): (-32.9442, -60.6505),
    ("mendoza", "argentina"): (-32.8895, -68.8458),
    ("montevideu", "uruguai"): (-34.9011, -56.1645),
    ("assuncao", "paraguai"): (-25.2637, -57.5759),
    ("santiago", "chile"): (-33.4489, -70.6693),
    ("bogota", "colombia"): (4.7110, -74.0721),
    ("medellin", "colombia"): (6.2442, -75.5812),
    ("lima", "peru"): (-12.0464, -77.0428),
}

COMPETICOES_MAPA_MUNDI = set()


def calcular_centroide_feature(feature):
    geom = feature.get("geometry", {})
    tipo = geom.get("type")
    coords = geom.get("coordinates", [])

    pontos = []
    if tipo == "Polygon":
        for anel in coords:
            pontos.extend(anel)
    elif tipo == "MultiPolygon":
        for poligono in coords:
            for anel in poligono:
                pontos.extend(anel)

    if not pontos:
        return None
    lon_media = sum(p[0] for p in pontos) / len(pontos)
    lat_media = sum(p[1] for p in pontos) / len(pontos)
    return (lat_media, lon_media)


@st.cache_data(show_spinner=False)
def carregar_indice_coordenadas_locais():
    indice = {}
    if not os.path.exists(MAPAS_DIR):
        return indice

    arquivos_ignorar = {"brasil_estados.json", "world.json", "south-america.geojson"}

    for arq in os.listdir(MAPAS_DIR):
        if arq in arquivos_ignorar or not arq.endswith((".json", ".geojson")):
            continue
        uf_chave = normalizar_chave(os.path.splitext(arq)[0])
        caminho = os.path.join(MAPAS_DIR, arq)
        try:
            with open(caminho, "r", encoding="utf-8") as f:
                geo = json.load(f)
            for feat in geo.get("features", []):
                props = feat.get("properties", {})
                nome_mun = props.get("name") or props.get("NM_MUN") or props.get("nome") or ""
                mun_chave = normalizar_chave(nome_mun)
                if mun_chave:
                    centro = calcular_centroide_feature(feat)
                    if centro:
                        indice[(mun_chave, uf_chave)] = centro
        except Exception:
            continue

    for arq_pais in ["south-america.geojson", "world.json"]:
        caminho_p = os.path.join(MAPAS_DIR, arq_pais)
        if os.path.exists(caminho_p):
            try:
                with open(caminho_p, "r", encoding="utf-8") as f:
                    geo_p = json.load(f)
                for feat in geo_p.get("features", []):
                    props = feat.get("properties", {})
                    nome_pais = props.get("name") or props.get("ADMIN") or ""
                    pais_chave = normalizar_chave(nome_pais)
                    if pais_chave:
                        centro = calcular_centroide_feature(feat)
                        if centro:
                            indice[(pais_chave,)] = centro
            except Exception:
                continue

    return indice


@st.cache_data(show_spinner=False)
def carregar_mapa_clubes():
    mapa = {}

    if os.path.exists(PLANILHA_CLUBES):
        df_br = pd.read_excel(PLANILHA_CLUBES)
        for _, row in df_br.iterrows():
            clube = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ""
            local = str(row.iloc[3]).strip() if len(row) > 3 and pd.notna(row.iloc[3]) else ""
            if clube and local and local.lower() != "nan":
                partes = [p.strip() for p in local.split(",")]
                if len(partes) >= 2:
                    mapa[clube] = (normalizar_chave(partes[0]), normalizar_chave(partes[1]), local)
                elif len(partes) == 1:
                    mapa[clube] = ("", normalizar_chave(partes[0]), local)

    if os.path.exists(PLANILHA_ESTRANGEIROS):
        df_est = pd.read_excel(PLANILHA_ESTRANGEIROS)
        for _, row in df_est.iterrows():
            clube = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ""
            pais = str(row.iloc[2]).strip() if len(row) > 2 and pd.notna(row.iloc[2]) else ""
            cidade = str(row.iloc[3]).strip() if len(row) > 3 and pd.notna(row.iloc[3]) else ""

            if clube and (cidade or pais) and pais.lower() != "nan":
                cid_clean = cidade if cidade.lower() != "nan" else ""
                label = f"{cid_clean}, {pais}" if cid_clean else pais
                mapa[clube] = (normalizar_chave(cid_clean), normalizar_chave(pais), label)

    return mapa


@st.cache_data(show_spinner=False)
def carregar_geojson_fundo(natureza, estado=None, nome_comp=None):
    comp_norm = normalizar_chave(nome_comp)
    nat_norm = normalizar_chave(natureza)

    if comp_norm in COMPETICOES_MAPA_MUNDI:
        candidatos = ["world.json", "world.geojson"]
    elif estado:
        base = normalizar_chave(estado)
        candidatos = [f"{base}.json", f"{base}.geojson"]
    elif any(k in nat_norm for k in ["nacional", "brasil", "regional", "interestadual"]):
        candidatos = ["brasil_estados.json", "brasil_estados.geojson"]
    elif any(k in nat_norm for k in ["intercontinent", "mundial", "internacional", "global"]):
        candidatos = ["world.json", "world.geojson"]
    elif any(k in nat_norm for k in ["continent", "sul_americ", "americas"]):
        candidatos = ["south-america.geojson", "south-america.json"]
    else:
        candidatos = ["world.json", "world.geojson"]

    for arq in candidatos:
        caminho = os.path.join(MAPAS_DIR, arq)
        if os.path.exists(caminho):
            with open(caminho, "r", encoding="utf-8") as f:
                return json.load(f), arq
    return None, None


@st.cache_data(show_spinner=False)
def extrair_linhas_geojson(geojson_obj, passo_simplificacao=1, precisao=3):
    xs, ys = [], []
    if not geojson_obj:
        return xs, ys

    for feat in geojson_obj.get("features", []):
        geom = feat.get("geometry", {})
        tipo = geom.get("type")
        coords = geom.get("coordinates", [])
        poligonos = [coords] if tipo == "Polygon" else (coords if tipo == "MultiPolygon" else [])

        for pol in poligonos:
            for anel in pol:
                if len(anel) > 15 and passo_simplificacao > 1:
                    anel_proc = anel[::passo_simplificacao]
                    if anel_proc[-1] != anel[-1]:
                        anel_proc.append(anel[-1])
                else:
                    anel_proc = anel

                xs.extend([round(p[0], precisao) for p in anel_proc] + [None])
                ys.extend([round(p[1], precisao) for p in anel_proc] + [None])

    return xs, ys


def renderizar_mapa_competicao(dados):
    camps = dados.get("campeoes", [])
    if not camps:
        return

    geojson_fundo, arquivo_mapa = carregar_geojson_fundo(
        dados["natureza"],
        dados.get("estado"),
        dados.get("nome"),
    )
    if not geojson_fundo:
        return

    mapa_clubes = carregar_mapa_clubes()
    indice_coords = carregar_indice_coordenadas_locais()

    traducao_paises = {
        "argentina": "argentina", "uruguai": "uruguay", "paraguai": "paraguay",
        "chile": "chile", "colombia": "colombia", "equador": "ecuador",
        "peru": "peru", "bolivia": "bolivia", "venezuela": "venezuela",
        "espanha": "spain", "inglaterra": "united_kingdom", "reino_unido": "united_kingdom",
        "escocia": "united_kingdom", "italia": "italy", "alemanha": "germany",
        "portugal": "portugal", "franca": "france", "holanda": "netherlands",
        "paises_baixos": "netherlands", "mexico": "mexico", "japao": "japan",
    }

    por_local = {}
    nao_mapeados = []

    for c in camps:
        clube = c["clube"]
        info_clube = mapa_clubes.get(clube)
        if not info_clube:
            nao_mapeados.append(clube)
            continue

        cid_k, regiao_k, label_local = info_clube
        regiao_uf = SIGLAS_UF.get(regiao_k, regiao_k)
        coord = None

        if cid_k and regiao_uf:
            coord = indice_coords.get((cid_k, regiao_uf))
        if not coord and cid_k and regiao_k:
            coord = COORDENADAS_CIDADES_ESTRANGEIRAS.get((cid_k, regiao_k))
        if not coord and regiao_k:
            pais_en = traducao_paises.get(regiao_k, regiao_k)
            coord = indice_coords.get((pais_en,))

        if coord:
            chave_agrup = f"{cid_k}_{regiao_uf}"
            nome_cidade_limpo = label_local.split(",")[0].strip() if "," in label_local else label_local
            por_local.setdefault(chave_agrup, {
                "coord": coord,
                "label": label_local,
                "cidade": nome_cidade_limpo,
                "clubes": [],
            })["clubes"].append(c)
        else:
            nao_mapeados.append(clube)

    if not por_local:
        if nao_mapeados:
            st.markdown("---")
            st.subheader("Mapa Geográfico dos Campeões")
            st.info(f"Aguardando cadastro de cidade/país para: {', '.join(nao_mapeados)}.")
        return

    st.markdown("---")
    st.subheader("Mapa Geográfico dos Campeões")

    if "world" in arquivo_mapa or "south-america" in arquivo_mapa or "brasil" in arquivo_mapa:
        passo = 1
    elif len(geojson_fundo.get("features", [])) > 400:
        passo = 2
    else:
        passo = 1

    xs_foco, ys_foco = extrair_linhas_geojson(geojson_fundo, passo_simplificacao=passo, precisao=4)
    xs_validos = [x for x in xs_foco if x is not None]
    ys_validos = [y for y in ys_foco if y is not None]

    if "world" in arquivo_mapa:
        min_lon, max_lon = -130.0, 155.0
        min_lat, max_lat = -56.0, 72.0
    else:
        min_lon = min(xs_validos) if xs_validos else -60.0
        max_lon = max(xs_validos) if xs_validos else -30.0
        min_lat = min(ys_validos) if ys_validos else -35.0
        max_lat = max(ys_validos) if ys_validos else 5.0

    span_lon = max(1.0, max_lon - min_lon)
    span_lat = max(1.0, max_lat - min_lat)
    escala_base = max(span_lon, span_lat)

    if "world" in arquivo_mapa:
        tamanho_escudo = min(6.5, escala_base * 0.022)
    elif "south-america" in arquivo_mapa:
        tamanho_escudo = min(3.2, escala_base * 0.040)
    elif "brasil" in arquivo_mapa:
        tamanho_escudo = min(2.0, escala_base * 0.045)
    else:
        tamanho_escudo = min(0.40, escala_base * 0.052)

    lats_hover, lons_hover, textos_hover, imagens_mapa = [], [], [], []
    pinos_lon, pinos_lat, pinos_hover = [], [], []
    cidades_multiplas = []

    for info in por_local.values():
        lat, lon = info["coord"]
        label_local = info["label"]
        cidade_nome = info["cidade"]
        lista_c = sorted(info["clubes"], key=lambda x: x["qtd"], reverse=True)

        if len(lista_c) == 1:
            item = lista_c[0]
            lats_hover.append(lat)
            lons_hover.append(lon)
            textos_hover.append(f"<b>{item['clube']}</b><br>{label_local}")

            b64 = get_escudo_b64(item["clube"])
            if b64:
                imagens_mapa.append(dict(
                    source=f"data:image/png;base64,{b64}",
                    xref="x",
                    yref="y",
                    x=lon,
                    y=lat,
                    sizex=tamanho_escudo,
                    sizey=tamanho_escudo,
                    xanchor="center",
                    yanchor="middle",
                    layer="above",
                ))
        else:
            pinos_lon.append(lon)
            pinos_lat.append(lat)
            resumo_hover = "<br>".join([f"• {c['clube']}" for c in lista_c])
            pinos_hover.append(f"<b>{label_local}</b><br>{resumo_hover}")
            cidades_multiplas.append({
                "lat": lat,
                "lon": lon,
                "cidade": cidade_nome,
                "label": label_local,
                "clubes": lista_c,
            })

    fig = go.Figure()

    eh_mapa_estadual = dados.get("estado") is not None and "brasil" not in arquivo_mapa
    if eh_mapa_estadual:
        geo_br, _ = carregar_geojson_fundo("Nacional", None, None)
        if geo_br:
            xs_br, ys_br = extrair_linhas_geojson(geo_br, passo_simplificacao=2, precisao=3)
            fig.add_trace(go.Scatter(
                x=xs_br, y=ys_br, mode="lines", fill="toself",
                fillcolor="#e5dec9", line=dict(color="#8c8576", width=0.9),
                hoverinfo="skip", showlegend=False,
            ))

    fig.add_trace(go.Scatter(
        x=xs_foco, y=ys_foco, mode="lines", fill="toself",
        fillcolor="#f5f2e6", line=dict(color="rgba(130, 130, 130, 0.45)", width=0.6),
        hoverinfo="skip", showlegend=False,
    ))

    if lons_hover:
        fig.add_trace(go.Scatter(
            x=lons_hover, y=lats_hover, mode="markers",
            marker=dict(size=16, opacity=0),
            hoverinfo="text", hovertext=textos_hover, showlegend=False,
        ))

    if pinos_lon:
        fig.add_trace(go.Scatter(
            x=pinos_lon, y=pinos_lat, mode="markers",
            marker=dict(size=9, color="#1b4d3e", line=dict(color="#ffffff", width=1.8)),
            hoverinfo="text", hovertext=pinos_hover, showlegend=False,
        ))

    fator_dir = 0.18 if cidades_multiplas else 0.04
    x0_box = min_lon - span_lon * 0.03
    x1_box = max_lon + span_lon * fator_dir
    y0_box = min_lat - span_lat * 0.04
    y1_box = max_lat + span_lat * 0.04

    altura_fig = max(540, 135 * len(cidades_multiplas)) if cidades_multiplas else 520

    shapes_mapa = [
        dict(
            type="rect", xref="paper", yref="paper",
            x0=0, y0=0, x1=1, y1=1,
            line=dict(color="#1b4d3e", width=4),
            fillcolor="rgba(0,0,0,0)", layer="above",
        )
    ]
    anotacoes_caixas = []

    if cidades_multiplas:
        cidades_ord = sorted(cidades_multiplas, key=lambda c: c["lat"], reverse=True)
        n_caixas = len(cidades_ord)

        icon_w, icon_h = 0.020, 0.034
        step_x, step_y = 0.022, 0.040
        header_h = 0.030
        pad_x, pad_y = 0.006, 0.008

        alturas_caixas, larguras_caixas = [], []
        for cid_info in cidades_ord:
            qtd_c = len(cid_info["clubes"])
            cols_g = min(4, max(2, qtd_c))
            lins_g = math.ceil(qtd_c / cols_g)
            larg_titulo = (len(cid_info["cidade"]) * 0.0052) + (pad_x * 2) + 0.006
            larg_grade = (cols_g * step_x) + (pad_x * 2)
            larguras_caixas.append(max(larg_titulo, larg_grade))
            alturas_caixas.append(header_h + (lins_g * step_y) + pad_y)

        gap_vertical = 0.014
        altura_total_bloco = sum(alturas_caixas) + gap_vertical * max(0, n_caixas - 1)
        y_cursor = min(0.95, 0.5 + (altura_total_bloco / 2))

        for i, cid_info in enumerate(cidades_ord):
            clubes_cid = cid_info["clubes"]
            cols_g = min(4, max(2, len(clubes_cid)))

            box_w = larguras_caixas[i]
            box_h = alturas_caixas[i]

            px1 = 0.985
            px0 = px1 - box_w
            py1 = y_cursor
            py0 = py1 - box_h
            py_mid = (py0 + py1) / 2
            y_cursor = py0 - gap_vertical

            shapes_mapa.append(dict(
                type="rect", xref="paper", yref="paper",
                x0=px0, y0=py0, x1=px1, y1=py1,
                fillcolor="rgba(245, 242, 230, 0.94)",
                line=dict(color="#1b4d3e", width=1.0), layer="below",
            ))

            anotacoes_caixas.append(dict(
                x=cid_info["lon"], y=cid_info["lat"],
                xref="x", yref="y", ax=px0, ay=py_mid,
                axref="x domain", ayref="y domain", text="",
                showarrow=True, arrowhead=2, arrowsize=0.65,
                arrowwidth=1.0, arrowcolor="#1b4d3e",
            ))

            anotacoes_caixas.append(dict(
                x=px0 + pad_x, y=py1 - (header_h * 0.52),
                xref="paper", yref="paper",
                text=f"<b>{cid_info['cidade']}:</b>",
                showarrow=False, xanchor="left", yanchor="middle",
                font=dict(size=10, color="#1b4d3e", family="Arial, sans-serif"),
            ))

            for idx_cl, cl in enumerate(clubes_cid):
                col_idx = idx_cl % cols_g
                row_idx = idx_cl // cols_g
                ix = px0 + pad_x + (step_x * (col_idx + 0.5))
                iy = py1 - header_h - (step_y * (row_idx + 0.5))

                b64 = get_escudo_b64(cl["clube"])
                if b64:
                    imagens_mapa.append(dict(
                        source=f"data:image/png;base64,{b64}",
                        xref="paper", yref="paper",
                        x=ix, y=iy, sizex=icon_w, sizey=icon_h,
                        xanchor="center", yanchor="middle", layer="above",
                    ))

    fig.update_layout(
        images=imagens_mapa, annotations=anotacoes_caixas, shapes=shapes_mapa,
        xaxis=dict(visible=False, scaleanchor="y", scaleratio=1, range=[x0_box, x1_box]),
        yaxis=dict(visible=False, range=[y0_box, y1_box]),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#b8d8eb",
        height=altura_fig, margin=dict(l=4, r=4, t=4, b=4),
    )

    st.plotly_chart(fig, use_container_width=True, config={"responsive": True})

    if nao_mapeados:
        st.caption(f"Clubes sem localidade mapeada ainda: {', '.join(nao_mapeados)}")


dados = (
    carregar_dados_competicao(nome_comp_foco, planilha_ativa, os.path.getmtime(planilha_ativa))
    if os.path.exists(planilha_ativa)
    else None
)

# --- 9. RENDERIZAÇÃO DA PÁGINA ---
if dados:
    b64_trofeu = get_trofeu_b64(dados["nome"])
    trofeu_html = (
        f'<div class="comp-trofeu-wrap">'
        f'<img class="comp-trofeu-img" src="data:image/png;base64,{b64_trofeu}" alt="Troféu {html.escape(dados["nome"])}" />'
        f"</div>"
        if b64_trofeu
        else ""
    )

    meta_comp = []
    if dados["estado"]:
        meta_comp.append(f'<span><strong>Federação:</strong> {html.escape(dados["estado"])}</span>')
    meta_comp.append(f'<span><strong>Edições Registradas:</strong> {len(dados["historico"])}</span>')

    st.markdown(
        f"""
        <div class="comp-hero">
            {trofeu_html}
            <div class="comp-info">
                <div class="comp-tags">
                    <span class="tag-categoria">{html.escape(dados["natureza"])}</span>
                    <span class="tag-modalidade">{html.escape(label_modalidade)}</span>
                </div>
                <div class="comp-title">{html.escape(dados["nome"])}</div>
                <div class="comp-meta">{"".join(meta_comp)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader("Quadro de Campeões e Vice-Campeões")
    renderizar_tabela_sumario(dados["campeoes"], dados["vices"])

    st.markdown("---")
    st.subheader("Resultados Ano a Ano")

    historico = dados["historico"]
    if historico:
        historico_ord = sorted(historico, key=lambda x: int(x["ano"]) if str(x["ano"]).isdigit() else 0, reverse=True)

        linhas_hist = []
        for item in historico_ord:
            ano = item["ano"]
            camp_nome = item["campeao"]
            vice_nome = item["vice"]

            escudo_c = get_escudo_img_tag(camp_nome)
            escudo_v = get_escudo_img_tag(vice_nome)

            linhas_hist.append(
                f"<tr>"
                f'<td class="col-ano">{html.escape(str(ano))}</td>'
                f'<td style="width:32px; text-align:center;">{escudo_c}</td>'
                f"<td><b>{html.escape(str(camp_nome))}</b></td>"
                f'<td style="width:32px; text-align:center;">{escudo_v}</td>'
                f"<td>{html.escape(str(vice_nome))}</td>"
                f"</tr>"
            )

        corpo_hist = "".join(linhas_hist)
        html_hist = (
            '<div class="table-scroll">'
            '<table class="tabela-sem-borda tabela-hist">'
            "<thead><tr>"
            '<th class="col-ano">Ano</th>'
            '<th style="width:32px;"></th>'
            "<th>Campeão</th>"
            '<th style="width:32px;"></th>'
            "<th>Vice-Campeão</th>"
            "</tr></thead>"
            f"<tbody>{corpo_hist}</tbody>"
            "</table></div>"
        )
        st.html(html_hist)
    else:
        st.info("Nenhuma edição cadastrada no histórico desta competição.")

    renderizar_grafico_evolucao(dados)
    renderizar_curiosidades_e_filtro_era(dados)
    renderizar_mapa_competicao(dados)
else:
    st.warning(f"Não foi possível localizar '{nome_comp_foco}' na planilha de {label_modalidade}.")

if st.sidebar.button("⬅ Voltar para Competições"):
    st.switch_page("pages/comp.py")
