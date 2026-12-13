from typing import Optional

from PyQt6.QtWidgets import QDialog, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout

from sql_viewer.models import User
from sql_viewer.storage.user_store import UserStore


class LoginDialog(QDialog):
    def __init__(self, user_store: UserStore, parent=None):
        super().__init__(parent)
        self._store = user_store
        self.user: Optional[User] = None

        self.setWindowTitle("Вхід")
        self.setMinimumWidth(300)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Користувач:"))
        self.user_input = QLineEdit()
        layout.addWidget(self.user_input)

        layout.addWidget(QLabel("Пароль:"))
        self.pass_input = QLineEdit()
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.pass_input)

        login_button = QPushButton("Увійти")
        login_button.setDefault(True)  # Enter in any field logs in
        login_button.clicked.connect(self._attempt_login)
        layout.addWidget(login_button)

    def _attempt_login(self):
        user = self._store.authenticate(self.user_input.text().strip(), self.pass_input.text())
        if user is None:
            QMessageBox.warning(self, "Помилка входу", "Невірний логін або пароль")
            self.pass_input.clear()
            return
        self.user = user
        self.accept()
