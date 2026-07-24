import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import subprocess
import threading
import json
import os
import shutil
import io
import sys
from PIL import Image, ImageTk, ImageEnhance
from data.advanced_ui import AdvancedTab

def system_uses_dark_mode():
    if sys.platform == "darwin":
        try:
            result = subprocess.run(
                ["defaults", "read", "-g", "AppleInterfaceStyle"],
                capture_output=True,
                text=True,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            return result.stdout.strip().lower() == "dark"
        except Exception:
            return False

    return True

def get_color_scheme():
    if system_uses_dark_mode():
        return {
            "bg": "#1e1e1e",
            "panel": "#2d2d30",
            "input": "#3a3a3c",
            "text": "#ffffff",
            "muted": "#aaaaaa",
            "subtle": "#98989d",
            "button_text": "#ffffff",
            "canvas": "#000000",
        }

    return {
        "bg": "#f5f5f7",
        "panel": "#ffffff",
        "input": "#ffffff",
        "text": "#1d1d1f",
        "muted": "#6e6e73",
        "subtle": "#6e6e73",
        "button_text": "#1d1d1f",
        "canvas": "#000000",
    }

class RangeSlider(tk.Canvas):
    def __init__(self, parent, width=800, height=110, show_trimmer=True, on_change=None, on_release=None, **kwargs):
        super().__init__(parent, width=width, height=height, bg="#1e1e1e", highlightthickness=0, **kwargs)
        self.show_trimmer = show_trimmer
        self.on_change = on_change
        self.on_release = on_release
        
        self.width = width
        self.height = height
        
        self.val_min = 0.0
        self.val_max = 100.0
        
        self.left_val = 0.0
        self.right_val = 100.0
        self.scrub_val = 0.0
        
        self.track_margin = 40
        self.track_y0 = 30
        self.track_y1 = 42
        
        self.waveform_img = None
        self.waveform_photo = None
        
        self.active_handle = None 
        self.disabled = False
        
        self.bind("<ButtonPress-1>", self.on_press)
        self.bind("<B1-Motion>", self.on_drag)
        self.bind("<ButtonRelease-1>", self.on_release_mouse)
        
        self.draw()
        
    @property
    def track_w(self):
        return self.winfo_width() - 2 * self.track_margin if self.winfo_width() > 100 else self.width - 2 * self.track_margin

    def set_range(self, max_val):
        self.val_min = 0.0
        self.val_max = max(max_val, 0.1)
        self.left_val = 0.0
        self.right_val = self.val_max
        self.scrub_val = 0.0
        self.draw()
        
    def val_to_x(self, val):
        return self.track_margin + (val - self.val_min) / (self.val_max - self.val_min) * self.track_w
        
    def x_to_val(self, x):
        val = self.val_min + (x - self.track_margin) / self.track_w * (self.val_max - self.val_min)
        return max(self.val_min, min(self.val_max, val))
        
    def set_waveform(self, img):
        self.waveform_img = img
        self.draw()
        
    def draw(self):
        self.delete("all")
        if self.val_max <= 0.1: return
        
        c_w = self.winfo_width() if self.winfo_width() > 100 else self.width
        
        if self.waveform_img:
            wf_w = max(1, int(self.track_w))
            wf_h = 50
            resized_wf = self.waveform_img.resize((wf_w, wf_h), Image.BILINEAR)
            self.waveform_photo = ImageTk.PhotoImage(resized_wf)
            self.create_image(self.track_margin, 50, anchor="nw", image=self.waveform_photo)
            self.create_rectangle(self.track_margin, 50, self.track_margin + wf_w, 50 + wf_h, outline="#333333")
        
        # Track background
        self.create_rectangle(self.track_margin, self.track_y0, c_w - self.track_margin, self.track_y1, fill="#3a3a3c", outline="")
        
        x_left = self.val_to_x(self.left_val)
        x_right = self.val_to_x(self.right_val)
        x_scrub = self.val_to_x(self.scrub_val)
        
        h_w = 12
        h_h = 16
        cy = 36
        
        if self.show_trimmer:
            # Track selected
            self.create_rectangle(x_left, self.track_y0, x_right, self.track_y1, fill="#0a84ff", outline="")
            
            if self.waveform_img:
                if x_left > self.track_margin:
                    self.create_rectangle(self.track_margin, 50, x_left, 100, fill="#1e1e1e", stipple="gray50", outline="")
                if x_right < self.track_margin + wf_w:
                    self.create_rectangle(x_right, 50, self.track_margin + wf_w, 100, fill="#1e1e1e", stipple="gray50", outline="")
            
            # Left Handle (Arrow shape pointing right)
            self.create_polygon(x_left, cy-h_h, x_left-h_w, cy-h_h, x_left-h_w, cy+h_h, x_left, cy+h_h, x_left+6, cy, fill="#ffffff", outline="#cccccc", tags="left_handle")
            
            # Right Handle (Arrow shape pointing left)
            self.create_polygon(x_right, cy-h_h, x_right+h_w, cy-h_h, x_right+h_w, cy+h_h, x_right, cy+h_h, x_right-6, cy, fill="#ffffff", outline="#cccccc", tags="right_handle")
            
            # Text times
            self.create_text(x_left, 15, text=f"{self.left_val:.2f}s", fill="#98989d", font=("Segoe UI", 9))
            self.create_text(x_right, 15, text=f"{self.right_val:.2f}s", fill="#98989d", font=("Segoe UI", 9))
        else:
            # Just fill the whole track if not trimming
            x_min = self.val_to_x(self.val_min)
            x_max = self.val_to_x(self.val_max)
            self.create_rectangle(x_min, self.track_y0, x_max, self.track_y1, fill="#0a84ff", outline="")
            
        # Scrubber
        self.create_line(x_scrub, 10, x_scrub, self.height - 5, fill="#ff453a", width=2, tags="scrub_handle")
        self.create_polygon(x_scrub-6, 10, x_scrub+6, 10, x_scrub, 18, fill="#ff453a", tags="scrub_handle")
        self.create_text(x_scrub, cy - 25, text=f"{self.scrub_val:.2f}s", fill="#ff453a", font=("Segoe UI", 10, "bold"))

    def on_press(self, event):
        if self.disabled: return
        x_left = self.val_to_x(self.left_val)
        x_right = self.val_to_x(self.right_val)
        x_scrub = self.val_to_x(self.scrub_val)
        
        if abs(event.x - x_scrub) < 15:
            self.active_handle = 'scrub'
        elif self.show_trimmer and abs(event.x - x_left) < 15:
            self.active_handle = 'left'
        elif self.show_trimmer and abs(event.x - x_right) < 15:
            self.active_handle = 'right'
        else:
            self.scrub_val = self.x_to_val(event.x)
            self.active_handle = 'scrub'
            self.draw()
            if self.on_change: self.on_change(self.scrub_val)

    def on_drag(self, event):
        if not self.active_handle or self.disabled: return
        val = self.x_to_val(event.x)
        
        preview_time = self.scrub_val
        
        if self.active_handle == 'left':
            self.left_val = min(val, self.right_val - 0.1)
            if self.scrub_val < self.left_val: self.scrub_val = self.left_val
            preview_time = self.left_val
        elif self.active_handle == 'right':
            self.right_val = max(val, self.left_val + 0.1)
            if self.scrub_val > self.right_val: self.scrub_val = self.right_val
            preview_time = self.right_val
        elif self.active_handle == 'scrub':
            if self.show_trimmer:
                self.scrub_val = max(self.left_val, min(self.right_val, val))
            else:
                self.scrub_val = max(self.val_min, min(self.val_max, val))
            preview_time = self.scrub_val
            
        self.draw()
        if self.on_change: self.on_change(preview_time)

    def on_release_mouse(self, event):
        if self.disabled: return
        self.active_handle = None
        if self.on_release: self.on_release(self.scrub_val)

class VideoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("8mber")
        self.root.geometry("1000x800")
        self.root.minsize(800, 600)
        self.colors = get_color_scheme()
        self.root.configure(bg=self.colors["bg"])
        self.apply_tk_defaults()
        
        self.app_dir = os.path.dirname(os.path.abspath(__file__))
        self.ffmpeg_path = self.get_executable_path("ffmpeg")
        self.ffprobe_path = self.get_executable_path("ffprobe")
        self.ffplay_path = self.get_executable_path("ffplay")
        
        if not self.ffmpeg_path or not self.ffprobe_path:
            messagebox.showwarning("Dependencies Missing", "FFmpeg or FFprobe not found. Please ensure they are installed or placed in the application folder.")
        
        self._is_extracting = False
        self._pending_scrub_time = None

        self.video_path = None
        self.duration = 0
        self.orig_w = 0
        self.orig_h = 0
        self.has_audio = False
        self.source_audio_bitrate = 0
        self.current_frame_img = None
        self.photo_img = None 
        
        self.crop_mode = False
        self.is_drawing_crop = False
        self.crop_rect = None # (ox, oy, ow, oh) in original video pixels
        self.active_crop_handle = None
        self.crop_start_x = 0
        self.crop_start_y = 0
        self.crop_current_x = 0
        self.crop_current_y = 0
        
        self.canvas_img_x = 0
        self.canvas_img_y = 0
        self.canvas_img_w = 0
        self.canvas_img_h = 0
        self.scale_factor = 1.0
        
        self.build_ui()
        self.apply_widget_colors(self.root)

    def apply_tk_defaults(self):
        self.root.option_add("*Background", self.colors["bg"])
        self.root.option_add("*Foreground", self.colors["text"])
        self.root.option_add("*activeBackground", self.colors["panel"])
        self.root.option_add("*activeForeground", self.colors["text"])
        self.root.option_add("*insertBackground", self.colors["text"])
        self.root.option_add("*selectBackground", "#0a84ff")
        self.root.option_add("*selectForeground", "#ffffff")

    def apply_widget_colors(self, widget):
        cls = widget.winfo_class()
        try:
            if cls in ("Frame", "TFrame", "Panedwindow"):
                widget.configure(bg=self.colors["bg"])
            elif cls == "Canvas":
                current_bg = str(widget.cget("bg"))
                if current_bg != "#000000":
                    widget.configure(bg=self.colors["bg"])
            elif cls == "Label":
                widget.configure(bg=self.colors["bg"])
                current_fg = str(widget.cget("fg"))
                if current_fg in ("white", "#ffffff"):
                    widget.configure(fg=self.colors["text"])
                elif current_fg in ("#98989d", "#aaaaaa", "#555555"):
                    widget.configure(fg=self.colors["subtle"])
            elif cls == "Button":
                widget.configure(fg=self.colors["button_text"], activeforeground=self.colors["button_text"])
            elif cls in ("Entry", "Text"):
                widget.configure(bg=self.colors["input"], fg=self.colors["text"], insertbackground=self.colors["text"])
            elif cls == "Checkbutton":
                widget.configure(
                    bg=self.colors["bg"],
                    fg=self.colors["text"],
                    selectcolor=self.colors["bg"],
                    activebackground=self.colors["bg"],
                    activeforeground=self.colors["text"]
                )
        except tk.TclError:
            pass

        for child in widget.winfo_children():
            self.apply_widget_colors(child)
        
    def get_executable_path(self, exe_name):
        exe = exe_name + (".exe" if os.name == "nt" else "")
        bundle_dir = getattr(sys, "_MEIPASS", None)
        search_dirs = [
            os.path.join(self.app_dir, "ffmpeg"),
            self.app_dir,
        ]

        if bundle_dir:
            search_dirs.extend([
                os.path.join(bundle_dir, "data", "ffmpeg"),
                os.path.join(bundle_dir, "data"),
                bundle_dir,
            ])

        for search_dir in search_dirs:
            local_exe = os.path.join(search_dir, exe)
            if os.path.isfile(local_exe) and os.access(local_exe, os.X_OK):
                return local_exe

        return shutil.which(exe_name)
        
    def build_ui(self):
        style = ttk.Style()
        style.theme_use('default')
        style.configure("green.Horizontal.TProgressbar", background='#28a745', troughcolor='#333333', thickness=8)
        
        style.configure("TNotebook", background=self.colors["bg"], borderwidth=0)
        style.configure("TNotebook.Tab", background=self.colors["input"], foreground=self.colors["text"], font=("Segoe UI", 10), padding=[15, 5], borderwidth=0)
        style.map("TNotebook.Tab", background=[("selected", "#0a84ff")])
        style.configure("TEntry", fieldbackground=self.colors["input"], foreground=self.colors["text"], insertcolor=self.colors["text"])
        style.configure("TCombobox", fieldbackground=self.colors["input"], foreground=self.colors["text"], background=self.colors["input"])

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.basic_tab = tk.Frame(self.notebook, bg="#1e1e1e")
        self.advanced_tab = AdvancedTab(self.notebook, main_app=self)

        self.notebook.add(self.basic_tab, text="Basic")
        self.notebook.add(self.advanced_tab, text="Advanced")

        # Top Bar
        top_frame = tk.Frame(self.basic_tab, bg="#1e1e1e", pady=15)
        top_frame.pack(fill="x", padx=20)
        
        self.btn_load = tk.Button(top_frame, text="📁 Load Video", bg="#0a84ff", fg="white", font=("Segoe UI", 11, "bold"), relief="flat", padx=15, pady=6, cursor="hand2", command=self.load_video)
        self.btn_load.pack(side="left")
        
        self.lbl_info = tk.Label(top_frame, text="No video loaded", bg="#1e1e1e", fg="#98989d", font=("Segoe UI", 10))
        self.lbl_info.pack(side="left", padx=20)
        
        self.btn_clear_crop = tk.Button(top_frame, text="❌ Clear Crop", bg="#3a3a3c", fg="white", font=("Segoe UI", 10), relief="flat", padx=10, pady=6, cursor="hand2", command=self.clear_crop, state="disabled")
        self.btn_clear_crop.pack(side="right", padx=(10, 0))
        
        self.btn_crop = tk.Button(top_frame, text="⛶ Crop", bg="#3a3a3c", fg="white", font=("Segoe UI", 10), relief="flat", padx=10, pady=6, cursor="hand2", command=self.toggle_crop, state="disabled")
        self.btn_crop.pack(side="right")

        # Center Preview Canvas
        self.preview_frame = tk.Frame(self.basic_tab, bg="#000000")
        self.preview_frame.pack(fill="both", expand=True, padx=20, pady=5)
        
        self.canvas = tk.Canvas(self.preview_frame, bg="#000000", highlightthickness=0, cursor="crosshair")
        self.canvas.pack(fill="both", expand=True)
        
        self.canvas.bind("<Configure>", self.on_canvas_resize)
        self.canvas.bind("<ButtonPress-1>", self.on_canvas_press)
        self.canvas.bind("<B1-Motion>", self.on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_canvas_release)
        
        # Bottom Controls
        bot_frame = tk.Frame(self.basic_tab, bg="#1e1e1e", pady=10)
        bot_frame.pack(fill="x", padx=20, side="bottom")
        
        # Processing Action Bar
        action_frame = tk.Frame(bot_frame, bg="#1e1e1e")
        action_frame.pack(fill="x", pady=(10, 5), side="bottom")
        
        self.btn_process = tk.Button(action_frame, text="▶ Export", bg="#28a745", fg="white", font=("Segoe UI", 11, "bold"), relief="flat", padx=20, pady=8, cursor="hand2", command=self.start_processing, state="disabled")
        self.btn_process.pack(side="right")
        
        # Target Size
        size_frame = tk.Frame(action_frame, bg="#1e1e1e")
        size_frame.pack(side="right", padx=(0, 10))
        tk.Label(size_frame, text="Target Size:", bg="#1e1e1e", fg="#98989d", font=("Segoe UI", 10)).pack(side="left")
        
        self.size_var = tk.StringVar(value="8")
        self.size_entry = ttk.Entry(size_frame, textvariable=self.size_var, width=4, font=("Segoe UI", 10))
        self.size_entry.pack(side="left", padx=(5, 0))
        
        self.btn_size_slider = tk.Label(size_frame, text="▼", bg="#1e1e1e", fg="#98989d", font=("Segoe UI", 8), cursor="hand2")
        self.btn_size_slider.pack(side="left", padx=(2, 5))
        self.btn_size_slider.bind("<Button-1>", self.show_size_slider)
        
        tk.Label(size_frame, text="MB", bg="#1e1e1e", fg="#98989d", font=("Segoe UI", 10)).pack(side="left")

        self.keep_audio_var = tk.BooleanVar(value=False)
        self.keep_audio_check = tk.Checkbutton(
            action_frame,
            text="Keep original audio",
            variable=self.keep_audio_var,
            bg="#1e1e1e",
            fg="#98989d",
            selectcolor="#1e1e1e",
            activebackground="#1e1e1e",
            activeforeground="white",
            font=("Segoe UI", 10),
            state="disabled"
        )
        self.keep_audio_check.pack(side="right", padx=(0, 10))
        
        prog_frame = tk.Frame(action_frame, bg="#1e1e1e")
        prog_frame.pack(side="left", fill="x", expand=True, padx=(0, 20))
        
        self.lbl_status = tk.Label(prog_frame, text="Status: Waiting for video...", bg="#1e1e1e", fg="#aaaaaa", font=("Segoe UI", 10, "italic"))
        self.lbl_status.pack(anchor="w", pady=(0, 5))
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(prog_frame, variable=self.progress_var, maximum=100, style="green.Horizontal.TProgressbar")
        self.progress_bar.pack(fill="x")
        
        # Range Slider
        self.slider = RangeSlider(bot_frame, height=110, on_change=self.on_scrub_change, on_release=self.on_scrub_release)
        self.slider.pack(fill="x", pady=(0, 10))
        self.slider.bind("<Configure>", lambda e: self.slider.draw())
        
        # Playback Controls
        play_frame = tk.Frame(bot_frame, bg="#1e1e1e")
        play_frame.pack(fill="x")
        
        self.btn_play = tk.Button(play_frame, text="▶ Play", bg="#007acc", fg="white", font=("Segoe UI", 10), relief="flat", padx=15, pady=5, cursor="hand2", command=self.play_preview, state="disabled")
        self.btn_play.pack(side="left")

    def show_size_slider(self, event):
        if hasattr(self, 'slider_popup') and self.slider_popup.winfo_exists():
            self.slider_popup.destroy()
            return
            
        self.slider_popup = tk.Toplevel(self.root)
        self.slider_popup.overrideredirect(True)
        self.slider_popup.configure(bg="#2d2d30", highlightbackground="#555555", highlightthickness=1)
        
        try:
            current_val = float(self.size_var.get())
        except ValueError:
            current_val = 8.0
            
        scale = tk.Scale(
            self.slider_popup, 
            from_=200, to=1, 
            orient="vertical", 
            length=150, 
            bg="#2d2d30", 
            fg="white", 
            highlightthickness=0, 
            troughcolor="#1e1e1e",
            activebackground="#0a84ff",
            showvalue=False,
            command=lambda v: self.size_var.set(v)
        )
        scale.set(current_val)
        scale.pack(padx=10, pady=10)
        
        self.slider_popup.update_idletasks()
        x = self.btn_size_slider.winfo_rootx() - 10
        y = self.btn_size_slider.winfo_rooty() - scale.winfo_reqheight() - 20
        
        if y < 0:
            y = self.btn_size_slider.winfo_rooty() + self.btn_size_slider.winfo_height()
            
        self.slider_popup.geometry(f"+{x}+{y}")
        self.slider_popup.focus_set()
        
        def on_focus_out(event):
            if not self.slider_popup.winfo_exists(): return
            focus_widget = self.slider_popup.focus_displayof()
            if focus_widget == self.slider_popup or (focus_widget and str(focus_widget).startswith(str(self.slider_popup))):
                return
            self.slider_popup.destroy()
            
        self.slider_popup.bind("<FocusOut>", on_focus_out)

    def load_video(self):
        if not self.ffmpeg_path or not self.ffprobe_path:
            self.ffmpeg_path = self.get_executable_path("ffmpeg")
            self.ffprobe_path = self.get_executable_path("ffprobe")
            if not self.ffmpeg_path or not self.ffprobe_path:
                messagebox.showerror("Error", "FFmpeg/FFprobe binaries not found.")
                return

        filepath = filedialog.askopenfilename(filetypes=[("Video Files", "*.mp4 *.mkv *.avi *.mov *.wmv *.flv")])
        if not filepath: return
        
        self.video_path = filepath
        self.lbl_status.config(text="Loading video info...")
        self.root.update()
        
        try:
            cmd = [self.ffprobe_path, "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", self.video_path]
            proc = subprocess.run(cmd, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            info = json.loads(proc.stdout)
            
            # Sync video path to advanced tab
            if hasattr(self, 'advanced_tab'):
                self.advanced_tab.set_video_path(self.video_path)
            
            self.duration = float(info['format'].get('duration', 0))
            self.has_audio = False
            self.source_audio_bitrate = 0
            for stream in info.get('streams', []):
                if stream.get('codec_type') == 'video':
                    self.orig_w = int(stream.get('width', 0))
                    self.orig_h = int(stream.get('height', 0))
                elif stream.get('codec_type') == 'audio':
                    self.has_audio = True
                    try:
                        self.source_audio_bitrate = int(stream.get('bit_rate') or self.source_audio_bitrate)
                    except (TypeError, ValueError):
                        pass
                    
            self.lbl_info.config(text=f"{os.path.basename(filepath)} | {self.orig_w}x{self.orig_h} | {self.duration:.2f}s", fg=self.colors["text"])
            
            self.slider.set_range(self.duration)
            self.btn_crop.config(state="normal")
            self.btn_process.config(state="normal")
            self.keep_audio_check.config(state="normal" if self.has_audio else "disabled")
            if not self.has_audio:
                self.keep_audio_var.set(False)
            
            self.crop_mode = False
            self.crop_rect = None
            self.btn_crop.config(bg="#3a3a3c", text="⛶ Crop")
            self.btn_clear_crop.config(state="disabled")
            
            if self.ffplay_path:
                self.btn_play.config(state="normal")
            
            threading.Thread(target=self.generate_waveform, daemon=True).start()
            self.on_scrub_release(0.0) # Load first frame
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load video info:\n{e}")
            self.lbl_status.config(text="Error loading video.")

    def generate_waveform(self):
        if not self.has_audio:
            self.slider.set_waveform(None)
            return
            
        cmd = [
            self.ffmpeg_path, "-y",
            "-i", self.video_path,
            "-filter_complex", "showwavespic=s=1000x80:colors=#0a84ff",
            "-frames:v", "1",
            "-f", "image2",
            "-vcodec", "png",
            "pipe:1"
        ]
        try:
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            if proc.returncode == 0 and proc.stdout:
                img = Image.open(io.BytesIO(proc.stdout)).convert("RGBA")
                self.root.after(0, lambda: self.slider.set_waveform(img))
        except Exception as e:
            print("Waveform error:", e)

    def on_scrub_change(self, time_sec):
        if not self.video_path: return
        if getattr(self, 'is_playing', False):
            self.play_preview() # Pause playback if scrubbing
        self._pending_scrub_time = time_sec
        self._try_extract()

    def on_scrub_release(self, time_sec):
        if not self.video_path: return
        self._pending_scrub_time = time_sec
        self._try_extract()
        
    def _try_extract(self):
        if self._is_extracting or self._pending_scrub_time is None:
            return
            
        time_to_extract = self._pending_scrub_time
        self._pending_scrub_time = None
        self._is_extracting = True
        
        threading.Thread(target=self._extract_thread, args=(time_to_extract,), daemon=True).start()
        
    def play_preview(self):
        if not self.video_path: return
        import cv2
        
        if getattr(self, 'is_playing', False):
            self.is_playing = False
            self.btn_play.config(text="▶ Play")
            if hasattr(self, 'cap') and self.cap:
                self.cap.release()
                self.cap = None
            return
            
        self.is_playing = True
        self.btn_play.config(text="⏸ Pause")
        self.lbl_status.config(text="Playing preview in-window...")
        
        self.cap = cv2.VideoCapture(self.video_path)
        start_time = self.slider.scrub_val
        self.cap.set(cv2.CAP_PROP_POS_MSEC, start_time * 1000)
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
        
        self._play_loop()

    def _play_loop(self):
        if not getattr(self, 'is_playing', False): return
        import cv2
        
        ret, frame = self.cap.read()
        if ret:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            self.current_frame_img = Image.fromarray(frame)
            
            current_msec = self.cap.get(cv2.CAP_PROP_POS_MSEC)
            current_sec = current_msec / 1000.0
            
            if current_sec >= self.slider.right_val:
                self.play_preview() # Stop playback
                self.lbl_status.config(text="Ready.")
                return
                
            self.slider.scrub_val = current_sec
            self.slider.draw()
            self.render_preview()
            
            delay = int(1000 / self.fps)
            self.root.after(max(1, delay - 5), self._play_loop)
        else:
            self.play_preview() # Stop playback
            self.lbl_status.config(text="Ready.")

    def on_ffplay_finished(self):
        self.btn_play.config(state="normal")
        self.lbl_status.config(text="Ready.")

    def _extract_thread(self, time_sec):
        cmd = [
            self.ffmpeg_path, "-y",
            "-ss", str(time_sec),
            "-i", self.video_path,
            "-frames:v", "1",
            "-f", "image2",
            "-vcodec", "mjpeg",
            "pipe:1"
        ]
        try:
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            if proc.returncode == 0 and proc.stdout:
                img = Image.open(io.BytesIO(proc.stdout)).convert("RGB")
                self.current_frame_img = img
                self.root.after(0, self.render_preview)
        except Exception as e:
            pass
            
        self.root.after(0, self._on_extract_done)

    def _on_extract_done(self):
        self._is_extracting = False
        self._try_extract()

    def on_canvas_resize(self, event):
        self.render_preview()

    def get_canvas_crop_coords(self):
        if self.is_drawing_crop:
            if self.active_crop_handle == 'new':
                x1, x2 = min(self.crop_start_x, self.crop_current_x), max(self.crop_start_x, self.crop_current_x)
                y1, y2 = min(self.crop_start_y, self.crop_current_y), max(self.crop_start_y, self.crop_current_y)
            elif self.active_crop_handle in ['tl', 'tr', 'bl', 'br']:
                ox, oy, ow, oh = self.crop_rect
                rx1 = self.canvas_img_x + ox * self.scale_factor
                ry1 = self.canvas_img_y + oy * self.scale_factor
                rx2 = rx1 + ow * self.scale_factor
                ry2 = ry1 + oh * self.scale_factor
                
                cx, cy = self.crop_current_x, self.crop_current_y
                
                if self.active_crop_handle == 'tl':
                    rx1, ry1 = cx, cy
                elif self.active_crop_handle == 'tr':
                    rx2, ry1 = cx, cy
                elif self.active_crop_handle == 'bl':
                    rx1, ry2 = cx, cy
                elif self.active_crop_handle == 'br':
                    rx2, ry2 = cx, cy
                    
                x1, x2 = min(rx1, rx2), max(rx1, rx2)
                y1, y2 = min(ry1, ry2), max(ry1, ry2)
            elif self.active_crop_handle == 'move':
                ox, oy, ow, oh = self.crop_rect
                dx = self.crop_current_x - self.crop_start_x
                dy = self.crop_current_y - self.crop_start_y
                w_px = ow * self.scale_factor
                h_px = oh * self.scale_factor
                
                rx1 = self.canvas_img_x + ox * self.scale_factor + dx
                ry1 = self.canvas_img_y + oy * self.scale_factor + dy
                
                rx1 = max(self.canvas_img_x, min(rx1, self.canvas_img_x + self.canvas_img_w - w_px))
                ry1 = max(self.canvas_img_y, min(ry1, self.canvas_img_y + self.canvas_img_h - h_px))
                
                x1, y1 = rx1, ry1
                x2, y2 = rx1 + w_px, ry1 + h_px
            else:
                x1, y1, x2, y2 = 0, 0, 0, 0
                
            x1 = max(self.canvas_img_x, min(x1, self.canvas_img_x + self.canvas_img_w))
            x2 = max(self.canvas_img_x, min(x2, self.canvas_img_x + self.canvas_img_w))
            y1 = max(self.canvas_img_y, min(y1, self.canvas_img_y + self.canvas_img_h))
            y2 = max(self.canvas_img_y, min(y2, self.canvas_img_y + self.canvas_img_h))
            
            return x1, y1, x2, y2
            
        elif self.crop_rect:
            ox, oy, ow, oh = self.crop_rect
            x1 = self.canvas_img_x + ox * self.scale_factor
            y1 = self.canvas_img_y + oy * self.scale_factor
            x2 = x1 + ow * self.scale_factor
            y2 = y1 + oh * self.scale_factor
            return x1, y1, x2, y2
            
        return 0, 0, 0, 0

    def render_preview(self):
        if not self.current_frame_img:
            self.canvas.delete("all")
            return
            
        c_w = self.canvas.winfo_width()
        c_h = self.canvas.winfo_height()
        if c_w < 10 or c_h < 10: return
        
        if not self.crop_mode and self.crop_rect:
            # Preview the actual cropped video
            ox, oy, ow, oh = self.crop_rect
            ox, oy = max(0, min(ox, self.orig_w)), max(0, min(oy, self.orig_h))
            ow, oh = max(1, min(ow, self.orig_w - ox)), max(1, min(oh, self.orig_h - oy))
            
            cropped_img = self.current_frame_img.crop((ox, oy, ox + ow, oy + oh))
            
            scale = min(c_w / ow, c_h / oh)
            new_w = max(1, int(ow * scale))
            new_h = max(1, int(oh * scale))
            
            self.canvas_img_x = (c_w - new_w) / 2
            self.canvas_img_y = (c_h - new_h) / 2
            self.canvas_img_w = new_w
            self.canvas_img_h = new_h
            self.scale_factor = scale
            
            resized = cropped_img.resize((new_w, new_h), Image.LANCZOS)
            self.photo_img = ImageTk.PhotoImage(resized)
            
            self.canvas.delete("all")
            self.canvas.create_image(self.canvas_img_x, self.canvas_img_y, anchor="nw", image=self.photo_img)
            return

        scale = min(c_w / self.orig_w, c_h / self.orig_h)
        new_w = max(1, int(self.orig_w * scale))
        new_h = max(1, int(self.orig_h * scale))
        
        self.canvas_img_x = (c_w - new_w) / 2
        self.canvas_img_y = (c_h - new_h) / 2
        self.canvas_img_w = new_w
        self.canvas_img_h = new_h
        self.scale_factor = scale
        
        resized = self.current_frame_img.resize((new_w, new_h), Image.LANCZOS)
        
        if self.crop_mode and (self.crop_rect or self.is_drawing_crop):
            enhancer = ImageEnhance.Brightness(resized)
            dimmed = enhancer.enhance(0.15)
            
            cx1, cy1, cx2, cy2 = self.get_canvas_crop_coords()
            if cx2 > cx1 and cy2 > cy1:
                ix1 = max(0, min(new_w, int(cx1 - self.canvas_img_x)))
                iy1 = max(0, min(new_h, int(cy1 - self.canvas_img_y)))
                ix2 = max(0, min(new_w, int(cx2 - self.canvas_img_x)))
                iy2 = max(0, min(new_h, int(cy2 - self.canvas_img_y)))
                
                if ix2 > ix1 and iy2 > iy1:
                    bright_crop = resized.crop((ix1, iy1, ix2, iy2))
                    dimmed.paste(bright_crop, (ix1, iy1))
                    
            self.photo_img = ImageTk.PhotoImage(dimmed)
        else:
            self.photo_img = ImageTk.PhotoImage(resized)
            
        self.canvas.delete("all")
        self.canvas.create_image(self.canvas_img_x, self.canvas_img_y, anchor="nw", image=self.photo_img)
        
        if self.crop_mode and (self.crop_rect or self.is_drawing_crop):
            cx1, cy1, cx2, cy2 = self.get_canvas_crop_coords()
            if cx2 > cx1 and cy2 > cy1:
                self.canvas.create_rectangle(cx1, cy1, cx2, cy2, outline="#ffffff", width=2)
                # 3x3 Grid
                w = cx2 - cx1
                h = cy2 - cy1
                if w > 20 and h > 20:
                    self.canvas.create_line(cx1 + w/3, cy1, cx1 + w/3, cy2, fill="#ffffff", dash=(2, 4))
                    self.canvas.create_line(cx1 + 2*w/3, cy1, cx1 + 2*w/3, cy2, fill="#ffffff", dash=(2, 4))
                    self.canvas.create_line(cx1, cy1 + h/3, cx2, cy1 + h/3, fill="#ffffff", dash=(2, 4))
                    self.canvas.create_line(cx1, cy1 + 2*h/3, cx2, cy1 + 2*h/3, fill="#ffffff", dash=(2, 4))
                
                # Transform Handles
                h_r = 5
                self.canvas.create_oval(cx1-h_r, cy1-h_r, cx1+h_r, cy1+h_r, fill="#ffffff", outline="#000000") # TL
                self.canvas.create_oval(cx2-h_r, cy1-h_r, cx2+h_r, cy1+h_r, fill="#ffffff", outline="#000000") # TR
                self.canvas.create_oval(cx1-h_r, cy2-h_r, cx1+h_r, cy2+h_r, fill="#ffffff", outline="#000000") # BL
                self.canvas.create_oval(cx2-h_r, cy2-h_r, cx2+h_r, cy2+h_r, fill="#ffffff", outline="#000000") # BR

    def hit_test(self, x, y):
        if not self.crop_rect: return 'new'
        ox, oy, ow, oh = self.crop_rect
        cx1 = self.canvas_img_x + ox * self.scale_factor
        cy1 = self.canvas_img_y + oy * self.scale_factor
        cx2 = cx1 + ow * self.scale_factor
        cy2 = cy1 + oh * self.scale_factor
        
        hit_r = 10
        if abs(x - cx1) < hit_r and abs(y - cy1) < hit_r: return 'tl'
        if abs(x - cx2) < hit_r and abs(y - cy1) < hit_r: return 'tr'
        if abs(x - cx1) < hit_r and abs(y - cy2) < hit_r: return 'bl'
        if abs(x - cx2) < hit_r and abs(y - cy2) < hit_r: return 'br'
        
        if cx1 < x < cx2 and cy1 < y < cy2:
            return 'move'
        return 'new'

    def on_canvas_press(self, event):
        if not self.crop_mode or not self.current_frame_img: return
        self.is_drawing_crop = True
        self.crop_start_x = event.x
        self.crop_start_y = event.y
        self.crop_current_x = event.x
        self.crop_current_y = event.y
        
        self.active_crop_handle = self.hit_test(event.x, event.y)
        self.render_preview()

    def on_canvas_drag(self, event):
        if not self.crop_mode or not self.is_drawing_crop: return
        self.crop_current_x = event.x
        self.crop_current_y = event.y
        self.render_preview()

    def on_canvas_release(self, event):
        if not self.crop_mode or not self.is_drawing_crop: return
        self.crop_current_x = event.x
        self.crop_current_y = event.y
        
        cx1, cy1, cx2, cy2 = self.get_canvas_crop_coords()
        self.is_drawing_crop = False
        
        if cx2 - cx1 > 10 and cy2 - cy1 > 10:
            ox = (cx1 - self.canvas_img_x) / self.scale_factor
            oy = (cy1 - self.canvas_img_y) / self.scale_factor
            ow = (cx2 - cx1) / self.scale_factor
            oh = (cy2 - cy1) / self.scale_factor
            
            ox, oy, ow, oh = int(ox), int(oy), int(ow), int(oh)
            ox -= ox % 2; oy -= oy % 2; ow -= ow % 2; oh -= oh % 2 # Make even
            
            self.crop_rect = (ox, oy, max(2, ow), max(2, oh))
            self.btn_clear_crop.config(state="normal")
            self.btn_crop.config(text="✔ Finish Crop")
        else:
            self.crop_rect = None
            self.btn_clear_crop.config(state="disabled")
            
        self.active_crop_handle = None
        self.render_preview()

    def toggle_crop(self):
        self.crop_mode = not self.crop_mode
        if self.crop_mode:
            self.btn_crop.config(bg="#0a84ff", text="✔ Crop" if self.crop_rect else "Crop")
            self.lbl_status.config(text="Draw a rectangle on the video to crop.")
            self.canvas.config(cursor="crosshair")
        else:
            self.btn_crop.config(bg="#3a3a3c", text="⛶ Crop")
            self.lbl_status.config(text="Crop defined." if self.crop_rect else "Ready.")
            self.canvas.config(cursor="arrow")
        self.render_preview()

    def clear_crop(self):
        self.crop_rect = None
        self.btn_clear_crop.config(state="disabled")
        self.render_preview()
        if not self.crop_mode:
            self.lbl_status.config(text="Crop cleared.")

    def start_processing(self):
        start_time = self.slider.left_val
        end_time = self.slider.right_val
        duration = end_time - start_time
        
        if duration <= 0:
            messagebox.showerror("Error", "End time must be greater than start time.")
            return
            
        try:
            target_mb = float(self.size_var.get())
        except ValueError:
            messagebox.showerror("Error", "Invalid target size. Please enter a number.")
            return

        if target_mb <= 0:
            messagebox.showerror("Error", "Target size must be greater than 0.")
            return

        initial_file = f"compressed_{int(target_mb)}mb.mp4" if target_mb.is_integer() else f"compressed_{target_mb}mb.mp4"
            
        output_path = filedialog.asksaveasfilename(
            defaultextension=".mp4", 
            filetypes=[("MP4 file", "*.mp4")],
            initialfile=initial_file
        )
        if not output_path: return

        self.btn_process.config(state="disabled", bg="#555555")
        self.btn_load.config(state="disabled")
        self.slider.disabled = True
        
        keep_original_audio = self.keep_audio_var.get() and self.has_audio
        threading.Thread(target=self.process_video, args=(start_time, duration, output_path, target_mb, keep_original_audio), daemon=True).start()

    def process_video(self, start_time, duration, output_path, target_mb=8.0, keep_original_audio=False):
        target_size_bits = target_mb * 1024 * 1024 * 8 * 0.95 
        total_bitrate = target_size_bits / duration
        if keep_original_audio:
            audio_bitrate = self.source_audio_bitrate or 128000
        else:
            audio_bitrate = 128000 if self.has_audio else 0
        video_bitrate = total_bitrate - audio_bitrate
        
        if video_bitrate < 10000:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Video duration is too long to compress to {target_mb}MB."))
            self.root.after(0, self.reset_ui_state)
            return
            
        v_bitrate_str = f"{int(video_bitrate/1000)}k"
        
        vf_args = []
        if self.crop_rect:
            x, y, w, h = self.crop_rect
            vf_args.extend(["-vf", f"crop={w}:{h}:{x}:{y}"])
            
        passlog = os.path.join(self.app_dir, "ffmpeg2pass")

        self.root.after(0, lambda: self.lbl_status.config(text=f"Status: Pass 1/2 (Bitrate: {v_bitrate_str})..."))
        self.root.after(0, lambda: self.progress_var.set(0))
        
        devnull = "NUL" if os.name == "nt" else "/dev/null"
        
        cmd_pass1 = [
            self.ffmpeg_path, "-y", 
            "-ss", str(start_time), 
            "-i", self.video_path, 
            "-t", str(duration)
        ] + vf_args + [
            "-c:v", "libx264", 
            "-b:v", v_bitrate_str, 
            "-pass", "1", 
            "-passlogfile", passlog,
            "-an", 
            "-f", "mp4", devnull
        ]
        
        if not self.run_ffmpeg_with_progress(cmd_pass1, duration):
            self.root.after(0, self.reset_ui_state)
            return

        self.root.after(0, lambda: self.lbl_status.config(text="Status: Pass 2/2..."))
        self.root.after(0, lambda: self.progress_var.set(0))
        
        if self.has_audio:
            pass2_audio_args = ["-c:a", "copy"] if keep_original_audio else ["-c:a", "aac", "-b:a", "128k"]
        else:
            pass2_audio_args = ["-an"]
        
        cmd_pass2 = [
            self.ffmpeg_path, "-y", 
            "-ss", str(start_time), 
            "-i", self.video_path, 
            "-t", str(duration)
        ] + vf_args + [
            "-c:v", "libx264", 
            "-b:v", v_bitrate_str, 
            "-pass", "2", 
            "-passlogfile", passlog
        ] + pass2_audio_args + [
            output_path
        ]
        
        if not self.run_ffmpeg_with_progress(cmd_pass2, duration):
            self.root.after(0, self.reset_ui_state)
            return

        try:
            for ext in ["-0.log", "-0.log.mbtree"]:
                fpath = passlog + ext
                if os.path.exists(fpath):
                    os.remove(fpath)
        except: pass

        self.root.after(0, lambda: self.lbl_status.config(text="Status: Finished successfully!"))
        self.root.after(0, lambda: self.progress_var.set(100))
        self.root.after(0, self.reset_ui_state)
        self.root.after(0, lambda: messagebox.showinfo("Success", f"Video saved to:\n{output_path}"))

    def run_ffmpeg_with_progress(self, cmd, total_duration):
        try:
            process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, 
                universal_newlines=True, encoding='utf-8', errors='ignore',
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            for line in process.stderr:
                if "time=" in line:
                    try:
                        time_str = line.split("time=")[1].split(" ")[0]
                        h, m, s = time_str.split(":")
                        secs = float(h) * 3600 + float(m) * 60 + float(s)
                        pct = (secs / total_duration) * 100
                        self.root.after(0, lambda p=pct: self.progress_var.set(min(max(p, 0), 100)))
                    except: pass
            process.wait()
            return process.returncode == 0
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"FFmpeg error:\n{e}"))
            return False

    def reset_ui_state(self):
        self.btn_process.config(state="normal", bg="#28a745")
        self.btn_load.config(state="normal")
        self.slider.disabled = False

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoApp(root)
    root.mainloop()
