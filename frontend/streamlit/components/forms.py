import streamlit as st


def form_section_title(title):
    st.markdown(f'<div class="form-section-title">{title}</div>', unsafe_allow_html=True)