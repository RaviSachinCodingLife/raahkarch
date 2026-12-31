"""One palette drives the app, every Plotly chart and the Power BI theme file."""
import json
import plotly.graph_objects as go
import plotly.io as pio

THEMES = {  # name: background, glow 1, glow 2, chart colours
    "Neon Highway": ("#0D0B2B", "#5B21B6", "#0E7490", ["#A3E635", "#F472B6", "#22D3EE", "#8B5CF6", "#FBBF24", "#60A5FA"]),
    "Sunset Drive": ("#2A0E1F", "#BE185D", "#C2410C", ["#FDBA74", "#F9A8D4", "#FDE047", "#FB7185", "#C4B5FD", "#5EEAD4"]),
    "Ocean Ghat": ("#041C2C", "#0369A1", "#0F766E", ["#5EEAD4", "#7DD3FC", "#FDE68A", "#A5B4FC", "#FDA4AF", "#86EFAC"]),
    "Forest Route": ("#0B1F14", "#166534", "#4D7C0F", ["#BEF264", "#FCD34D", "#6EE7B7", "#93C5FD", "#F0ABFC", "#FDBA74"]),
}

def apply(name):
    bg, g1, g2, colors = THEMES[name]
    t = go.layout.Template(pio.templates["plotly_dark"])
    t.layout.update(colorway=colors, paper_bgcolor="rgba(255,255,255,0.05)", plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#FFFFFF", family="Sora"))
    pio.templates["rk"] = t
    pio.templates.default = "rk"
    px_defaults = __import__("plotly.express").express.defaults
    px_defaults.template, px_defaults.color_discrete_sequence = "rk", colors
    css = f".stApp{{background:radial-gradient(circle at 10% 0,{g1} 0,transparent 40%),radial-gradient(circle at 90% 20%,{g2} 0,transparent 35%),{bg}}}"
    return css, colors

def powerbi_json(name):
    bg, _, _, colors = THEMES[name]
    solid = lambda c: {"solid": {"color": c}}
    return json.dumps({"name": f"RaahKharch {name}", "dataColors": colors, "background": bg, "foreground": "#FFFFFF",
                       "tableAccent": colors[0],
                       "visualStyles": {"page": {"*": {"background": [{"color": solid(bg), "transparency": 0}]}},
                                        "*": {"*": {"background": [{"color": solid(bg), "transparency": 0}]}}}}, indent=1)

if __name__ == "__main__":
    for n in THEMES:
        open(f"powerbi/themes/{n.replace(' ', '_')}.json", "w").write(powerbi_json(n))
