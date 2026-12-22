import gradio as gr

from data import PEOPLE


def search(query):
    q = (query or "").lower()
    found = [p for p in PEOPLE if q in p["name"].lower() or q in p["role"].lower()]
    return f"{len(found)} people", "\n".join(f"- **{p['name']}** · {p['role']}" for p in found)


count0, rows0 = search("")
with gr.Blocks(title="Team directory") as demo:
    gr.Markdown("# Team directory")
    box = gr.Textbox(placeholder="Search by name or role", show_label=False)
    count = gr.Markdown(count0)
    rows = gr.Markdown(rows0)
    # Search on Enter (.submit), Gradio's usual pattern. Searching as you type (.input) showed stale results in
    # our runs: the default trigger_mode="once" drops keys typed while a search runs, and with "always_last"
    # an earlier search could still finish after a later one.
    box.submit(search, box, [count, rows])

demo.launch(server_name="127.0.0.1", server_port=8502)
