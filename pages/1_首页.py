import streamlit as st

from src.home_view import render_home
from src.startup import run_startup_loader
from src.ui_theme import apply_theme, render_sidebar


st.set_page_config(page_title="首页 - StudyMate AI", layout="wide", initial_sidebar_state="expanded")
apply_theme()
render_sidebar("首页")
run_startup_loader()
render_home()
