import streamlit as st

from src import glossary
from src.ui.theme import hero

hero("📖 Help & Glossary", "Plain-English meanings of every term in the app, and how to use it safely")

with st.expander("🚀 Start here (30 seconds)", expanded=True):
    st.markdown(
        "1. Open **Research**, pick an example or type any topic, press **Get News**.\n"
        "2. Read the cited report. Click a tag like **[S1]** to find its source article.\n"
        "3. Use **Ask AI** to ask follow-up questions about those articles.\n"
        "4. Change **Explain at** (Simple / Standard / Expert), **Answer language** and **Topic focus** under "
        "*🌍 Audience & accessibility* in the sidebar.\n"
        "5. No API keys yet? Use **Try demo mode** to explore with fictional sample data.")

c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
q = c1.text_input("Search terms", placeholder="e.g. RSI, tone, citation")
cat = c2.selectbox("Category", ["All", *glossary.categories()])
hits = glossary.search(q, cat)
st.caption(f"{len(hits)} term(s)")
for term, (c, text) in hits.items():
    st.markdown(f'<div class="card"><div class="meta"><span class="pill">{c}</span></div><h4>{term}</h4><div>{text}</div></div>',
                unsafe_allow_html=True)
if not hits:
    st.info("No matching terms. Try a shorter search.")
