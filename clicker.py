import sys
import time
import ctypes
import threading
from PyQt5 import QtCore, QtWidgets
import keyboard
import pyautogui


class AutoClickerUI(QtWidgets.QMainWindow):
    # сигналы
    start_signal = QtCore.pyqtSignal()
    stop_signal = QtCore.pyqtSignal()

    start_signall = QtCore.pyqtSignal()
    stop_signall = QtCore.pyqtSignal()

    toggle_button_signal = QtCore.pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("AutoClicker Pro")
        self.resize(320, 300)

        self.toggle_button_signal.connect(self.toggle_mouse_button)

        cw = QtWidgets.QWidget(self)
        self.setCentralWidget(cw)
        layout = QtWidgets.QVBoxLayout(cw)

        lbl = QtWidgets.QLabel("Настройки", self)
        lbl.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(lbl)

        row = QtWidgets.QHBoxLayout()
        self.delay_edit = QtWidgets.QLineEdit(self)
        self.delay_edit.setPlaceholderText("Задержка (например 0.5)")
        row.addWidget(self.delay_edit)

        self.chk_delay = QtWidgets.QCheckBox("Использовать задержку", self)
        self.chk_delay.setChecked(True)
        row.addWidget(self.chk_delay)
        layout.addLayout(row)

        self.chk_left = QtWidgets.QCheckBox("Левая кнопка", self)
        self.chk_left.setChecked(True)
        layout.addWidget(self.chk_left)

        self.combo = QtWidgets.QComboBox(self)
        self.combo.addItems(["Простой клик", "Двойной клик"])
        layout.addWidget(self.combo)

        # кнопка автокликера
        self.btn_clicker = QtWidgets.QPushButton("Включить кликер", self)
        self.btn_clicker.setStyleSheet("font-size:18px; background-color:green; color:white")
        layout.addWidget(self.btn_clicker)

        # кнопка бриджинга (ОДНА)
        self.btn_bridge = QtWidgets.QPushButton("Бриджинг", self)
        self.btn_bridge.setStyleSheet("font-size:18px; background-color:orange; color:white")
        layout.addWidget(self.btn_bridge)

        self.status = QtWidgets.QLabel("Остановлен", self)
        self.status.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(self.status)

        # таймер кликов
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self._perform_click)

        self.timer2 = QtCore.QTimer(self)
        self.timer2.timeout.connect(self._perform_click)

        self._running = False
        self.bridge_running = False

        self.btn_clicker.clicked.connect(self.toggle_clicks)
        self.btn_bridge.clicked.connect(self.toggle_bridging)

        # сигналы
        self.start_signal.connect(self.start_clicks)
        self.stop_signal.connect(self.stop_clicks)

        self.start_signall.connect(self.start_bridging)
        self.stop_signall.connect(self.stop_bridging)

        pressed = set()

        IGNORED_KEYS = {'s'}  # те, которые игнорируем

        def on_key(event):
            name = event.name

            if event.event_type == 'down':
                pressed.add(name)
            else:
                pressed.discard(name)

            clean = pressed - IGNORED_KEYS

            # Ctrl + H → стоп бридж
            if {'ctrl', 'h'} <= clean:
                self.stop_signall.emit()

            # Ctrl + X → переключение ЛКМ / ПКМ
            if {'ctrl', 'x'} <= clean:
                self.toggle_button_signal.emit()

        keyboard.add_hotkey('ctrl+m', lambda: self.start_signal.emit())
        keyboard.add_hotkey('ctrl+g', lambda: self.stop_signal.emit())
        keyboard.add_hotkey('ctrl+b', lambda: self.start_signall.emit())
        keyboard.hook(on_key)

    # ===== КЛИК =====
    def system_click(self, button='left', double=False):
        if button == 'left':
            down, up = 2, 4
        else:
            down, up = 8, 16

        for _ in range(2 if double else 1):
            ctypes.windll.user32.mouse_event(down, 0, 0, 0, 0)
            ctypes.windll.user32.mouse_event(up, 0, 0, 0, 0)
            if double:
                time.sleep(0.05)

    def toggle_clicks(self):
        if not self._running:
            self.start_clicks()
        else:
            self.stop_clicks()

    def start_clicks(self):
        if self._running:
            return

        delay = 0.0
        if self.chk_delay.isChecked():
            try:
                delay = float(self.delay_edit.text())
            except:
                QtWidgets.QMessageBox.warning(self, "Ошибка", "Неверная задержка")
                return

        interval = 1 if not self.chk_delay.isChecked() else int(delay * 1000)
        self.timer.start(interval)
        self._running = True

        self.btn_clicker.setText("Отключить кликер")
        self.btn_clicker.setStyleSheet("background-color:red; color:white")
        self.status.setText("Кликер запущен")

    def stop_clicks(self):
        self.timer.stop()
        self._running = False

        self.btn_clicker.setText("Включить кликер")
        self.btn_clicker.setStyleSheet("background-color:green; color:white")
        self.status.setText("Кликер остановлен")

    def _perform_click(self):
        button = 'left' if self.chk_left.isChecked() else 'right'
        double = self.combo.currentText() == "Двойной клик"
        self.system_click(button, double)

    # ===== БРИДЖИНГ =====
    def toggle_bridging(self):
        if not self.bridge_running:
            self.start_bridging()
        else:
            self.stop_bridging()

    def start_bridging(self):
        if self.bridge_running:
            return

        self.bridge_running = True
        self.btn_bridge.setText("Стоп бриджинг")
        self.btn_bridge.setStyleSheet("background-color:red; color:white")
        self.status.setText("Бриджинг запущен")

        self.bridge_thread = threading.Thread(
            target=self.bridge_loop,
            daemon=True
        )
        self.bridge_thread.start()

    def bridge_loop(self):
        pyautogui.keyDown('s')

        last_s_toggle = time.time()  # время последнего "пережатия S"sdasdadaad
        
        while self.bridge_running:
            now = time.time()
            # раз в 1 секунду пережимаем S
            if now - last_s_toggle >= 0.4:
                pyautogui.keyUp('s')
                time.sleep(0.1)
                pyautogui.keyDown('s')
                last_s_toggle = now
            pyautogui.keyDown('d')
            time.sleep(0.04)
            pyautogui.keyUp('d')
            time.sleep(0.04)
        pyautogui.keyUp('s')

    def stop_bridging(self):
        print("2")
        self.timer2.stop()
        self.bridge_running = False
        self.btn_bridge.setText("Бриджинг")
        self.btn_bridge.setStyleSheet("background-color:orange; color:white")
        self.status.setText("Бриджинг остановлен")

    def toggle_mouse_button(self):
        if self.chk_left.isChecked():
            self.chk_left.setChecked(False)
            self.status.setText("Кнопка: ПРАВАЯ")
        else:
            self.chk_left.setChecked(True)
            self.status.setText("Кнопка: ЛЕВАЯ")


if __name__ == ("__main__"):
    pyautogui.FAILSAFE = True
    app = QtWidgets.QApplication(sys.argv)
    win = AutoClickerUI()
    win.show()
    sys.exit(app.exec_())







