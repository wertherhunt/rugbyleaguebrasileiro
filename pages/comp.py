import streamlit as st
import pandas as pd
import os
import base64
import unicodedata
import re

# --- 1. CONFIGURAÇÃO DE CAMINHOS (DINÂMICO) ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANILHA_TORNEIOS_XIII = os.path.join(BASE_DIR, "torneiosalpha.xlsx")
PLANILHA_TORNEIOS_9S = os.path.join(BASE_DIR, "torneiosnines.xlsx")
ASSETS_COMP = os.path.join(BASE_DIR, "assets", "assets_competicoes")
TROFEUS_DIR = os.path.join(BASE_DIR, "assets", "assets_trofeus")

def normalizar_chave(texto):
    if not texto or pd.isna(texto):
        return ""
    sem_acento = unicodedata.normalize("NFKD", str(texto)).encode("ASCII", "ignore").decode("utf-8")
    return re.sub(r"[^a-zA-Z0-9]+", "_", sem_acento.lower()).strip("_")

@st.cache_data
def get_imagem_comp_b64(nome_competicao):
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

# --- 2. CONFIGURAÇÃO VISUAL E CSS ---
st.markdown("""
    <style>
        .titulo-centralizado {
            text-align: center;
            font-size: 38px;
            font-weight: bold;
            margin-bottom: 25px;
            color: var(--text-color);
        }
        .categoria-header {
            font-size: 22px;
            font-weight: 700;
            margin-top: 30px;
            margin-bottom: 15px;
            padding-bottom: 6px;
            border-bottom: 2px solid rgba(128, 128, 128, 0.35);
            color: var(--text-color);
        }
        .box-trofeu-card {
            display: flex;
            justify-content: center;
            align-items: center;
            height: 90px;
            width: 100%;
            margin-bottom: 6px;
        }
        .box-trofeu-card img {
            max-height: 85px;
            max-width: 85px;
            width: auto;
            height: auto;
            object-fit: contain;
        }
        .placeholder-trofeu {
            width: 72px;
            height: 72px;
            border-radius: 50%;
            background: rgba(128, 128, 128, 0.10);
            border: 1px dashed rgba(128, 128, 128, 0.35);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 26px;
            color: rgba(128, 128, 128, 0.6);
        }
        .stButton button {
            border: none;
            background: transparent;
            font-weight: 600;
            padding: 4px 0px;
            font-size: 13px;
            line-height: 1.25;
            text-align: center;
            width: 100%;
        }
        .stButton button:hover {
            color: #ff4b4b;
            background: transparent;
        }
    </style>
""", unsafe_allow_html=True)

st.markdown('<div class="titulo-centralizado">Competições Oficiais</div>', unsafe_allow_html=True)

# --- 3. CARREGAMENTO DINÂMICO DAS COMPETIÇÕES ---
@st.cache_data
def carregar_catalogo_competicoes(caminho_planilha):
    if not os.path.exists(caminho_planilha):
        return {}

    df_meta = pd.read_excel(caminho_planilha, header=None, nrows=3)
    cat_row = df_meta.iloc[0, 1:].ffill()
    nome_row = df_meta.iloc[2, 1:]

    catalogo = {}
    for cat, nome in zip(cat_row, nome_row):
        if pd.isna(nome) or pd.isna(cat):
            continue
        nome_str = str(nome).strip()
        cat_str = str(cat).strip()
        if not nome_str or nome_str.lower() == "nan":
            continue
        if cat_str not in catalogo:
            catalogo[cat_str] = []
        if nome_str not in catalogo[cat_str]:
            catalogo[cat_str].append(nome_str)

    return catalogo

def renderizar_catalogo(caminho_planilha, modalidade_codigo, label_modalidade):
    catalogo = carregar_catalogo_competicoes(caminho_planilha)

    if not catalogo:
        st.info(f"Nenhuma competição de {label_modalidade} cadastrada ainda.")
        return

    for categoria, lista_torneios in catalogo.items():
        st.markdown(f'<div class="categoria-header">{categoria.title()}</div>', unsafe_allow_html=True)

        for i in range(0, len(lista_torneios), 5):
            cols = st.columns(5)
            batch = lista_torneios[i:i + 5]

            for idx, nome_comp in enumerate(batch):
                with cols[idx]:
                    b64_img = get_imagem_comp_b64(nome_comp)

                    if b64_img:
                        st.markdown(
                            f'<div class="box-trofeu-card">'
                            f'<img src="data:image/png;base64,{b64_img}" alt="{nome_comp}">'
                            f'</div>',
                            unsafe_allow_html=True
                        )
                    else:
                        st.markdown(
                            '<div class="box-trofeu-card"><div class="placeholder-trofeu">🏆</div></div>',
                            unsafe_allow_html=True
                        )

                    if st.button(nome_comp, key=f"comp_{modalidade_codigo}_{nome_comp}", use_container_width=True):
                        st.session_state['competicao_foco'] = nome_comp
                        st.session_state['modalidade_comp_foco'] = modalidade_codigo
                        st.switch_page("pages/perfil_competicao.py")

# --- 4. ABAS DE MODALIDADES ---
tab_xiii, tab_9s = st.tabs(["Rugby XIII", "Rugby Nines"])

with tab_xiii:
    renderizar_catalogo(PLANILHA_TORNEIOS_XIII, "XIII", "Rugby XIII")

with tab_9s:
    renderizar_catalogo(PLANILHA_TORNEIOS_9S, "9s", "Rugby Nines")
