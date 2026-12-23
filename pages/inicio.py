import streamlit as st
import os
import base64

# --- 1. DEFINIÇÃO DE CAMINHOS (DINÂMICO) ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
FONTS_DIR = os.path.join(ASSETS_DIR, "assets_fonts")


@st.cache_data(show_spinner=False)
def img_to_b64(caminho, mtime):
    with open(caminho, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def obter_b64_seguro(caminho):
    if os.path.exists(caminho):
        return img_to_b64(caminho, os.path.getmtime(caminho))
    return None


# --- CARREGAMENTO OFFLINE DA FONTE MONTSERRAT ---
@st.cache_data(show_spinner=False)
def get_css_montserrat():
    pesos = [
        ("Montserrat-Medium.ttf", 500),
        ("Montserrat-SemiBold.ttf", 600),
        ("Montserrat-ExtraBold.ttf", 800),
    ]
    regras_font_face = []
    for arquivo, peso in pesos:
        caminho = os.path.join(FONTS_DIR, arquivo)
        if os.path.exists(caminho):
            with open(caminho, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            regras_font_face.append(f"""
                @font-face {{
                    font-family: 'Montserrat';
                    src: url("data:font/ttf;base64,{b64}") format('truetype');
                    font-weight: {peso};
                    font-style: normal;
                }}
            """)

    if not regras_font_face:
        caminho_var = os.path.join(FONTS_DIR, "Montserrat-VariableFont_wght.ttf")
        if os.path.exists(caminho_var):
            with open(caminho_var, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            regras_font_face.append(f"""
                @font-face {{
                    font-family: 'Montserrat';
                    src: url("data:font/ttf;base64,{b64}") format('truetype');
                    font-weight: 100 900;
                    font-style: normal;
                }}
            """)

    return "\n".join(regras_font_face)


# --- 2. CSS RESPONSIVO + FUNDO EM MARCA D'ÁGUA ---
fundo_b64 = obter_b64_seguro(os.path.join(ASSETS_DIR, "fundo_inicio.png"))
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

css_fonte = get_css_montserrat()

st.markdown(
    f"""
    <style>
        {bg_css}
        {css_fonte}

        /* Container principal padronizado com folga para a barra superior do Streamlit */
        .block-container {{
            max-width: 1120px !important;
            padding-top: clamp(3.75rem, 6vw, 4.5rem) !important;
            padding-left: clamp(0.85rem, 3vw, 2.2rem) !important;
            padding-right: clamp(0.85rem, 3vw, 2.2rem) !important;
            padding-bottom: 2.5rem !important;
        }}

        /* Banner / Logo tipográfico fluido */
        .banner-wrap {{
            display: flex;
            justify-content: center;
            margin-bottom: clamp(1.2rem, 3vw, 2rem);
        }}
        .banner-img {{
            max-width: min(100%, 720px);
            max-height: clamp(90px, 18vw, 170px);
            width: auto;
            height: auto;
            object-fit: contain;
            display: block;
        }}
        .logo-container {{
            text-align: center;
            padding: clamp(0.5rem, 2vw, 1.2rem) 0 clamp(1.2rem, 3vw, 2rem) 0;
        }}
        .logo-principal {{
            font-family: 'Montserrat', sans-serif;
            font-size: clamp(1.75rem, 5.5vw, 3.35rem);
            font-weight: 800;
            letter-spacing: 0.02em;
            color: var(--text-color);
            margin: 0;
            line-height: 1.1;
            text-transform: lowercase;
            word-break: break-word;
        }}
        .logo-linha {{
            width: clamp(90px, 22vw, 160px);
            height: 3px;
            margin: clamp(10px, 2vw, 14px) auto;
            background: linear-gradient(90deg, #009c3b 0%, #ffdf00 50%, #002776 100%);
            border-radius: 2px;
        }}
        .logo-sub {{
            font-family: 'Montserrat', sans-serif;
            font-size: clamp(0.68rem, 1.6vw, 0.85rem);
            font-weight: 600;
            letter-spacing: clamp(2px, 0.8vw, 6px);
            color: var(--text-color);
            opacity: 0.72;
            text-transform: uppercase;
            margin: 0;
        }}

        /* Grade de navegação fluida (3 cards proporcionais no desktop, empilhamento limpo no celular) */
        [data-testid="stHorizontalBlock"] {{
            display: grid !important;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)) !important;
            gap: clamp(0.85rem, 2.2vw, 1.4rem) !important;
            align-items: stretch !important;
            margin-top: 0.5rem;
        }}
        [data-testid="stHorizontalBlock"] > div[data-testid="column"],
        [data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{
            width: 100% !important;
            min-width: 0 !important;
            flex: none !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: space-between !important;
        }}

        .nav-card-img-wrap {{
            width: 100%;
            margin-bottom: 0.5rem;
            border-radius: 10px;
            overflow: hidden;
        }}
        .nav-card-img {{
            width: 100%;
            height: clamp(110px, 16vw, 160px);
            object-fit: cover;
            display: block;
            border-radius: 10px;
        }}

        [data-testid="stHorizontalBlock"] .stButton button {{
            height: clamp(82px, 13vw, 128px) !important;
            font-size: clamp(0.88rem, 2vw, 1.1rem) !important;
            font-weight: 700 !important;
            letter-spacing: clamp(0.8px, 0.25vw, 1.8px) !important;
            text-transform: uppercase;
            border-radius: 12px !important;
            background-color: rgba(128, 128, 128, 0.08) !important;
            border: 1px solid rgba(128, 128, 128, 0.22) !important;
            backdrop-filter: blur(4px);
            transition: transform 0.18s ease, border-color 0.18s ease, background-color 0.18s ease;
            line-height: 1.25 !important;
            padding: 0.75rem !important;
        }}
        [data-testid="stHorizontalBlock"] .stButton button:hover {{
            transform: translateY(-2px);
            border-color: rgba(255, 75, 75, 0.55) !important;
            background-color: rgba(128, 128, 128, 0.14) !important;
        }}

        /* Rodapé limpo */
        .home-footer {{
            margin-top: clamp(2rem, 6vw, 3.5rem);
            padding-top: 1.1rem;
            border-top: 1px solid rgba(128, 128, 128, 0.22);
            text-align: center;
            font-size: clamp(0.78rem, 1.7vw, 0.9rem);
        }}
        .home-footer-sub {{
            font-size: clamp(0.7rem, 1.5vw, 0.8rem);
            opacity: 0.68;
            margin-top: 0.25rem;
            margin-bottom: 0.75rem;
        }}

        @media (max-width: 640px) {{
            [data-testid="stVerticalBlock"] {{
                gap: 0.65rem !important;
            }}
            [data-testid="stHorizontalBlock"] {{
                grid-template-columns: 1fr !important;
                gap: 0.75rem !important;
            }}
        }}
    </style>
    """,
    unsafe_allow_html=True,
)

# --- 3. BANNER / LOGOTIPO TIPOGRÁFICO ---
b64_banner = obter_b64_seguro(os.path.join(ASSETS_DIR, "rugby_league_brasileiro_logo.png"))
if b64_banner:
    st.markdown(
        f'<div class="banner-wrap"><img class="banner-img" src="data:image/png;base64,{b64_banner}" alt="Rugby League Brasileiro" /></div>',
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        """
        <div class="logo-container">
            <h1 class="logo-principal">rugby league brasileiro</h1>
            <div class="logo-linha"></div>
            <p class="logo-sub">Almanaque &bull; Memória &bull; Estatística</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

# --- 4. GRID DE NAVEGAÇÃO ---
botoes = [
    {"label": "Jogadores Brasileiros", "img": "btn_br.png", "page": "pages/jog-bras.py"},
    {"label": "Clubes", "img": "btn_clubes.png", "page": "pages/club.py"},
    {"label": "Competições", "img": "btn_competicoes.png", "page": "pages/comp.py"},
]

cols = st.columns(len(botoes))
for idx, btn in enumerate(botoes):
    with cols[idx]:
        b64_btn = obter_b64_seguro(os.path.join(ASSETS_DIR, btn["img"]))
        if b64_btn:
            st.markdown(
                f'<div class="nav-card-img-wrap"><img class="nav-card-img" src="data:image/png;base64,{b64_btn}" alt="{btn["label"]}" /></div>',
                unsafe_allow_html=True,
            )

        if st.button(btn["label"], use_container_width=True, key=f"home_{btn['label']}"):
            st.switch_page(btn["page"])

# --- 5. RODAPÉ ---
st.markdown(
    """
    <div class="home-footer">
        <div>© 2026 <strong>Rugby League Brasileiro</strong> | Gestão de Dados e Memória Esportiva</div>
        <div class="home-footer-sub">Acesse as seções através dos botões superiores.</div>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.dialog("Informações Legais")
def mostrar_info():
    st.write("### Termos de Uso")
    st.write("Sistema de uso interno para análise estatística e documental.")
    st.write("Desenvolvido por Rocky Le Zweig.")


if st.button("Créditos", use_container_width=False):
    mostrar_info()
