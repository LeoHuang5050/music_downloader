import asyncio
from qqmusic_api.songlist import get_songlist
from ytmusicapi import YTMusic
import json

PLAYLIST_ID = 9508291287
TARGET_SONG = "春秋"

def debug_matching():
    print(f"Fetching QQ Playlist {PLAYLIST_ID}...")
    try:
        songs = asyncio.run(get_songlist(PLAYLIST_ID))
    except Exception as e:
        print(f"Error fetching playlist: {e}")
        return

    # Find the song
    target_song_info = None
    for song in songs:
        title = song.get('name') or song.get('title')
        if title == TARGET_SONG:
            artists_list = song.get('singer', [])
            artist = "Unknown"
            if artists_list:
                artist = artists_list[0].get('name', 'Unknown')
            target_song_info = {"title": title, "artist": artist}
            break
    
    if not target_song_info:
        print(f"Song '{TARGET_SONG}' not found in playlist.")
        return

    print(f"\n[QQ Music Info]")
    print(f"Title: {target_song_info['title']}")
    print(f"Artist: {target_song_info['artist']}")
    
    # Construct query
    query = f"{target_song_info['title']} {target_song_info['artist']}"
    print(f"\n[YouTube Music Search - No Filter (Current Logic)]")
    yt = YTMusic()
    data = yt.search(query)
    
    print(f"\n[Search Results - Top 5]")
    for i, entry in enumerate(data[:5]):
        print(f"Result {i+1}:")
        print(f"  Title: {entry.get('title')}")
        print(f"  Type: {entry.get('resultType')}")
        print(f"  VideoID: {entry.get('videoId')}")
        artists = entry.get('artists', [])
        artist_names = ", ".join([a.get('name') for a in artists])
        print(f"  Artists: {artist_names}")
        print("-" * 30)

    # Test with filter="songs"
    print(f"\n[YouTube Music Search - filter='songs']")
    data_filtered = yt.search(query, filter="songs")
    for i, entry in enumerate(data_filtered[:5]):
        print(f"Result {i+1}:")
        print(f"  Title: {entry.get('title')}")
        print(f"  Type: {entry.get('resultType')}")
        print(f"  VideoID: {entry.get('videoId')}")
        artists = entry.get('artists', [])
        artist_names = ", ".join([a.get('name') for a in artists])
        print(f"  Artists: {artist_names}")
        print("-" * 30)
    
    # Simulate filtering logic from core.py
    songs_only = [entry for entry in data if entry["resultType"] == "song"]
    
    print(f"\n[Matching Logic]")
    if songs_only:
        match = songs_only[0]
        print(f"Selected (ResultType='song' priority):")
        print(f"  Title: {match.get('title')}")
        print(f"  VideoID: {match.get('videoId')}")
    elif data:
        top_result = data[0]
        print(f"Selected (Fallback to top result):")
        print(f"  Title: {top_result.get('title')}")
        print(f"  VideoID: {top_result.get('videoId')}")
    else:
        print("No match found.")

if __name__ == "__main__":
    debug_matching()
