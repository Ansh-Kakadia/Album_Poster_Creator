import re
from dataclasses import dataclass
from config import get_spotify_credentials
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials



@dataclass
class album_metadata:
    '''Structured representation of a spotify album'''
    name: str
    artists: list[str]
    total_tracks: int
    track_names: list[str]
    cover_url: str | None
    scannable_code_url: str

    def summary(self) -> str:
        """Human-readable summary useful for prompt building."""
        lines = [
            f"Album: {self.name}",
            f"Artist(s): {', '.join(self.artists)}",
            f"Tracks ({self.total_tracks}): {', '.join(self.track_names)}",
        ]
        return "\n".join(lines)


def get_album_id(url: str) -> str:
    '''gets the album id from the given url. Raises a ValueError if the url is invalid'''
    album_id = re.search(r"album[/:]([A-Za-z0-9]{22})", url)
    if not album_id:
        raise ValueError(f"invalid url: {url}")
    print(album_id)
    return album_id.group(1)

def fetch_album_metadata(url: str) -> album_metadata:
    '''creates a album_metadata from the given url. Raises a ValueError if the url is invalid'''
    client_id, client_secret = get_spotify_credentials()
    
    sp = spotipy.Spotify(auth_manager=SpotifyClientCredentials(client_id=client_id, client_secret=client_secret))
    
    album_id = get_album_id(url)
    album = sp.album(album_id=album_id)
    
    if not album:
        raise ValueError(f"no album found with id {album_id}")
    
    artist_names = [a["name"] for a in album["artists"]]

    track_names = [track["name"] for track in album["tracks"]["items"]]
    
    cover_url = None
    if album.get("images"):
        cover_url = album["images"][0]["url"]
    
    scannable_code_url = "https://scannables.scdn.co/uri/plain/jpeg/000000/white/640/spotify:album:" + album_id
    
    return album_metadata(album["name"], artist_names, len(track_names), track_names, cover_url, scannable_code_url)