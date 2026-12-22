import streamlit as st

from data import ROWS

st.title("Team table")
query = st.text_input("Search", placeholder="Search by name or role", label_visibility="collapsed")
q = query.lower()
found = [r for r in ROWS if q in r["name"].lower() or q in r["role"].lower()]
st.caption(f"{len(found)} rows")
st.dataframe(found, hide_index=True)
