import gradio as gr

from data import ROWS

HEADERS = ["name", "role", "team"]


def search(query):
    q = (query or "").lower()
    found = [r for r in ROWS if q in r["name"].lower() or q in r["role"].lower()]
    return f"{len(found)} rows", [[r[h] for h in HEADERS] for r in found]


count0, rows0 = search("")
with gr.Blocks(title="Team table") as demo:
    gr.Markdown("# Team table")
    box = gr.Textbox(placeholder="Search by name or role", show_label=False)
    count = gr.Markdown(count0)
    table = gr.Dataframe(value=rows0, headers=HEADERS, interactive=False)
    box.submit(search, box, [count, table])   # search on Enter, as in the main test

demo.launch(server_name="127.0.0.1", server_port=8502)
