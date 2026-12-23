import streamlit as st
import pandas as pd
import os
import base64
import unicodedata
import re

# --- 1. DEFINIÇÃO DE CAMINHOS (DINÂMICO) ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
FEDERACOES_DIR = os.path.join(ASSETS_DIR, "assets_federacoes")
ESCUDOS_DIR = os.path.join(ASSETS_DIR, "assets_escudos")
DB_CLUBES = os.path.join(BASE_DIR, "clubes.xlsx")

PLANILHAS_TORNEIOS = [
    os.path.join(BASE_DIR, "torneiosalpha.xlsx"),
    os.path.join(BASE_DIR, "torneiossevens.xlsx"),
    os.path.join(BASE_DIR, "torneiosnines.xlsx"),
]

def normalizar_nome_arquivo(texto):
    """Converte 'São Paulo' -> 'sao_paulo', 'Rio de Janeiro' -> 'rio_de_janeiro', 'Acre' -> 'acre'."""
    texto_sem_acento = unicodedata.normalize('NFKD', str(texto)).encode('ASCII', 'ignore').decode('utf-8')
    texto_limpo = re.sub(r'[^a-zA-Z0-9]+', '_', texto_sem_acento.lower()).strip('_')
    return texto_limpo

# --- 2. RECUPERAR O ESTADO SELECIONADO ---
if 'estado_foco' not in st.session_state:
    st.switch_page("pages/club.py")

estado_atual = st.session_state['estado_foco']

# --- 3. FUNDO EM MARCA D'ÁGUA DA FEDERAÇÃO ---
if estado_atual:
    nome_img = f"{normalizar_nome_arquivo(estado_atual)}.png"
    fundo_fed_path = os.path.join(FEDERACOES_DIR, nome_img)

    if os.path.exists(fundo_fed_path):
        with open(fundo_fed_path, "rb") as f:
            fundo_b64 = base64.b64encode(f.read()).decode()

        st.markdown(f"""
            <style>
                [data-testid="stAppViewContainer"]::before {{
                    content: "";
                    position: fixed;
                    inset: 0;
                    background-image: url("data:image/png;base64,{fundo_b64}");
                    background-repeat: no-repeat;
                    background-position: 60% center;
                    background-size: 48vh auto;
                    opacity: 0.08;
                    filter: grayscale(100%);
                    pointer-events: none;
                    z-index: 0;
                }}
            </style>
        """, unsafe_allow_html=True)

# --- 4. CSS ---
st.markdown("""
    <style>
        .titulo-estado {
            text-align: center;
            font-size: 36px;
            font-weight: bold;
            margin-bottom: 30px;
            color: var(--text-color);
        }
        .card-clube {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            width: 100%;
        }
        div[data-testid="column"] {
            display: flex;
            flex-direction: column;
            align-items: center;
            text-align: center;
        }
        div[data-testid="column"] [data-testid="stImage"] {
            display: flex;
            justify-content: center;
            align-items: center;
            height: 110px;
            width: 100%;
            margin-bottom: 6px;
        }
        div[data-testid="column"] [data-testid="stImage"] img {
            max-height: 100px;
            max-width: 100px;
            width: auto !important;
            height: auto !important;
            object-fit: contain;
        }
        div[data-testid="column"] .stButton {
            width: 100%;
            display: flex;
            justify-content: center;
        }
        div[data-testid="column"] .stButton button {
            width: 100%;
            text-align: center;
            justify-content: center;
            border: none;
            background: transparent;
            font-weight: 600;
            font-size: 14px;
            padding: 4px 2px;
            line-height: 1.25;
        }
        div[data-testid="column"] .stButton button:hover {
            color: #ff4b4b;
            background: transparent;
        }
    </style>
""", unsafe_allow_html=True)

