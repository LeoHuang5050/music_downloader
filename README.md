<div align="center">  
  <h1>Spotify & QQ Music Downloader</h1>
  <p>A graphical user interface extension of the original spotify-downloader with additional features.</p>
</div> 

## 📝 Description

This project is an extended GUI application based on the original [spotify-downloader](https://github.com/invzfnc/spotify-downloader) repository. The base downloading functionality comes from the original repo, while this version provides a user-friendly interface and extended capabilities for better ease of use.

## ✨ Features

This application supports four main features:

1. **Spotify Playlist Download**: Download entire Spotify playlists in high quality.
   **(Example: `https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M`)**
2. **QQ Music Playlist Download**: Download playlists directly from QQ Music.
   **(Example: `https://y.qq.com/n/ryqq/playlist/7836640573`)**
3. **Song Name Search Download**: Search for specific song names and download them easily.
   **(Example: `Never Gonna Give You Up`)**
4. **Direct YouTube Link Download**: Download audio directly using YouTube video URLs.
   **(Example: `https://www.youtube.com/watch?v=dQw4w9WgXcQ`)**

## 🚀 How to Use (Compilation & Execution)

To use this application, you can compile the source code into a standalone executable (`.exe`) file.

### Prerequisites

1. Ensure **Python** (3.8 or higher) is installed on your system.
2. **FFmpeg**: [Download FFmpeg](https://ffmpeg.org/download.html) and extract `ffmpeg.exe` and `ffprobe.exe` into a new folder named `ffmpeg_bin` in the project's root directory.
3. Clone or download this repository to your local machine.

### Compilation Steps

1. **Install dependencies**: Open a command prompt or terminal in the project directory and install the required Python packages:

   ```sh
   pip install -r requirements.txt
   ```

2. **Compile the executable**: Build the executable using PyInstaller with the provided specification file (`SpotifyDownloader.spec`). This spec file includes all necessary configurations:

   ```sh
   pyinstaller SpotifyDownloader.spec
   ```

3. **Run the program**: Once the compilation is complete, PyInstaller will create a `dist` folder. Navigate into the `dist` folder and simply double-click **`SpotifyDownloader.exe`** to launch the application.

## 🙏 Credits

- The core Spotify downloading functionality and the foundation of this project is sourced from [invzfnc/spotify-downloader](https://github.com/invzfnc/spotify-downloader). This repository merely serves as an extension to provide a GUI and extra features tailored for desktop use.
- Original Icon designed by [exia098](https://www.artstation.com/exia098).

## 📄 License

This software is licensed under the [MIT License](LICENSE).
