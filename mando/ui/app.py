"""Aplicación TUI construida con Textual."""

from __future__ import annotations

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, Footer, Header, Label, Static

from .. import systemd
from ..i18n import I18n

FILTERS = ["todos", "active", "inactive", "failed"]


class ConfirmScreen(ModalScreen[bool]):
    """Pide confirmación antes de una acción peligrosa."""

    BINDINGS = [Binding("escape", "cancelar", "Cancelar")]

    def action_cancelar(self) -> None:
        self.dismiss(False)

    def __init__(self, message: str, yes: str, no: str) -> None:
        super().__init__()
        self._message = message
        self._yes = yes
        self._no = no

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label(self._message, id="dialog-msg")
            yield Button(self._yes, variant="error", id="yes")
            yield Button(self._no, variant="primary", id="no")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "yes")


class LogScreen(ModalScreen[None]):
    """Muestra los registros (journalctl) de un servicio."""

    BINDINGS = [Binding("escape", "cerrar", "Cerrar")]

    def action_cerrar(self) -> None:
        self.dismiss(None)

    def __init__(self, title: str, content: str, close: str) -> None:
        super().__init__()
        self._title = title
        self._content = content
        self._close = close

    def compose(self) -> ComposeResult:
        with Vertical(id="logbox"):
            yield Label(self._title, id="log-title")
            with VerticalScroll(id="log-scroll"):
                yield Static(self._content, id="log-content")
            yield Button(self._close, variant="primary", id="close")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(None)


class MandoApp(App):
    CSS = """
    DataTable { height: 1fr; }
    #status {
        height: 1;
        background: $panel;
        color: $text;
        padding: 0 1;
    }
    #dialog {
        align: center middle;
        width: 70;
        height: auto;
        border: thick $error;
        background: $surface;
        padding: 1 2;
        margin: 4 8;
    }
    #dialog-msg { margin-bottom: 1; }
    #dialog Button { width: 100%; margin-top: 1; }
    #logbox {
        width: 90%;
        height: 85%;
        border: thick $primary;
        background: $surface;
        padding: 1 2;
        margin: 2 4;
    }
    #log-title { text-style: bold; margin-bottom: 1; }
    #log-scroll { height: 1fr; border: round $panel; }
    #logbox Button { width: 100%; margin-top: 1; }
    """

    BINDINGS = [
        Binding("s", "start", "Iniciar"),
        Binding("x", "stop", "Detener"),
        Binding("r", "restart", "Reiniciar"),
        Binding("e", "enable", "Activar inicio"),
        Binding("d", "disable", "Desactivar"),
        Binding("l", "logs", "Logs"),
        Binding("f", "filter", "Filtro"),
        Binding("ctrl+r", "refresh", "Refrescar"),
        Binding("q", "quit", "Salir"),
    ]

    def __init__(self, lang: str | None = None) -> None:
        super().__init__()
        self.i18n = I18n(lang)
        self.filter_idx = 0
        self.services: list[systemd.Service] = []

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield DataTable(id="table", cursor_type="row", zebra_stripes=True)
        yield Static("", id="status")
        yield Footer()

    def on_mount(self) -> None:
        self.title = self.i18n.t("title")
        self.sub_title = self.i18n.t("subtitle")
        table = self.query_one(DataTable)
        table.add_columns(
            self.i18n.t("col_service"),
            self.i18n.t("col_desc"),
            self.i18n.t("col_state"),
            self.i18n.t("col_boot"),
        )
        self.load_services()

    # --- datos ---------------------------------------------------------

    def load_services(self) -> None:
        table = self.query_one(DataTable)
        table.clear()
        self.services = systemd.list_services()
        states = systemd.unit_file_states()
        flt = FILTERS[self.filter_idx]
        shown = 0
        for svc in self.services:
            if flt != "todos" and svc.active != flt:
                continue
            desc, critico = self.i18n.describe(svc.name, svc.description)
            enabled = states.get(svc.name, "")
            boot = self.i18n.t("yes") if enabled == "enabled" else self.i18n.t("no")
            name_label = ("⚠ " if critico else "") + svc.name
            table.add_row(name_label, desc, self._state_label(svc.active), boot, key=svc.name)
            shown += 1
        if shown == 0:
            self.set_status(self.i18n.t("no_services"))
        else:
            self.set_status(self.i18n.t("count", n=shown, filter=self._filter_label()))

    def _state_label(self, active: str) -> str:
        key = {
            "active": "state_active",
            "inactive": "state_inactive",
            "failed": "state_failed",
        }.get(active)
        if key:
            return self.i18n.t(key)
        return self.i18n.t("state_other", state=active)

    def _filter_label(self) -> str:
        return self.i18n.t("filter_" + FILTERS[self.filter_idx])

    def set_status(self, msg: str) -> None:
        self.query_one("#status", Static).update(msg)

    def _current(self) -> tuple[str | None, bool]:
        table = self.query_one(DataTable)
        if table.row_count == 0:
            return None, False
        key = table.coordinate_to_cell_key(table.cursor_coordinate).row_key
        name = key.value
        _, critico = self.i18n.describe(name, "")
        return name, critico

    # --- acciones ------------------------------------------------------

    def _do(self, verb: str, name: str) -> None:
        ok, msg = getattr(systemd, verb)(name)
        if ok:
            self.set_status(self.i18n.t("action_ok", verb=self.i18n.t("verb_" + verb), name=name))
        else:
            self.set_status(self.i18n.t("action_err", name=name, error=msg))
        self.load_services()

    def _confirm_then(self, verb: str, name: str) -> None:
        msg = self.i18n.t("confirm_critical", name=name, verb=self.i18n.t("verb_" + verb))

        def cb(result: bool | None) -> None:
            if result:
                self._do(verb, name)

        self.push_screen(ConfirmScreen(msg, self.i18n.t("yes_btn"), self.i18n.t("no_btn")), cb)

    def action_start(self) -> None:
        name, _ = self._current()
        if name:
            self._do("start", name)

    def action_restart(self) -> None:
        name, _ = self._current()
        if name:
            self._do("restart", name)

    def action_enable(self) -> None:
        name, _ = self._current()
        if name:
            self._do("enable", name)

    def action_stop(self) -> None:
        name, critico = self._current()
        if not name:
            return
        self._confirm_then("stop", name) if critico else self._do("stop", name)

    def action_disable(self) -> None:
        name, critico = self._current()
        if not name:
            return
        self._confirm_then("disable", name) if critico else self._do("disable", name)

    def action_logs(self) -> None:
        name, _ = self._current()
        if not name:
            return
        content = systemd.logs(name) or self.i18n.t("no_logs")
        self.push_screen(LogScreen(self.i18n.t("logs_title", name=name), content, self.i18n.t("close_btn")))

    def action_filter(self) -> None:
        self.filter_idx = (self.filter_idx + 1) % len(FILTERS)
        self.load_services()

    def action_refresh(self) -> None:
        self.load_services()
