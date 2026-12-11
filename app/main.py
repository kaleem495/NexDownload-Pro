
import os
import sys
import json
import time
import secrets
import shutil
import subprocess
import threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QTableWidget, QTableWidgetItem, QFileDialog,
    QMessageBox, QComboBox, QProgressBar, QHeaderView
)

from rpc import Aria2RPC


APP_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "NexDownloadPro"
APP_DIR.mkdir(parents=True, exist_ok=True)

CONFIG = APP_DIR / "config.json"

DEFAULT_CONFIG = {
    "download_dir": str(Path.home() / "Downloads" / "NexDownload"),
    "theme": "dark",
    "rpc_secret": secrets.token_hex(24)
}

if CONFIG.exists():
    try:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        DEFAULT_CONFIG.update(cfg)
    except Exception:
        cfg = DEFAULT_CONFIG
else:
    CONFIG.write_text(json.dumps(DEFAULT_CONFIG, indent=2), encoding="utf-8")
    cfg = DEFAULT_CONFIG

cfg = DEFAULT_CONFIG
Path(cfg["download_dir"]).mkdir(parents=True, exist_ok=True)


def aria_path():
    """Locate bundled aria2 executable."""
    bundle_dir = Path(
        getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)
    )

    candidates = [
        bundle_dir / "aria-runtime" / "aria2c.exe",
        Path(__file__).resolve().parent / "aria-runtime" / "aria2c.exe",
    ]

    for candidate in candidates:
        if candidate.is_file():
            return str(candidate.resolve())

    return shutil.which("aria2c.exe") or shutil.which("aria2c")


