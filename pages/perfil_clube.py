import streamlit as st
import pandas as pd
import os
import base64
import html
import re

# --- 1. CONFIGURAÇÃO DE CAMINHOS (DINÂMICO) ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_CLUBES = os.path.join(BASE_DIR, "clubes.xlsx")
PLANILHA_TORNEIOS_XIII = os.path.join(BASE_DIR, "torneiosalpha.xlsx")
PLANILHA_TORNEIOS_9S = os.path.join(BASE_DIR, "torneiosnines.xlsx")
ESCUDOS_DIR = os.path.join(BASE_DIR, "assets", "assets_escudos")


# --- 2. FUNÇÕES AUXILIARES DE IMAGEM ---
@st.cache_data(show_spinner=False)
def get_escudo_base64(caminho, mtime):
    with open(caminho, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def obter_b64_seguro(caminho):
    if caminho and os.path.exists(caminho):
        return get_escudo_base64(caminho, os.path.getmtime(caminho))
    return ""


@st.cache_data(show_spinner=False)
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
            rotulo = f"Anterior ({idx})" if len(historicos) > 1 else "Escudo Anterior"
            escudos.append({"caminho": caminho, "rotulo": rotulo})

    return escudos


# --- 3. RECUPERAR O CLUBE SELECIONADO ---
if "clube_foco" not in st.session_state:
    st.error("Nenhum clube selecionado.")
    if st.button("Voltar para Clubes"):
        st.switch_page("pages/club.py")
    st.stop()

nome_clube_busca = st.session_state["clube_foco"]


# --- 4. CARREGAMENTO DOS DADOS CADASTRAIS (clubes.xlsx) ---
@st.cache_data(show_spinner=False)
def carregar_dados_clube(nome_busca, mtime):
    df = pd.read_excel(DB_CLUBES, header=0)
    dados = df[df["Nome"].astype(str).str.strip() == str(nome_busca).strip()]
    if not dados.empty:
        return dados.iloc[0]
    return None


clube = carregar_dados_clube(nome_clube_busca, os.path.getmtime(DB_CLUBES)) if os.path.exists(DB_CLUBES) else None


# --- 5. PROCESSAMENTO DE PONTOS, RANKING E TÍTULOS (XIII E NINES) ---
@st.cache_data(show_spinner=False)
def processar_ranking_e_conquistas(nome_clube_alvo, caminho_planilha, mtime_planilha, mtime_clubes):
    df_cad = pd.read_excel(DB_CLUBES, header=0)
    clubes_brasileiros = set(df_cad["Nome"].dropna().astype(str).str.strip())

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
            if pd.notna(val) and str(val).strip() != "":
                clube_reg = str(val).strip().replace("\xa0", "")
                ano_str = str(ano).strip()
                if ano_str.endswith(".0"):
                    ano_str = ano_str[:-2]
                ano_val = int(ano_str) if ano_str.isdigit() else ano_str

                if clube_reg in clubes_brasileiros:
                    pontos_por_clube[clube_reg] = pontos_por_clube.get(clube_reg, 0.0) + peso

                if clube_reg == nome_clube_alvo:
                    if cat not in titulos_clube_alvo:
                        titulos_clube_alvo[cat] = {}
                    if comp not in titulos_clube_alvo[cat]:
                        titulos_clube_alvo[cat][comp] = {"campeao": [], "vice": []}

                    if is_campeao:
                        titulos_clube_alvo[cat][comp]["campeao"].append(ano_val)
                    elif is_vice:
                        titulos_clube_alvo[cat][comp]["vice"].append(ano_val)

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
        "conquistas": titulos_clube_alvo,
    }


def obter_dados_modalidade(nome_clube_alvo, caminho_planilha):
    if not os.path.exists(caminho_planilha) or not os.path.exists(DB_CLUBES):
        return {"pontos": 0, "ranking": "—", "conquistas": {}}
    return processar_ranking_e_conquistas(
        nome_clube_alvo,
        caminho_planilha,
        os.path.getmtime(caminho_planilha),
        os.path.getmtime(DB_CLUBES),
    )


dados_xiii = obter_dados_modalidade(nome_clube_busca, PLANILHA_TORNEIOS_XIII)
dados_9s = obter_dados_modalidade(nome_clube_busca, PLANILHA_TORNEIOS_9S)


def tem_conquistas_dict(conquistas_dict):
    for comps in conquistas_dict.values():
        for info in comps.values():
            if info["campeao"] or info["vice"]:
                return True
    return False


tem_xiii = dados_xiii["ranking"] != "—" or tem_conquistas_dict(dados_xiii["conquistas"])
tem_9s = dados_9s["ranking"] != "—" or tem_conquistas_dict(dados_9s["conquistas"])


