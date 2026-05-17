import os
import re
import time
import queue
import shutil
import subprocess
import threading
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk, ImageOps

# ============================================================
# EBS Camera Sync - Kusursuz Wi-Fi Kararlılık Sürümü
# ============================================================

ADB_PATH = r"C:\adb"
ADB_EXE = os.path.join(ADB_PATH, "adb.exe")
LOCAL_FOLDER_NAME = "ebsresimler"
REMOTE_CAMERA_PATH = "/storage/emulated/0/DCIM/Camera"
CHECK_INTERVAL = 1.5
RECENT_FILE_LIMIT = 25
SUPPORTED_EXTENSIONS = (".jpg", ".jpeg", ".png", ".mp4", ".heic", ".webp")
PREVIEW_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")
ADB_START_TIMEOUT = 25
ADB_KILL_TIMEOUT = 10

os.environ["PATH"] = ADB_PATH + os.pathsep + os.environ.get("PATH", "")


class EbsCameraSyncGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("EBS Camera Sync - Wi-Fi ADB Güncel")
        self.root.geometry("980x610")
        self.root.minsize(900, 560)
        self.root.configure(bg="#121212")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.is_running = False
        self.sync_thread = None
        self.current_device_serial = None
        self.current_preview_image = None
        self.ui_queue = queue.Queue()

        self.bg_dark = "#121212"
        self.bg_panel = "#1a1a1a"
        self.bg_input = "#0d0d0d"
        self.gold_primary = "#d4af37"
        self.gold_light = "#f3e5ab"
        self.text_light = "#e0e0e0"
        self.text_dim = "#888888"
        self.accent_red = "#cf6679"
        self.accent_green = "#7bd88f"

        self.build_ui()
        self.show_placeholder_image()
        self.root.after(80, self.process_ui_queue)
        self.run_thread(self.startup_check)

    # ---------------- UI ----------------
    def build_ui(self):
        self.left_frame = tk.Frame(self.root, bg=self.bg_dark)
        self.left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=15, pady=15)

        self.right_frame = tk.Frame(
            self.root,
            bg=self.bg_panel,
            width=360,
            bd=1,
            relief=tk.SOLID,
            highlightbackground=self.gold_primary,
        )
        self.right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, padx=15, pady=15)
        self.right_frame.pack_propagate(False)

        title = tk.Label(
            self.left_frame,
            text="EBS CAMERA SYNC",
            font=("Segoe UI", 20, "bold"),
            fg=self.gold_primary,
            bg=self.bg_dark,
        )
        title.pack(anchor="w")

        self.status_label = tk.Label(
            self.left_frame,
            text="Durum: Hazırlanıyor...",
            font=("Segoe UI", 10, "bold"),
            fg=self.text_dim,
            bg=self.bg_dark,
        )
        self.status_label.pack(anchor="w", pady=(2, 12))

        btn_frame = tk.Frame(self.left_frame, bg=self.bg_dark)
        btn_frame.pack(fill=tk.X, pady=(0, 12))

        self.btn_usb = self.make_button(
            btn_frame,
            "🔌 USB İLE WI-FI ADB AÇ (tcpip 5555)",
            self.start_usb_wifi_setup,
            fg=self.gold_primary,
        )
        self.btn_usb.pack(fill=tk.X, pady=3)

        self.btn_pair = self.make_button(
            btn_frame,
            "🔐 ANDROID 11+ EŞLEŞTİR (adb pair)",
            self.open_pair_window,
            fg=self.gold_light,
        )
        self.btn_pair.pack(fill=tk.X, pady=3)

        self.btn_manual = self.make_button(
            btn_frame,
            "📶 MANUEL KABLOSUZ BAĞLAN (IP:PORT)",
            self.open_connect_window,
            fg=self.gold_light,
        )
        self.btn_manual.pack(fill=tk.X, pady=3)

        self.btn_stop = self.make_button(
            btn_frame,
            "🛑 TAKİBİ DURDUR",
            self.stop_sync,
            fg=self.accent_red,
        )
        self.btn_stop.config(state=tk.DISABLED)
        self.btn_stop.pack(fill=tk.X, pady=3)

        small_info = tk.Label(
            self.left_frame,
            text="Kayıt klasörü: Masaüstü / ebsresimler  |  Kamera klasörü: DCIM/Camera",
            font=("Segoe UI", 9),
            fg=self.text_dim,
            bg=self.bg_dark,
        )
        small_info.pack(anchor="w", pady=(2, 8))

        log_header = tk.Frame(self.left_frame, bg=self.bg_dark)
        log_header.pack(fill=tk.X, pady=(8, 5))

        tk.Label(
            log_header,
            text="Sistem ve Transfer Logları:",
            font=("Segoe UI", 10, "bold"),
            fg=self.text_dim,
            bg=self.bg_dark,
        ).pack(side=tk.LEFT)

        tk.Button(
            log_header,
            text="🗑️ Temizle",
            font=("Segoe UI", 8, "bold"),
            bg=self.bg_dark,
            fg=self.accent_red,
            bd=0,
            cursor="hand2",
            command=self.clear_logs,
        ).pack(side=tk.RIGHT)

        self.log_text = tk.Text(
            self.left_frame,
            bg=self.bg_input,
            fg=self.text_light,
            font=("Consolas", 10),
            bd=1,
            relief=tk.SOLID,
            highlightbackground="#333333",
            insertbackground="white",
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.tag_config("image_tag", foreground=self.gold_primary)
        self.log_text.tag_config("ok_tag", foreground=self.accent_green)
        self.log_text.tag_config("err_tag", foreground=self.accent_red)

        tk.Label(
            self.right_frame,
            text="📸 ANLIK RESİM ÖNİZLEME",
            font=("Segoe UI", 11, "bold"),
            fg=self.gold_primary,
            bg=self.bg_panel,
        ).pack(pady=10)

        self.image_label = tk.Label(self.right_frame, bg="#151515", bd=1, relief=tk.SOLID)
        self.image_label.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))

    def make_button(self, parent, text, command, fg):
        return tk.Button(
            parent,
            text=text,
            font=("Segoe UI", 10, "bold"),
            bg=self.bg_panel,
            fg=fg,
            activebackground=fg,
            activeforeground=self.bg_dark,
            bd=1,
            relief=tk.SOLID,
            cursor="hand2",
            command=command,
            height=2,
        )

    def ui(self, func, *args, **kwargs):
        self.ui_queue.put((func, args, kwargs))

    def process_ui_queue(self):
        try:
            while True:
                func, args, kwargs = self.ui_queue.get_nowait()
                func(*args, **kwargs)
        except queue.Empty:
            pass
        self.root.after(80, self.process_ui_queue)

    def set_status(self, text, color=None):
        self.status_label.config(text=f"Durum: {text}", fg=color or self.text_dim)

    def log(self, text, kind="system"):
        timestamp = time.strftime("%H:%M:%S")
        if kind == "image":
            prefix = "[📸 RESİM]"
            tag = "image_tag"
        elif kind == "ok":
            prefix = "[✅ OK]"
            tag = "ok_tag"
        elif kind == "error":
            prefix = "[❌ HATA]"
            tag = "err_tag"
        else:
            prefix = "[⚙️ SİSTEM]"
            tag = None

        start = self.log_text.index(tk.END)
        self.log_text.insert(tk.END, f"[{timestamp}] {prefix} {text}\n")
        end = self.log_text.index(tk.END)
        if tag:
            self.log_text.tag_add(tag, start, end)
        self.log_text.see(tk.END)

    def thread_log(self, text, kind="system"):
        self.ui(self.log, text, kind)

    def clear_logs(self):
        self.log_text.delete("1.0", tk.END)
        self.log("Log geçmişi temizlendi.")

    def show_placeholder_image(self):
        img = Image.new("RGB", (320, 450), color="#151515")
        self.update_preview(img)

    def update_preview(self, pil_image):
        img = ImageOps.exif_transpose(pil_image.copy())
        img.thumbnail((330, 470), Image.Resampling.LANCZOS)
        self.current_preview_image = ImageTk.PhotoImage(img)
        self.image_label.config(image=self.current_preview_image)

    def load_and_preview_file(self, file_path):
        try:
            time.sleep(0.25)
            img = Image.open(file_path)
            self.ui(self.update_preview, img)
        except Exception as exc:
            self.thread_log(f"Önizleme yüklenemedi: {exc}", "error")

    def set_busy(self, busy):
        state = tk.DISABLED if busy else tk.NORMAL
        self.btn_usb.config(state=state)
        self.btn_pair.config(state=state)
        self.btn_manual.config(state=state)
        self.btn_stop.config(state=tk.NORMAL if self.is_running else tk.DISABLED)

    # ---------------- Helpers ----------------
    def run_thread(self, target, *args):
        threading.Thread(target=target, args=args, daemon=True).start()

    def get_desktop_path(self):
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.isdir(desktop):
            desktop = os.path.expanduser("~")
        return os.path.join(desktop, LOCAL_FOLDER_NAME)

    def get_adb_exe(self):
        if os.path.exists(ADB_EXE):
            return ADB_EXE
        fallback = shutil.which("adb")
        return fallback if fallback else ADB_EXE

    def adb_cmd(self, args, timeout=12, check_timeout=True):
        exe = self.get_adb_exe()
        try:
            return subprocess.run(
                [exe] + args,
                capture_output=True,
                text=True,
                timeout=timeout,
                encoding="utf-8",
                errors="replace",
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
        except subprocess.TimeoutExpired as exc:
            if check_timeout:
                self.thread_log(f"ADB komutu zaman aşımına uğradı ({timeout} sn): adb {' '.join(args)}", "error")
            raise exc

    def force_kill_adb_processes(self):
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/IM", "adb.exe"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )

    def restart_adb_server(self):
        try:
            self.adb_cmd(["kill-server"], timeout=ADB_KILL_TIMEOUT, check_timeout=False)
        except subprocess.TimeoutExpired:
            self.thread_log("adb kill-server takıldı; adb.exe işlemleri zorla kapatılıyor.", "error")
            self.force_kill_adb_processes()
        time.sleep(1)

        try:
            res = self.adb_cmd(["start-server"], timeout=ADB_START_TIMEOUT, check_timeout=False)
            msg = ((res.stdout or "") + " " + (res.stderr or "")).strip()
            if msg:
                self.thread_log(msg)
            return True
        except subprocess.TimeoutExpired:
            self.thread_log("adb start-server yine zaman aşımına uğradı; adb.exe işlemleri temizlenip son kez deneniyor.", "error")
            self.force_kill_adb_processes()
            time.sleep(1.5)
            res = self.adb_cmd(["start-server"], timeout=ADB_START_TIMEOUT, check_timeout=False)
            msg = ((res.stdout or "") + " " + (res.stderr or "")).strip()
            if msg:
                self.thread_log(msg)
            return res.returncode == 0

    def startup_check(self):
        self.thread_log("ADB kontrol ediliyor...")
        try:
            res = self.adb_cmd(["version"], timeout=10)
            if res.returncode == 0:
                first_line = res.stdout.splitlines()[0] if res.stdout else "ADB bulundu"
                self.thread_log(first_line, "ok")
                self.ui(self.set_status, "ADB hazır", self.accent_green)
            else:
                self.thread_log(res.stderr.strip() or "ADB çalıştırılamadı.", "error")
                self.ui(self.set_status, "ADB hatası", self.accent_red)
        except Exception as exc:
            self.thread_log(f"ADB bulunamadı: {exc}", "error")
            self.ui(self.set_status, "C:\\adb\\adb.exe kontrol et", self.accent_red)

    def parse_adb_devices(self):
        try:
            res = self.adb_cmd(["devices"], timeout=8)
            devices = []
            for line in res.stdout.splitlines()[1:]:
                line = line.strip()
                if not line:
                    continue
                parts = line.split()
                if len(parts) >= 2:
                    devices.append((parts[0], parts[1]))
            return devices
        except Exception:
            return []

    def get_usb_device_serial(self):
        devices = self.parse_adb_devices()
        usb_devices = [(s, st) for s, st in devices if ":" not in s and st == "device"]
        unauthorized = [(s, st) for s, st in devices if st == "unauthorized"]

        if unauthorized:
            self.thread_log("Telefonda USB hata ayıklama izni bekliyor. Ekrandaki RSA iznini onaylayın.", "error")
            return None
        if not usb_devices:
            self.thread_log("USB ile bağlı yetkili cihaz bulunamadı.", "error")
            return None
        return usb_devices[0][0]

    def get_phone_ip(self, serial):
        commands = [
            ["-s", serial, "shell", "ip", "route", "get", "1.1.1.1"],
            ["-s", serial, "shell", "ip", "addr", "show", "wlan0"],
        ]
        for cmd in commands:
            try:
                res = self.adb_cmd(cmd, timeout=8)
                text = (res.stdout or "") + "\n" + (res.stderr or "")
                src_match = re.search(r"\bsrc\s+(\d+\.\d+\.\d+\.\d+)", text)
                if src_match:
                    return src_match.group(1)
                inet_match = re.search(r"\binet\s+(\d+\.\d+\.\d+\.\d+)", text)
                if inet_match:
                    return inet_match.group(1)
            except Exception:
                continue
        return None

    # ---------------- Connection flows ----------------
    def start_usb_wifi_setup(self):
        if self.is_running:
            return
        self.set_busy(True)
        self.set_status("USB ile Wi-Fi ADB hazırlanıyor...")
        self.run_thread(self.usb_wifi_setup_logic)

    def usb_wifi_setup_logic(self):
        self.thread_log("USB yöntemi başlatıldı. Telefon kabloyla bağlı olmalı.")
        try:
            if not self.restart_adb_server():
                self.thread_log("ADB server başlatılamadı. C:\\adb klasörünü ve adb.exe izinlerini kontrol edin.", "error")
                self.ui(self.set_busy, False)
                return
            time.sleep(1.0)

            serial = self.get_usb_device_serial()
            if not serial:
                self.ui(self.set_busy, False)
                return

            self.thread_log(f"USB cihaz bulundu: {serial}", "ok")
            phone_ip = self.get_phone_ip(serial)
            if not phone_ip:
                self.thread_log("Telefon IP adresi alınamadı. Telefon ve PC aynı Wi-Fi ağında mı?", "error")
                self.ui(self.set_busy, False)
                return

            self.thread_log(f"Telefon Wi-Fi IP: {phone_ip}", "ok")
            self.thread_log("ADB TCP/IP portu açılıyor: 5555")
            tcpip_res = self.adb_cmd(["-s", serial, "tcpip", "5555"], timeout=10)
            self.thread_log((tcpip_res.stdout or tcpip_res.stderr).strip())
            time.sleep(1.5)

            self.connect_and_start_loop(f"{phone_ip}:5555")
        except Exception as exc:
            self.thread_log(f"USB Wi-Fi kurulum hatası: {exc}", "error")
            self.ui(self.set_busy, False)

    def open_pair_window(self):
        win = tk.Toplevel(self.root)
        win.title("Android 11+ Kablosuz Eşleştirme")
        win.geometry("470x260")
        win.configure(bg=self.bg_panel)
        win.resizable(False, False)

        tk.Label(
            win,
            text="Telefonda: Geliştirici seçenekleri > Kablosuz hata ayıklama > Cihazı eşleştir",
            fg=self.text_light,
            bg=self.bg_panel,
            font=("Segoe UI", 9, "bold"),
            wraplength=430,
            justify="left",
        ).pack(anchor="w", padx=15, pady=(15, 8))

        tk.Label(win, text="Eşleştirme adresi IP:PORT", fg=self.text_dim, bg=self.bg_panel).pack(anchor="w", padx=15)
        pair_addr = tk.Entry(win, width=42, font=("Consolas", 11))
        pair_addr.insert(0, "192.168.1.55:37123")
        pair_addr.pack(anchor="w", padx=15, pady=(3, 8))

        tk.Label(win, text="Eşleştirme kodu", fg=self.text_dim, bg=self.bg_panel).pack(anchor="w", padx=15)
        pair_code = tk.Entry(win, width=18, font=("Consolas", 11))
        pair_code.pack(anchor="w", padx=15, pady=(3, 8))

        tk.Label(win, text="Normal bağlantı adresi IP:PORT", fg=self.text_dim, bg=self.bg_panel).pack(anchor="w", padx=15)
        connect_addr = tk.Entry(win, width=42, font=("Consolas", 11))
        connect_addr.insert(0, "192.168.1.55:40123")
        connect_addr.pack(anchor="w", padx=15, pady=(3, 10))

        def submit():
            p_addr = pair_addr.get().strip()
            p_code = pair_code.get().strip()
            c_addr = connect_addr.get().strip()
            win.destroy()
            if p_addr and p_code and c_addr:
                self.set_busy(True)
                self.run_thread(self.pair_and_connect_logic, p_addr, p_code, c_addr)
            else:
                messagebox.showwarning("Eksik Bilgi", "IP:PORT ve eşleştirme kodunu doldurun.")

        tk.Button(
            win,
            text="Eşleştir ve Bağlan",
            bg=self.gold_primary,
            fg=self.bg_dark,
            font=("Segoe UI", 9, "bold"),
            command=submit,
            width=22,
        ).pack(pady=5)

    def pair_and_connect_logic(self, pair_addr, pair_code, connect_addr):
        try:
            self.thread_log(f"adb pair başlatıldı: {pair_addr}")
            proc = subprocess.Popen(
                [self.get_adb_exe(), "pair", pair_addr],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            stdout, stderr = proc.communicate(input=pair_code + "\n", timeout=15)
            out = (stdout + stderr).strip()
            self.thread_log(out or "adb pair tamamlandı.")

            if "successfully paired" not in out.lower():
                self.thread_log("Eşleştirme başarısız görünüyor. Kod veya eşleştirme portu yanlış olabilir.", "error")
                self.ui(self.set_busy, False)
                return

            self.connect_and_start_loop(connect_addr)
        except Exception as exc:
            self.thread_log(f"adb pair hatası: {exc}", "error")
            self.ui(self.set_busy, False)

    def open_connect_window(self):
        win = tk.Toplevel(self.root)
        win.title("Kablosuz Doğrudan Bağlantı")
        win.geometry("390x150")
        win.configure(bg=self.bg_panel)
        win.resizable(False, False)

        tk.Label(
            win,
            text="Telefon bağlantı adresi IP:PORT",
            fg=self.text_light,
            bg=self.bg_panel,
            font=("Segoe UI", 9, "bold"),
        ).pack(pady=(14, 5))

        entry = tk.Entry(win, width=34, font=("Consolas", 11))
        entry.insert(0, "192.168.2.150:5555")
        entry.pack(pady=5)

        def submit():
            target = entry.get().strip()
            win.destroy()
            if target:
                self.set_busy(True)
                self.run_thread(self.connect_and_start_loop, target)

        tk.Button(
            win,
            text="Bağlan",
            bg=self.gold_primary,
            fg=self.bg_dark,
            font=("Segoe UI", 9, "bold"),
            command=submit,
            width=15,
        ).pack(pady=10)

    def connect_and_start_loop(self, target):
        self.thread_log(f"Kablosuz bağlantı deneniyor: {target}")
        self.adb_cmd(["disconnect", target], timeout=6)
        time.sleep(0.4)

        connected = False
        last_output = ""
        for i in range(1, 4):
            self.thread_log(f"Bağlantı denemesi {i}/3...")
            try:
                res = self.adb_cmd(["connect", target], timeout=10)
                last_output = ((res.stdout or "") + " " + (res.stderr or "")).strip()
                self.thread_log(last_output)
                low = last_output.lower()
                if "connected" in low or "already connected" in low:
                    connected = True
                    break
            except Exception:
                pass
            time.sleep(1)

        if not connected:
            self.thread_log("Kablosuz bağlantı kurulamadı.", "error")
            self.ui(self.set_status, "Bağlantı başarısız", self.accent_red)
            self.ui(messagebox.showerror, "Bağlantı Hatası", f"ADB bağlanamadı:\n{last_output}")
            self.ui(self.set_busy, False)
            return

        self.current_device_serial = target
        self.is_running = True
        self.ui(self.set_status, f"Bağlandı: {target}", self.accent_green)
        self.ui(self.set_busy, False)
        self.ui(lambda: self.btn_stop.config(state=tk.NORMAL))
        self.thread_log("Kablosuz ADB bağlantısı başarılı.", "ok")

        self.sync_thread = threading.Thread(target=self.sync_loop_logic, args=(target,), daemon=True)
        self.sync_thread.start()

    # ---------------- Sync ----------------
    def get_remote_files(self, serial):
        try:
            cmd = ["-s", serial, "shell", f"ls -1t '{REMOTE_CAMERA_PATH}' 2>/dev/null"]
            res = self.adb_cmd(cmd, timeout=8, check_timeout=False)
            if res.returncode != 0 and not res.stdout:
                return []

            files = []
            for line in res.stdout.splitlines():
                name = line.strip().strip("\r")
                if not name or name.startswith(".") or name.lower() == "cache":
                    continue
                if name.lower().endswith(SUPPORTED_EXTENSIONS):
                    files.append(name)
                if len(files) >= RECENT_FILE_LIMIT:
                    break
            return files
        except Exception:
            return []

    def pull_file(self, serial, file_name, target_dir):
        remote = f"{REMOTE_CAMERA_PATH.rstrip('/')}/{file_name}"
        local = os.path.join(target_dir, file_name)

        base, ext = os.path.splitext(local)
        counter = 1
        final_local = local
        while os.path.exists(final_local):
            final_local = f"{base}_{counter}{ext}"
            counter += 1

        try:
            res = self.adb_cmd(["-s", serial, "pull", remote, final_local], timeout=30)
            out = ((res.stdout or "") + "\n" + (res.stderr or "")).strip()
            if res.returncode != 0:
                return None, out
            if os.path.exists(final_local) and os.path.getsize(final_local) > 0:
                return final_local, out
        except Exception as e:
            return None, str(e)
        return None, "Dosya indirildi görünmüyor."

    def reconnect(self, serial):
        """Hard-Reset Destekli Güvenli Bağlantı Onarıcısı."""
        self.thread_log(f"[🔄 HARD-RESET] ADB Sunucusu temizlenip tünel tazeleniyor: {serial}", "error")
        
        # 1. Kilitlenen eski server yapılarını Windows'tan kazı
        self.restart_adb_server()
        time.sleep(1.0)
        
        # 2. Havadan IP adresine tertemiz sıfır bir hat aç
        try:
            res = self.adb_cmd(["connect", serial], timeout=10)
            text = ((res.stdout or "") + " " + (res.stderr or "")).lower()
            return "connected" in text or "already connected" in text
        except Exception:
            return False

    def sync_loop_logic(self, serial):
        target_dir = self.get_desktop_path()
        os.makedirs(target_dir, exist_ok=True)
        self.thread_log(f"Kayıt klasörü hazır: {target_dir}", "ok")

        known_files = set(self.get_remote_files(serial))
        self.thread_log("Canlı takip devrede. Yeni kamera dosyası bekleniyor...", "ok")

        signal_loss_count = 0
        while self.is_running:
            time.sleep(CHECK_INTERVAL)
            try:
                files = self.get_remote_files(serial)
                if not files:
                    signal_loss_count += 1
                    # Sinyal kaybı toleransını 4 döngüye (~6 Saniye) çıkardık, ani kopmalarda hemen pes etmez
                    if signal_loss_count >= 4:
                        self.thread_log("[⚠️ SİNYAL KAYBI] Kablo söküldü veya Wi-Fi hattı düştü. Kurtarma modu devrede...", "error")
                        if not self.reconnect(serial):
                            self.thread_log("❌ Bağlantı kurtarılamadı! Telefon portu kapatmış olabilir.", "error")
                            # Kullanıcıyı döngüyü kırıp kilitlemek yerine dinlemeye devam ettiriyoruz (Manuel bağlanabilir)
                            signal_loss_count = 0 
                            continue
                        self.thread_log("✅ Bağlantı Wi-Fi üzerinden BAŞARIYLA KURTARILDI, takibe devam ediliyor.", "ok")
                        signal_loss_count = 0
                    continue

                signal_loss_count = 0
                current = set(files)
                new_files = [f for f in files if f not in known_files]

                for file_name in reversed(new_files):
                    if not self.is_running:
                        break
                    self.thread_log(f"Yeni dosya bulundu: {file_name}", "image")
                    local_path, output = self.pull_file(serial, file_name, target_dir)
                    if local_path:
                        self.thread_log(f"Kaydedildi: {local_path}", "image")
                        if file_name.lower().endswith(PREVIEW_EXTENSIONS):
                            self.load_and_preview_file(local_path)
                    else:
                        self.thread_log(f"İndirme başarısız: {file_name} | {output}", "error")
                        # Çekim anında hat koparsa hemen kurtarmaya zorla
                        self.reconnect(serial)

                    known_files.add(file_name)

                known_files = (known_files & current) | set(new_files)
            except Exception as exc:
                self.thread_log(f"Takip döngüsü hatası: {exc}", "error")
                self.reconnect(serial)

        self.thread_log("Canlı takip döngüsü kapatıldı.")
        self.ui(self.set_status, "Durduruldu", self.text_dim)
        self.ui(self.set_busy, False)

    def stop_sync(self):
        self.is_running = False
        self.log("Kullanıcı tarafından durduruldu.")
        self.set_busy(False)

    def on_close(self):
        self.is_running = False
        self.root.after(150, self.root.destroy)


if __name__ == "__main__":
    root = tk.Tk()
    app = EbsCameraSyncGUI(root)
    root.mainloop()
