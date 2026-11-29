"""Temas turquesa (claro e escuro). Tokens com os mesmos nomes do CSS do site."""
import json

from ..paths import config_dir

THEMES = {
    "claro": dict(
        nome="Claro", desc="Turquesa, rosa e dourado sobre fundo creme",
        bg="#fdf6ee", surface="#fffefb", cream="#f6ebe0", rose="#f9dcd8", champagne="#f3e2c2",
        line="#e8d9c8", ink="#34302c", muted="#6b6058",
        primary="#2b7f77", on_primary="#fffefb", accent="#b4524c", gold="#b8892a",
        sidebar_bg="#fffaf4", nav_active="#fbe3df", zebra="#fdf9f3", select="#d6efe9",
        chip_ok=("#d6efe9", "#1f6b63"), chip_warn=("#f7e8c4", "#7a5a12"),
        chip_hot=("#fbdcd8", "#a3443e"), chip_off=("#efe7de", "#6b6058"),
    ),
    "escuro": dict(
        nome="Escuro", desc="Verde-petróleo profundo com turquesa, rosa e dourado",
        bg="#182322", surface="#213030", cream="#2a3b3a", rose="#4a3335", champagne="#3d3a2a",
        line="#37504e", ink="#f3ece2", muted="#a9bdb8",
        primary="#5cbdb0", on_primary="#10211f", accent="#f0a9a3", gold="#d9b25a",
        sidebar_bg="#141e1d", nav_active="#213030", zebra="#1d2b2a", select="#2f4b48",
        chip_ok=("#1f4a44", "#9be0d3"), chip_warn=("#4a3d1c", "#ecd08a"),
        chip_hot=("#52302f", "#f4b6b0"), chip_off=("#2c3a38", "#a9bdb8"),
    ),
}
T = dict(THEMES["claro"])  # tema atual (mutável; a interface é reconstruída ao trocar)


def mix(a, b, t):
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


def aplicar(chave: str):
    T.clear()
    T.update(THEMES[chave])


def chave_atual() -> str:
    return "escuro" if T["nome"] == "Escuro" else "claro"


# ----- preferência de aparência (arquivo JSON fora do repositório; não é dado de negócio)
def _arquivo():
    return config_dir() / "preferencias.json"


def carregar_preferencia() -> str:
    try:
        chave = json.loads(_arquivo().read_text(encoding="utf-8")).get("tema")
        return chave if chave in THEMES else "claro"
    except (OSError, ValueError, AttributeError):
        return "claro"


def salvar_preferencia(chave: str) -> None:
    try:
        _arquivo().parent.mkdir(parents=True, exist_ok=True)
        _arquivo().write_text(json.dumps({"tema": chave}), encoding="utf-8")
    except OSError:
        pass  # preferência é conveniência: nunca derruba o app
