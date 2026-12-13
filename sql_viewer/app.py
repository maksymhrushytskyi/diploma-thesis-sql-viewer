"""Application entry point: set up storage, log in, open the main window."""

import logging
import sys

from sql_viewer import config
from sql_viewer.storage.user_store import UserStore
from sql_viewer.utils import setup_logging

log = logging.getLogger(__name__)


def main() -> int:
    setup_logging()

    from PyQt6.QtWidgets import QApplication, QDialog

    from sql_viewer.ui.login_dialog import LoginDialog
    from sql_viewer.ui.main_window import MainWindow

    app = QApplication(sys.argv)

    store = UserStore(config.USER_DB_PATH)
    store.initialize(config.DEFAULT_ADMIN_USERNAME, config.DEFAULT_ADMIN_PASSWORD)

    login = LoginDialog(store)
    if login.exec() != QDialog.DialogCode.Accepted or login.user is None:
        log.info("Login cancelled")
        return 0

    log.info("Logged in as %s (%s)", login.user.username, login.user.role)
    window = MainWindow(login.user, store)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
