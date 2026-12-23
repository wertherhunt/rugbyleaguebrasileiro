import streamlit as st
import pandas as pd
import os
import base64
import html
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
    texto_sem_acento = unicodedata.normalize("NFKD", str(texto)).encode("ASCII", "ignore").decode("utf-8")
    texto_limpo = re.sub(r"[^a-zA-Z0-9]+", "_", texto_sem_acento.lower()).strip("_")
    return texto_limpo


@st.cache_data(show_spinner=False)
def img_to_b64(caminho, mtime):
    with open(caminho, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def obter_b64_seguro(caminho):
    if os.path.exists(caminho):
        return img_to_b64(caminho, os.path.getmtime(caminho))
    return None


# --- 2. RECUPERAR O ESTADO SELECIONADO ---
if "estado_foco" not in st.session_state:
    st.switch_page("pages/club.py")

estado_atual = st.session_state["estado_foco"]

# --- 3. CSS RESPONSIVO + MARCA D'ÁGUA DA FEDERAÇÃO ---
bg_css = ""
if estado_atual:
    nome_img = f"{normalizar_nome_arquivo(estado_atual)}.png"
    fundo_b64 = obter_b64_seguro(os.path.join(FEDERACOES_DIR, nome_img))
    if fundo_b64:
        bg_css = f"""
        [data-testid="stAppViewContainer"]::before {{
            content: "";
            position: fixed;
            inset: 0;
            background-image: url("data:image/png;base64,{fundo_b64}");
            background-repeat: no-repeat;
            background-position: center center;
            background-size: clamp(220px, 45vh, 460px) auto;
            opacity: 0.07;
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

        /* Título fluido */
        .titulo-estado {{
            text-align: center;
            font-size: clamp(1.45rem, 4vw, 2.25rem);
            font-weight: 800;
            line-height: 1.15;
            margin: 0 0 clamp(1rem, 3vw, 1.8rem) 0;
            color: var(--text-color);
            word-break: break-word;
        }}

        /* Grade responsiva real para st.columns (evita empilhar em 1 coluna gigante no celular) */
        [data-testid="stHorizontalBlock"] {{
            display: grid !important;
            grid-template-columns: repeat(auto-fill, minmax(165px, 1fr)) !important;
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
            align-items: center !important;
            justify-content: space-between !important;
            padding: clamp(0.65rem, 1.5vw, 0.9rem) 0.55rem !important;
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

        /* Escudo com tamanho fluido travado */
        .crest-box {{
            display: flex;
            align-items: center;
            justify-content: center;
            width: 100%;
            height: clamp(64px, 12vw, 96px);
            margin-bottom: 0.35rem;
        }}
        .crest-img {{
            max-width: clamp(58px, 11vw, 88px);
            max-height: clamp(58px, 11vw, 88px);
            width: auto;
            height: auto;
            object-fit: contain;
            display: block;
        }}
        .crest-fallback {{
            width: clamp(54px, 10vw, 76px);
            height: clamp(54px, 10vw, 76px);
            border-radius: 12px;
            background: rgba(128, 128, 128, 0.15);
            border: 1px dashed rgba(128, 128, 128, 0.32);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: clamp(0.85rem, 2vw, 1.05rem);
            font-weight: 700;
            opacity: 0.75;
        }}

        /* Botão do nome do clube dentro do card */
        [data-testid="stHorizontalBlock"] .stButton {{
            width: 100% !important;
            display: flex !important;
            justify-content: center !important;
        }}
        [data-testid="stHorizontalBlock"] .stButton button {{
            width: 100% !important;
            min-height: 2.2rem !important;
            text-align: center !important;
            justify-content: center !important;
            border: none !important;
            background: transparent !important;
            font-weight: 600 !important;
            font-size: clamp(0.76rem, 1.7vw, 0.88rem) !important;
            padding: 0.25rem 0.2rem !important;
            line-height: 1.2 !important;
            box-shadow: none !important;
        }}
        [data-testid="stHorizontalBlock"] .stButton button:hover {{
            color: #ff4b4b !important;
            background: transparent !important;
        }}

        /* Ajustes para celulares (2 a 3 cards por linha) */
        @media (max-width: 640px) {{
            [data-testid="stVerticalBlock"] {{
                gap: 0.65rem !important;
            }}
            [data-testid="stHorizontalBlock"] {{
                grid-template-columns: repeat(auto-fill, minmax(125px, 1fr)) !important;
                gap: 0.6rem !important;
            }}
        }}
    </style>
    """,
    unsafe_allow_html=True,
)


