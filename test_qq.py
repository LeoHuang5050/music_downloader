
import asyncio
from qqmusic_api.songlist import get_songlist

async def main():
    # Sample playlist ID
    tid = 8848777934 
    # Try the one form search result: 4100249474
    tid = 4100249474
    
    print(f"Fetching playlist {tid}...")
    try:
        songs = await get_songlist(tid)
        print(f"Found {len(songs)} songs.")
        if songs:
            first_song = songs[0]
            print("First song data:")
            # Print keys to understand structure
            print(first_song.keys())
            print(first_song)
            
            # Try to extract title and artist
            title = first_song.get('name') or first_song.get('title')
            artists = first_song.get('singer', [])
            artist_names = [a.get('name') for a in artists]
            print(f"Song: {title} - {', '.join(artist_names)}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
