import streamlit as st
import pandas as pd
import os
import base64
import html

# --- 1. DEFINIÇÃO DE CAMINHOS (DINÂMICO) ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
BANDEIRAS_DIR = os.path.join(ASSETS_DIR, "assets_bandeiras")
DB_CLUBES = os.path.join(BASE_DIR, "clubes.xlsx")


@st.cache_data(show_spinner=False)
def img_to_b64(caminho, mtime):
    with open(caminho, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def obter_b64_seguro(caminho):
    if os.path.exists(caminho):
        return img_to_b64(caminho, os.path.getmtime(caminho))
    return None


# --- 2. CSS RESPONSIVO + FUNDO EM MARCA D'ÁGUA ---
fundo_b64 = obter_b64_seguro(os.path.join(ASSETS_DIR, "fundo_clubes.png"))
bg_css = ""
if fundo_b64:
    bg_css = f"""
        [data-testid="stAppViewContainer"]::before {{
            content: "";
            position: fixed;
            inset: 0;
            background-image: url("data:image/png;base64,{fundo_b64}");
            background-size: cover;
            background-position: center;
            opacity: 0.08;
            filter: grayscale(100%);
            pointer-events: none;
            z-index: 0;
        }}
    """

st.markdown(
    f"""
    <style>
        {bg_css}

        /* Container principal padronizado com folga para a barra superior do Streamlit */
        .block-container {{
            max-width: 1240px !important;
            padding-top: clamp(3.75rem, 6vw, 4.5rem) !important;
            padding-left: clamp(0.75rem, 3vw, 2.2rem) !important;
            padding-right: clamp(0.75rem, 3vw, 2.2rem) !important;
            padding-bottom: 2.5rem !important;
        }}

        .titulo-centralizado {{
            text-align: center;
            font-size: clamp(1.45rem, 4vw, 2.25rem);
            font-weight: 800;
            line-height: 1.15;
            margin: 0 0 clamp(1rem, 3vw, 1.8rem) 0;
            color: var(--text-color);
        }}

        /* Grade responsiva real para bandeiras (evita empilhar bandeiras gigantes no celular) */
        [data-testid="stHorizontalBlock"] {{
            display: grid !important;
            grid-template-columns: repeat(auto-fill, minmax(175px, 1fr)) !important;
            gap: clamp(0.65rem, 1.8vw, 1.1rem) !important;
            align-items: stretch !important;
        }}

        [data-testid="stHorizontalBlock"] > div[data-testid="column"],
        [data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{
            width: 100% !important;
            min-width: 0 !important;
            flex: none !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: space-between !important;
            padding: clamp(0.5rem, 1.2vw, 0.7rem) !important;
            border-radius: 12px;
            background: rgba(128, 128, 128, 0.06);
            border: 1px solid rgba(128, 128, 128, 0.16);
            transition: border-color 0.18s ease, background 0.18s ease;
        }}

        [data-testid="stHorizontalBlock"] > div[data-testid="column"]:hover,
        [data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:hover {{
            border-color: rgba(255, 75, 75, 0.45);
            background: rgba(128, 128, 128, 0.11);
        }}

        .flag-box {{
            width: 100%;
            aspect-ratio: 1280 / 896;
            border-radius: 6px;
            overflow: hidden;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.16);
            margin-bottom: 0.45rem;
            background: rgba(128, 128, 128, 0.08);
        }}
        .flag-img {{
            width: 100%;
            height: 100%;
            object-fit: cover;
            display: block;
        }}
        .placeholder-bandeira {{
            width: 100%;
            aspect-ratio: 1280 / 896;
            border-radius: 6px;
            border: 1px dashed rgba(128, 128, 128, 0.35);
            background: rgba(128, 128, 128, 0.08);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: clamp(1.3rem, 3vw, 1.8rem);
            font-weight: 800;
            opacity: 0.8;
            margin-bottom: 0.45rem;
        }}

        [data-testid="stHorizontalBlock"] .stButton {{
            width: 100% !important;
        }}
        [data-testid="stHorizontalBlock"] .stButton button {{
            width: 100% !important;
            min-height: 2.25rem !important;
            font-weight: 700 !important;
            font-size: clamp(0.76rem, 1.7vw, 0.88rem) !important;
            padding: 0.3rem 0.25rem !important;
            line-height: 1.2 !important;
            border: none !important;
            background: transparent !important;
            box-shadow: none !important;
        }}
        [data-testid="stHorizontalBlock"] .stButton button:hover {{
            color: #ff4b4b !important;
            background: transparent !important;
        }}

        @media (max-width: 640px) {{
            [data-testid="stVerticalBlock"] {{
                gap: 0.65rem !important;
            }}
            [data-testid="stHorizontalBlock"] {{
                grid-template-columns: repeat(auto-fill, minmax(135px, 1fr)) !important;
                gap: 0.6rem !important;
            }}
        }}
    </style>
    """,
    unsafe_allow_html=True,
)

# --- 3. FILTRAGEM DINÂMICA DE ESTADOS COM CLUBES CADASTRADOS ---
ESTADOS_OFICIAIS = [
    "Acre", "Alagoas", "Amapá", "Amazonas", "Bahia", "Ceará", "Distrito Federal",
    "Espírito Santo", "Goiás", "Maranhão", "Mato Grosso", "Mato Grosso do Sul",
    "Minas Gerais", "Pará", "Paraíba", "Paraná", "Pernambuco", "Piauí",
    "Rio de Janeiro", "Rio Grande do Norte", "Rio Grande do Sul", "Rondônia",
    "Roraima", "Santa Catarina", "São Paulo", "Sergipe", "Tocantins",
]


@st.cache_data(show_spinner=False)
def carregar_estados_ativos(mtime):
    df = pd.read_excel(DB_CLUBES, header=0)
    if "Nome" not in df.columns or "Estado" not in df.columns:
        return []

    df_valido = df.dropna(subset=["Nome", "Estado"]).copy()
    df_valido["Nome"] = df_valido["Nome"].astype(str).str.strip()
    df_valido["Estado"] = df_valido["Estado"].astype(str).str.strip()
    df_valido = df_valido[(df_valido["Nome"] != "") & (df_valido["Estado"] != "")]

    estados_presentes = set(df_valido["Estado"].unique())
    lista_exibicao = [uf for uf in ESTADOS_OFICIAIS if uf in estados_presentes]

    if lista_exibicao:
        lista_exibicao.append("Top 10")

    return lista_exibicao


estados = carregar_estados_ativos(os.path.getmtime(DB_CLUBES)) if os.path.exists(DB_CLUBES) else []

st.markdown('<div class="titulo-centralizado">Clubes por Federação</div>', unsafe_allow_html=True)

# --- 4. GRADE RESPONSIVA DE NAVEGAÇÃO ---
if not estados:
    st.info("Nenhum clube cadastrado na base 'clubes.xlsx' ainda.")
else:
    cols = st.columns(len(estados))
    for idx, nome_estado in enumerate(estados):
        with cols[idx]:
            b64_flag = obter_b64_seguro(os.path.join(BANDEIRAS_DIR, f"{nome_estado}.png"))
            if b64_flag:
                st.markdown(
                    f'<div class="flag-box"><img class="flag-img" src="data:image/png;base64,{b64_flag}" alt="{html.escape(nome_estado)}" /></div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown('<div class="placeholder-bandeira">🏆</div>', unsafe_allow_html=True)

            if st.button(nome_estado, key=f"btn_{nome_estado}", use_container_width=True):
                st.session_state["estado_foco"] = nome_estado
                st.switch_page("pages/perfil_estado.py")