# --- 4. CÁLCULO OCULTO DE PONTOS DOS CLUBES BRASILEIROS ---
@st.cache_data
def calcular_pontos_brasileiros():
    if not os.path.exists(DB_CLUBES):
        return {}

    df_cad = pd.read_excel(DB_CLUBES, header=0)
    clubes_brasileiros = set(df_cad["Nome"].dropna().astype(str).str.strip())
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
                if pd.notna(val) and str(val).strip() != "":
                    clube_reg = str(val).strip().replace("\xa0", "")
                    if clube_reg in clubes_brasileiros:
                        pontos_por_clube[clube_reg] = pontos_por_clube.get(clube_reg, 0.0) + peso

    return pontos_por_clube


# --- 5. ORDENAÇÃO HIERÁRQUICA POR ESCOPO (TOP 10 OU ESTADO) ---
@st.cache_data
def carregar_clubes_ordenados(estado):
    if not os.path.exists(DB_CLUBES):
        return None

    df_cad = pd.read_excel(DB_CLUBES, header=0)
    df_cad["Nome"] = df_cad["Nome"].astype(str).str.strip()
    df_cad["Estado"] = df_cad["Estado"].astype(str).str.strip()
    pontos_dict = calcular_pontos_brasileiros()

    if estado == "Top 10":
        df_top = df_cad[df_cad["Nome"].isin(pontos_dict.keys())].copy()
        df_top["Pontos"] = df_top["Nome"].map(pontos_dict).fillna(0.0)
        df_top = df_top.sort_values(by=["Pontos", "Nome"], ascending=[False, True]).head(10).reset_index(drop=True)
        return df_top

    df_estado = df_cad[df_cad["Estado"] == estado].copy()
    if df_estado.empty:
        return df_estado

    df_estado["Pontos"] = df_estado["Nome"].map(pontos_dict).fillna(0.0)
    df_estado = df_estado.sort_values(by=["Pontos", "Nome"], ascending=[False, True]).reset_index(drop=True)
    return df_estado


df_filtrado = carregar_clubes_ordenados(estado_atual)

# --- 6. TÍTULO CENTRALIZADO ---
st.markdown(f'<div class="titulo-estado">{html.escape(str(estado_atual))}</div>', unsafe_allow_html=True)

# --- 7. GRADE RESPONSIVA DE ESCUDOS ---
if df_filtrado is not None and not df_filtrado.empty:
    cols = st.columns(len(df_filtrado))

    for idx, (_, clube) in enumerate(df_filtrado.iterrows()):
        with cols[idx]:
            nome_clube = clube["Nome"]
            escudo_path = os.path.join(ESCUDOS_DIR, f"{nome_clube}.png")
            b64_esc = obter_b64_seguro(escudo_path)

            if b64_esc:
                esc_html = f'<img class="crest-img" src="data:image/png;base64,{b64_esc}" alt="{html.escape(nome_clube)}" />'
            else:
                iniciais = "".join(p[0] for p in nome_clube.split()[:2]).upper() or "S/L"
                esc_html = f'<div class="crest-fallback">{html.escape(iniciais)}</div>'

            st.markdown(f'<div class="crest-box">{esc_html}</div>', unsafe_allow_html=True)

            if st.button(nome_clube, key=f"perfil_{nome_clube}", use_container_width=True):
                st.session_state["clube_foco"] = nome_clube
                st.switch_page("pages/perfil_clube.py")

else:
    st.warning(f"Nenhum clube encontrado para {estado_atual}.")

# --- 8. RODAPÉ DE NAVEGAÇÃO INTERNA ---
st.markdown("---")
if st.button("⬅ Voltar para Federações"):
    st.switch_page("pages/club.py")
