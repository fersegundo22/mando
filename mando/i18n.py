"""Carga de textos por idioma (i18n ligero).

El idioma se detecta de la variable de entorno LANG, pero se puede forzar.
El español es el idioma por defecto y de respaldo.
"""

from __future__ import annotations

import os
from pathlib import Path

import yaml

DATA_DIR = Path(__file__).parent / "data"
DEFAULT_LANG = "es"


class I18n:
    def __init__(self, lang: str | None = None) -> None:
        self.lang = (lang or self._detect()).lower()
        self.data = self._load(self.lang)
        if not self.data:
            self.lang = DEFAULT_LANG
            self.data = self._load(DEFAULT_LANG)

    def _detect(self) -> str:
        raw = os.environ.get("LANG") or os.environ.get("LC_ALL") or ""
        code = raw.split("_")[0].split(".")[0].lower()
        if code and (DATA_DIR / f"{code}.yaml").exists():
            return code
        return DEFAULT_LANG

    def _load(self, lang: str) -> dict:
        path = DATA_DIR / f"{lang}.yaml"
        if path.exists():
            return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return {}

    def t(self, key: str, **kw) -> str:
        text = self.data.get("ui", {}).get(key, key)
        try:
            return text.format(**kw) if kw else text
        except (KeyError, IndexError):
            return text

    def describe(self, service_name: str, fallback: str = "") -> tuple[str, bool]:
        svc = self.data.get("services", {}).get(service_name)
        if svc:
            return svc.get("desc", fallback), bool(svc.get("critico", False))
        return fallback, False
