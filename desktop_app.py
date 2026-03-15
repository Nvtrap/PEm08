"""
Desktop-приложение «Мониторинг конкурентов» (PyQt6).
Запускает backend локально и открывает веб-интерфейс в окне.
"""
import sys
import os
import traceback
from pathlib import Path

# Для PyInstaller: подмена рабочей директории и пути при сборке в exe
if getattr(sys, "frozen", False):
    _base = Path(sys._MEIPASS)
    sys.path.insert(0, str(_base))
    os.chdir(_base)

LOG_FILE = Path(sys.executable).parent / "competitor_monitor_log.txt" if getattr(sys, "frozen", False) else Path(__file__).resolve().parent / "competitor_monitor_log.txt"

def _log_error(msg: str) -> None:
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception:
        pass

# Лог самого старта (до импорта Qt)
_log_error("desktop_app: script started")


import threading
import webbrowser
import urllib.request
import urllib.error

from PyQt6.QtCore import QUrl, QTimer, Qt
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QToolBar, QStatusBar, QMessageBox,
    QStackedWidget, QWidget, QVBoxLayout, QLabel, QPushButton,
)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtGui import QAction

def _app_url():
    from backend.config import settings
    return f"http://127.0.0.1:{settings.api_port}"


def run_server():
    """Запуск uvicorn в отдельном потоке (без reload)."""
    try:
        import uvicorn
        from backend.config import settings
        uvicorn.run(
            "backend.main:app",
            host="127.0.0.1",
            port=settings.api_port,
            reload=False,
            log_level="warning",
        )
    except Exception as e:
        _log_error(f"Сервер не запустился: {e}\n{traceback.format_exc()}")


def _server_ready(url: str) -> bool:
    """Проверка, отвечает ли сервер."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "CompetitorMonitor/1.0"})
        urllib.request.urlopen(req, timeout=2)
        return True
    except (urllib.error.URLError, OSError):
        return False


class WebPage(QWebEnginePage):
    """Открытие внешних ссылок в системном браузере."""

    def acceptNavigationRequest(self, url: QUrl, _type: int, isMainFrame: bool) -> bool:
        from backend.config import settings
        if isMainFrame and (url.host() != "127.0.0.1" or url.port() != settings.api_port):
            if url.scheme() in ("http", "https"):
                webbrowser.open(url.toString())
            return False
        return super().acceptNavigationRequest(url, _type, isMainFrame)


class MainWindow(QMainWindow):
    PAGE_LOADING = 0
    PAGE_WEB = 1

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Мониторинг конкурентов — AI Ассистент")
        self.setMinimumSize(900, 700)
        self.resize(1100, 800)

        self.stacked = QStackedWidget()

        # Страница «Загрузка» — обычные виджеты (всегда видна, не зависит от WebEngine)
        loading_page = QWidget()
        loading_layout = QVBoxLayout(loading_page)
        loading_layout.addStretch()
        loading_label = QLabel(
            "Мониторинг конкурентов\n\n"
            "Загрузка приложения…\n\n"
            "Когда внизу окна появится «Готово», нажмите «Открыть в браузере».\n"
            "Если страница в браузере пустая — запустите в терминале: python run.py"
        )
        loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        loading_label.setStyleSheet("font-size: 14px; padding: 20px;")
        loading_label.setWordWrap(True)
        loading_layout.addWidget(loading_label)
        open_btn = QPushButton("Открыть в браузере")
        open_btn.setMaximumWidth(220)
        open_btn.clicked.connect(self._open_in_browser)
        loading_layout.addWidget(open_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        loading_layout.addStretch()
        self.stacked.addWidget(loading_page)

        # Страница с веб-интерфейсом
        self.view = QWebEngineView()
        self.view.setPage(WebPage(self.view))
        self.stacked.addWidget(self.view)

        self.setCentralWidget(self.stacked)
        self.stacked.setCurrentIndex(self.PAGE_LOADING)

        toolbar = QToolBar()
        self.addToolBar(toolbar)
        refresh_act = QAction("Обновить", self)
        refresh_act.triggered.connect(self._reload)
        toolbar.addAction(refresh_act)
        open_browser_act = QAction("Открыть в браузере", self)
        open_browser_act.triggered.connect(self._open_in_browser)
        toolbar.addAction(open_browser_act)

        self.statusBar().showMessage("Инициализация…")

        # Отложенный запуск backend (окно уже видно)
        self._load_attempts = 0
        self._load_max_attempts = 50
        QTimer.singleShot(300, self._start_backend)

    def _open_in_browser(self):
        try:
            url = _app_url()
            if not _server_ready(url):
                QMessageBox.information(
                    self,
                    "Сервер не готов",
                    "Сервер ещё не запущен. Подождите, пока внизу окна появится «Готово», затем нажмите снова.\n\n"
                    "Либо запустите приложение вручную:\n"
                    "1. Откройте терминал в папке проекта\n"
                    "2. Выполните: python run.py\n"
                    "3. В браузере откройте: " + url,
                )
                return
            webbrowser.open(url)
            self.statusBar().showMessage("Открыто в браузере: " + url, 5000)
        except Exception as e:
            self.statusBar().showMessage(str(e))

    def _start_backend(self):
        """Импорт backend и запуск сервера (после появления окна)."""
        try:
            import backend.main  # noqa: F401
        except Exception as e:
            _log_error(f"Ошибка импорта backend.main:\n{traceback.format_exc()}")
            self.statusBar().showMessage(f"Ошибка backend: {e}. См. {LOG_FILE}")
            return
        self._server_thread = threading.Thread(target=run_server, daemon=True)
        self._server_thread.start()
        QTimer.singleShot(500, self._wait_and_load)

    def _wait_and_load(self):
        try:
            url = _app_url()
        except Exception as e:
            self.statusBar().showMessage(str(e))
            return
        self.statusBar().showMessage("Ожидание сервера…")
        if _server_ready(url):
            self.view.setUrl(QUrl(url))
            self.stacked.setCurrentIndex(self.PAGE_WEB)
            self.statusBar().showMessage("Готово")
            return
        self._load_attempts += 1
        if self._load_attempts >= self._load_max_attempts:
            self.statusBar().showMessage("Сервер не ответил. Нажмите «Открыть в браузере».")
            self.view.setUrl(QUrl(url))
            self.stacked.setCurrentIndex(self.PAGE_WEB)
        else:
            QTimer.singleShot(500, self._wait_and_load)

    def _reload(self):
        if self.stacked.currentIndex() == self.PAGE_WEB:
            self.view.reload()
        else:
            QTimer.singleShot(100, self._wait_and_load)

    def closeEvent(self, event):
        event.accept()


def main():
    _log_error("=== CompetitorMonitor start ===")
    try:
        app = QApplication(sys.argv)
        app.setApplicationName("Мониторинг конкурентов")
        _log_error("QApplication created")
        win = MainWindow()
        _log_error("MainWindow created")
        win.show()
        win.raise_()
        win.activateWindow()
        _log_error("Window shown, entering event loop")
        sys.exit(app.exec())
    except Exception as e:
        err = traceback.format_exc()
        _log_error(err)
        try:
            QMessageBox.critical(
                None,
                "Ошибка запуска",
                f"Не удалось запустить приложение.\n\nОшибка: {e}\n\nПодробности записаны в:\n{LOG_FILE}",
            )
        except Exception:
            print(err)
        sys.exit(1)


if __name__ == "__main__":
    main()
