import streamlit as st
import os
import base64

# --- 1. DEFINIÇÃO DE CAMINHOS (DINÂMICO) ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
FONTS_DIR = os.path.join(ASSETS_DIR, "assets_fonts")

# --- CARREGAMENTO OFFLINE DA FONTE MONTSERRAT ---
@st.cache_data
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

# --- FUNDO EM MARCA D'ÁGUA ---
fundo_path = os.path.join(ASSETS_DIR, "fundo_inicio.png")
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

# --- 2. CSS PARA ESTÉTICA CLEAN ---
st.markdown("""
    <style>
        .stButton button {
            height: 3.5em;
            font-weight: 500;
            font-size: 16px;
            border-radius: 5px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] .stButton button {
            height: 150px !important;
            font-size: 19px !important;
            font-weight: 700 !important;
            letter-spacing: 2px;
            border-radius: 8px !important;
            background-color: rgba(128, 128, 128, 0.08) !important;
            backdrop-filter: blur(4px);
            transition: all 0.2s ease-in-out;
        }
        [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] .stButton button:hover {
            transform: translateY(-2px);
            border-color: rgba(255, 255, 255, 0.4) !important;
        }
        .block-container {
            padding-top: 2rem;
        }
    </style>
""", unsafe_allow_html=True)

# --- 3. BANNER / LOGOTIPO TIPOGRÁFICO ---
banner_path = os.path.join(ASSETS_DIR, "rugby_league_brasileiro_logo.png")
if os.path.exists(banner_path):
    st.image(banner_path, use_container_width=True)
else:
    css_fonte = get_css_montserrat()
    st.markdown(f"""
        <style>
            {css_fonte}
            .logo-container {{
                text-align: center;
                padding: 15px 0 10px 0;
            }}
            .logo-principal {{
                font-family: 'Montserrat', sans-serif;
                font-size: 56px;
                font-weight: 800;
                letter-spacing: 1px;
                color: var(--text-color);
                margin: 0;
                line-height: 1.1;
                text-transform: lowercase;
            }}
            .logo-linha {{
                width: 150px;
                height: 3px;
                margin: 14px auto;
                background: linear-gradient(90deg, #009c3b 0%, #ffdf00 50%, #002776 100%);
                border-radius: 2px;
            }}
            .logo-sub {{
                font-family: 'Montserrat', sans-serif;
                font-size: 13px;
                font-weight: 600;
                letter-spacing: 6px;
                color: var(--text-color);
                opacity: 0.7;
                text-transform: uppercase;
                margin: 0;
            }}
        </style>

        <div class="logo-container">
            <h1 class="logo-principal">rugby league brasileiro</h1>
            <div class="logo-linha"></div>
            <p class="logo-sub">Almanaque &bull; Memória &bull; Estatística</p>
        </div>
    """, unsafe_allow_html=True)

# --- 4. GRID DE NAVEGAÇÃO ---
botoes = [
    {"label": "Jogadores Brasileiros", "img": "btn_br.png", "page": "pages/jog-bras.py"},
    {"label": "Clubes", "img": "btn_clubes.png", "page": "pages/club.py"},
    {"label": "Competições", "img": "btn_competicoes.png", "page": "pages/comp.py"},
]

_, area_grid, _ = st.columns([1, 4, 1])

with area_grid:
    for i in range(0, len(botoes), 2):
        cols = st.columns(2, gap="large")
        par_botoes = botoes[i:i + 2]

        for idx, btn in enumerate(par_botoes):
            with cols[idx]:
                img_p = os.path.join(ASSETS_DIR, btn["img"])
                if os.path.exists(img_p):
                    st.image(img_p, use_container_width=True)

                if st.button(btn["label"], use_container_width=True, key=f"home_{btn['label']}"):
                    st.switch_page(btn["page"])

        if i == 0:
            st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

# --- 5. RODAPÉ ---
st.markdown("<br><br><br>", unsafe_allow_html=True)
st.markdown("---")
c_left, c_right = st.columns([4, 1])

with c_left:
    st.markdown("© 2026 **Rugby League Brasileiro** | Gestão de Dados e Memória Esportiva")
    st.caption("Acesse as seções através dos botões superiores.")

@st.dialog("Informações Legais")
def mostrar_info():
    st.write("### Termos de Uso")
    st.write("Sistema de uso interno para análise estatística e documental.")
    st.write("Desenvolvido por Rocky Le Zweig.")

with c_right:
    if st.button("Créditos", use_container_width=True):
        mostrar_info()
