import streamlit as st
import pandas as pd
import os
import base64
import html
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


@st.cache_data(show_spinner=False)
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


# --- 2. CONFIGURAÇÃO VISUAL E CSS RESPONSIVO ---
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

        .titulo-centralizado {
            text-align: center;
            font-size: clamp(1.45rem, 4vw, 2.25rem);
            font-weight: 800;
            line-height: 1.15;
            margin: 0 0 clamp(0.9rem, 2.5vw, 1.5rem) 0;
            color: var(--text-color);
        }

        .categoria-header {
            font-size: clamp(1rem, 2.2vw, 1.25rem);
            font-weight: 700;
            margin: clamp(1.1rem, 2.5vw, 1.65rem) 0 0.75rem 0;
            padding-bottom: 0.35rem;
            border-bottom: 1px solid rgba(128, 128, 128, 0.28);
            color: var(--text-color);
        }

        /* Grade responsiva real para st.columns */
        [data-testid="stHorizontalBlock"] {
            display: grid !important;
            grid-template-columns: repeat(auto-fill, minmax(165px, 1fr)) !important;
            gap: clamp(0.65rem, 1.8vw, 1.1rem) !important;
            align-items: stretch !important;
            margin-bottom: 0.4rem;
        }

        [data-testid="stHorizontalBlock"] > div[data-testid="column"],
        [data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
            width: 100% !important;
            min-width: 0 !important;
            flex: none !important;
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: space-between !important;
            padding: clamp(0.65rem, 1.5vw, 0.9rem) 0.55rem !important;
            border-radius: 12px;
            background: rgba(128, 128, 128, 0.06);
            border: 1px solid rgba(128, 128, 128, 0.16);
            transition: border-color 0.18s ease, background 0.18s ease;
        }

        [data-testid="stHorizontalBlock"] > div[data-testid="column"]:hover,
        [data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:hover {
            border-color: rgba(255, 75, 75, 0.45);
            background: rgba(128, 128, 128, 0.11);
        }

        .box-trofeu-card {
            display: flex;
            justify-content: center;
            align-items: center;
            height: clamp(64px, 12vw, 92px);
            width: 100%;
            margin-bottom: 0.35rem;
        }
        .box-trofeu-card img {
            max-height: clamp(58px, 11vw, 86px);
            max-width: clamp(58px, 11vw, 86px);
            width: auto;
            height: auto;
            object-fit: contain;
            display: block;
        }
        .placeholder-trofeu {
            width: clamp(54px, 10vw, 72px);
            height: clamp(54px, 10vw, 72px);
            border-radius: 50%;
            background: rgba(128, 128, 128, 0.10);
            border: 1px dashed rgba(128, 128, 128, 0.35);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: clamp(1.2rem, 2.5vw, 1.6rem);
            color: rgba(128, 128, 128, 0.7);
        }

        [data-testid="stHorizontalBlock"] .stButton {
            width: 100% !important;
            display: flex !important;
            justify-content: center !important;
        }
        [data-testid="stHorizontalBlock"] .stButton button {
            width: 100% !important;
            min-height: 2.2rem !important;
            border: none !important;
            background: transparent !important;
            font-weight: 600 !important;
            padding: 0.25rem 0.2rem !important;
            font-size: clamp(0.74rem, 1.65vw, 0.86rem) !important;
            line-height: 1.22 !important;
            text-align: center !important;
            box-shadow: none !important;
        }
        [data-testid="stHorizontalBlock"] .stButton button:hover {
            color: #ff4b4b !important;
            background: transparent !important;
        }

        .empty-note {
            font-size: clamp(0.8rem, 1.8vw, 0.9rem);
            opacity: 0.7;
            padding: 0.7rem 0.9rem;
            border-radius: 10px;
            background: rgba(128, 128, 128, 0.06);
            border: 1px dashed rgba(128, 128, 128, 0.24);
        }

        @media (max-width: 640px) {
            [data-testid="stVerticalBlock"] {
                gap: 0.65rem !important;
            }
            [data-testid="stHorizontalBlock"] {
                grid-template-columns: repeat(auto-fill, minmax(128px, 1fr)) !important;
                gap: 0.6rem !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="titulo-centralizado">Competições Oficiais</div>', unsafe_allow_html=True)


# --- 3. CARREGAMENTO DINÂMICO DAS COMPETIÇÕES ---
@st.cache_data(show_spinner=False)
def carregar_catalogo_competicoes(caminho_planilha, mtime):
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


def obter_catalogo(caminho_planilha):
    if not os.path.exists(caminho_planilha):
        return {}
    return carregar_catalogo_competicoes(caminho_planilha, os.path.getmtime(caminho_planilha))


def renderizar_catalogo(catalogo, modalidade_codigo, label_modalidade):
    if not catalogo:
        st.markdown(
            f'<div class="empty-note">Nenhuma competição de {html.escape(label_modalidade)} cadastrada ainda.</div>',
            unsafe_allow_html=True,
        )
        return

    for categoria, lista_torneios in catalogo.items():
        st.markdown(f'<div class="categoria-header">{html.escape(categoria.title())}</div>', unsafe_allow_html=True)

        cols = st.columns(len(lista_torneios))
        for idx, nome_comp in enumerate(lista_torneios):
            with cols[idx]:
                b64_img = get_imagem_comp_b64(nome_comp)

                if b64_img:
                    st.markdown(
                        f'<div class="box-trofeu-card">'
                        f'<img src="data:image/png;base64,{b64_img}" alt="{html.escape(nome_comp)}">'
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        '<div class="box-trofeu-card"><div class="placeholder-trofeu">🏆</div></div>',
                        unsafe_allow_html=True,
                    )

                if st.button(nome_comp, key=f"comp_{modalidade_codigo}_{nome_comp}", use_container_width=True):
                    st.session_state["competicao_foco"] = nome_comp
                    st.session_state["modalidade_comp_foco"] = modalidade_codigo
                    st.switch_page("pages/perfil_competicao.py")


# --- 4. ABAS DINÂMICAS DE MODALIDADES ---
cat_xiii = obter_catalogo(PLANILHA_TORNEIOS_XIII)
cat_9s = obter_catalogo(PLANILHA_TORNEIOS_9S)

ativos = []
if cat_xiii:
    ativos.append(("Rugby XIII", cat_xiii, "XIII"))
if cat_9s:
    ativos.append(("Rugby Nines", cat_9s, "9s"))

if not ativos:
    st.markdown('<div class="empty-note">Nenhuma competição cadastrada ainda.</div>', unsafe_allow_html=True)
elif len(ativos) == 1:
    label, cat, cod = ativos[0]
    st.caption(f"**{label}**")
    renderizar_catalogo(cat, cod, label)
else:
    abas = st.tabs([a[0] for a in ativos])
    for aba, (label, cat, cod) in zip(abas, ativos):
        with aba:
            renderizar_catalogo(cat, cod, label)
