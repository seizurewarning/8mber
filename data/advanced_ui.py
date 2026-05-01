import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import subprocess
import threading
import os
import sys
import shlex
import json
import io
import shutil
from PIL import Image, ImageTk

class AdvancedTab(tk.Frame):
    def __init__(self, parent, main_app, **kwargs):
        super().__init__(parent, bg="#1e1e1e", **kwargs)
        self.main_app = main_app
        self.video_path = None
        self.process = None
        self.build_ui()

    def build_ui(self):
        # Input Section
        input_frame = tk.Frame(self, bg="#1e1e1e", pady=15)
        input_frame.pack(fill="x", padx=20)
        
        tk.Label(input_frame, text="Input Video:", bg="#1e1e1e", fg="white", font=("Segoe UI", 10)).pack(side="left")
        
        self.entry_video = tk.Entry(input_frame, bg="#3a3a3c", fg="white", font=("Segoe UI", 10), insertbackground="white", relief="flat")
        self.entry_video.pack(side="left", fill="x", expand=True, padx=(10, 10))
        
        self.btn_load = tk.Button(input_frame, text="📁 Browse", bg="#0a84ff", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=15, pady=4, cursor="hand2", command=self.load_video)
        self.btn_load.pack(side="right")
        
        # Command Prompt Section
        cmd_frame = tk.Frame(self, bg="#1e1e1e", pady=10)
        cmd_frame.pack(fill="x", padx=20)
        
        # Favorites Section
        fav_frame = tk.Frame(cmd_frame, bg="#1e1e1e")
        fav_frame.pack(fill="x", pady=(0, 5))
        
        tk.Label(fav_frame, text="Favorites:", bg="#1e1e1e", fg="white", font=("Segoe UI", 10)).pack(side="left")
        
        self.fav_combo = ttk.Combobox(fav_frame, state="readonly", width=30)
        self.fav_combo.pack(side="left", padx=(10, 10))
        self.fav_combo.bind("<<ComboboxSelected>>", self.load_favorite)
        
        self.btn_save_fav = tk.Button(fav_frame, text="⭐ Save", bg="#3a3a3c", fg="white", font=("Segoe UI", 9), relief="flat", padx=10, cursor="hand2", command=self.save_favorite)
        self.btn_save_fav.pack(side="left")
        
        self.btn_del_fav = tk.Button(fav_frame, text="🗑 Delete", bg="#3a3a3c", fg="white", font=("Segoe UI", 9), relief="flat", padx=10, cursor="hand2", command=self.delete_favorite)
        self.btn_del_fav.pack(side="left", padx=(5, 0))
        
        tk.Label(cmd_frame, text="FFmpeg Command / Arguments:", bg="#1e1e1e", fg="white", font=("Segoe UI", 10)).pack(anchor="w", pady=(5, 5))
        
        cmd_input_frame = tk.Frame(cmd_frame, bg="#1e1e1e")
        cmd_input_frame.pack(fill="x")
        
        self.entry_cmd = tk.Text(cmd_input_frame, height=3, bg="#3a3a3c", fg="white", font=("Consolas", 10), insertbackground="white", relief="flat")
        self.entry_cmd.pack(side="left", fill="x", expand=True)
        self.entry_cmd.insert("1.0", "-c:v libx264 -preset fast -crf 22 -c:a aac output.mp4")
        
        self.btn_run = tk.Button(cmd_input_frame, text="▶ Run", bg="#28a745", fg="white", font=("Segoe UI", 11, "bold"), relief="flat", padx=15, pady=8, cursor="hand2", command=self.run_command)
        self.btn_run.pack(side="right", padx=(10, 0))
        
        info_lbl = tk.Label(cmd_frame, text="Note: If your command does not contain '-i', the input video above will be automatically prepended.", bg="#1e1e1e", fg="#aaaaaa", font=("Segoe UI", 9, "italic"), justify="left")
        info_lbl.pack(anchor="w", pady=(5, 0))

        # Split Section
        self.paned = tk.PanedWindow(self, orient=tk.VERTICAL, bg="#333333", bd=0, sashwidth=6, sashpad=2, sashcursor="sb_v_double_arrow")
        self.paned.pack(fill="both", expand=True, padx=20, pady=5)
        
        # Preview Section
        preview_frame = tk.Frame(self.paned, bg="#000000")
        self.paned.add(preview_frame, minsize=150)
        
        from data.app_ui import RangeSlider
        self.slider = RangeSlider(preview_frame, height=60, show_trimmer=False, on_change=self.on_scrub_change, on_release=self.on_scrub_release)
        self.slider.pack(fill="x", side="bottom")
        self.slider.bind("<Configure>", lambda e: self.slider.draw())
        
        self.preview_canvas = tk.Canvas(preview_frame, bg="#000000", highlightthickness=0, cursor="hand2")
        self.preview_canvas.pack(fill="both", expand=True)
        self.preview_canvas.bind("<Configure>", self.on_canvas_resize)
        self.preview_img_ref = None
        self.output_video_path = None
        self.preview_image = None
        
        self.preview_canvas.bind("<ButtonPress-1>", self.play_preview)
        
        # Terminal Output Section
        output_frame = tk.Frame(self.paned, bg="#1e1e1e")
        self.paned.add(output_frame, minsize=100)
        
        tk.Label(output_frame, text="Terminal Output:", bg="#1e1e1e", fg="white", font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 5))
        
        self.text_output = tk.Text(output_frame, bg="#000000", fg="#00ff00", font=("Consolas", 9), insertbackground="white", relief="flat", state="disabled", height=5)
        self.text_output.pack(fill="both", expand=True)
        
        self.btn_stop = tk.Button(self.text_output, text="⏹ Stop", bg="#dc3545", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=10, pady=5, cursor="hand2", command=self.stop_command)

        # Bottom Action
        action_frame = tk.Frame(self, bg="#1e1e1e", pady=15)
        action_frame.pack(fill="x", padx=20, side="bottom")

        self.btn_export = tk.Button(action_frame, text="💾 Export", bg="#0a84ff", fg="white", font=("Segoe UI", 11, "bold"), relief="flat", padx=20, pady=8, cursor="hand2", command=self.export_output, state="disabled")
        self.btn_export.pack(side="right")
        
        self.setup_favorites()

    def setup_favorites(self):
        if getattr(sys, 'frozen', False):
            self.fav_file = os.path.join(os.path.dirname(sys.executable), "8mber_favorites.json")
        else:
            self.fav_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "8mber_favorites.json")
            
        self.favorites = {
            "Basic H.264 Conversion": "-c:v libx264 -preset fast -crf 22 -c:a aac output.mp4",
            "Extract Audio to MP3": "-vn -acodec libmp3lame -q:a 2 audio.mp3",
            "Convert to GIF (10fps)": "-vf \"fps=10,scale=320:-1:flags=lanczos\" -c:v gif output.gif"
        }
        self.load_favorites_file()
        
    def load_favorites_file(self):
        if os.path.exists(self.fav_file):
            try:
                with open(self.fav_file, "r") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        self.favorites.update(data)
            except Exception as e:
                print("Failed to load favorites", e)
                
        self.update_favorites_combo()
        
    def update_favorites_combo(self):
        names = list(self.favorites.keys())
        self.fav_combo['values'] = names
        if names and not self.fav_combo.get():
            self.fav_combo.current(0)
            self.load_favorite()
            
    def load_favorite(self, event=None):
        name = self.fav_combo.get()
        if name in self.favorites:
            self.entry_cmd.delete("1.0", tk.END)
            self.entry_cmd.insert("1.0", self.favorites[name])

    def save_favorite(self):
        cmd = self.entry_cmd.get("1.0", tk.END).strip()
        if not cmd: return
            
        import tkinter.simpledialog as sd
        name = sd.askstring("Save Favorite", "Enter a name for this favorite command:")
        if name:
            self.favorites[name] = cmd
            self.save_favorites_file()
            self.update_favorites_combo()
            self.fav_combo.set(name)
            
    def delete_favorite(self):
        name = self.fav_combo.get()
        if not name: return
        
        if messagebox.askyesno("Delete Favorite", f"Are you sure you want to delete '{name}'?"):
            if name in self.favorites:
                del self.favorites[name]
                self.save_favorites_file()
                self.update_favorites_combo()
                if self.favorites:
                    self.load_favorite()
                else:
                    self.entry_cmd.delete("1.0", tk.END)
                    self.fav_combo.set("")

    def save_favorites_file(self):
        try:
            with open(self.fav_file, "w") as f:
                json.dump(self.favorites, f, indent=4)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save favorites:\n{e}")

    def load_video(self):
        filepath = filedialog.askopenfilename(filetypes=[("Video Files", "*.mp4 *.mkv *.avi *.mov *.wmv *.flv")])
        if not filepath: return
        self.set_video_path(filepath)
        
    def set_video_path(self, filepath):
        self.video_path = filepath
        self.entry_video.config(state="normal")
        self.entry_video.delete(0, tk.END)
        self.entry_video.insert(0, filepath)

    def export_output(self):
        if not self.output_video_path or not os.path.exists(self.output_video_path): return
        default_ext = os.path.splitext(self.output_video_path)[1]
        if not default_ext: default_ext = ".mp4"
        
        save_path = filedialog.asksaveasfilename(defaultextension=default_ext, initialfile=os.path.basename(self.output_video_path))
        if save_path:
            shutil.copy(self.output_video_path, save_path)
            messagebox.showinfo("Success", f"Output exported to:\n{save_path}")

    def on_scrub_change(self, time_sec):
        if getattr(self, 'is_playing', False):
            self.play_preview()
        self.seek_to_time(time_sec)

    def on_scrub_release(self, time_sec):
        self.seek_to_time(time_sec)

    def seek_to_time(self, time_sec):
        if not self.output_video_path: return
        import cv2
        if not hasattr(self, 'cap') or not self.cap:
            self.cap = cv2.VideoCapture(self.output_video_path)
        self.cap.set(cv2.CAP_PROP_POS_MSEC, time_sec * 1000)
        ret, frame = self.cap.read()
        if ret:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            self.preview_image = Image.fromarray(frame)
            self.render_preview()

    def log_output(self, text):
        self.text_output.config(state="normal")
        self.text_output.insert(tk.END, text)
        self.text_output.see(tk.END)
        self.text_output.config(state="disabled")

    def run_command(self):
        video_path = self.entry_video.get().strip()
        cmd_str = self.entry_cmd.get("1.0", tk.END).strip()
        
        if not cmd_str:
            messagebox.showerror("Error", "Please enter an FFmpeg command.")
            return

        if cmd_str.startswith("ffmpeg "):
            cmd_str = cmd_str[7:]
            
        try:
            user_args = shlex.split(cmd_str)
        except ValueError as e:
            messagebox.showerror("Error", f"Failed to parse command:\n{e}")
            return
            
        if "-i" not in user_args:
            if not video_path or not os.path.exists(video_path):
                messagebox.showerror("Error", "Please select a valid input video file or specify '-i' manually in the command.")
                return
            cmd = [self.main_app.ffmpeg_path, "-y", "-i", video_path] + user_args
        else:
            cmd = [self.main_app.ffmpeg_path] + user_args

        self.text_output.config(state="normal")
        self.text_output.delete("1.0", tk.END)
        self.text_output.config(state="disabled")
        
        self.log_output(f"> Executing: {' '.join(cmd)}\n\n")
        
        self.btn_run.config(state="disabled")
        self.btn_stop.place(relx=1.0, rely=1.0, x=-10, y=-10, anchor="se")
        
        threading.Thread(target=self._run_process, args=(cmd,), daemon=True).start()

    def _run_process(self, cmd):
        output_candidate = None
        for arg in reversed(cmd):
            if not arg.startswith("-"):
                output_candidate = arg
                break
                
        try:
            self.process = subprocess.Popen(
                cmd, 
                stdout=subprocess.PIPE, 
                stderr=subprocess.STDOUT, 
                universal_newlines=True, 
                encoding='utf-8', 
                errors='replace',
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            
            for line in self.process.stdout:
                self.winfo_toplevel().after(0, self.log_output, line)
                
            self.process.wait()
            self.winfo_toplevel().after(0, self.log_output, f"\n[Process completed with code {self.process.returncode}]\n")
            
        except Exception as e:
            self.winfo_toplevel().after(0, self.log_output, f"\n[Error executing command]: {str(e)}\n")
        finally:
            self.winfo_toplevel().after(0, self._on_process_complete, output_candidate)

    def stop_command(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            self.log_output("\n[Process terminated by user]\n")
        self.btn_stop.place_forget()

    def _on_process_complete(self, output_candidate=None):
        self.process = None
        self.btn_run.config(state="normal")
        self.btn_stop.place_forget()
        
        if output_candidate and os.path.exists(output_candidate):
            self.output_video_path = output_candidate
            self.btn_export.config(state="normal")
            self.load_preview(self.output_video_path)

    def load_preview(self, path):
        import cv2
        try:
            if hasattr(self, 'cap') and self.cap:
                self.cap.release()
            self.cap = cv2.VideoCapture(path)
            fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
            frame_count = self.cap.get(cv2.CAP_PROP_FRAME_COUNT)
            duration = frame_count / fps if fps > 0 else 0
            
            self.slider.set_range(duration)
            self.slider.scrub_val = 0.0
            self.slider.draw()
            
            ret, frame = self.cap.read()
            if ret:
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                self.preview_image = Image.fromarray(frame)
                self.winfo_toplevel().after(0, self.render_preview)
        except Exception as e:
            print("Preview load error:", e)

    def on_canvas_resize(self, event):
        self.render_preview()
        
    def render_preview(self):
        c_w = self.preview_canvas.winfo_width()
        c_h = self.preview_canvas.winfo_height()
        if c_w < 10 or c_h < 10: return
        
        self.preview_canvas.delete("all")
        
        if not hasattr(self, 'preview_image') or not self.preview_image:
            self.preview_canvas.create_text(c_w/2, c_h/2, text="No Output Video Yet", fill="#555555", font=("Segoe UI", 14))
            return
            
        orig_w, orig_h = self.preview_image.size
        scale = min(c_w / orig_w, c_h / orig_h)
        new_w = max(1, int(orig_w * scale))
        new_h = max(1, int(orig_h * scale))
        
        x = (c_w - new_w) / 2
        y = (c_h - new_h) / 2
        
        resized = self.preview_image.resize((new_w, new_h), Image.LANCZOS)
        self.preview_img_ref = ImageTk.PhotoImage(resized)
        
        self.preview_canvas.create_image(x, y, anchor="nw", image=self.preview_img_ref)
        
        if not getattr(self, 'is_playing', False):
            # Draw a semi-transparent play overlay
            play_r = 30
            self.preview_canvas.create_oval(c_w/2 - play_r, c_h/2 - play_r, c_w/2 + play_r, c_h/2 + play_r, fill="#0a84ff", outline="")
            self.preview_canvas.create_polygon(c_w/2 - 10, c_h/2 - 15, c_w/2 - 10, c_h/2 + 15, c_w/2 + 15, c_h/2, fill="#ffffff")
        
    def play_preview(self, event=None):
        if not self.output_video_path or not os.path.exists(self.output_video_path): return
        import cv2
        
        if getattr(self, 'is_playing', False):
            self.is_playing = False
            if hasattr(self, 'cap') and self.cap:
                self.cap.release()
                self.cap = None
            self.render_preview()
            return
            
        self.is_playing = True
        self.cap = cv2.VideoCapture(self.output_video_path)
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
        self._play_loop()

    def _play_loop(self):
        if not getattr(self, 'is_playing', False): return
        import cv2
        
        ret, frame = self.cap.read()
        if ret:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            self.preview_image = Image.fromarray(frame)
            
            current_msec = self.cap.get(cv2.CAP_PROP_POS_MSEC)
            current_sec = current_msec / 1000.0
            
            if current_sec >= self.slider.right_val:
                self.play_preview() # Stop
                return
                
            self.slider.scrub_val = current_sec
            self.slider.draw()
            self.render_preview()
            
            delay = int(1000 / self.fps)
            self.winfo_toplevel().after(max(1, delay - 5), self._play_loop)
        else:
            self.is_playing = False
            if hasattr(self, 'cap') and self.cap:
                self.cap.release()
                self.cap = None
            self.render_preview()
