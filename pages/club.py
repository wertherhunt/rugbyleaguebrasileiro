import streamlit as st
import pandas as pd
import os
import base64

# --- 1. DEFINIÇÃO DE CAMINHOS (DINÂMICO) ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
BANDEIRAS_DIR = os.path.join(ASSETS_DIR, "assets_bandeiras")
DB_CLUBES = os.path.join(BASE_DIR, "clubes.xlsx")

# --- FUNDO EM MARCA D'ÁGUA ---
fundo_path = os.path.join(ASSETS_DIR, "fundo_clubes.png")
if os.path.exists(fundo_path):
    with open(fundo_path, "rb") as f:
        fundo_b64 = base64.b64encode(f.read()).decode()
    st.markdown(f"""
        <style>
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
        </style>
    """, unsafe_allow_html=True)

# --- 2. CONFIGURAÇÃO VISUAL ---
st.markdown("""
    <style>
        .titulo-centralizado {
            text-align: center;
            font-size: 40px;
            font-weight: bold;
            margin-bottom: 30px;
            color: var(--text-color);
        }
        div[data-testid="column"] [data-testid="stImage"],
        div[data-testid="column"] [data-testid="stImageContainer"] {
            display: block !important;
            width: 100% !important;
            aspect-ratio: 1280 / 896 !important;
            overflow: hidden !important;
            border-radius: 4px;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.15);
            margin-bottom: 6px;
        }
        div[data-testid="column"] [data-testid="stImage"] img {
            display: block !important;
            width: 100% !important;
            height: 100% !important;
            max-height: none !important;
            object-fit: fill !important;
        }
        .placeholder-bandeira {
            width: 100%;
            aspect-ratio: 1280 / 896;
            border-radius: 4px;
            border: 1px dashed rgba(128, 128, 128, 0.4);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 26px;
            font-weight: 800;
            opacity: 0.75;
            margin-bottom: 6px;
        }
        .stButton button {
            height: 40px;
            font-weight: bold;
            margin-top: 0px;
        }
    </style>
""", unsafe_allow_html=True)

# --- 3. FILTRAGEM DINÂMICA DE ESTADOS COM CLUBES CADASTRADOS ---
ESTADOS_OFICIAIS = [
    "Acre", "Alagoas", "Amapá", "Amazonas", "Bahia", "Ceará", "Distrito Federal",
    "Espírito Santo", "Goiás", "Maranhão", "Mato Grosso", "Mato Grosso do Sul",
    "Minas Gerais", "Pará", "Paraíba", "Paraná", "Pernambuco", "Piauí",
    "Rio de Janeiro", "Rio Grande do Norte", "Rio Grande do Sul", "Rondônia",
    "Roraima", "Santa Catarina", "São Paulo", "Sergipe", "Tocantins"
]

@st.cache_data
def carregar_estados_ativos():
    if not os.path.exists(DB_CLUBES):
        return []

    df = pd.read_excel(DB_CLUBES, header=0)
    if 'Nome' not in df.columns or 'Estado' not in df.columns:
        return []

    df_valido = df.dropna(subset=['Nome', 'Estado']).copy()
    df_valido['Nome'] = df_valido['Nome'].astype(str).str.strip()
    df_valido['Estado'] = df_valido['Estado'].astype(str).str.strip()
    df_valido = df_valido[(df_valido['Nome'] != '') & (df_valido['Estado'] != '')]

    estados_presentes = set(df_valido['Estado'].unique())
    lista_exibicao = [uf for uf in ESTADOS_OFICIAIS if uf in estados_presentes]

    if lista_exibicao:
        lista_exibicao.append("Top 10")

    return lista_exibicao

estados = carregar_estados_ativos()

# --- 4. MATRIZ DE NAVEGAÇÃO (5 COLUNAS POR LINHA) ---
if not estados:
    st.info("Nenhum clube cadastrado na base 'clubes.xlsx' ainda.")
else:
    for linha_inicio in range(0, len(estados), 5):
        cols = st.columns(5)
        grupo = estados[linha_inicio:linha_inicio + 5]

        for idx, nome_estado in enumerate(grupo):
            with cols[idx]:
                caminho_bandeira = os.path.join(BANDEIRAS_DIR, f"{nome_estado}.png")

                if os.path.exists(caminho_bandeira):
                    st.image(caminho_bandeira, use_container_width=True)
                else:
                    st.markdown('<div class="placeholder-bandeira">🏆</div>', unsafe_allow_html=True)

                if st.button(nome_estado, key=f"btn_{nome_estado}", use_container_width=True):
                    st.session_state['estado_foco'] = nome_estado
                    st.switch_page("pages/perfil_estado.py")

        st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)