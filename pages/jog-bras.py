import streamlit as st
import pandas as pd
import os
import base64
import re

# =========================================================
# 1. FUNÇÕES DE PARSER E UTILITÁRIOS
# =========================================================
def parse_ano(val):
    if pd.isna(val) or str(val).strip() == "":
        return None, None
    s = str(val).strip()
    if s.endswith('.0'):
        s = s[:-2]
    try:
        match = re.search(r'\d{4}', s)
        base = int(match.group()) if match else 0
    except Exception:
        base = 0
    return s, base

def limpar_str(val):
    if pd.isna(val):
        return ""
    s = str(val).strip()
    if s.endswith('.0') and s[:-2].isdigit():
        s = s[:-2]
    return "" if s.lower() == "nan" else s

def to_int(val):
    num = pd.to_numeric(val, errors='coerce')
    return int(num) if pd.notna(num) else 0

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
# 3. FUNÇÃO DA MARCA D'ÁGUA
# =========================================================
def adicionar_marca_dagua(caminho_imagem):
    if os.path.exists(caminho_imagem):
        with open(caminho_imagem, "rb") as image_file:
            encoded_string = base64.b64encode(image_file.read()).decode()
        st.markdown(
            f"""
            <style>
            [data-testid="stAppViewContainer"]::before {{
                content: ""; position: fixed; top: 60px; left: 0;
                width: 100vw; height: calc(100vh - 60px);
                background-image: url(data:image/png;base64,{encoded_string});
                background-size: cover; background-position: center center;
                background-repeat: no-repeat; opacity: 0.05; pointer-events: none; z-index: 0;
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
df_raw = pd.read_excel(path, header=None)

cabecalho_l1 = df_raw.iloc[0]
df = df_raw.iloc[2:].reset_index(drop=True)

lista_jogadores = df.iloc[:, COL_NOME].dropna().unique()
if len(lista_jogadores) == 0:
    st.warning("Nenhum atleta cadastrado na planilha jogadoresalpha.xlsx ainda.")
    st.stop()

atleta_sel = st.sidebar.selectbox("Escolha o Atleta", lista_jogadores)
dados_atleta = df[df.iloc[:, COL_NOME] == atleta_sel].iloc[0]

adicionar_marca_dagua(os.path.join(PASTA_FUNDOS, f"{atleta_sel}.png"))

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

j_xiii, pts_xiii = somar_bloco_league(IDX_STATS_XIII_INI, IDX_STATS_XIII_FIM)
media_xiii = pts_xiii / j_xiii if j_xiii > 0 else 0.0

j_9s, pts_9s = somar_bloco_league(IDX_STATS_9S_INI, IDX_STATS_9S_FIM)
media_9s = pts_9s / j_9s if j_9s > 0 else 0.0

jogou_sel_br = limpar_str(dados_atleta.iloc[COL_SELECAO_BR]).lower() == "sim"
estreia_sel = limpar_str(dados_atleta.iloc[COL_SELECAO_ESTREIA])
ultimo_sel = limpar_str(dados_atleta.iloc[COL_SELECAO_ULTIMO])

# =========================================================
# 6. LAYOUT - PERFIL E RANKINGS
# =========================================================
col_perfil, col_tabelas = st.columns([2, 1])

with col_perfil:
    c_card, c_info = st.columns([1, 2])
    with c_card:
        cam_card = os.path.join(PASTA_CARDS, f"{atleta_sel}.png")
        if os.path.exists(cam_card):
            st.image(cam_card, use_container_width=True)
        else:
            st.warning("Foto não encontrada")

    with c_info:
        st.title(f"{atleta_sel}")
        nome_completo = limpar_str(dados_atleta.iloc[COL_NOME_COMPLETO])
        if nome_completo:
            st.subheader(nome_completo)

        st.caption("**Rugby XIII**")
        r1, r2, r3 = st.columns(3)
        r1.metric("Jogos (XIII)", j_xiii)
        r2.metric("Pontos (XIII)", pts_xiii)
        r3.metric("Média (XIII)", f"{media_xiii:.2f}")

        st.caption("**Rugby Nines**")
        s1, s2, s3 = st.columns(3)
        s1.metric("Jogos (9s)", j_9s)
        s2.metric("Pontos (9s)", pts_9s)
        s3.metric("Média (9s)", f"{media_9s:.2f}")

    # --- INSÍGNIAS (RIBBONS) ---
    st.divider()
    st.write("### Galeria de Insígnias")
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
        cols_ins = st.columns(min(len(insignias), 6))
        for idx, ins in enumerate(insignias):
            with cols_ins[idx % len(cols_ins)]:
                st.markdown(f"🏆 **{ins}**")
    else:
        st.info("Nenhuma insígnia registrada.")

    # --- CLUBES (SEPARADO EM XIII E NINES) ---
    st.divider()
    st.write("### Estatísticas por Clube")

    def renderizar_clubes_modalidade(ini_c, fim_c, ini_s, fim_s, label_vazio):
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
            st.info(label_vazio)
            return

        df_rk = (
            pd.DataFrame.from_dict(resumo_ent, orient="index")
            .reset_index()
            .rename(columns={"index": "Clube"})
            .sort_values(by=["J", "Pts"], ascending=False)
        )
        l_cl = list(df_rk.iterrows())
        for i in range(0, len(l_cl), 4):
            cols = st.columns(12)
            for j in range(4):
                if (i + j) < len(l_cl):
                    _, row = l_cl[i + j]
                    b = j * 3
                    with cols[b]:
                        c_e = os.path.join(PASTA_ESCUDOS, f"{row['Clube']}.png")
                        if os.path.exists(c_e):
                            st.image(c_e, use_container_width=True)
                        else:
                            st.caption(row["Clube"])
                    with cols[b + 1]:
                        st.metric("J", int(row["J"]))
                    with cols[b + 2]:
                        st.metric("Pts", int(row["Pts"]))

    tab_cl_xiii, tab_cl_9s = st.tabs(["Rugby XIII", "Rugby Nines"])
    with tab_cl_xiii:
        renderizar_clubes_modalidade(
            IDX_CLUBES_XIII_INI, IDX_CLUBES_XIII_FIM,
            IDX_STATS_XIII_INI, IDX_STATS_XIII_FIM,
            "Nenhum clube registrado em Rugby XIII.",
        )
    with tab_cl_9s:
        renderizar_clubes_modalidade(
            IDX_CLUBES_9S_INI, IDX_CLUBES_9S_FIM,
            IDX_STATS_9S_INI, IDX_STATS_9S_FIM,
            "Nenhum clube registrado em Rugby Nines.",
        )

    # --- MATRIZES DE DESEMPENHO POR TEMPORADA ---
    st.divider()
    st.write("### Matrizes de Desempenho por Temporada")

    def gerar_matriz_league(titulo, ini, fim):
        st.write(f"#### {titulo}")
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
            st.info(f"Sem dados para {titulo}.")
            return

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
        st.dataframe(df_m[cols_s], use_container_width=True, hide_index=True)

    gerar_matriz_league("Clubes — Rugby XIII", IDX_STATS_XIII_INI, IDX_STATS_XIII_FIM)
    gerar_matriz_league("Clubes — Rugby Nines", IDX_STATS_9S_INI, IDX_STATS_9S_FIM)

# =========================================================
# 7. COLUNA DIREITA (HISTÓRICO DE PASSAGENS EM ABAS: XIII / 9s)
# =========================================================
with col_tabelas:
    st.write("### Histórico de Passagens")
    tab_hist_xiii, tab_hist_9s = st.tabs(["Rugby XIII", "Rugby Nines"])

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

    with tab_hist_xiii:
        df_hist_xiii = montar_historico_clubes(
            IDX_CLUBES_XIII_INI, IDX_CLUBES_XIII_FIM,
            IDX_STATS_XIII_INI, IDX_STATS_XIII_FIM,
        )
        if df_hist_xiii is not None:
            st.dataframe(df_hist_xiii, use_container_width=True, hide_index=True)
        else:
            st.info("Sem passagens registradas em Rugby XIII.")

    with tab_hist_9s:
        df_hist_9s = montar_historico_clubes(
            IDX_CLUBES_9S_INI, IDX_CLUBES_9S_FIM,
            IDX_STATS_9S_INI, IDX_STATS_9S_FIM,
        )
        if df_hist_9s is not None:
            st.dataframe(df_hist_9s, use_container_width=True, hide_index=True)
        else:
            st.info("Sem passagens registradas em Rugby Nines.")