# --- 6. INTERFACE DO PERFIL ---
if clube is not None:
    nome_atual = str(clube["Nome"]).strip()
    lista_escudos = listar_escudos_clube(nome_atual)

    chave_rotulo = f"rotulo_escudo_{nome_atual}"
    if len(lista_escudos) > 1:
        rotulos = [e["rotulo"] for e in lista_escudos]
        if chave_rotulo not in st.session_state or st.session_state[chave_rotulo] not in rotulos:
            st.session_state[chave_rotulo] = rotulos[0]
        escudo_ativo = next(e for e in lista_escudos if e["rotulo"] == st.session_state[chave_rotulo])
        escudo_b64 = obter_b64_seguro(escudo_ativo["caminho"])
    elif len(lista_escudos) == 1:
        escudo_b64 = obter_b64_seguro(lista_escudos[0]["caminho"])
    else:
        escudo_b64 = ""

    bg_css = ""
    if escudo_b64:
        bg_css = f"""
        [data-testid="stAppViewContainer"]::before {{
            content: "";
            position: fixed;
            top: 50%;
            left: 55%;
            transform: translate(-50%, -50%);
            width: clamp(240px, 42vw, 480px);
            height: clamp(240px, 42vw, 480px);
            background-image: url("data:image/png;base64,{escudo_b64}");
            background-repeat: no-repeat;
            background-position: center;
            background-size: contain;
            opacity: 0.06;
            pointer-events: none;
            z-index: 0;
        }}
        """

    st.markdown(
        f"""
        <style>
            {bg_css}

            /* Container principal padronizado com folga para a barra superior */
            .block-container {{
                max-width: 1180px !important;
                padding-top: clamp(3.75rem, 6vw, 4.5rem) !important;
                padding-left: clamp(0.75rem, 3vw, 2.2rem) !important;
                padding-right: clamp(0.75rem, 3vw, 2.2rem) !important;
                padding-bottom: 2.5rem !important;
            }}

            .sec-title {{
                font-size: clamp(1rem, 2.2vw, 1.25rem);
                font-weight: 700;
                margin: 1.25rem 0 0.7rem 0;
                padding-bottom: 0.35rem;
                border-bottom: 1px solid rgba(128, 128, 128, 0.25);
            }}

            /* ---- HERO DO CLUBE ---- */
            .club-hero {{
                display: flex;
                flex-wrap: wrap;
                align-items: center;
                gap: clamp(1rem, 2.5vw, 1.75rem);
                padding: clamp(0.95rem, 2.2vw, 1.45rem);
                border-radius: 14px;
                background: rgba(128, 128, 128, 0.07);
                border: 1px solid rgba(128, 128, 128, 0.18);
                margin-bottom: 0.75rem;
            }}
            .club-crest-wrap {{
                flex: 0 0 auto;
                width: clamp(92px, 18vw, 145px);
                height: clamp(92px, 18vw, 145px);
                display: flex;
                align-items: center;
                justify-content: center;
            }}
            .club-crest-hero {{
                max-width: 100%;
                max-height: 100%;
                width: auto;
                height: auto;
                object-fit: contain;
                display: block;
            }}
            .club-crest-empty {{
                width: 100%;
                height: 100%;
                border-radius: 12px;
                background: rgba(128, 128, 128, 0.14);
                border: 1px dashed rgba(128, 128, 128, 0.35);
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: clamp(0.75rem, 1.8vw, 0.9rem);
                opacity: 0.7;
                text-align: center;
                padding: 0.5rem;
            }}
            .club-info {{
                flex: 1 1 250px;
                min-width: 0;
            }}
            .club-title {{
                font-size: clamp(1.35rem, 3.8vw, 2.15rem);
                font-weight: 800;
                line-height: 1.12;
                margin: 0;
                word-break: break-word;
            }}
            .club-fullname {{
                font-size: clamp(0.84rem, 2vw, 1.02rem);
                opacity: 0.82;
                font-weight: 600;
                margin: 0.25rem 0 0.55rem 0;
                line-height: 1.3;
                word-break: break-word;
            }}
            .club-meta {{
                display: flex;
                flex-wrap: wrap;
                gap: 0.45rem 1rem;
                font-size: clamp(0.78rem, 1.8vw, 0.92rem);
                opacity: 0.88;
            }}
            .club-extinto {{
                color: #ff4b4b;
                font-weight: 600;
            }}

            /* Bloco de métricas (Ranking / Pontos) dentro do Hero */
            .club-metrics {{
                flex: 0 1 300px;
                display: flex;
                flex-direction: column;
                gap: 0.65rem;
                min-width: 220px;
            }}
            .metric-group-label {{
                font-size: clamp(0.68rem, 1.5vw, 0.78rem);
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.06em;
                opacity: 0.72;
                margin-bottom: 0.3rem;
            }}
            .metric-pair {{
                display: grid;
                grid-template-columns: repeat(2, minmax(0, 1fr));
                gap: 0.5rem;
            }}
            .metric-box {{
                background: rgba(128, 128, 128, 0.08);
                border: 1px solid rgba(128, 128, 128, 0.16);
                border-radius: 10px;
                padding: clamp(0.45rem, 1.2vw, 0.65rem) 0.45rem;
                text-align: center;
            }}
            .metric-val {{
                font-size: clamp(1.05rem, 2.8vw, 1.5rem);
                font-weight: 700;
                line-height: 1.15;
            }}
            .metric-lbl {{
                font-size: clamp(0.66rem, 1.4vw, 0.76rem);
                opacity: 0.75;
                margin-top: 0.15rem;
            }}

            /* Galeria de Títulos */
            .categoria-hierarquica {{
                font-size: clamp(0.95rem, 2.1vw, 1.16rem);
                font-weight: 700;
                margin: 1.15rem 0 0.65rem 0;
                padding-bottom: 0.3rem;
                border-bottom: 1px solid rgba(128, 128, 128, 0.28);
                color: var(--text-color);
            }}
            .bloco-torneio {{
                padding: clamp(0.65rem, 1.6vw, 0.85rem) clamp(0.75rem, 1.8vw, 1rem);
                margin-bottom: 0.65rem;
                border-radius: 10px;
                background: rgba(128, 128, 128, 0.06);
                border: 1px solid rgba(128, 128, 128, 0.16);
                line-height: 1.45;
            }}
            .nome-torneio {{
                font-size: clamp(0.86rem, 1.9vw, 0.98rem);
                font-weight: 700;
                margin-bottom: 0.25rem;
            }}
            .linha-conquista {{
                font-size: clamp(0.78rem, 1.7vw, 0.9rem);
                opacity: 0.9;
                margin-left: 0.35rem;
            }}
            .empty-note {{
                font-size: clamp(0.8rem, 1.8vw, 0.9rem);
                opacity: 0.7;
                padding: 0.65rem 0.85rem;
                border-radius: 10px;
                background: rgba(128, 128, 128, 0.06);
                border: 1px dashed rgba(128, 128, 128, 0.24);
            }}

            @media (max-width: 640px) {{
                [data-testid="stVerticalBlock"] {{
                    gap: 0.65rem !important;
                }}
                .club-hero {{
                    justify-content: center;
                }}
                .club-title, .club-fullname {{
                    text-align: center;
                }}
                .club-meta {{
                    justify-content: center;
                }}
                .club-metrics {{
                    flex: 1 1 100%;
                }}
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    fundacao_txt = str(int(clube["Ano de Fundação"])) if not pd.isna(clube["Ano de Fundação"]) else "Dados em processamento"
    nome_completo_txt = str(clube["Nome Completo"]).strip() if not pd.isna(clube["Nome Completo"]) else ""

    meta_itens = []
    if not pd.isna(clube["Cidade"]):
        meta_itens.append(f"<span>📍 {html.escape(str(clube['Cidade']).strip())}</span>")
    meta_itens.append(f"<span>📅 Fundação: {html.escape(fundacao_txt)}</span>")
    if not pd.isna(clube["Ano de Extinção"]):
        meta_itens.append(f'<span class="club-extinto">⚰️ Extinção: {int(clube["Ano de Extinção"])}</span>')

    if escudo_b64:
        escudo_html = f'<img class="club-crest-hero" src="data:image/png;base64,{escudo_b64}" alt="{html.escape(nome_atual)}" />'
    else:
        escudo_html = '<div class="club-crest-empty">Escudo não encontrado</div>'

    def bloco_metrica_html(label, dados_mod):
        return (
            f"<div>"
            f'<div class="metric-group-label">{html.escape(label)}</div>'
            f'<div class="metric-pair">'
            f'<div class="metric-box"><div class="metric-val">{html.escape(str(dados_mod["ranking"]))}</div><div class="metric-lbl">Ranking</div></div>'
            f'<div class="metric-box"><div class="metric-val">{html.escape(str(dados_mod["pontos"]))}</div><div class="metric-lbl">Pontos</div></div>'
            f"</div></div>"
        )

    metricas_html = ""
    if tem_xiii or not tem_9s:
        metricas_html += bloco_metrica_html("Rugby XIII", dados_xiii)
    if tem_9s or not tem_xiii:
        metricas_html += bloco_metrica_html("Rugby Nines", dados_9s)

    fullname_html = f'<div class="club-fullname">{html.escape(nome_completo_txt)}</div>' if nome_completo_txt else ""

    st.markdown(
        f"""
        <div class="club-hero">
            <div class="club-crest-wrap">{escudo_html}</div>
            <div class="club-info">
                <div class="club-title">{html.escape(nome_atual)}</div>
                {fullname_html}
                <div class="club-meta">{"".join(meta_itens)}</div>
            </div>
            <div class="club-metrics">{metricas_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if len(lista_escudos) > 1:
        st.segmented_control(
            "Escudos históricos:",
            options=[e["rotulo"] for e in lista_escudos],
            key=chave_rotulo,
        )

    if not pd.isna(clube["Observações"]) and str(clube["Observações"]).strip():
        with st.expander("📖 Observações Históricas", expanded=False):
            st.write(clube["Observações"])

    st.markdown('<div class="sec-title">Galeria de Títulos e Conquistas</div>', unsafe_allow_html=True)

    ordem_hierarquica = [
        ("COMPETIÇÕES INTERCONTINENTAIS", "Títulos Intercontinentais"),
        ("COMPETIÇÕES CONTINENTAIS DA AMÉRICA DO SUL", "Títulos Continentais"),
        ("COMPETIÇÕES NACIONAIS BRASILEIROS", "Títulos Nacionais"),
        ("COMPETIÇÕES REGIONAIS DO BRASIL", "Títulos Regionais"),
        ("COMPETIÇÕES ESTADUAIS", "Títulos Estaduais"),
    ]

    def renderizar_galeria_titulos(conquistas_clube, modalidade_label):
        blocos_html = []

        for chave_planilha, label_hierarquico in ordem_hierarquica:
            comps_categoria = conquistas_clube.get(chave_planilha, {})
            comps_com_dados = {
                comp: info for comp, info in comps_categoria.items()
                if len(info["campeao"]) > 0 or len(info["vice"]) > 0
            }

            if comps_com_dados:
                blocos_html.append(f'<div class="categoria-hierarquica">{html.escape(label_hierarquico)}</div>')

                for comp_nome, info in comps_com_dados.items():
                    anos_c = sorted(info["campeao"])
                    anos_v = sorted(info["vice"])

                    linhas = [f'<div class="nome-torneio">{html.escape(comp_nome)}</div>']
                    if anos_c:
                        txt_anos_c = ", ".join(str(a) for a in anos_c) + "."
                        linhas.append(f'<div class="linha-conquista"><strong>Campeão ({len(anos_c)}):</strong> {html.escape(txt_anos_c)}</div>')
                    if anos_v:
                        txt_anos_v = ", ".join(str(a) for a in anos_v) + "."
                        linhas.append(f'<div class="linha-conquista"><strong>Vice-campeão ({len(anos_v)}):</strong> {html.escape(txt_anos_v)}</div>')

                    blocos_html.append(f'<div class="bloco-torneio">{"".join(linhas)}</div>')

        if not blocos_html:
            st.markdown(
                f'<div class="empty-note">Nenhum título ou vice-campeonato oficial de {html.escape(modalidade_label)} registrado para este clube na base.</div>',
                unsafe_allow_html=True,
            )
            return

        st.markdown("".join(blocos_html), unsafe_allow_html=True)

    ativos_conq = []
    if tem_conquistas_dict(dados_xiii["conquistas"]):
        ativos_conq.append(("Rugby XIII", dados_xiii["conquistas"]))
    if tem_conquistas_dict(dados_9s["conquistas"]):
        ativos_conq.append(("Rugby Nines", dados_9s["conquistas"]))

    if not ativos_conq:
        st.markdown(
            '<div class="empty-note">Nenhum título ou vice-campeonato oficial registrado para este clube na base.</div>',
            unsafe_allow_html=True,
        )
    elif len(ativos_conq) == 1:
        label, conq = ativos_conq[0]
        st.caption(f"**{label}**")
        renderizar_galeria_titulos(conq, label)
    else:
        abas = st.tabs([a[0] for a in ativos_conq])
        for aba, (label, conq) in zip(abas, ativos_conq):
            with aba:
                renderizar_galeria_titulos(conq, label)

else:
    st.error(f"Erro ao localizar os dados de '{nome_clube_busca}'.")

if st.sidebar.button("⬅ Voltar para a Federação"):
    st.switch_page("pages/perfil_estado.py")
