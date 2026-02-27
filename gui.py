import customtkinter as ctk
import threading
import sys
import os
import subprocess
from tkinter import filedialog, messagebox
import traceback
import asyncio
import re
from qqmusic_api.songlist import get_songlist

# Import core logic from spotify-downloader
# Adjust path to find core.py if necessary, but since gui.py is in the same dir it should work
try:
    from core import main as dl_main
    from core import get_song_urls, download_from_urls
    from ytmusicapi import YTMusic
except ImportError:
    # Fallback if running from exe and structure is flattened
    try:
        from core import main as dl_main
        from core import get_song_url, download_from_urls
        from ytmusicapi import YTMusic
    except Exception as e:
        print(f"Error importing core: {e}")

# Configuration
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# IORedirector class to capture stdout/stderr
class IORedirector(object):
    def __init__(self, text_widget):
        self.text_widget = text_widget
        
    def write(self, string):
        # Schedule the update on the main thread to avoid crashes/silent failures
        try:
            self.text_widget.after(0, lambda: self._insert(string))
        except:
            pass
            
    def _insert(self, string):
        try:
            # Handle carriage return for in-place updates (progress bars)
            if '\r' in string:
                # If the string starts with \r, we want to overwrite the last line
                # But typically \r means "go to start of line". 
                # In a text widget, we can delete the last line.
                # Let's split by \r to handle multiple updates in one chunk
                parts = string.split('\r')
                for i, part in enumerate(parts):
                    if i > 0:
                        # If we have a part after \r, delete last line content
                        # Get current text to find last newline? 
                        # Easier: delete from "end-1c linestart" to "end-1c"
                        self.text_widget.delete("end-2l", "end-1l") 
                        # Note: 'end-1c' is just before newline. 'end-1l' is start of last line?
                        # Text widget indexing is tricky.
                        # "end-1c linestart" is the start of the current line (if no newline at very end).
                        # Let's try deleting the last line.
                        self.text_widget.delete("end-1c linestart", "end")
                    
                    if part:
                        self.text_widget.insert("end", part)
            else:
                self.text_widget.insert("end", string)
            
            self.text_widget.see("end")
        except:
            pass
            
    def flush(self):
        pass

class SpotifyDownloaderApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Spotify & QQ Music Downloader")
        self.geometry("800x600")

        # The original layout used grid for the main window.
        # The new layout uses pack for the tabview, which might conflict or require adjustment.
        # Let's keep the original grid for the main window and place the tabview within it.
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1) # Row for tabview

        # Title
        self.title_label = ctk.CTkLabel(self, text="Spotify Downloader", font=ctk.CTkFont(size=24, weight="bold"))
        self.title_label.grid(row=0, column=0, padx=20, pady=20)

        # Tab View
        self.tabview = ctk.CTkTabview(self, width=750, height=450) # Adjusted width/height to fit original grid
        self.tabview.grid(row=1, column=0, padx=20, pady=20, sticky="nsew") # Placed in grid

        self.tab_playlist = self.tabview.add("Spotify Playlist")
        self.tab_qq = self.tabview.add("QQ Music Playlist")
        self.tab_search = self.tabview.add("Song Searcher")
        self.tab_youtube = self.tabview.add("YouTube Download")

        # Initialize Modes
        self.setup_playlist_tab()
        self.setup_qq_tab() 
        self.setup_search_tab()
        self.setup_youtube_tab()

        # Output/Log Area
        self.log_textbox = ctk.CTkTextbox(self, width=750, height=150)
        self.log_textbox.grid(row=2, column=0, padx=20, pady=(0, 20), sticky="ew")
        self.log_textbox.insert("0.0", "Ready...\n")

        # Download Directory
        self.download_dir = os.path.join(os.getcwd(), "downloads")
        self.dir_button = ctk.CTkButton(self, text=f"Save to: {self.download_dir}", command=self.select_directory, fg_color="gray")
        self.dir_button.grid(row=3, column=0, padx=20, pady=(0, 20))

        # Check for ffmpeg
        self.check_ffmpeg()

    def log(self, message):
        self.log_textbox.after(0, lambda: self._log_impl(message))

    def _log_impl(self, message):
        try:
            self.log_textbox.insert("end", message + "\n")
            self.log_textbox.see("end")
        except:
            pass

    def progress_log(self, message, replace=False):
        # Schedule GUI update on main thread
        self.log_textbox.after(0, lambda: self._progress_log_impl(message, replace))

    def _progress_log_impl(self, message, replace):
        try:
            if replace:
                # Delete last line (assuming it's a progress line)
                # "end-2l" to "end-1l" ? 
                # Let's try deleting the content of the last line.
                # "end-1c linestart" is start of last line
                self.log_textbox.delete("end-1c linestart", "end")
            
            self.log_textbox.insert("end", message)
            # If not replacing (or even if replacing?), we usually want a newline for next print?
            # Wait, core.py "Matching..." was print(..., end='\r'). 
            # If I insert "Matching...", cursor is at end of that line.
            # Next call replace=True deletes that line and inserts new one.
            # So we DON'T add \n if replace=True or if we want to be replaced.
            # But if we use insert("end", message), we need to ensure we are on a new line or same line?
            
            # Simple logic: 
            # If replace=True: delete last line, insert message. 
            # If replace=False: insert message + \n (standard log).
            
            # But core.py calls status_callback(msg, True). Msg does not have \n.
            # So checks:
            if not replace:
                 self.log_textbox.insert("end", "\n") # Ensure we start on new line if previous was a progress line?
                 # Actually standard log adds \n.
            
            # Adjusting:
            # If replace: delete current last line content (which was "Matching..."), insert new "Matching..."
            # Note: "end" in text widget is always after the last char (which is usually newline?).
            
            self.log_textbox.see("end")
        except:
            pass

    def select_directory(self):
        directory = filedialog.askdirectory()
        if directory:
            self.download_dir = directory
            self.dir_button.configure(text=f"Save to: {self.download_dir}")

    def check_ffmpeg(self):
        # Determine the base path based on whether we are running as a script or frozen exe
        if getattr(sys, 'frozen', False):
            # If running as compiled exe, ffmpeg should be in the temp _MEI directory
            base_path = sys._MEIPASS
            ffmpeg_path = os.path.join(base_path, 'ffmpeg.exe')
            
            # Add this temporary directory to PATH so subprocesses can find it
            os.environ["PATH"] += os.pathsep + base_path
            
            if os.path.exists(ffmpeg_path):
                # self.log(f"FFmpeg check: Found bundled version.")
                pass
            else:
                 self.log("WARNING: Bundled FFmpeg not found!")
        else:
            # Running as script, check PATH or local /bin
            # Also check our local ./ffmpeg_bin folder if it exists (development mode)
            local_bin = os.path.join(os.getcwd(), 'ffmpeg_bin')
            if os.path.exists(os.path.join(local_bin, 'ffmpeg.exe')):
                os.environ["PATH"] += os.pathsep + local_bin
                # self.log(f"FFmpeg check: Found in local ./ffmpeg_bin.")

        # Final verification
        try:
            # Capture output to avoid console window popping up if possible, though check_ffmpeg runs in init (main thread)
            subprocess.run(["ffmpeg", "-version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
            # self.log("FFmpeg check: operational.")
        except FileNotFoundError:
             self.log("WARNING: FFmpeg binary not executable or missing.")
             messagebox.showwarning("Dependency Error", "FFmpeg not found. Please ensure it is installed.")

    # --- Playlist Tab ---
    def setup_playlist_tab(self):
        self.tab_playlist.grid_columnconfigure(0, weight=1)
        
        self.url_entry = ctk.CTkEntry(self.tab_playlist, placeholder_text="Enter Spotify Playlist URL")
        self.url_entry.grid(row=0, column=0, padx=20, pady=20, sticky="ew")

        self.playlist_dl_btn = ctk.CTkButton(self.tab_playlist, text="Download Playlist", command=self.start_playlist_download)
        self.playlist_dl_btn.grid(row=1, column=0, padx=20, pady=10)

    def start_playlist_download(self):
        url = self.url_entry.get()
        if not url:
            messagebox.showerror("Error", "Please enter a URL")
            return

        self.playlist_dl_btn.configure(state="disabled")
        self.log(f"Starting playlist download...")
        
        thread = threading.Thread(target=self.run_playlist_download, args=(url,))
        thread.start()

    def run_playlist_download(self, url):
        try:
            # Using core.main(playlist_id, output_dir, audio_format, title_first, concurrent_limit, download_archive)
            # We expand this to add callback support
            from core import get_playlist_info, get_song_urls, download_from_urls

            self.log(f"Fetching Spotify playlist info...")
            playlist_info = get_playlist_info(url)
            
            if not playlist_info:
                self.log("Invalid playlist URL or empty.")
                return

            self.log(f"Found {len(playlist_info)} songs.")
            
            # Use callback
            download_urls = get_song_urls(playlist_info, 3, status_callback=self.progress_log)
            
            self.log("Starting download...")
            download_from_urls(download_urls, self.download_dir, "mp3", False, None, status_callback=self.progress_log)
            
            self.log("Playlist Download Completed Successfully!")
            messagebox.showinfo("Success", "Playlist Download Complete!")
        except Exception as e:
            self.log(f"Error downloading playlist: {e}")
            self.log(traceback.format_exc())
            messagebox.showerror("Error", f"Download occurred: {e}")
        finally:
            self.cleanup_directory()
            # self.playlist_dl_btn.configure(state="normal") -> needs to be on main thread
            self.playlist_dl_btn.after(0, lambda: self.playlist_dl_btn.configure(state="normal"))


    # --- QQ Music Tab ---
    def setup_qq_tab(self):
        self.tab_qq.grid_columnconfigure(0, weight=1)
        
        self.qq_url_entry = ctk.CTkEntry(self.tab_qq, placeholder_text="Enter QQ Music Playlist URL (e.g. https://y.qq.com/n/ryqq/playlist/...)")
        self.qq_url_entry.grid(row=0, column=0, padx=20, pady=20, sticky="ew")

        self.qq_dl_btn = ctk.CTkButton(self.tab_qq, text="Download QQ Playlist", command=self.start_qq_download)
        self.qq_dl_btn.grid(row=1, column=0, padx=20, pady=10)

    def start_qq_download(self):
        url = self.qq_url_entry.get()
        if not url:
            messagebox.showerror("Error", "Please enter a URL")
            return

        self.qq_dl_btn.configure(state="disabled")
        self.log(f"Starting QQ Music playlist download...")
        
        thread = threading.Thread(target=self.run_qq_download, args=(url,))
        thread.start()

    def run_qq_download(self, url):
        try:
            # Import core functions locally to avoid NameError in EXE
            from core import get_song_urls, download_from_urls

            # Extract ID
            # Patterns: playlist/(\d+), id=(\d+)
            tid = None
            match = re.search(r'playlist/(\d+)', url)
            if match:
                tid = match.group(1)
            else:
                match = re.search(r'id=(\d+)', url)
                if match:
                    tid = match.group(1)
            
            if not tid:
                raise ValueError("Could not extract playlist ID from URL")

            self.log(f"Fetching QQ Playlist ID: {tid}...")
            
            # Fetch songs using asyncio.run
            songs = asyncio.run(get_songlist(int(tid)))
            self.log(f"Found {len(songs)} songs in QQ Playlist.")
            
            # Convert to core.PlaylistInfo format: [{"title": ..., "artist": ...}]
            playlist_info = []
            for song in songs:
                try:
                    title = song.get('name') or song.get('title')
                    artists_list = song.get('singer', [])
                    artist = "Unknown"
                    if artists_list:
                        artist = artists_list[0].get('name', 'Unknown')
                    
                    if title:
                        playlist_info.append({"title": title, "artist": artist})
                except Exception as e:
                    print(f"Error parsing song: {e}")
            
            if not playlist_info:
                self.log("No songs found to download.")
                return

            self.log("Matching songs on YouTube Music...")
            
            # Note: get_song_urls is blocking, but we are in a thread.
            download_urls = get_song_urls(playlist_info, 3, status_callback=self.progress_log) # concurrent_limit=3
            
            self.log(f"Found {len(download_urls)} matching videos. Starting download...")
            
            # download_from_urls(urls, output_dir, audio_format, title_first, download_archive)
            try:
                # Default to m4a as requested by user previously, though core.py's implementation might differ slightly
                download_from_urls(download_urls, self.download_dir, "m4a", False, None, status_callback=self.progress_log)
                self.log("QQ Playlist Download Completed Successfully!")
                messagebox.showinfo("Success", "QQ Playlist Download Complete!")
            except Exception as e:
                 self.log(f"Error during download: {e}")
                 raise e

        except Exception as e:
            self.log(f"Error downloading QQ playlist: {e}")
            self.log(traceback.format_exc())
            messagebox.showerror("Error", f"Download occurred: {e}")
        finally:
            self.cleanup_directory()
            self.qq_dl_btn.configure(state="normal")


    # --- Search Tab ---
    def setup_search_tab(self):
        self.tab_search.grid_columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(self.tab_search, placeholder_text="Enter Song Name (e.g. 'Lady Gaga Poker Face')")
        self.search_entry.grid(row=0, column=0, padx=20, pady=20, sticky="ew")

        self.search_btn = ctk.CTkButton(self.tab_search, text="Search", command=self.start_search)
        self.search_btn.grid(row=1, column=0, padx=20, pady=10)

        self.results_frame = ctk.CTkScrollableFrame(self.tab_search, height=200)
        self.results_frame.grid(row=2, column=0, padx=20, pady=10, sticky="nsew")

        self.selected_song = ctk.StringVar(value="")

    def start_search(self):
        query = self.search_entry.get()
        if not query:
            return
        
        self.search_btn.configure(state="disabled")
        self.log(f"Searching for: {query}...")
        
        # Clear previous results
        for widget in self.results_frame.winfo_children():
            widget.destroy()

        thread = threading.Thread(target=self.run_search, args=(query,))
        thread.start()

    def run_search(self, query):
        try:
            yt = YTMusic()
            results = yt.search(query, filter="songs")
            
            # Update UI on main thread (ctk usually handles this ok, but purely it should be queued)
            # We'll just create widgets here, keeping it simple.
            if not results:
                self.log("No results found.")
                return

            self.log(f"Found {len(results)} results.")

            for res in results[:10]: # Top 10
                title = res.get('title', 'Unknown')
                artist = 'Unknown'
                if 'artists' in res and res['artists']:
                    artist = ", ".join([a['name'] for a in res['artists']])
                video_id = res['videoId']
                duration = res.get('duration', 'N/A')

                display_text = f"{title} - {artist} ({duration})"
                
                # Radio button or Button? Button to download directly is easier?
                # Or select then download. Let's do select then download style if preferred, 
                # but "Click to Download" is faster for user.
                
                # Let's simple "Download" button next to label
                row_frame = ctk.CTkFrame(self.results_frame)
                row_frame.pack(fill="x", padx=5, pady=5)
                
                lbl = ctk.CTkLabel(row_frame, text=display_text, anchor="w")
                lbl.pack(side="left", padx=10, fill="x", expand=True)

                btn = ctk.CTkButton(row_frame, text="Download", width=100, 
                                    command=lambda vid=video_id, t=title: self.download_single_song(vid, t))
                btn.pack(side="right", padx=10)

        except Exception as e:
            self.log(f"Search error: {e}")
        finally:
            self.search_btn.configure(state="normal")

    def download_single_song(self, video_id, title):
        url = f"https://music.youtube.com/watch?v={video_id}"
        self.log(f"Queued download: {title}")
        
        thread = threading.Thread(target=self.run_single_download, args=(url, title))
        thread.start()

    def cleanup_directory(self):
        try:
            for filename in os.listdir(self.download_dir):
                if filename.endswith(".temp.mp3") or filename.endswith(".temp.m4a") or filename.endswith(".part"):
                    try:
                        os.remove(os.path.join(self.download_dir, filename))
                        self.log(f"Cleaned up temp file: {filename}")
                    except Exception as e:
                        print(f"Failed to delete {filename}: {e}")
        except Exception as e:
            print(f"Error cleaning directory: {e}")

    def run_single_download(self, url, title):
        try:
            from core import download_from_urls
            self.log(f"Downloading {title}...")
            download_from_urls([url], self.download_dir, "m4a", False, None, status_callback=self.progress_log)
            self.log(f"Successfully downloaded: {title}")
            messagebox.showinfo("Success", f"Downloaded: {title}")
        except Exception as e:
            self.log(f"Error downloading {title}: {e}")
            self.log(traceback.format_exc())
            messagebox.showerror("Error", f"Download occurred: {e}")
        finally:
            self.cleanup_directory()

    # --- YouTube Tab ---
    def setup_youtube_tab(self):
        self.tab_youtube.grid_columnconfigure(0, weight=1)
        
        self.yt_url_entry = ctk.CTkEntry(self.tab_youtube, placeholder_text="Enter YouTube Video URL (e.g. https://www.youtube.com/watch?v=...)")
        self.yt_url_entry.grid(row=0, column=0, padx=20, pady=20, sticky="ew")

        self.yt_dl_btn = ctk.CTkButton(self.tab_youtube, text="Download from YouTube", command=self.start_youtube_download)
        self.yt_dl_btn.grid(row=1, column=0, padx=20, pady=10)
    
    def start_youtube_download(self):
        url = self.yt_url_entry.get()
        if not url:
            messagebox.showerror("Error", "Please enter a URL")
            return
            
        self.yt_dl_btn.configure(state="disabled")
        self.log("Starting YouTube download...")
        
        thread = threading.Thread(target=self.run_youtube_download, args=(url,))
        thread.start()
        
    def run_youtube_download(self, url):
        try:
            from core import download_from_urls
            self.log(f"Downloading from URL: {url}...")
            
            # download_from_urls expects a list
            download_from_urls([url], self.download_dir, "m4a", False, None, status_callback=self.progress_log)
            
            self.log("YouTube Download Completed Successfully!")
            messagebox.showinfo("Success", "Download Complete!")
        except Exception as e:
            self.log(f"Error downloading YouTube video: {e}")
            self.log(traceback.format_exc())
            messagebox.showerror("Error", f"Download occurred: {e}")
        finally:
            self.cleanup_directory()
            self.yt_dl_btn.after(0, lambda: self.yt_dl_btn.configure(state="normal"))


if __name__ == "__main__":
    app = SpotifyDownloaderApp()
    app.mainloop()
