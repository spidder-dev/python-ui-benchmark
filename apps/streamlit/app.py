import streamlit as st

from data import PEOPLE

st.title("Team directory")
query = st.text_input("Search", placeholder="Search by name or role", label_visibility="collapsed")
q = query.lower()
found = [p for p in PEOPLE if q in p["name"].lower() or q in p["role"].lower()]
st.caption(f"{len(found)} people")
st.markdown("\n".join(f"- **{p['name']}** · {p['role']}" for p in found))
