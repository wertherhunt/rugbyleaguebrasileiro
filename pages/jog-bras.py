import streamlit as st
import pandas as pd
import os
import base64
import html
import re

# =========================================================
# 1. FUNÇÕES DE PARSER E UTILITÁRIOS
# =========================================================
def parse_ano(val):
    if pd.isna(val) or str(val).strip() == "":
        return None, None
    s = str(val).strip()
    if s.endswith(".0"):
        s = s[:-2]
    try:
        match = re.search(r"\d{4}", s)
        base = int(match.group()) if match else 0
    except Exception:
        base = 0
    return s, base


def limpar_str(val):
    if pd.isna(val):
        return ""
    s = str(val).strip()
    if s.endswith(".0") and s[:-2].isdigit():
        s = s[:-2]
    return "" if s.lower() == "nan" else s


def to_int(val):
    num = pd.to_numeric(val, errors="coerce")
    return int(num) if pd.notna(num) else 0


@st.cache_data(show_spinner=False)
def carregar_planilha(caminho, mtime):
    return pd.read_excel(caminho, header=None)


@st.cache_data(show_spinner=False)
def img_to_b64(caminho, mtime):
    with open(caminho, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def obter_b64_seguro(caminho):
    if os.path.exists(caminho):
        return img_to_b64(caminho, os.path.getmtime(caminho))
    return None


# =========================================================
# 2. CONSTANTES DE MAPEAMENTO (ÍNDICES 0-BASED — RUGBY LEAGUE)
# =========================================================
COL_NOME = 0
COL_NOME_COMPLETO = 1
COL_JOGOS_RESUMO = 2
COL_SELECAO_BR = 3
COL_SELECAO_ESTREIA = 4
COL_SELECAO_ULTIMO = 5

# Blocos de clubes (stride = 4; +0: Ano, +2: Clube por conta das mesclagens)
IDX_CLUBES_XIII_INI, IDX_CLUBES_XIII_FIM, SALTO_CLUBES = 6, 114, 4   # G..DJ (27 entradas)
IDX_CLUBES_9S_INI, IDX_CLUBES_9S_FIM = 114, 174                      # DK..FR (15 entradas)
OFF_CLUBE_NOME = 2

# Blocos de estatísticas (stride = 10)
IDX_STATS_XIII_INI, IDX_STATS_XIII_FIM, SALTO_STATS = 174, 544, 10   # FS..TX (37 entradas)
IDX_STATS_9S_INI, IDX_STATS_9S_FIM = 544, 724                        # TY..AAV (18 entradas)

OFF_COMP = 1
OFF_HIER = 2
OFF_CLUBE = 3
OFF_JOGOS = 4
OFF_TRIES = 5
OFF_CONV = 6
OFF_PENAIS = 7
OFF_DROPS = 8
OFF_PONTOS = 9

# Futuros ribbons adicionais (a partir da coluna AAW)
IDX_RIBBONS_EXTRAS_INI = 724


# =========================================================
# 3. CSS RESPONSIVO GLOBAL + MARCA D'ÁGUA
# =========================================================
def injetar_css_responsivo(caminho_marca_dagua=None):
    bg_css = ""
    b64_bg = obter_b64_seguro(caminho_marca_dagua) if caminho_marca_dagua else None
    if b64_bg:
        bg_css = f"""
        [data-testid="stAppViewContainer"]::before {{
            content: "";
            position: fixed;
            top: 60px;
            left: 0;
            width: 100vw;
            height: calc(100vh - 60px);
            background-image: url(data:image/png;base64,{b64_bg});
            background-size: cover;
            background-position: center center;
            background-repeat: no-repeat;
            opacity: 0.05;
            pointer-events: none;
            z-index: 0;
        }}
        """

    st.markdown(
        f"""
        <style>
        {bg_css}

        /* Container principal com largura controlada e folga para a barra superior do Streamlit */
        .block-container {{
            max-width: 1240px !important;
            padding-top: clamp(3.75rem, 6vw, 4.5rem) !important;
            padding-left: clamp(0.75rem, 3vw, 2.2rem) !important;
            padding-right: clamp(0.75rem, 3vw, 2.2rem) !important;
            padding-bottom: 2.5rem !important;
        }}

        /* Tipografia fluida nos elementos nativos */
        h1 {{
            font-size: clamp(1.4rem, 3.5vw, 2.2rem) !important;
            line-height: 1.15 !important;
        }}
        h2 {{
            font-size: clamp(1.15rem, 2.5vw, 1.55rem) !important;
            line-height: 1.2 !important;
        }}
        h3 {{
            font-size: clamp(1rem, 2vw, 1.25rem) !important;
            line-height: 1.25 !important;
            margin-top: 0.2rem !important;
        }}
        h4 {{
            font-size: clamp(0.9rem, 1.8vw, 1.08rem) !important;
        }}

        /* Títulos de seção customizados */
        .sec-title {{
            font-size: clamp(0.98rem, 2vw, 1.18rem);
            font-weight: 700;
            margin: 1.15rem 0 0.65rem 0;
            padding-bottom: 0.35rem;
            border-bottom: 1px solid rgba(128, 128, 128, 0.22);
            letter-spacing: 0.01em;
        }}

        /* ---- HERO DO JOGADOR ---- */
        .player-hero {{
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: clamp(0.9rem, 2.5vw, 1.5rem);
            padding: clamp(0.85rem, 2.2vw, 1.35rem);
            border-radius: 14px;
            background: rgba(128, 128, 128, 0.07);
            border: 1px solid rgba(128, 128, 128, 0.18);
            margin-bottom: 0.75rem;
        }}
        .player-photo-wrap {{
            flex: 0 0 auto;
            width: clamp(115px, 22vw, 185px);
            display: flex;
            justify-content: center;
            align-items: center;
        }}
        .player-photo {{
            width: 100%;
            height: auto;
            max-height: 230px;
            object-fit: contain;
            border-radius: 10px;
            display: block;
        }}
        .player-photo-placeholder {{
            width: 100%;
            aspect-ratio: 3 / 4;
            border-radius: 10px;
            background: rgba(128, 128, 128, 0.12);
            border: 1px dashed rgba(128, 128, 128, 0.35);
            display: flex;
            align-items: center;
            justify-content: center;
            text-align: center;
            font-size: clamp(0.72rem, 1.8vw, 0.85rem);
            opacity: 0.7;
            padding: 0.5rem;
        }}
        .player-info {{
            flex: 1 1 260px;
            min-width: 0;
        }}
        .player-name {{
            font-size: clamp(1.35rem, 3.8vw, 2.15rem);
            font-weight: 800;
            line-height: 1.12;
            margin: 0;
            word-break: break-word;
        }}
        .player-fullname {{
            font-size: clamp(0.82rem, 2vw, 1.02rem);
            opacity: 0.78;
            margin: 0.25rem 0 0.85rem 0;
            line-height: 1.3;
            word-break: break-word;
        }}

        /* Blocos de estatísticas (XIII / Nines) dentro do Hero */
        .stats-group {{
            margin-top: 0.65rem;
        }}
        .stats-group-label {{
            font-size: clamp(0.7rem, 1.6vw, 0.8rem);
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            opacity: 0.72;
            margin-bottom: 0.35rem;
        }}
        .stats-row {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: clamp(0.4rem, 1.2vw, 0.7rem);
        }}
        .stat-box {{
            background: rgba(128, 128, 128, 0.08);
            border: 1px solid rgba(128, 128, 128, 0.16);
            border-radius: 10px;
            padding: clamp(0.45rem, 1.2vw, 0.65rem) 0.4rem;
            text-align: center;
            min-width: 0;
        }}
        .stat-val {{
            font-size: clamp(1.05rem, 3vw, 1.55rem);
            font-weight: 700;
            line-height: 1.15;
            white-space: nowrap;
        }}
        .stat-lbl {{
            font-size: clamp(0.65rem, 1.5vw, 0.78rem);
            opacity: 0.75;
            margin-top: 0.15rem;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}

        /* ---- INSÍGNIAS (RIBBONS) ---- */
        .ribbons-wrap {{
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            align-items: center;
            margin-bottom: 0.4rem;
        }}
        .ribbon-pill {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 5px 11px;
            border-radius: 999px;
            background: rgba(128, 128, 128, 0.1);
            border: 1px solid rgba(128, 128, 128, 0.22);
            font-size: clamp(0.74rem, 1.8vw, 0.86rem);
            font-weight: 600;
            line-height: 1.25;
        }}

        /* ---- GRADE DE CLUBES (SUBSTITUI st.columns(12)) ---- */
        .clubs-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(170px, 1fr));
            gap: clamp(0.55rem, 1.5vw, 0.85rem);
            margin-top: 0.4rem;
        }}
        .club-card {{
            display: flex;
            align-items: center;
            gap: 0.65rem;
            padding: 0.65rem 0.75rem;
            border-radius: 11px;
            background: rgba(128, 128, 128, 0.06);
            border: 1px solid rgba(128, 128, 128, 0.18);
            min-width: 0;
        }}
        .club-crest {{
            width: clamp(36px, 6vw, 48px);
            height: clamp(36px, 6vw, 48px);
            object-fit: contain;
            flex-shrink: 0;
            display: block;
        }}
        .club-crest-fallback {{
            width: clamp(36px, 6vw, 48px);
            height: clamp(36px, 6vw, 48px);
            border-radius: 8px;
            background: rgba(128, 128, 128, 0.16);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.75rem;
            font-weight: 700;
            flex-shrink: 0;
        }}
        .club-body {{
            min-width: 0;
            flex: 1;
        }}
        .club-name {{
            font-size: clamp(0.76rem, 1.7vw, 0.88rem);
            font-weight: 700;
            line-height: 1.2;
            margin-bottom: 0.3rem;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}
        .club-nums {{
            display: flex;
            gap: 0.65rem;
            font-size: clamp(0.72rem, 1.6vw, 0.82rem);
            opacity: 0.88;
        }}
        .club-nums strong {{
            font-weight: 700;
        }}

        /* Mensagem discreta para blocos sem dados */
        .empty-note {{
            font-size: clamp(0.78rem, 1.8vw, 0.88rem);
            opacity: 0.68;
            padding: 0.55rem 0.75rem;
            border-radius: 8px;
            background: rgba(128, 128, 128, 0.06);
            border: 1px dashed rgba(128, 128, 128, 0.22);
        }}

        /* Ajustes finos para telas pequenas (celulares) */
        @media (max-width: 640px) {{
            [data-testid="stVerticalBlock"] {{
                gap: 0.65rem !important;
            }}
            .player-hero {{
                justify-content: center;
            }}
            .player-photo-wrap {{
                width: clamp(110px, 38vw, 155px);
            }}
            .player-name, .player-fullname {{
                text-align: center;
            }}
            .clubs-grid {{
                grid-template-columns: repeat(auto-fill, minmax(145px, 1fr));
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# =========================================================
# 4. CONFIGURAÇÃO E DADOS
# =========================================================
st.set_page_config(layout="wide", page_title="Rugby League Brasileiro")

DIRETORIO_PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PASTA_CARDS = os.path.join(DIRETORIO_PROJETO, "assets", "assets_cards_jogadores")
PASTA_ESCUDOS = os.path.join(DIRETORIO_PROJETO, "assets", "assets_escudos")
PASTA_FUNDOS = os.path.join(DIRETORIO_PROJETO, "assets", "assets_fundo_jogadores")

path = os.path.join(DIRETORIO_PROJETO, "jogadoresalpha.xlsx")
df_raw = carregar_planilha(path, os.path.getmtime(path))

cabecalho_l1 = df_raw.iloc[0]
df = df_raw.iloc[2:].reset_index(drop=True)

lista_jogadores = df.iloc[:, COL_NOME].dropna().unique()
if len(lista_jogadores) == 0:
    st.warning("Nenhum atleta cadastrado na planilha jogadoresalpha.xlsx ainda.")
    st.stop()

atleta_sel = st.sidebar.selectbox("Escolha o Atleta", lista_jogadores)
dados_atleta = df[df.iloc[:, COL_NOME] == atleta_sel].iloc[0]

injetar_css_responsivo(os.path.join(PASTA_FUNDOS, f"{atleta_sel}.png"))


# =========================================================
# 5. MOTOR DE CÁLCULO (SEPARADO EM XIII E NINES)
# =========================================================
def somar_bloco_league(ini, fim):
    sj, spts = 0, 0
    limite = min(fim, len(dados_atleta))
    for i in range(ini, limite, SALTO_STATS):
        if i + OFF_PONTOS < len(dados_atleta) and pd.notna(dados_atleta.iloc[i]):
            sj += to_int(dados_atleta.iloc[i + OFF_JOGOS])
            spts += to_int(dados_atleta.iloc[i + OFF_PONTOS])
    return sj, spts


def coletar_clubes_modalidade(ini_c, fim_c, ini_s, fim_s):
    resumo_ent = {}

    for i in range(ini_c, min(fim_c, len(dados_atleta)), SALTO_CLUBES):
        if i + OFF_CLUBE_NOME < len(dados_atleta):
            nome = limpar_str(dados_atleta.iloc[i + OFF_CLUBE_NOME])
            if nome and nome not in resumo_ent:
                resumo_ent[nome] = {"J": 0, "Pts": 0}

    for i in range(ini_s, min(fim_s, len(dados_atleta)), SALTO_STATS):
        if i + OFF_PONTOS < len(dados_atleta):
            nome = limpar_str(dados_atleta.iloc[i + OFF_CLUBE])
            if nome:
                if nome not in resumo_ent:
                    resumo_ent[nome] = {"J": 0, "Pts": 0}
                resumo_ent[nome]["J"] += to_int(dados_atleta.iloc[i + OFF_JOGOS])
                resumo_ent[nome]["Pts"] += to_int(dados_atleta.iloc[i + OFF_PONTOS])

    if not resumo_ent:
        return pd.DataFrame(columns=["Clube", "J", "Pts"])

    return (
        pd.DataFrame.from_dict(resumo_ent, orient="index")
        .reset_index()
        .rename(columns={"index": "Clube"})
        .sort_values(by=["J", "Pts"], ascending=False)
    )


def montar_matriz_league(ini, fim):
    registros = []
    hierarquias_encontradas = []

    for i in range(ini, min(fim, len(dados_atleta)), SALTO_STATS):
        if i + OFF_PONTOS >= len(dados_atleta):
            break
        ano_disp, ano_base = parse_ano(dados_atleta.iloc[i])
        if not ano_disp:
            continue

        v_hier = limpar_str(dados_atleta.iloc[i + OFF_HIER]) or "Geral"
        v_clube = limpar_str(dados_atleta.iloc[i + OFF_CLUBE])
        if not v_clube:
            continue

        v_j = to_int(dados_atleta.iloc[i + OFF_JOGOS])
        v_pts = to_int(dados_atleta.iloc[i + OFF_PONTOS])

        if v_hier not in hierarquias_encontradas:
            hierarquias_encontradas.append(v_hier)

        registros.append((ano_base, ano_disp, v_clube, v_hier, v_j, v_pts))

    if not registros:
        return None

    matriz = {}
    for ano_base, ano_disp, v_clube, v_hier, v_j, v_pts in registros:
        chave = (ano_base, ano_disp, v_clube)
        if chave not in matriz:
            matriz[chave] = {
                ("Identificação", "AnoBase"): ano_base,
                ("Identificação", "Ano"): str(ano_disp),
                ("Identificação", "Equipe"): v_clube,
            }
            for h in hierarquias_encontradas + ["Soma Total"]:
                matriz[chave][(h, "Jogos")] = 0
                matriz[chave][(h, "Pontos")] = 0

        matriz[chave][(v_hier, "Jogos")] += v_j
        matriz[chave][(v_hier, "Pontos")] += v_pts
        matriz[chave][("Soma Total", "Jogos")] += v_j
        matriz[chave][("Soma Total", "Pontos")] += v_pts

    df_m = pd.DataFrame(list(matriz.values()))
    df_m.columns = pd.MultiIndex.from_tuples(df_m.columns)
    df_m = df_m.sort_values(("Identificação", "AnoBase"))
    cols_s = [c for c in df_m.columns if c[1] != "AnoBase"]
    return df_m[cols_s]


def montar_historico_clubes(ini_c, fim_c, ini_s, fim_s):
    resumo_c = []
    for i in range(ini_c, min(fim_c, len(dados_atleta)), SALTO_CLUBES):
        if i + OFF_CLUBE_NOME < len(dados_atleta):
            ano_d, ano_b = parse_ano(dados_atleta.iloc[i])
            if ano_d:
                ent = limpar_str(dados_atleta.iloc[i + OFF_CLUBE_NOME])
                if ent:
                    resumo_c.append({"Ano_D": ano_d, "Ano_B": ano_b, "Ent": ent})

    df_base = pd.DataFrame(resumo_c)
    if df_base.empty:
        return None

    detalhes = []
    for i in range(ini_s, min(fim_s, len(dados_atleta)), SALTO_STATS):
        if i + OFF_PONTOS < len(dados_atleta):
            ano_d_det, _ = parse_ano(dados_atleta.iloc[i])
            if ano_d_det:
                ent_det = limpar_str(dados_atleta.iloc[i + OFF_CLUBE])
                if ent_det:
                    detalhes.append({
                        "Ano_D": ano_d_det,
                        "Ent": ent_det,
                        "J": to_int(dados_atleta.iloc[i + OFF_JOGOS]),
                        "Pts": to_int(dados_atleta.iloc[i + OFF_PONTOS]),
                    })

    df_det = pd.DataFrame(detalhes)
    if not df_det.empty:
        df_det_sum = df_det.groupby(["Ano_D", "Ent"]).agg({"J": "sum", "Pts": "sum"}).reset_index()
        df_final = pd.merge(df_base, df_det_sum, on=["Ano_D", "Ent"], how="left").fillna(0)
    else:
        df_final = df_base.copy()
        df_final["J"] = 0
        df_final["Pts"] = 0

    df_final = df_final.sort_values(["Ent", "Ano_B"])
    df_final["gap"] = df_final.groupby("Ent")["Ano_B"].diff()
    df_final["stint"] = (df_final["gap"] > 1).cumsum()

    ag = (
        df_final.groupby(["Ent", "stint"])
        .agg(
            A_Min=("Ano_B", "min"),
            A_F=("Ano_D", "first"),
            A_L=("Ano_D", "last"),
            J=("J", "sum"),
            Pts=("Pts", "sum"),
        )
        .reset_index()
        .sort_values("A_Min")
    )

    f_disp = pd.DataFrame()
    f_disp["Ano"] = ag.apply(
        lambda x: f"{x['A_F']} - {x['A_L']}" if x["A_F"] != x["A_L"] else str(x["A_F"]),
        axis=1,
    )
    f_disp["Clube"] = ag["Ent"]
    f_disp["J"] = ag["J"].astype(int)
    f_disp["Pts"] = ag["Pts"].astype(int)
    return f_disp


# Pré-cálculo dos dados do atleta selecionado
j_xiii, pts_xiii = somar_bloco_league(IDX_STATS_XIII_INI, IDX_STATS_XIII_FIM)
media_xiii = pts_xiii / j_xiii if j_xiii > 0 else 0.0

j_9s, pts_9s = somar_bloco_league(IDX_STATS_9S_INI, IDX_STATS_9S_FIM)
media_9s = pts_9s / j_9s if j_9s > 0 else 0.0

df_cl_xiii = coletar_clubes_modalidade(
    IDX_CLUBES_XIII_INI, IDX_CLUBES_XIII_FIM, IDX_STATS_XIII_INI, IDX_STATS_XIII_FIM
)
df_cl_9s = coletar_clubes_modalidade(
    IDX_CLUBES_9S_INI, IDX_CLUBES_9S_FIM, IDX_STATS_9S_INI, IDX_STATS_9S_FIM
)

df_mat_xiii = montar_matriz_league(IDX_STATS_XIII_INI, IDX_STATS_XIII_FIM)
df_mat_9s = montar_matriz_league(IDX_STATS_9S_INI, IDX_STATS_9S_FIM)

df_hist_xiii = montar_historico_clubes(
    IDX_CLUBES_XIII_INI, IDX_CLUBES_XIII_FIM, IDX_STATS_XIII_INI, IDX_STATS_XIII_FIM
)
df_hist_9s = montar_historico_clubes(
    IDX_CLUBES_9S_INI, IDX_CLUBES_9S_FIM, IDX_STATS_9S_INI, IDX_STATS_9S_FIM
)

tem_xiii = (j_xiii > 0) or (not df_cl_xiii.empty)
tem_9s = (j_9s > 0) or (not df_cl_9s.empty)

jogou_sel_br = limpar_str(dados_atleta.iloc[COL_SELECAO_BR]).lower() == "sim"
estreia_sel = limpar_str(dados_atleta.iloc[COL_SELECAO_ESTREIA])
ultimo_sel = limpar_str(dados_atleta.iloc[COL_SELECAO_ULTIMO])


# =========================================================
# 6. COMPONENTES HTML RESPONSIVOS
# =========================================================
def bloco_stats_html(titulo, jogos, pontos, media):
    return (
        f'<div class="stats-group">'
        f'<div class="stats-group-label">{html.escape(titulo)}</div>'
        f'<div class="stats-row">'
        f'<div class="stat-box"><div class="stat-val">{jogos}</div><div class="stat-lbl">Jogos</div></div>'
        f'<div class="stat-box"><div class="stat-val">{pontos}</div><div class="stat-lbl">Pontos</div></div>'
        f'<div class="stat-box"><div class="stat-val">{media:.2f}</div><div class="stat-lbl">Média</div></div>'
        f"</div></div>"
    )


def renderizar_hero_jogador():
    cam_card = os.path.join(PASTA_CARDS, f"{atleta_sel}.png")
    b64_card = obter_b64_seguro(cam_card)
    if b64_card:
        foto_html = f'<img class="player-photo" src="data:image/png;base64,{b64_card}" alt="{html.escape(str(atleta_sel))}" />'
    else:
        foto_html = '<div class="player-photo-placeholder">Foto não encontrada</div>'

    nome_completo = limpar_str(dados_atleta.iloc[COL_NOME_COMPLETO])
    fullname_html = (
        f'<div class="player-fullname">{html.escape(nome_completo)}</div>'
        if nome_completo
        else ""
    )

    stats_html = ""
    if tem_xiii or not tem_9s:
        stats_html += bloco_stats_html("Rugby XIII", j_xiii, pts_xiii, media_xiii)
    if tem_9s or not tem_xiii:
        stats_html += bloco_stats_html("Rugby Nines", j_9s, pts_9s, media_9s)

    st.markdown(
        f"""
        <div class="player-hero">
            <div class="player-photo-wrap">{foto_html}</div>
            <div class="player-info">
                <div class="player-name">{html.escape(str(atleta_sel))}</div>
                {fullname_html}
                {stats_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def renderizar_grade_clubes(df_rk, msg_vazio):
    if df_rk.empty:
        st.markdown(f'<div class="empty-note">{html.escape(msg_vazio)}</div>', unsafe_allow_html=True)
        return

    cards = []
    for _, row in df_rk.iterrows():
        clube = str(row["Clube"])
        cam_escudo = os.path.join(PASTA_ESCUDOS, f"{clube}.png")
        b64_esc = obter_b64_seguro(cam_escudo)
        if b64_esc:
            esc_html = f'<img class="club-crest" src="data:image/png;base64,{b64_esc}" alt="{html.escape(clube)}" />'
        else:
            iniciais = "".join(p[0] for p in clube.split()[:2]).upper() or "?"
            esc_html = f'<div class="club-crest-fallback">{html.escape(iniciais)}</div>'

        cards.append(
            f'<div class="club-card" title="{html.escape(clube)}">'
            f"{esc_html}"
            f'<div class="club-body">'
            f'<div class="club-name">{html.escape(clube)}</div>'
            f'<div class="club-nums">'
            f'<span>J: <strong>{int(row["J"])}</strong></span>'
            f'<span>Pts: <strong>{int(row["Pts"])}</strong></span>'
            f"</div></div></div>"
        )

    st.markdown(f'<div class="clubs-grid">{"".join(cards)}</div>', unsafe_allow_html=True)


def renderizar_secao_modalidades(itens, msg_vazio_geral):
    """
    itens = lista de tuplas (titulo_aba, tem_dados, callback_render)
    Mostra apenas as abas que têm dados; se só houver uma, renderiza direto sem aba sobrando.
    """
    ativos = [(titulo, fn) for titulo, ok, fn in itens if ok]
    if not ativos:
        st.markdown(f'<div class="empty-note">{html.escape(msg_vazio_geral)}</div>', unsafe_allow_html=True)
        return
    if len(ativos) == 1:
        titulo, fn = ativos[0]
        st.caption(f"**{titulo}**")
        fn()
        return

    abas = st.tabs([t for t, _ in ativos])
    for aba, (_, fn) in zip(abas, ativos):
        with aba:
            fn()


# =========================================================
# 7. LAYOUT - PERFIL E HISTÓRICO
# =========================================================
col_perfil, col_tabelas = st.columns([1.85, 1], gap="medium")

with col_perfil:
    renderizar_hero_jogador()

    # --- INSÍGNIAS (RIBBONS) ---
    insignias = []
    if jogou_sel_br:
        if estreia_sel and ultimo_sel and estreia_sel != ultimo_sel:
            insignias.append(f"Seleção Brasileira ({estreia_sel}–{ultimo_sel})")
        elif estreia_sel:
            insignias.append(f"Seleção Brasileira ({estreia_sel})")
        else:
            insignias.append("Seleção Brasileira")

    for idx_r in range(IDX_RIBBONS_EXTRAS_INI, len(dados_atleta)):
        if limpar_str(dados_atleta.iloc[idx_r]).lower() == "sim":
            nome_r = limpar_str(cabecalho_l1.iloc[idx_r]).replace("Insígnia ", "").replace("'", "")
            if nome_r:
                insignias.append(nome_r)

    if insignias:
        st.markdown('<div class="sec-title">Galeria de Insígnias</div>', unsafe_allow_html=True)
        pills = "".join(
            f'<div class="ribbon-pill">🏆 {html.escape(ins)}</div>'
            for ins in insignias
        )
        st.markdown(f'<div class="ribbons-wrap">{pills}</div>', unsafe_allow_html=True)

    # --- CLUBES (GRADE RESPONSIVA) ---
    st.markdown('<div class="sec-title">Estatísticas por Clube</div>', unsafe_allow_html=True)
    renderizar_secao_modalidades(
        [
            ("Rugby XIII", not df_cl_xiii.empty, lambda: renderizar_grade_clubes(df_cl_xiii, "Nenhum clube registrado em Rugby XIII.")),
            ("Rugby Nines", not df_cl_9s.empty, lambda: renderizar_grade_clubes(df_cl_9s, "Nenhum clube registrado em Rugby Nines.")),
        ],
        "Nenhum clube registrado para este atleta.",
    )

    # --- MATRIZES DE DESEMPENHO POR TEMPORADA ---
    st.markdown('<div class="sec-title">Matrizes de Desempenho por Temporada</div>', unsafe_allow_html=True)
    renderizar_secao_modalidades(
        [
            ("Rugby XIII", df_mat_xiii is not None, lambda: st.dataframe(df_mat_xiii, use_container_width=True, hide_index=True)),
            ("Rugby Nines", df_mat_9s is not None, lambda: st.dataframe(df_mat_9s, use_container_width=True, hide_index=True)),
        ],
        "Sem matrizes de desempenho registradas para este atleta.",
    )


# =========================================================
# 8. COLUNA DIREITA (HISTÓRICO DE PASSAGENS)
# =========================================================
with col_tabelas:
    st.markdown('<div class="sec-title" style="margin-top: 0;">Histórico de Passagens</div>', unsafe_allow_html=True)

    col_cfg_hist = {
        "Ano": st.column_config.TextColumn("Ano"),
        "Clube": st.column_config.TextColumn("Clube"),
        "J": st.column_config.NumberColumn("J", format="%d"),
        "Pts": st.column_config.NumberColumn("Pts", format="%d"),
    }

    renderizar_secao_modalidades(
        [
            ("Rugby XIII", df_hist_xiii is not None, lambda: st.dataframe(df_hist_xiii, use_container_width=True, hide_index=True, column_config=col_cfg_hist)),
            ("Rugby Nines", df_hist_9s is not None, lambda: st.dataframe(df_hist_9s, use_container_width=True, hide_index=True, column_config=col_cfg_hist)),
        ],
        "Sem passagens registradas para este atleta.",
    )
