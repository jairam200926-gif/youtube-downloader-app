import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import os
import sys
import io

# Attempt to import necessary advanced libraries
try:
    import yt_dlp
    import requests
    from PIL import Image
except ImportError:
    print("Error: Missing required libraries.")
    print("Please install them by running: pip install yt-dlp requests Pillow")
    sys.exit(1)

# Set the theme to a clean, modern web look
ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")

class YouTubeDownloaderApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("YouTube Video Downloader - Quirktools Style")
        self.geometry("900x850")
        self.resizable(False, False)
        self.configure(fg_color="#F9FAFB") # Very light gray background like a website

        self.download_thread = None
        self.analyze_thread = None
        self.save_path = ctk.StringVar(value=os.path.expanduser('~/Downloads'))
        
        self.video_info = None # Will store fetched video metadata
        
        self.create_widgets()

    def create_widgets(self):
        # --- HEADER (Website Navbar Style) ---
        self.header = ctk.CTkFrame(self, fg_color="#FFFFFF", height=70, corner_radius=0)
        self.header.pack(fill="x", side="top")
        self.header.pack_propagate(False)
        
        ctk.CTkLabel(self.header, text="Quirktools", font=ctk.CTkFont(family="Helvetica", size=24, weight="bold"), text_color="#2563EB").pack(side="left", padx=40, pady=20)
        ctk.CTkLabel(self.header, text="YouTube Video Downloader", font=ctk.CTkFont(family="Helvetica", size=14, weight="bold"), text_color="#4B5563").pack(side="left", padx=10, pady=25)

        # --- HERO SECTION ---
        self.hero_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.hero_frame.pack(fill="x", padx=40, pady=(40, 20))
        
        ctk.CTkLabel(self.hero_frame, text="Download HD Videos", font=ctk.CTkFont(family="Helvetica", size=36, weight="bold"), text_color="#111827").pack(pady=(0, 10))
        ctk.CTkLabel(self.hero_frame, text="Download any YouTube video in high definition quality. \nChoose from multiple resolution options for the perfect quality-size balance.", 
                     font=ctk.CTkFont(family="Helvetica", size=14), text_color="#6B7280", justify="center").pack()

        # --- INPUT SECTION (The Search Bar) ---
        self.input_card = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=12, border_width=1, border_color="#E5E7EB")
        self.input_card.pack(fill="x", padx=60, pady=20)
        
        self.url_entry = ctk.CTkEntry(self.input_card, placeholder_text="Enter YouTube Video URL...", font=ctk.CTkFont(size=14), 
                                      height=50, corner_radius=8, fg_color="#F3F4F6", border_width=0)
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(10, 10), pady=10)
        
        self.analyze_btn = ctk.CTkButton(self.input_card, text="Analyze Video", font=ctk.CTkFont(size=14, weight="bold"), 
                                         height=50, width=150, corner_radius=8, fg_color="#2563EB", hover_color="#1D4ED8", command=self.start_analysis)
        self.analyze_btn.pack(side="right", padx=(0, 10), pady=10)

        # --- RESULT & DOWNLOAD SECTION (Hidden until analyzed) ---
        self.result_card = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=12, border_width=1, border_color="#E5E7EB")
        # We don't pack it yet. It appears after clicking Analyze.

        # Inside Result Card:
        self.result_grid = ctk.CTkFrame(self.result_card, fg_color="transparent")
        self.result_grid.pack(fill="both", expand=True, padx=20, pady=20)

        # Left side: Thumbnail
        self.thumb_label = ctk.CTkLabel(self.result_grid, text="Loading image...", width=320, height=180, fg_color="#E5E7EB", corner_radius=8)
        self.thumb_label.grid(row=0, column=0, rowspan=4, padx=(0, 20), sticky="nw")

        # Right side: Details and Options
        self.title_label = ctk.CTkLabel(self.result_grid, text="Video Title", font=ctk.CTkFont(size=18, weight="bold"), text_color="#111827", justify="left", wraplength=400)
        self.title_label.grid(row=0, column=1, sticky="nw", pady=(0, 15))

        # Format & Quality Settings
        settings_frame = ctk.CTkFrame(self.result_grid, fg_color="transparent")
        settings_frame.grid(row=1, column=1, sticky="nw", pady=(0, 15))
        
        ctk.CTkLabel(settings_frame, text="Format:", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, sticky="w")
        self.format_var = ctk.StringVar(value="mp4")
        ctk.CTkRadioButton(settings_frame, text="MP4 (Video)", variable=self.format_var, value="mp4", command=self.toggle_quality).grid(row=0, column=1, padx=10, sticky="w")
        ctk.CTkRadioButton(settings_frame, text="MP3 (Audio)", variable=self.format_var, value="mp3", command=self.toggle_quality).grid(row=0, column=2, padx=10, sticky="w")

        ctk.CTkLabel(settings_frame, text="Quality:", font=ctk.CTkFont(weight="bold")).grid(row=1, column=0, sticky="w", pady=(10,0))
        self.quality_var = ctk.StringVar(value="1080p")
        self.quality_menu = ctk.CTkOptionMenu(settings_frame, variable=self.quality_var, values=["4K (2160p)", "1080p", "720p", "480p", "360p"], fg_color="#F3F4F6", text_color="black", button_color="#E5E7EB", button_hover_color="#D1D5DB")
        self.quality_menu.grid(row=1, column=1, columnspan=2, sticky="w", pady=(10,0))

        # Bypass Browser Cookies
        ctk.CTkLabel(settings_frame, text="Bypass Bot (Cookies):", font=ctk.CTkFont(weight="bold", size=11), text_color="#6B7280").grid(row=2, column=0, sticky="w", pady=(10,0))
        self.browser_var = ctk.StringVar(value="None")
        self.browser_menu = ctk.CTkOptionMenu(settings_frame, variable=self.browser_var, values=["None", "chrome", "edge", "firefox", "brave"], fg_color="#F3F4F6", text_color="black", button_color="#E5E7EB", button_hover_color="#D1D5DB", height=25)
        self.browser_menu.grid(row=2, column=1, columnspan=2, sticky="w", pady=(10,0))

        # Download Actions
        action_frame = ctk.CTkFrame(self.result_grid, fg_color="transparent")
        action_frame.grid(row=3, column=1, sticky="sw")

        self.download_btn = ctk.CTkButton(action_frame, text="Download Now", font=ctk.CTkFont(size=14, weight="bold"), height=45, fg_color="#10B981", hover_color="#059669", command=self.start_download)
        self.download_btn.pack(side="left", pady=(10, 0))

        self.browse_btn = ctk.CTkButton(action_frame, text="Change Folder", font=ctk.CTkFont(size=14), height=45, fg_color="#F3F4F6", text_color="#374151", hover_color="#E5E7EB", command=self.browse_folder)
        self.browse_btn.pack(side="left", padx=10, pady=(10, 0))

        # Progress elements
        self.progress_frame = ctk.CTkFrame(self.result_card, fg_color="transparent")
        self.progress_bar = ctk.CTkProgressBar(self.progress_frame, progress_color="#10B981", height=10)
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", pady=5)
        
        self.status_lbl = ctk.CTkLabel(self.progress_frame, text="Ready", text_color="#6B7280", font=ctk.CTkFont(size=12))
        self.status_lbl.pack(fill="x")

        # --- FEATURES SECTION (Mimicking Website Footer Text) ---
        self.features_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.features_frame.pack(fill="x", padx=60, pady=20)
        
        features_text = "✨ Multiple Quality Options: 360p to 4K resolution.\n🚀 Fast & Reliable: Multi-threaded downloading.\n🔒 Privacy First: Direct to your local device storage."
        ctk.CTkLabel(self.features_frame, text=features_text, font=ctk.CTkFont(size=12), text_color="#9CA3AF", justify="center").pack()

    def toggle_quality(self):
        if self.format_var.get() == "mp3":
            self.quality_menu.configure(state="disabled")
        else:
            self.quality_menu.configure(state="normal")

    def browse_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.save_path.set(folder)

    # --- ANALYSIS LOGIC ---
    def start_analysis(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("Warning", "Please enter a valid URL.")
            return

        self.analyze_btn.configure(state="disabled", text="Analyzing...")
        self.result_card.pack_forget() # Hide previous results if any
        self.progress_frame.pack_forget() # Hide progress frame

        self.analyze_thread = threading.Thread(target=self.analyze_video, args=(url,), daemon=True)
        self.analyze_thread.start()

    def analyze_video(self, url):
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': 'in_playlist', # Fetch fast without downloading
                'extractor_args': {'youtube': ['player_client=android,web']}
            }
            
            # Use cookies if selected during analysis too
            browser = self.browser_var.get()
            if browser != "None":
                ydl_opts['cookiesfrombrowser'] = (browser,)

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                # Handle playlists (take the first video's info for preview)
                if 'entries' in info:
                    info = info['entries'][0]

            self.video_info = info
            
            # Fetch Thumbnail
            img_data = None
            if 'thumbnail' in info:
                response = requests.get(info['thumbnail'])
                img_data = Image.open(io.BytesIO(response.content))
                # Crop/Resize to 16:9 ratio
                img_data = img_data.resize((320, 180), Image.LANCZOS)
                
            self.after(0, self.show_results, True, img_data)

        except Exception as e:
            self.after(0, self.show_results, False, str(e))

    def show_results(self, success, img_data=None):
        self.analyze_btn.configure(state="normal", text="Analyze Video")
        
        if success and self.video_info:
            # Update UI with video details
            title = self.video_info.get('title', 'Unknown Title')
            self.title_label.configure(text=title)
            
            if img_data:
                ctk_img = ctk.CTkImage(light_image=img_data, dark_image=img_data, size=(320, 180))
                self.thumb_label.configure(image=ctk_img, text="")
            else:
                self.thumb_label.configure(image="", text="No Thumbnail")

            # Show the result card
            self.result_card.pack(fill="x", padx=60, pady=10)
        else:
            messagebox.showerror("Analysis Error", f"Could not analyze video.\n\nError: {img_data}")

    # --- DOWNLOAD LOGIC ---
    def progress_hook(self, d):
        if d['status'] == 'downloading':
            try:
                total = d.get('total_bytes') or d.get('total_bytes_estimate', 1)
                downloaded = d.get('downloaded_bytes', 0)
                percent = downloaded / total
                self.progress_bar.set(percent)
                
                speed = d.get('speed', 0)
                speed_mb = speed / 1024 / 1024 if speed else 0
                
                self.status_lbl.configure(text=f"Downloading... {percent*100:.1f}% | Speed: {speed_mb:.1f} MB/s")
            except Exception: pass
                
        elif d['status'] == 'finished':
            self.status_lbl.configure(text="Processing file... Please wait (Merging Audio & Video).")
            self.progress_bar.set(1.0)

    def start_download(self):
        url = self.url_entry.get().strip()
        save_dir = self.save_path.get()
        format_choice = self.format_var.get()
        quality_choice = self.quality_var.get()
        browser_choice = self.browser_var.get()

        # UI Lock
        self.download_btn.configure(state="disabled", text="Downloading...")
        self.browse_btn.configure(state="disabled")
        self.analyze_btn.configure(state="disabled")
        
        self.progress_bar.set(0)
        self.status_lbl.configure(text="Initializing Download...")
        self.progress_frame.pack(fill="x", padx=20, pady=(0, 20)) # Show progress bar inside card

        self.download_thread = threading.Thread(
            target=self.download_process, 
            args=(url, format_choice, quality_choice, save_dir, browser_choice),
            daemon=True
        )
        self.download_thread.start()

    def download_process(self, url, format_choice, quality_choice, save_dir, browser_choice):
        try:
            ydl_opts = {
                'outtmpl': os.path.join(save_dir, '%(title)s.%(ext)s'),
                'progress_hooks': [self.progress_hook],
                'ignoreerrors': True,
                'concurrent_fragment_downloads': 5,
                'http_chunk_size': 10485760,
                'extractor_args': {'youtube': ['player_client=android,web']},
            }

            if browser_choice != "None":
                ydl_opts['cookiesfrombrowser'] = (browser_choice,)

            if format_choice == 'mp3':
                ydl_opts.update({
                    'format': 'bestaudio/best',
                    'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '192'}],
                })
            else:
                # Map selected quality to YouTube formats
                res_map = {
                    "4K (2160p)": "2160",
                    "1080p": "1080",
                    "720p": "720",
                    "480p": "480",
                    "360p": "360"
                }
                res = res_map.get(quality_choice, "1080")
                
                # Download specific video height + best audio, then merge
                ydl_opts.update({
                    'format': f'bestvideo[height<={res}]+bestaudio/best[height<={res}]/best',
                    'merge_output_format': 'mp4'
                })

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])

            self.after(0, self.download_complete, True, f"Successfully saved to:\n{save_dir}")

        except Exception as e:
            self.after(0, self.download_complete, False, str(e))

    def download_complete(self, success, message):
        self.download_btn.configure(state="normal", text="Download Now")
        self.browse_btn.configure(state="normal")
        self.analyze_btn.configure(state="normal")
        
        if success:
            self.status_lbl.configure(text="Download Complete!")
            messagebox.showinfo("Success", message)
        else:
            self.status_lbl.configure(text="Download Failed.")
            messagebox.showerror("Error", f"Failed to download.\n\nError: {message}")

if __name__ == "__main__":
    app = YouTubeDownloaderApp()
    app.mainloop()