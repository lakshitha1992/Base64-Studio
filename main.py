import os
import sys
import base64
import mimetypes
import io
import threading
import queue
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from PIL import Image

# Initialize and enhance mimetypes
mimetypes.init()
mimetypes.add_type('image/webp', '.webp')
mimetypes.add_type('application/json', '.json')
mimetypes.add_type('application/xml', '.xml')
mimetypes.add_type('text/markdown', '.md')

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

MAX_PREVIEW_CHARS = 50000  # 50 KB display limit in textbox to prevent Tkinter freezing

def format_size(size_bytes):
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"

class Base64StudioApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Base64 Studio - Universal Converter & Previewer")
        self.geometry("1000x750")
        self.minsize(850, 650)
        
        # State variables for Encode
        self.encoded_file_path = None
        self.encoded_mime_type = None
        self.encoded_raw_b64 = None
        self.full_encode_output = ""  # Full string kept in memory for quick save/copy
        
        # State variables for Decode
        self.full_decode_input = ""   # Full input string kept in memory if loaded from file
        self.decoded_binary_data = None
        self.decoded_mime_type = None
        self.decoded_extension = None

        # Threading communication queue
        self.task_queue = queue.Queue()

        self._create_ui()
        self._check_queue()

    def _check_queue(self):
        """Continually check for completed background tasks without freezing GUI."""
        try:
            while True:
                task = self.task_queue.get_nowait()
                task()
        except queue.Empty:
            pass
        finally:
            self.after(50, self._check_queue)

    def _create_ui(self):
        # Top Header
        self.header_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.header_frame.pack(fill="x", padx=20, pady=(15, 5))
        
        self.app_title = ctk.CTkLabel(
            self.header_frame, 
            text="⚡ Base64 Studio", 
            font=ctk.CTkFont(family="Roboto", size=28, weight="bold")
        )
        self.app_title.pack(side="left")
        
        self.app_subtitle = ctk.CTkLabel(
            self.header_frame, 
            text="Universal File & Base64 Encoder / Decoder with Real Live Preview", 
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        self.app_subtitle.pack(side="right", pady=(8, 0))

        # Main Tabview
        self.tabs = ctk.CTkTabview(self, corner_radius=10)
        self.tabs.pack(fill="both", expand=True, padx=20, pady=(10, 20))
        
        self.tab_encode = self.tabs.add("🔒 File ➔ Base64 (Encode)")
        self.tab_decode = self.tabs.add("🔓 Base64 ➔ File (Decode & Preview)")

        self._build_encode_tab()
        self._build_decode_tab()

        # Status Bar & Spinner
        self.status_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.status_frame.pack(fill="x", padx=25, pady=(0, 10))

        self.status_bar = ctk.CTkLabel(
            self.status_frame, 
            text="Ready", 
            anchor="w", 
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        self.status_bar.pack(side="left")

        self.progress_bar = ctk.CTkProgressBar(self.status_frame, width=150, mode="indeterminated")
        # Hidden by default

    def show_status(self, message, is_working=False):
        self.status_bar.configure(text=f"Status: {message}")
        if is_working:
            self.progress_bar.pack(side="right", padx=10)
            self.progress_bar.start()
            self.configure_cursor("watch")
        else:
            self.progress_bar.stop()
            self.progress_bar.pack_forget()
            self.configure_cursor("")

    def configure_cursor(self, cursor_type):
        self.config(cursor=cursor_type)

    # ==========================================
    # ENCODE TAB (File -> Base64)
    # ==========================================
    def _build_encode_tab(self):
        self.tab_encode.grid_columnconfigure(0, weight=1)
        self.tab_encode.grid_rowconfigure(2, weight=1)

        # 1. File Selection Card
        sel_frame = ctk.CTkFrame(self.tab_encode, corner_radius=8)
        sel_frame.grid(row=0, column=0, sticky="ew", padx=15, pady=15)
        sel_frame.grid_columnconfigure(1, weight=1)

        self.browse_btn = ctk.CTkButton(
            sel_frame, 
            text="📂 Browse File...", 
            font=ctk.CTkFont(size=15, weight="bold"),
            width=160, 
            height=45,
            command=self.browse_file_to_encode
        )
        self.browse_btn.grid(row=0, column=0, padx=15, pady=15)

        self.file_info_label = ctk.CTkLabel(
            sel_frame, 
            text="No file selected. Please browse and select any file format.", 
            font=ctk.CTkFont(size=14),
            justify="left",
            anchor="w"
        )
        self.file_info_label.grid(row=0, column=1, padx=(0, 15), pady=15, sticky="ew")

        # 2. Options Frame
        opt_frame = ctk.CTkFrame(self.tab_encode, corner_radius=8, fg_color="transparent")
        opt_frame.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 15))

        self.inc_header_var = tk.BooleanVar(value=True)
        self.inc_header_switch = ctk.CTkSwitch(
            opt_frame, 
            text="Include Data URI Header (e.g. data:image/png;base64,...) - Highly recommended for auto format detection", 
            variable=self.inc_header_var,
            font=ctk.CTkFont(size=13),
            command=self.update_encode_output_async
        )
        self.inc_header_switch.pack(side="left", padx=5)

        # 3. Output Textbox
        self.encode_textbox = ctk.CTkTextbox(
            self.tab_encode, 
            wrap="word", 
            font=ctk.CTkFont(family="Consolas", size=13)
        )
        self.encode_textbox.grid(row=2, column=0, sticky="nsew", padx=15, pady=(0, 15))

        # 4. Action Buttons Bottom Bar
        act_frame = ctk.CTkFrame(self.tab_encode, fg_color="transparent")
        act_frame.grid(row=3, column=0, sticky="ew", padx=15, pady=(0, 15))

        self.copy_enc_btn = ctk.CTkButton(
            act_frame, 
            text="📋 Copy Base64", 
            font=ctk.CTkFont(size=14, weight="bold"),
            height=40,
            command=self.copy_encode_clipboard
        )
        self.copy_enc_btn.pack(side="left", padx=(0, 10))

        self.save_enc_btn = ctk.CTkButton(
            act_frame, 
            text="💾 Save Output to File (.b64 / .txt)", 
            font=ctk.CTkFont(size=14, weight="bold"),
            height=40,
            command=self.save_encode_file
        )
        self.save_enc_btn.pack(side="left", padx=10)

        self.clear_enc_btn = ctk.CTkButton(
            act_frame, 
            text="🗑️ Clear", 
            fg_color="#D9383A", 
            hover_color="#B32B2D",
            font=ctk.CTkFont(size=14, weight="bold"),
            height=40,
            command=self.clear_encode_tab
        )
        self.clear_enc_btn.pack(side="right")

    def browse_file_to_encode(self):
        file_path = filedialog.askopenfilename(title="Select Any File to Convert to Base64")
        if not file_path:
            return

        file_size = os.path.getsize(file_path)
        file_name = os.path.basename(file_path)
        mime_type, _ = mimetypes.guess_type(file_path)
        if not mime_type:
            mime_type = "application/octet-stream"

        self.encoded_file_path = file_path
        self.encoded_mime_type = mime_type

        self.file_info_label.configure(
            text=f"📁 {file_name}   |   📊 {format_size(file_size)}   |   🏷️ Type: {mime_type}"
        )

        self.show_status(f"Reading and encoding {file_name} in background... Please wait.", is_working=True)
        self.browse_btn.configure(state="disabled")

        # Run encoding in background thread
        threading.Thread(target=self._bg_encode_file, args=(file_path,), daemon=True).start()

    def _bg_encode_file(self, file_path):
        try:
            with open(file_path, 'rb') as f:
                binary_data = f.read()

            raw_b64 = base64.b64encode(binary_data).decode('utf-8')
            
            # Send result back to GUI thread
            self.task_queue.put(lambda: self._finish_encode(raw_b64))
        except Exception as e:
            err_msg = str(e)
            self.task_queue.put(lambda: self._fail_encode(err_msg))

    def _finish_encode(self, raw_b64):
        self.encoded_raw_b64 = raw_b64
        self.browse_btn.configure(state="normal")
        self.update_encode_output_async()
        self.show_status("Successfully encoded file to Base64.", is_working=False)

    def _fail_encode(self, err_msg):
        self.browse_btn.configure(state="normal")
        self.show_status("Encoding failed.", is_working=False)
        messagebox.showerror("Error", f"Failed to read and encode file:\n{err_msg}")

    def update_encode_output_async(self):
        if not self.encoded_raw_b64:
            return

        if self.inc_header_var.get() and self.encoded_mime_type:
            self.full_encode_output = f"data:{self.encoded_mime_type};base64,{self.encoded_raw_b64}"
        else:
            self.full_encode_output = self.encoded_raw_b64

        self.encode_textbox.delete("1.0", "end")
        
        # Display preview (Truncated if huge to keep UI lightning fast)
        total_len = len(self.full_encode_output)
        if total_len > MAX_PREVIEW_CHARS:
            preview_str = self.full_encode_output[:MAX_PREVIEW_CHARS] + \
                          f"\n\n... [UI Preview Truncated ({total_len:,} total characters)] ...\n" + \
                          "[Full Base64 data is preserved perfectly in memory for Copying or Saving!]"
            self.encode_textbox.insert("1.0", preview_str)
        else:
            self.encode_textbox.insert("1.0", self.full_encode_output)

    def copy_encode_clipboard(self):
        b64_str = self.full_encode_output or self.encode_textbox.get("1.0", "end-1c").strip()
        if not b64_str:
            messagebox.showwarning("Warning", "Nothing to copy!")
            return
        
        self.show_status("Copying Base64 string to clipboard...", is_working=True)
        self.copy_enc_btn.configure(state="disabled")

        # Copy in background thread to avoid freezing on huge strings
        threading.Thread(target=self._bg_copy_clipboard, args=(b64_str,), daemon=True).start()

    def _bg_copy_clipboard(self, text_to_copy):
        try:
            self.clipboard_clear()
            self.clipboard_append(text_to_copy)
            self.task_queue.put(self._finish_copy)
        except Exception as e:
            err = str(e)
            self.task_queue.put(lambda: messagebox.showerror("Error", f"Clipboard error:\n{err}"))

    def _finish_copy(self):
        self.update()
        self.copy_enc_btn.configure(state="normal")
        self.show_status("Base64 string successfully copied to clipboard!", is_working=False)

    def save_encode_file(self):
        b64_str = self.full_encode_output or self.encode_textbox.get("1.0", "end-1c").strip()
        if not b64_str:
            messagebox.showwarning("Warning", "Nothing to save!")
            return

        default_name = "encoded_output.b64"
        if self.encoded_file_path:
            orig_name = os.path.splitext(os.path.basename(self.encoded_file_path))[0]
            default_name = f"{orig_name}_base64.txt"

        save_path = filedialog.asksaveasfilename(
            title="Save Base64 File",
            initialfile=default_name,
            defaultextension=".txt",
            filetypes=[("Text File", "*.txt"), ("Base64 File", "*.b64"), ("All Files", "*.*")]
        )
        if not save_path:
            return

        self.show_status(f"Saving Base64 to {save_path}...", is_working=True)
        self.save_enc_btn.configure(state="disabled")

        threading.Thread(target=self._bg_save_encode, args=(save_path, b64_str), daemon=True).start()

    def _bg_save_encode(self, save_path, content):
        try:
            with open(save_path, 'w', encoding='utf-8') as f:
                f.write(content)
            self.task_queue.put(lambda: self._finish_save_encode(save_path))
        except Exception as e:
            err = str(e)
            self.task_queue.put(lambda: self._fail_save_encode(err))

    def _finish_save_encode(self, save_path):
        self.save_enc_btn.configure(state="normal")
        self.show_status(f"Saved Base64 to {save_path}", is_working=False)
        messagebox.showinfo("Success", f"Base64 file successfully saved:\n{save_path}")

    def _fail_save_encode(self, err):
        self.save_enc_btn.configure(state="normal")
        self.show_status("Save failed.", is_working=False)
        messagebox.showerror("Error", f"Failed to save file:\n{err}")

    def clear_encode_tab(self):
        self.encoded_file_path = None
        self.encoded_mime_type = None
        self.encoded_raw_b64 = None
        self.full_encode_output = ""
        self.file_info_label.configure(text="No file selected. Please browse and select any file format.")
        self.encode_textbox.delete("1.0", "end")
        self.show_status("Cleared Encode tab.")


    # ==========================================
    # DECODE TAB (Base64 -> File)
    # ==========================================
    def _build_decode_tab(self):
        self.tab_decode.grid_columnconfigure(0, weight=1)
        self.tab_decode.grid_rowconfigure(1, weight=1)

        # Split window into Left (Input Base64) and Right (Real Preview & Save)
        split_frame = ctk.CTkFrame(self.tab_decode, fg_color="transparent")
        split_frame.pack(fill="both", expand=True, padx=5, pady=5)
        split_frame.grid_columnconfigure(0, weight=1)
        split_frame.grid_columnconfigure(1, weight=1)
        split_frame.grid_rowconfigure(0, weight=1)

        # Left Column: Input
        left_panel = ctk.CTkFrame(split_frame, corner_radius=8)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left_panel.grid_columnconfigure(0, weight=1)
        left_panel.grid_rowconfigure(1, weight=1)

        input_header_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        input_header_frame.grid(row=0, column=0, sticky="ew", padx=12, pady=12)

        input_lbl = ctk.CTkLabel(
            input_header_frame, 
            text="Input Base64 Data:", 
            font=ctk.CTkFont(size=16, weight="bold")
        )
        input_lbl.pack(side="left")

        self.paste_btn = ctk.CTkButton(
            input_header_frame, 
            text="📋 Paste", 
            width=80, 
            height=30,
            command=self.paste_decode_clipboard
        )
        self.paste_btn.pack(side="right", padx=(5, 0))

        self.load_btn = ctk.CTkButton(
            input_header_frame, 
            text="📂 Load File", 
            width=100, 
            height=30,
            command=self.load_b64_file
        )
        self.load_btn.pack(side="right")

        self.decode_textbox = ctk.CTkTextbox(
            left_panel, 
            wrap="word", 
            font=ctk.CTkFont(family="Consolas", size=13)
        )
        self.decode_textbox.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

        self.decode_act_btn = ctk.CTkButton(
            left_panel, 
            text="⚡ Decode & Show Preview ➔", 
            font=ctk.CTkFont(size=16, weight="bold"),
            height=45,
            command=self.process_decode
        )
        self.decode_act_btn.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 12))


        # Right Column: Preview & Save
        right_panel = ctk.CTkFrame(split_frame, corner_radius=8)
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        right_panel.grid_columnconfigure(0, weight=1)
        right_panel.grid_rowconfigure(1, weight=1)

        preview_header_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        preview_header_frame.grid(row=0, column=0, sticky="ew", padx=12, pady=12)

        preview_lbl = ctk.CTkLabel(
            preview_header_frame, 
            text="Real Live Preview:", 
            font=ctk.CTkFont(size=16, weight="bold")
        )
        preview_lbl.pack(side="left")

        self.meta_lbl = ctk.CTkLabel(
            preview_header_frame, 
            text="No data decoded", 
            font=ctk.CTkFont(size=13), 
            text_color="#3498db"
        )
        self.meta_lbl.pack(side="right")

        # Container for preview
        self.preview_container = ctk.CTkFrame(right_panel, corner_radius=6, fg_color="#1E1E1E")
        self.preview_container.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        self.preview_container.grid_columnconfigure(0, weight=1)
        self.preview_container.grid_rowconfigure(0, weight=1)

        # Preview elements (stacked/switched)
        self.img_preview_lbl = ctk.CTkLabel(self.preview_container, text="")
        self.text_preview_box = ctk.CTkTextbox(self.preview_container, wrap="word", font=ctk.CTkFont(family="Consolas", size=13))
        self.binary_preview_lbl = ctk.CTkLabel(self.preview_container, text="📦 Binary File\nReady for Export", font=ctk.CTkFont(size=20, weight="bold"), text_color="gray")

        # Initial view
        self.binary_preview_lbl.grid(row=0, column=0, sticky="nsew")

        # Save Button
        self.save_decoded_btn = ctk.CTkButton(
            right_panel, 
            text="💾 Save Real Format File...", 
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="#27ae60",
            hover_color="#219653",
            height=45,
            state="disabled",
            command=self.save_decoded_file
        )
        self.save_decoded_btn.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 12))

    def paste_decode_clipboard(self):
        try:
            b64_str = self.clipboard_get()
            if b64_str:
                self.full_decode_input = b64_str
                self.decode_textbox.delete("1.0", "end")
                if len(b64_str) > MAX_PREVIEW_CHARS:
                    preview = b64_str[:MAX_PREVIEW_CHARS] + f"\n\n... [Pasted Base64 Truncated in UI ({len(b64_str):,} total chars)] ...\n[Full data loaded in memory ready for decoding!]"
                    self.decode_textbox.insert("1.0", preview)
                else:
                    self.decode_textbox.insert("1.0", b64_str)
                self.show_status("Pasted Base64 data from clipboard.")
        except Exception:
            messagebox.showwarning("Warning", "Clipboard is empty or does not contain text.")

    def load_b64_file(self):
        file_path = filedialog.askopenfilename(
            title="Load Base64 / Text File",
            filetypes=[("Text / B64 Files", "*.txt;*.b64;*.base64"), ("All Files", "*.*")]
        )
        if not file_path:
            return

        self.show_status(f"Loading Base64 from {os.path.basename(file_path)}...", is_working=True)
        self.load_btn.configure(state="disabled")

        threading.Thread(target=self._bg_load_b64_file, args=(file_path,), daemon=True).start()

    def _bg_load_b64_file(self, file_path):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            self.task_queue.put(lambda: self._finish_load_b64(content, os.path.basename(file_path)))
        except Exception as e:
            err = str(e)
            self.task_queue.put(lambda: self._fail_load_b64(err))

    def _finish_load_b64(self, content, fname):
        self.load_btn.configure(state="normal")
        self.full_decode_input = content
        self.decode_textbox.delete("1.0", "end")
        
        if len(content) > MAX_PREVIEW_CHARS:
            preview = content[:MAX_PREVIEW_CHARS] + f"\n\n... [File Base64 Truncated in UI ({len(content):,} total chars)] ...\n[Full file data loaded in memory ready for decoding!]"
            self.decode_textbox.insert("1.0", preview)
        else:
            self.decode_textbox.insert("1.0", content)
            
        self.show_status(f"Loaded Base64 from {fname}", is_working=False)

    def _fail_load_b64(self, err):
        self.load_btn.configure(state="normal")
        self.show_status("Loading file failed.", is_working=False)
        messagebox.showerror("Error", f"Failed to load file:\n{err}")

    def process_decode(self):
        raw_input = self.full_decode_input if self.full_decode_input else self.decode_textbox.get("1.0", "end-1c").strip()
        if not raw_input:
            raw_input = self.decode_textbox.get("1.0", "end-1c").strip()

        if not raw_input or "... [File Base64 Truncated" in raw_input or "... [Pasted Base64 Truncated" in raw_input:
            if not self.full_decode_input:
                messagebox.showwarning("Warning", "Please input valid Base64 data to decode.")
                return
            raw_input = self.full_decode_input

        self.show_status("Decoding and rendering preview in background... Please wait.", is_working=True)
        self.decode_act_btn.configure(state="disabled")

        threading.Thread(target=self._bg_process_decode, args=(raw_input,), daemon=True).start()

    def _bg_process_decode(self, raw_input):
        mime_type = None
        b64_data = raw_input

        if raw_input.startswith("data:"):
            try:
                header, b64_data = raw_input.split(",", 1)
                mime_part = header.split(";")[0]
                mime_type = mime_part.replace("data:", "").strip()
            except Exception:
                b64_data = raw_input

        b64_data = b64_data.strip()

        try:
            binary_data = base64.b64decode(b64_data, validate=True)
            if not mime_type:
                mime_type = self.sniff_mime(binary_data)

            ext = mimetypes.guess_extension(mime_type) if mime_type else None
            if not ext:
                if mime_type == "image/webp": ext = ".webp"
                elif mime_type == "application/json": ext = ".json"
                elif mime_type == "application/xml": ext = ".xml"
                elif mime_type == "application/pdf": ext = ".pdf"
                elif mime_type == "application/zip": ext = ".zip"
                else: ext = ".bin"

            # Prepare image thumbnail if it's an image (doing PIL open & resize in background thread!)
            ctk_img = None
            text_content = None
            if mime_type.startswith("image/"):
                try:
                    img = Image.open(io.BytesIO(binary_data))
                    img.thumbnail((480, 480), Image.Resampling.LANCZOS)
                    ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(img.width, img.height))
                except Exception as img_e:
                    text_content = f"⚠️ Image Preview Error:\n{str(img_e)}"

            elif mime_type.startswith("text/") or mime_type in ["application/json", "application/xml", "application/javascript"]:
                try:
                    text_content = binary_data.decode('utf-8')
                except Exception:
                    pass

            self.task_queue.put(lambda: self._finish_decode(binary_data, mime_type, ext, ctk_img, text_content))

        except Exception as e:
            err = str(e)
            self.task_queue.put(lambda: self._fail_decode(err))

    def _finish_decode(self, binary_data, mime_type, ext, ctk_img, text_content):
        self.decode_act_btn.configure(state="normal")
        self.decoded_binary_data = binary_data
        self.decoded_mime_type = mime_type
        self.decoded_extension = ext

        size_str = format_size(len(binary_data))
        self.meta_lbl.configure(text=f"🏷️ {mime_type}   |   📊 {size_str}")

        self._render_preview_sync(mime_type, ctk_img, text_content)

        self.save_decoded_btn.configure(state="normal", text=f"💾 Save Real Format File ({ext})...")
        self.show_status("Successfully decoded Base64 and rendered preview.", is_working=False)

    def _fail_decode(self, err):
        self.decode_act_btn.configure(state="normal")
        self.show_status("Decode failed.", is_working=False)
        messagebox.showerror("Decode Error", f"Invalid Base64 data:\n{err}")

    def sniff_mime(self, data):
        if data.startswith(b'\x89PNG\r\n\x1a\n'): return 'image/png'
        if data.startswith(b'\xff\xd8\xff'): return 'image/jpeg'
        if data.startswith(b'GIF87a') or data.startswith(b'GIF89a'): return 'image/gif'
        if data.startswith(b'%PDF-'): return 'application/pdf'
        if data.startswith(b'PK\x03\x04'): return 'application/zip'
        if data.startswith(b'RIFF') and b'WEBP' in data[:16]: return 'image/webp'
        
        try:
            txt = data[:5000].decode('utf-8')
            txt_s = txt.strip()
            if txt_s.startswith('{') and txt_s.endswith('}'): return 'application/json'
            if txt_s.startswith('<') and txt_s.endswith('>'):
                if 'html' in txt_s[:50].lower(): return 'text/html'
                return 'application/xml'
            return 'text/plain'
        except Exception:
            pass

        return 'application/octet-stream'

    def _hide_all_previews(self):
        self.img_preview_lbl.grid_forget()
        self.text_preview_box.grid_forget()
        self.binary_preview_lbl.grid_forget()

    def _render_preview_sync(self, mime_type, ctk_img, text_content):
        self._hide_all_previews()

        if ctk_img:
            self.img_preview_lbl.configure(image=ctk_img, text="")
            self.img_preview_lbl.grid(row=0, column=0, sticky="nsew")

        elif mime_type.startswith("text/") or mime_type in ["application/json", "application/xml", "application/javascript"]:
            if text_content is not None:
                self.text_preview_box.grid(row=0, column=0, sticky="nsew")
                self.text_preview_box.delete("1.0", "end")
                self.text_preview_box.insert("1.0", text_content)
            else:
                self.binary_preview_lbl.configure(text="📦 Binary Data\n(Cannot display text preview)")
                self.binary_preview_lbl.grid(row=0, column=0, sticky="nsew")

        else:
            format_name = mime_type.upper().split('/')[-1]
            self.binary_preview_lbl.configure(text=f"📦 {format_name} Format\nReady for Save / Export")
            self.binary_preview_lbl.grid(row=0, column=0, sticky="nsew")

    def save_decoded_file(self):
        if not self.decoded_binary_data:
            return

        ext = self.decoded_extension or ".bin"
        file_types = [(f"{ext.upper()} File", f"*{ext}"), ("All Files", "*.*")]

        save_path = filedialog.asksaveasfilename(
            title="Save Decoded File",
            initialfile=f"decoded_file{ext}",
            defaultextension=ext,
            filetypes=file_types
        )
        if not save_path:
            return

        self.show_status(f"Saving file to {save_path}...", is_working=True)
        self.save_decoded_btn.configure(state="disabled")

        threading.Thread(target=self._bg_save_decode, args=(save_path, self.decoded_binary_data), daemon=True).start()

    def _bg_save_decode(self, save_path, binary_data):
        try:
            with open(save_path, 'wb') as f:
                f.write(binary_data)
            self.task_queue.put(lambda: self._finish_save_decode(save_path))
        except Exception as e:
            err = str(e)
            self.task_queue.put(lambda: self._fail_save_decode(err))

    def _finish_save_decode(self, save_path):
        self.save_decoded_btn.configure(state="normal")
        self.show_status(f"Saved successfully to {save_path}", is_working=False)
        messagebox.showinfo("Success", f"File saved in its real format:\n{save_path}")

    def _fail_save_decode(self, err):
        self.save_decoded_btn.configure(state="normal")
        self.show_status("Save failed.", is_working=False)
        messagebox.showerror("Save Error", f"Failed to save file:\n{err}")


if __name__ == "__main__":
    app = Base64StudioApp()
    app.mainloop()
