# Results measured without a proxy

These are the first runs: each app measured as its own server delivers it. Gradio (brotli), NiceGUI
and Reflex compressed their files; Streamlit, Dash, and the plain static file server used for spidder
and Pyodide did not. On the emulated phone and far networks that difference, not the frameworks,
decided much of the timing (spidder's 5,000-person app spent 1.5 s downloading 285 KB of uncompressed
JavaScript that is 21 KB gzipped).

The results one folder up are measured with every app behind the same nginx with gzip on, as apps
are served in production. These are kept for comparison.