class LocalAPIHandler(BaseHTTPRequestHandler):

    def do_POST(self):
        if self.path != "/download":
            self.send_error(404)
            return

        token = self.headers.get("X-NexDownload-Token", "")

        if not secrets.compare_digest(token, cfg["rpc_secret"]):
            self.send_error(403)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(
                self.rfile.read(length).decode("utf-8")
            )

            url = payload.get("url", "")

            if not isinstance(url, str) or not url.startswith(
                ("http://", "https://")
            ):
                raise ValueError("Only HTTP and HTTPS URLs are supported.")

            self.server.enqueue(url)

            self.send_response(202)
            self.end_headers()
            self.wfile.write(b'{"accepted":true}')

        except Exception as exc:
            self.send_error(400, str(exc))

    def log_message(self, *args):
        pass


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("NexDownload Pro")
        self.resize(1120, 720)

        self.rpc = Aria2RPC(secret=cfg["rpc_secret"])
        self.process = None
        self.engine_log = None
        self.api = None

        self.dark = cfg.get("theme", "dark") == "dark"

        self.build_ui()
        self.start_engine()
        self.start_local_api()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1000)

        self.apply_theme()

    def build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)

        layout = QVBoxLayout(root)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(14)

        top = QHBoxLayout()

        title = QLabel("NexDownload Pro")
        title.setObjectName("title")

        subtitle = QLabel("Fast, organized downloads")

        top.addWidget(title)
        top.addWidget(subtitle)
        top.addStretch()

        self.theme_btn = QPushButton("Switch Theme")
        self.theme_btn.clicked.connect(self.toggle_theme)

        self.token_btn = QPushButton("Copy Extension Token")
        self.token_btn.clicked.connect(self.copy_extension_token)

        top.addWidget(self.token_btn)
        top.addWidget(self.theme_btn)
        layout.addLayout(top)

        entry = QHBoxLayout()

        self.url = QLineEdit()
        self.url.setPlaceholderText(
            "Paste a direct HTTP/HTTPS download URL…"
        )

        self.add_btn = QPushButton("＋  Add Download")
        self.add_btn.clicked.connect(self.add_download)

        entry.addWidget(self.url, 1)
        entry.addWidget(self.add_btn)
        layout.addLayout(entry)

        controls = QHBoxLayout()

        self.folder_label = QLabel("Save to: " + cfg["download_dir"])

        folder_btn = QPushButton("Choose Folder")
        folder_btn.clicked.connect(self.choose_folder)

        self.connections = QComboBox()
        self.connections.addItems(["4", "8", "16", "32"])
        self.connections.setCurrentText("8")

        controls.addWidget(self.folder_label, 1)
        controls.addWidget(QLabel("Connections:"))
        controls.addWidget(self.connections)
        controls.addWidget(folder_btn)

        layout.addLayout(controls)

        stats = QHBoxLayout()

        self.speed_label = QLabel("0 B/s")
        self.active_label = QLabel("0 active downloads")

        stats.addWidget(QLabel("CURRENT SPEED"))
        stats.addWidget(self.speed_label)
        stats.addSpacing(24)
        stats.addWidget(self.active_label)
        stats.addStretch()

        layout.addLayout(stats)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["File", "Status", "Progress", "Speed", "Size"]
        )

        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.Stretch
        )

        for col in (1, 2, 3, 4):
            self.table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.ResizeToContents
            )

        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)

        layout.addWidget(self.table, 1)

        bottom = QHBoxLayout()

        self.pause_btn = QPushButton("Pause Selected")
        self.pause_btn.clicked.connect(self.pause_selected)

        self.resume_btn = QPushButton("Resume Selected")
        self.resume_btn.clicked.connect(self.resume_selected)

        self.remove_btn = QPushButton("Remove Selected")
        self.remove_btn.clicked.connect(self.remove_selected)

        bottom.addWidget(self.pause_btn)
        bottom.addWidget(self.resume_btn)
        bottom.addWidget(self.remove_btn)
        bottom.addStretch()

        self.status_label = QLabel("Starting download engine…")
        bottom.addWidget(self.status_label)

        layout.addLayout(bottom)

        help_text = QLabel(
            "Chrome: load the extension folder at chrome://extensions, "
            "then paste the copied token in its popup. Keep this app running."
        )

        help_text.setWordWrap(True)
        help_text.setStyleSheet("color:#8fa5c2;font-size:9pt")

        layout.addWidget(help_text)

        self.gid_rows = {}
        self.table.itemSelectionChanged.connect(self.update_controls)

    def start_engine(self):
        exe = aria_path()

        if not exe:
            self.status_label.setText(
                "aria2c.exe is missing from the application bundle."
            )
            return

        exe_path = Path(exe).resolve()
        runtime_dir = exe_path.parent

        args = [
            str(exe_path),
            "--enable-rpc=true",
            "--rpc-listen-all=false",
            "--rpc-listen-port=6800",
            "--rpc-secret=" + cfg["rpc_secret"],
            "--continue=true",
            "--allow-overwrite=false",
            "--auto-file-renaming=true",
            "--max-concurrent-downloads=5",
            "--max-connection-per-server=8",
            "--split=8",
            "--min-split-size=1M",
            "--file-allocation=none",
            "--summary-interval=0",
            "--console-log-level=notice",
            "--dir=" + cfg["download_dir"]
        ]

        child_env = os.environ.copy()
        child_env["PATH"] = (
            str(runtime_dir) + os.pathsep + child_env.get("PATH", "")
        )

        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        log_path = APP_DIR / "aria2-engine.log"

        try:
            self.engine_log = open(
                log_path,
                "a",
                encoding="utf-8",
                errors="replace"
            )

            self.engine_log.write(
                "\n--- NexDownload Pro engine start ---\n"
            )
            self.engine_log.flush()

            self.process = subprocess.Popen(
                args,
                cwd=str(runtime_dir),
                env=child_env,
                stdout=self.engine_log,
                stderr=subprocess.STDOUT,
                creationflags=creationflags
            )

        except Exception as exc:
            self.status_label.setText(
                f"Could not start aria2: {exc}"
            )
            return

        for _ in range(40):
            if self.process.poll() is not None:
                self.status_label.setText(
                    f"aria2 stopped (exit {self.process.returncode}). "
                    f"Log: {log_path}"
                )
                return

            try:
                self.rpc.call("aria2.getVersion")
                self.status_label.setText(
                    "Download engine connected"
                )
                return

            except Exception:
                time.sleep(0.25)

        self.status_label.setText(
            f"aria2 started but RPC did not respond. Log: {log_path}"
        )

    def start_local_api(self):
        try:
            server = ThreadedHTTPServer(
                ("127.0.0.1", 8765),
                LocalAPIHandler
            )

            server.enqueue = lambda url: self.rpc.add_uri(
                url,
                cfg["download_dir"],
                connections=8
            )

            self.api = server

            threading.Thread(
                target=server.serve_forever,
                daemon=True
            ).start()

        except OSError:
            self.status_label.setText(
                "Local browser bridge port 8765 is unavailable."
            )

    def add_download(self):
        url = self.url.text().strip()

        if not url.startswith(("http://", "https://")):
            QMessageBox.warning(
                self,
                "Invalid URL",
                "Enter a direct HTTP or HTTPS download URL."
            )
            return

        try:
            self.rpc.add_uri(
                url,
                cfg["download_dir"],
                connections=int(self.connections.currentText())
            )

            self.url.clear()
            self.status_label.setText("Download added")
            self.refresh()

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Download engine error",
                str(exc)
            )

    def copy_extension_token(self):
        QApplication.clipboard().setText(cfg["rpc_secret"])
        self.status_label.setText(
            "Extension token copied. Paste it into the Chrome extension popup."
        )

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "Choose download folder",
            cfg["download_dir"]
        )

        if folder:
            cfg["download_dir"] = folder
            Path(folder).mkdir(parents=True, exist_ok=True)

            CONFIG.write_text(
                json.dumps(cfg, indent=2),
                encoding="utf-8"
            )

            self.folder_label.setText("Save to: " + folder)
            self.status_label.setText(
                "Folder changed. New downloads will use this folder."
            )

    def all_downloads(self):
        result = []

        for method in (
            self.rpc.active,
            self.rpc.waiting,
            self.rpc.stopped
        ):
            try:
                result.extend(method())
            except Exception:
                pass

        seen = set()
        out = []

        for item in result:
            if item["gid"] not in seen:
                seen.add(item["gid"])
                out.append(item)

        return out

    def refresh(self):
        if not self.process or self.process.poll() is not None:
            self.status_label.setText(
                "Download engine is not running. Check aria2-engine.log."
            )
            return

        try:
            items = self.all_downloads()
            self.table.setRowCount(len(items))

            for row, item in enumerate(items):
                files = item.get("files", [])

                name = (
                    Path(files[0].get("path", "Download")).name
                    if files else "Download"
                )

                total = int(item.get("totalLength") or 0)
                done = int(item.get("completedLength") or 0)
                speed = int(item.get("downloadSpeed") or 0)

                pct = int(done * 100 / total) if total else 0

                values = [
                    name,
                    item.get("status", ""),
                    f"{pct}%",
                    self.fmt(speed),
                    self.fmt(total)
                ]

                for col, value in enumerate(values):
                    cell = QTableWidgetItem(value)
                    cell.setData(Qt.UserRole, item["gid"])
                    self.table.setItem(row, col, cell)

                bar = QProgressBar()
                bar.setRange(0, 100)
                bar.setValue(pct)
                bar.setFormat(f"{pct}%")

                self.table.setCellWidget(row, 2, bar)

            try:
                stat = self.rpc.global_stat()

                self.speed_label.setText(
                    self.fmt(int(stat.get("downloadSpeed", 0))) + "/s"
                )

                self.active_label.setText(
                    stat.get("numActive", "0") + " active downloads"
                )

            except Exception:
                pass

        except Exception:
            self.status_label.setText("Updating downloads…")

    @staticmethod
    def fmt(n):
        n = float(n)

        for unit in ("B", "KB", "MB", "GB", "TB"):
            if n < 1024:
                return f"{n:.1f} {unit}"
            n /= 1024

        return f"{n:.1f} PB"

    def selected_gid(self):
        row = self.table.currentRow()

        if row < 0:
            return None

        item = self.table.item(row, 0)
        return item.data(Qt.UserRole) if item else None

    def pause_selected(self):
        gid = self.selected_gid()

        if gid:
            try:
                self.rpc.pause(gid)
                self.refresh()
            except Exception as exc:
                QMessageBox.warning(self, "Pause failed", str(exc))

    def resume_selected(self):
        gid = self.selected_gid()

        if gid:
            try:
                self.rpc.resume(gid)
                self.refresh()
            except Exception as exc:
                QMessageBox.warning(self, "Resume failed", str(exc))

    def remove_selected(self):
        gid = self.selected_gid()

        if gid:
            try:
                self.rpc.remove(gid)
            except Exception:
                try:
                    self.rpc.remove_result(gid)
                except Exception as exc:
                    QMessageBox.warning(
                        self,
                        "Remove failed",
                        str(exc)
                    )

            self.refresh()

    def update_controls(self):
        pass

    def toggle_theme(self):
        self.dark = not self.dark
        cfg["theme"] = "dark" if self.dark else "light"

        CONFIG.write_text(
            json.dumps(cfg, indent=2),
            encoding="utf-8"
        )

        self.apply_theme()

    def apply_theme(self):
        if self.dark:
            self.setStyleSheet("""
            QMainWindow,QWidget {
                background:#101827;
                color:#e8eef8;
                font-family:Segoe UI;
                font-size:10pt
            }
            QLabel#title {
                font-size:24pt;
                font-weight:700;
                color:#ffffff
            }
            QLineEdit,QComboBox,QTableWidget {
                background:#182438;
                border:1px solid #2b3c55;
                border-radius:8px;
                padding:9px;
                color:#f4f7fb
            }
            QHeaderView::section {
                background:#22334c;
                color:#dbe7f8;
                padding:9px;
                border:0
            }
            QPushButton {
                background:#2563eb;
                color:white;
                border:0;
                border-radius:8px;
                padding:10px 14px;
                font-weight:600
            }
            QPushButton:hover {
                background:#1d4ed8
            }
            QProgressBar {
                background:#26364d;
                border:0;
                border-radius:5px;
                text-align:center;
                color:white
            }
            QProgressBar::chunk {
                background:#3b82f6;
                border-radius:5px
            }
            """)
        else:
            self.setStyleSheet("""
            QMainWindow,QWidget {
                background:#f4f7fb;
                color:#172033;
                font-family:Segoe UI;
                font-size:10pt
            }
            QLabel#title {
                font-size:24pt;
                font-weight:700;
                color:#10213c
            }
            QLineEdit,QComboBox,QTableWidget {
                background:white;
                border:1px solid #d6dfeb;
                border-radius:8px;
                padding:9px;
                color:#172033
            }
            QHeaderView::section {
                background:#e8eef7;
                color:#20334f;
                padding:9px;
                border:0
            }
            QPushButton {
                background:#2563eb;
                color:white;
                border:0;
                border-radius:8px;
                padding:10px 14px;
                font-weight:600
            }
            QPushButton:hover {
                background:#1d4ed8
            }
            QProgressBar {
                background:#e1e9f3;
                border:0;
                border-radius:5px;
                text-align:center;
                color:#172033
            }
            QProgressBar::chunk {
                background:#3b82f6;
                border-radius:5px
            }
            """)

    def closeEvent(self, event):
        if self.api:
            self.api.shutdown()
            self.api.server_close()

        if self.process and self.process.poll() is None:
            self.process.terminate()

            try:
                self.process.wait(timeout=3)
            except Exception:
                self.process.kill()

        if self.engine_log:
            try:
                self.engine_log.flush()
                self.engine_log.close()
            except Exception:
                pass

        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("NexDownload Pro")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())