# --- 5. CÁLCULO OCULTO DE PONTOS DOS CLUBES BRASILEIROS ---
@st.cache_data
def calcular_pontos_brasileiros():
    if not os.path.exists(DB_CLUBES):
        return {}

    df_cad = pd.read_excel(DB_CLUBES, header=0)
    clubes_brasileiros = set(df_cad['Nome'].dropna().astype(str).str.strip())
    pontos_por_clube = {}

    for caminho_planilha in PLANILHAS_TORNEIOS:
        if not os.path.exists(caminho_planilha):
            continue

        df_raw = pd.read_excel(caminho_planilha, header=None)
        if df_raw.shape[0] <= 5:
            continue

        anos = df_raw.iloc[5:, 0].values

        for col_idx in range(1, df_raw.shape[1]):
            peso_raw = df_raw.iloc[4, col_idx]
            peso = 0.0
            if pd.notna(peso_raw):
                try:
                    peso = float(peso_raw)
                except Exception:
                    peso = 0.0

            col_valores = df_raw.iloc[5:, col_idx].values
            for _, val in zip(anos, col_valores):
                if pd.notna(val) and str(val).strip() != '':
                    clube_reg = str(val).strip().replace('\xa0', '')
                    if clube_reg in clubes_brasileiros:
                        pontos_por_clube[clube_reg] = pontos_por_clube.get(clube_reg, 0.0) + peso

    return pontos_por_clube

# --- 6. ORDENAÇÃO HIERÁRQUICA POR ESCOPO (TOP 10 OU ESTADO) ---
@st.cache_data
def carregar_clubes_ordenados(estado):
    if not os.path.exists(DB_CLUBES):
        return None

    df_cad = pd.read_excel(DB_CLUBES, header=0)
    df_cad['Nome'] = df_cad['Nome'].astype(str).str.strip()
    df_cad['Estado'] = df_cad['Estado'].astype(str).str.strip()
    pontos_dict = calcular_pontos_brasileiros()

    if estado == "Top 10":
        df_top = df_cad[df_cad['Nome'].isin(pontos_dict.keys())].copy()
        df_top['Pontos'] = df_top['Nome'].map(pontos_dict).fillna(0.0)
        df_top = df_top.sort_values(by=['Pontos', 'Nome'], ascending=[False, True]).head(10).reset_index(drop=True)
        return df_top

    df_estado = df_cad[df_cad['Estado'] == estado].copy()
    if df_estado.empty:
        return df_estado

    df_estado['Pontos'] = df_estado['Nome'].map(pontos_dict).fillna(0.0)
    df_estado = df_estado.sort_values(by=['Pontos', 'Nome'], ascending=[False, True]).reset_index(drop=True)
    return df_estado

df_filtrado = carregar_clubes_ordenados(estado_atual)

# --- 7. TÍTULO CENTRALIZADO ---
st.markdown(f'<div class="titulo-estado">{estado_atual}</div>', unsafe_allow_html=True)

# --- 8. MATRIZ DE ESCUDOS (5 COLUNAS) ---
if df_filtrado is not None and not df_filtrado.empty:
    for i in range(0, len(df_filtrado), 5):
        cols = st.columns(5)
        batch = df_filtrado.iloc[i:i + 5]

        for idx, (_, clube) in enumerate(batch.iterrows()):
            with cols[idx]:
                nome_clube = clube['Nome']
                escudo_path = os.path.join(ESCUDOS_DIR, f"{nome_clube}.png")

                st.markdown('<div class="card-clube">', unsafe_allow_html=True)

                if os.path.exists(escudo_path):
                    st.image(escudo_path, width=100)
                else:
                    st.image("https://via.placeholder.com/80?text=S/L", width=80)

                if st.button(nome_clube, key=f"perfil_{nome_clube}"):
                    st.session_state['clube_foco'] = nome_clube
                    st.switch_page("pages/perfil_clube.py")

                st.markdown('</div>', unsafe_allow_html=True)

else:
    st.warning(f"Nenhum clube encontrado para {estado_atual}.")

# Rodapé simples de navegação interna
st.markdown("---")
if st.button("⬅ Voltar para Federações"):
    st.switch_page("pages/club.py")