import streamlit as st
import pandas as pd
import os
import base64
import re

# --- 1. CONFIGURAÇÃO DE CAMINHOS (DINÂMICO) ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_CLUBES = os.path.join(BASE_DIR, "clubes.xlsx")
PLANILHA_TORNEIOS_XIII = os.path.join(BASE_DIR, "torneiosalpha.xlsx")
PLANILHA_TORNEIOS_9S = os.path.join(BASE_DIR, "torneiosnines.xlsx")
ESCUDOS_DIR = os.path.join(BASE_DIR, "assets", "assets_escudos")

# --- 2. FUNÇÕES AUXILIARES DE IMAGEM ---
@st.cache_data
def get_escudo_base64(caminho):
    if caminho and os.path.exists(caminho):
        with open(caminho, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return ""

@st.cache_data
def listar_escudos_clube(nome_clube):
    escudos = []
    principal = os.path.join(ESCUDOS_DIR, f"{nome_clube}.png")
    if os.path.exists(principal):
        escudos.append({"caminho": principal, "rotulo": "Escudo Atual"})

    if os.path.exists(ESCUDOS_DIR):
        padrao = re.compile(rf"^{re.escape(nome_clube)}-(\d+)\.png$", re.IGNORECASE)
        historicos = []
        for arquivo in os.listdir(ESCUDOS_DIR):
            match = padrao.match(arquivo)
            if match:
                ordem = int(match.group(1))
                historicos.append((ordem, os.path.join(ESCUDOS_DIR, arquivo)))

        historicos.sort(key=lambda x: x[0])
        for idx, (_, caminho) in enumerate(historicos, start=1):
            historicos_label = f"Escudo Anterior ({idx})" if len(historicos) > 1 else "Escudo Anterior"
            escudos.append({"caminho": caminho, "rotulo": historicos_label})

    return escudos

# --- 3. RECUPERAR O CLUBE SELECIONADO ---
if 'clube_foco' not in st.session_state:
    st.error("Nenhum clube selecionado.")
    if st.button("Voltar para Clubes"):
        st.switch_page("pages/club.py")
    st.stop()

nome_clube_busca = st.session_state['clube_foco']

# --- 4. ESTILO CSS ---
st.markdown("""
    <style>
        .container-escudo {
            display: flex;
            justify-content: center;
            align-items: flex-start;
            width: 100%;
            padding-top: 10px;
        }
        h1 {
            margin-top: -10px;
            margin-bottom: 0px;
        }
        .categoria-hierarquica {
            font-size: 20px;
            font-weight: 700;
            margin-top: 25px;
            margin-bottom: 12px;
            padding-bottom: 4px;
            border-bottom: 2px solid rgba(128, 128, 128, 0.35);
            color: var(--text-color);
        }
        .bloco-torneio {
            margin-bottom: 14px;
            line-height: 1.5;
        }
        .nome-torneio {
            font-size: 15px;
            font-weight: 700;
            margin-bottom: 2px;
        }
        .linha-conquista {
            font-size: 14px;
            margin-left: 10px;
        }
    </style>
""", unsafe_allow_html=True)

# --- 5. CARREGAMENTO DOS DADOS CADASTRAIS (clubes.xlsx) ---
@st.cache_data
def carregar_dados_clube(nome_busca):
    if os.path.exists(DB_CLUBES):
        df = pd.read_excel(DB_CLUBES, header=0)
        dados = df[df['Nome'] == nome_busca]
        if not dados.empty:
            return dados.iloc[0]
    return None

clube = carregar_dados_clube(nome_clube_busca)

# --- 6. PROCESSAMENTO DE PONTOS, RANKING E TÍTULOS (XIII E NINES) ---
@st.cache_data
def processar_ranking_e_conquistas(nome_clube_alvo, caminho_planilha):
    if not os.path.exists(caminho_planilha) or not os.path.exists(DB_CLUBES):
        return {"pontos": 0, "ranking": "—", "conquistas": {}}

    df_cad = pd.read_excel(DB_CLUBES, header=0)
    clubes_brasileiros = set(df_cad['Nome'].dropna().astype(str).str.strip())

    df_raw = pd.read_excel(caminho_planilha, header=None)
    if df_raw.shape[0] <= 5:
        return {"pontos": 0, "ranking": "—", "conquistas": {}}

    linha_0_ffill = df_raw.iloc[0, 1:].ffill()
    anos = df_raw.iloc[5:, 0].values

    pontos_por_clube = {}
    titulos_clube_alvo = {}

    for col_idx in range(1, df_raw.shape[1]):
        pos = str(df_raw.iloc[3, col_idx]).strip().upper() if pd.notna(df_raw.iloc[3, col_idx]) else ""
        nome_cel = df_raw.iloc[2, col_idx]
        if pd.isna(nome_cel) and "VICE" in pos and col_idx > 1:
            nome_cel = df_raw.iloc[2, col_idx - 1]
        if pd.isna(nome_cel):
            continue

        cat = str(df_raw.iloc[0, col_idx]).strip()
        if pd.isna(df_raw.iloc[0, col_idx]):
            cat = str(linha_0_ffill.iloc[col_idx - 1]).strip()

        comp = str(nome_cel).strip()
        if not comp or comp.lower() == "nan":
            continue

        peso_raw = df_raw.iloc[4, col_idx]
        peso = 0.0
        if pd.notna(peso_raw):
            try:
                peso = float(peso_raw)
            except Exception:
                peso = 0.0

        is_campeao = "CAMPEÃO" in pos and "VICE" not in pos
        is_vice = "VICE" in pos

        col_valores = df_raw.iloc[5:, col_idx].values

        for ano, val in zip(anos, col_valores):
            if pd.notna(val) and str(val).strip() != '':
                clube_reg = str(val).strip().replace('\xa0', '')
                ano_str = str(ano).strip()
                if ano_str.endswith('.0'):
                    ano_str = ano_str[:-2]
                ano_val = int(ano_str) if ano_str.isdigit() else ano_str

                if clube_reg in clubes_brasileiros:
                    pontos_por_clube[clube_reg] = pontos_por_clube.get(clube_reg, 0.0) + peso

                if clube_reg == nome_clube_alvo:
                    if cat not in titulos_clube_alvo:
                        titulos_clube_alvo[cat] = {}
                    if comp not in titulos_clube_alvo[cat]:
                        titulos_clube_alvo[cat][comp] = {'campeao': [], 'vice': []}

                    if is_campeao:
                        titulos_clube_alvo[cat][comp]['campeao'].append(ano_val)
                    elif is_vice:
                        titulos_clube_alvo[cat][comp]['vice'].append(ano_val)

    ranking_series = pd.Series(pontos_por_clube).sort_values(ascending=False)

    if nome_clube_alvo in ranking_series:
        posicao = ranking_series.index.get_loc(nome_clube_alvo) + 1
        posicao_txt = f"{posicao}º"
        val_pts = ranking_series[nome_clube_alvo]
        pontos_total = int(val_pts) if float(val_pts).is_integer() else round(float(val_pts), 1)
    else:
        posicao_txt = "—"
        pontos_total = 0

    return {
        "pontos": pontos_total,
        "ranking": posicao_txt,
        "conquistas": titulos_clube_alvo
    }

dados_xiii = processar_ranking_e_conquistas(nome_clube_busca, PLANILHA_TORNEIOS_XIII)
dados_9s = processar_ranking_e_conquistas(nome_clube_busca, PLANILHA_TORNEIOS_9S)

# --- 7. INTERFACE DO PERFIL ---
if clube is not None:
    nome_atual = clube['Nome']
    lista_escudos = listar_escudos_clube(nome_atual)

    chave_idx = f"idx_escudo_{nome_atual}"
    if chave_idx not in st.session_state:
        st.session_state[chave_idx] = 0

    if lista_escudos:
        idx_atual = st.session_state[chave_idx] % len(lista_escudos)
        escudo_ativo = lista_escudos[idx_atual]
        escudo_path = escudo_ativo["caminho"]
        escudo_b64 = get_escudo_base64(escudo_path)
    else:
        escudo_path = ""
        escudo_b64 = ""

    if escudo_b64:
        st.markdown(f"""
            <style>
                [data-testid="stAppViewContainer"]::before {{
                    content: "";
                    position: fixed;
                    top: 50%;
                    left: 55%;
                    transform: translate(-50%, -50%);
                    width: 480px;
                    height: 480px;
                    background-image: url("data:image/png;base64,{escudo_b64}");
                    background-repeat: no-repeat;
                    background-position: center;
                    background-size: contain;
                    opacity: 0.06;
                    pointer-events: none;
                    z-index: 0;
                }}
                div[data-testid="column"] button[kind="secondary"] {{
                    border: none !important;
                    background: transparent !important;
                    font-size: 16px !important;
                    padding: 0px !important;
                    min-height: 24px !important;
                    line-height: 1 !important;
                    opacity: 0.65;
                }}
                div[data-testid="column"] button[kind="secondary"]:hover {{
                    opacity: 1;
                    color: #ff4b4b !important;
                }}
            </style>
        """, unsafe_allow_html=True)

    fundacao_txt = str(int(clube['Ano de Fundação'])) if not pd.isna(clube['Ano de Fundação']) else "Dados em processamento"

    col_escudo, col_dados, col_metricas = st.columns([1.2, 1.8, 1.4])

    with col_escudo:
        if len(lista_escudos) > 1:
            c_esq, c_img, c_dir = st.columns([0.6, 3.8, 0.6], vertical_alignment="center", gap="small")

            with c_esq:
                if st.button("‹", key=f"prev_{nome_atual}", help="Escudo anterior"):
                    st.session_state[chave_idx] = (idx_atual - 1) % len(lista_escudos)
                    st.rerun()

            with c_img:
                st.markdown('<div class="container-escudo">', unsafe_allow_html=True)
                st.image(escudo_path, width=120)
                st.markdown('</div>', unsafe_allow_html=True)

            with c_dir:
                if st.button("›", key=f"next_{nome_atual}", help="Próximo escudo"):
                    st.session_state[chave_idx] = (idx_atual + 1) % len(lista_escudos)
                    st.rerun()

        elif len(lista_escudos) == 1:
            st.markdown('<div class="container-escudo">', unsafe_allow_html=True)
            st.image(escudo_path, width=120)
            st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.warning("Escudo não encontrado")

    with col_dados:
        st.markdown(f"# {clube['Nome']}")
        st.markdown(f"**{clube['Nome Completo']}**")

        if not pd.isna(clube['Cidade']):
            st.write(f"📍 {clube['Cidade']}")

        st.write(f"📅 Fundação: {fundacao_txt}")

        if not pd.isna(clube['Ano de Extinção']):
            st.markdown(f"⚰️ Extinção: :red[{int(clube['Ano de Extinção'])}]")

    with col_metricas:
        m_xiii, m_9s = st.columns(2)
        with m_xiii:
            st.caption("**Rugby XIII**")
            st.metric(label="Ranking XIII", value=dados_xiii["ranking"])
            st.metric(label="Pontos XIII", value=dados_xiii["pontos"])
        with m_9s:
            st.caption("**Rugby Nines**")
            st.metric(label="Ranking 9s", value=dados_9s["ranking"])
            st.metric(label="Pontos 9s", value=dados_9s["pontos"])

    if not pd.isna(clube['Observações']):
        st.markdown("---")
        with st.expander("📖 Observações Históricas", expanded=False):
            st.write(clube['Observações'])

    st.markdown("---")

    st.subheader("Galeria de Títulos e Conquistas")

    ordem_hierarquica = [
        ("COMPETIÇÕES INTERCONTINENTAIS", "Títulos Intercontinentais"),
        ("COMPETIÇÕES CONTINENTAIS DA AMÉRICA DO SUL", "Títulos Continentais"),
        ("COMPETIÇÕES NACIONAIS BRASILEIROS", "Títulos Nacionais"),
        ("COMPETIÇÕES REGIONAIS DO BRASIL", "Títulos Regionais"),
        ("COMPETIÇÕES ESTADUAIS", "Títulos Estaduais")
    ]

    def renderizar_galeria_titulos(conquistas_clube, modalidade_label):
        tem_conquistas = False

        for chave_planilha, label_hierarquico in ordem_hierarquica:
            comps_categoria = conquistas_clube.get(chave_planilha, {})

            comps_com_dados = {
                comp: dados for comp, dados in comps_categoria.items()
                if len(dados['campeao']) > 0 or len(dados['vice']) > 0
            }

            if comps_com_dados:
                tem_conquistas = True
                st.markdown(f'<div class="categoria-hierarquica">{label_hierarquico}</div>', unsafe_allow_html=True)

                for comp_nome, info in comps_com_dados.items():
                    anos_c = sorted(info['campeao'])
                    anos_v = sorted(info['vice'])

                    st.markdown(f'<div class="bloco-torneio"><div class="nome-torneio">{comp_nome}:</div>', unsafe_allow_html=True)

                    if anos_c:
                        txt_anos_c = ", ".join(str(a) for a in anos_c) + "."
                        st.markdown(f'<div class="linha-conquista"><b>Campeão ({len(anos_c)}):</b> {txt_anos_c}</div>', unsafe_allow_html=True)

                    if anos_v:
                        txt_anos_v = ", ".join(str(a) for a in anos_v) + "."
                        st.markdown(f'<div class="linha-conquista"><b>Vice-campeão ({len(anos_v)}):</b> {txt_anos_v}</div>', unsafe_allow_html=True)

                    st.markdown('</div>', unsafe_allow_html=True)

        if not tem_conquistas:
            st.info(f"Nenhum título ou vice-campeonato oficial de {modalidade_label} registrado para este clube na base.")

    tab_xiii, tab_9s = st.tabs(["Rugby XIII", "Rugby Nines"])
    with tab_xiii:
        renderizar_galeria_titulos(dados_xiii["conquistas"], "Rugby XIII")
    with tab_9s:
        renderizar_galeria_titulos(dados_9s["conquistas"], "Rugby Nines")

else:
    st.error(f"Erro ao localizar os dados de '{nome_clube_busca}'.")

if st.sidebar.button("⬅ Voltar para a Federação"):
    st.switch_page("pages/perfil_estado.py")