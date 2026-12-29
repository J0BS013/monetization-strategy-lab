import streamlit as st

from monetization.dashboard import navigation_pages

st.navigation(navigation_pages(), position="hidden").run()
