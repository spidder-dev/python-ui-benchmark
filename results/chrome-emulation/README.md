# Results measured with Chrome's own network emulation

These runs had every app behind the gzip proxy, and slowed the phone and far networks with Chrome's
DevTools emulation (CDP `Network.emulateNetworkConditions`). That emulation delays page requests but
not WebSocket messages: a round trip over a WebSocket took 3-5 ms on the "far" profile (300 ms), where
a request took 305 ms. So the search and usable times of the apps that use WebSockets (Streamlit,
NiceGUI, Reflex, and Gradio where it uses them) were too fast on the phone and far profiles.

The results one folder up are measured with shaper.py, which slows every kind of traffic the same way.
These are kept for comparison.
