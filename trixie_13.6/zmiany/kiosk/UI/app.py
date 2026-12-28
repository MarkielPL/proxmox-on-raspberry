"""Główna aplikacja Raspberry Pi Kiosk Dashboard."""

from __future__ import annotations

import threading

from textual import work
from textual.app import App, ComposeResult
from textual.widgets import Footer, Header

import config

from models import DashboardState
from services.collector_manager import collector_manager
from UI.screens.dashboard import DashboardScreen


class RaspberryPiKioskApp(App[None]):

    TITLE = config.APP_NAME
    SUB_TITLE = f"v{config.APP_VERSION}"

    CSS = """
    Screen {
        background: $surface;
    }
    """

    def __init__(self) -> None:
        super().__init__()

        self._refresh_lock = threading.Lock()
        self._refresh_in_progress = False

    # ------------------------------------------------------
    # COMPOSE
    # ------------------------------------------------------

    def compose(self) -> ComposeResult:
        yield Header()
        yield DashboardScreen(id="dashboard")
        yield Footer()

    # ------------------------------------------------------
    # START
    # ------------------------------------------------------

    def on_mount(self) -> None:
        self.set_interval(
            config.UI_REFRESH,
            self.refresh_data,
        )

        self.refresh_data()

    # ------------------------------------------------------
    # COLLECTOR WORKER
    # ------------------------------------------------------

    @work(
        thread=True,
        group="collector-refresh",
        exclusive=True,
    )
    def refresh_data(self) -> None:
        """
        Aktualizuje dane poza głównym wątkiem UI.

        UI nie wykonuje odczytów systemowych.
        """

        with self._refresh_lock:

            if self._refresh_in_progress:
                return

            self._refresh_in_progress = True

        try:
            state = collector_manager.update()

            self.call_from_thread(
                self._apply_state,
                state,
            )

        except Exception as exc:

            try:
                self.call_from_thread(
                    self._show_error,
                    str(exc),
                )
            except RuntimeError:
                pass

        finally:

            with self._refresh_lock:
                self._refresh_in_progress = False

    # ------------------------------------------------------
    # APPLY STATE
    # ------------------------------------------------------

    def _apply_state(
        self,
        state: DashboardState,
    ) -> None:

        try:
            screen = self.query_one(
                DashboardScreen
            )

            screen.update_state(state)

        except Exception as exc:
            self._show_error(
                f"{type(exc).__name__}: {exc}"
            )

    # ------------------------------------------------------
    # ERROR DISPLAY
    # ------------------------------------------------------

    def _show_error(
        self,
        message: str,
    ) -> None:

        try:
            screen = self.query_one(
                DashboardScreen
            )

            screen.show_error(message)

        except Exception:
            self.log.error(
                "Dashboard UI error: %s",
                message,
            )

    # ------------------------------------------------------
    # STOP
    # ------------------------------------------------------

    def on_unmount(self) -> None:
        collector_manager.state.running = False


def main() -> None:
    RaspberryPiKioskApp().run()


if __name__ == "__main__":
    main()