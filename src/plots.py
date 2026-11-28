"""Shared figure helpers: one style, a source line under every chart, PDF + PNG out."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from . import config  # noqa: E402

ACCENT = "#1f5fa8"
MUTED = "#b8c4d6"
WARN = "#c2582b"


def fig(**kw):
    plt.style.use(config.STYLE)
    return plt.subplots(**kw)


def save(f, name: str, source: str, title: str | None = None) -> None:
    ax = f.axes[0]
    if title:
        ax.set_title(title)
    f.text(0.01, -0.02, f"Source: {source}", fontsize=7, color="#666666", ha="left", va="top")
    config.FIGURES.mkdir(parents=True, exist_ok=True)
    f.savefig(config.FIGURES / f"{name}.pdf")
    f.savefig(config.FIGURES / f"{name}.png", dpi=150)
    plt.close(f)
