"""
Сборка desktop-приложения «Мониторинг конкурентов» (PyQt6 + PyInstaller).
Запуск: python build.py
Требуется: pip install -r requirements-desktop.txt
"""
import os
import subprocess
import sys
from pathlib import Path

# Корень проекта
ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)


def check_imports():
    try:
        import PyQt6.QtWebEngineWidgets  # noqa: F401
        import PyInstaller  # noqa: F401
    except ImportError as e:
        print("Установите зависимости для сборки:")
        print("  pip install -r requirements-desktop.txt")
        print("Ошибка:", e)
        sys.exit(1)

SEP = ";" if os.name == "nt" else ":"
ENTRY = "desktop_app.py"
APP_NAME = "CompetitorMonitor"


def run(*args: str) -> None:
    cmd = [sys.executable, "-m", "PyInstaller", *args]
    subprocess.run(cmd, check=True, cwd=ROOT)


def main() -> None:
    check_imports()
    frontend = ROOT / "frontend"
    if not frontend.exists():
        print("Папка frontend/ не найдена.")
        sys.exit(1)

    add_data = f"frontend{SEP}frontend"

    # По умолчанию — с консолью, чтобы видеть ошибки. Для релиза без консоли: python build.py --windowed
    use_console = "--windowed" not in sys.argv
    window_flag = "--console" if use_console else "--windowed"

    run(
        "--noconfirm",
        "--onefile",
        window_flag,
        f"--name={APP_NAME}",
        f"--add-data={add_data}",
        "--hidden-import=uvicorn.logging",
        "--hidden-import=uvicorn.loops",
        "--hidden-import=uvicorn.loops.auto",
        "--hidden-import=uvicorn.protocols",
        "--hidden-import=uvicorn.protocols.http",
        "--hidden-import=uvicorn.protocols.http.auto",
        "--hidden-import=uvicorn.protocols.websockets",
        "--hidden-import=uvicorn.protocols.websockets.auto",
        "--hidden-import=uvicorn.lifespan",
        "--hidden-import=uvicorn.lifespan.on",
        "--collect-submodules=backend",
        "--collect-submodules=starlette",
        "--collect-submodules=fastapi",
        "--collect-submodules=pydantic",
        "--collect-submodules=pydantic_core",
        "--hidden-import=pydantic_settings",
        "--collect-submodules=httpx",
        "--collect-submodules=httpcore",
        "--collect-submodules=anyio",
        "--collect-submodules=sniffio",
        "--collect-submodules=multidict",
        "--collect-submodules=idna",
        "--collect-submodules=openai",
        "--collect-submodules=bs4",
        "--collect-submodules=selenium",
        "--collect-submodules=webdriver_manager",
        "--collect-all=PyQt6.QtWebEngineCore",
        ENTRY,
    )

    print()
    print("Сборка завершена.")
    print(f"Исполняемый файл: dist{os.sep}{APP_NAME}.exe" if os.name == "nt" else f"Исполняемый файл: dist/{APP_NAME}")
    if use_console:
        print("Сборка с консолью: при запуске exe откроется окно с логом ошибок.")
        print("Для сборки без консоли: python build.py --windowed")
    print("При сбое запуска проверьте competitor_monitor_log.txt рядом с exe.")


if __name__ == "__main__":
    main()
