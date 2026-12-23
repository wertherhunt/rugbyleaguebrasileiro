import streamlit as st

# --- CONFIGURAÇÃO MANUAL DE NAVEGAÇÃO ---
# O segredo: "app.py" NÃO entra na lista abaixo. 
# A primeira página da lista vira a Home automática.

pg = st.navigation([
    st.Page("pages/inicio.py", title="Página Inicial"),
    st.Page("pages/jog-bras.py", title="Jogadores Brasileiros"),
    st.Page("pages/club.py", title="Clubes"),
    st.Page("pages/comp.py", title="Competições"),
    st.Page("pages/perfil_estado.py", title="Estado"),
    st.Page("pages/perfil_clube.py", title="Clube"),
    st.Page("pages/perfil_competicao.py", title="Campeonato"),
])

# Configuração global que vale para todas as páginas
st.set_page_config(layout="wide", initial_sidebar_state="collapsed")

# Executa a navegação
pg.run()