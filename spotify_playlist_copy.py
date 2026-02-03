#!/usr/bin/env python3
"""
Spotify Playlist Copy Tool
Copies tracks from one Spotify playlist to another using the Web API.

Features:
- OAuth authentication with environment variables
- Handles pagination for large playlists (1000+ tracks)
- Skips duplicates and local files
- Adds tracks in batches of 100 (Spotify API limit)
- Idempotent behavior (safe to run repeatedly)
- Detailed summary output

Usage:
    python spotify_playlist_copy.py <source_playlist> <destination_playlist>

Arguments:
    source_playlist:      Playlist ID or full URL (https://open.spotify.com/playlist/...)
    destination_playlist: Playlist ID or full URL
"""

import os
import sys
import re
from typing import List, Set, Dict, Optional
import spotipy
from spotipy.oauth2 import SpotifyOAuth


# ============================================================================
# Configuration and Initialization
# ============================================================================

def get_spotify_client() -> spotipy.Spotify:
    """
    Initialize and authenticate the Spotify API client using OAuth.
    
    Environment variables required:
    - SPOTIPY_CLIENT_ID
    - SPOTIPY_CLIENT_SECRET
    - SPOTIPY_REDIRECT_URI
    
    Returns:
        spotipy.Spotify: Authenticated Spotify client
        
    Raises:
        ValueError: If environment variables are not set
    """
    required_env_vars = ['SPOTIPY_CLIENT_ID', 'SPOTIPY_CLIENT_SECRET', 'SPOTIPY_REDIRECT_URI']
    
    for var in required_env_vars:
        if not os.getenv(var):
            raise ValueError(
                f"Environment variable '{var}' is not set. "
                f"Please set all required variables: {', '.join(required_env_vars)}"
            )
    
    # OAuth scope: need to modify playlists
    scope = "playlist-modify-public playlist-modify-private"
    
    auth_manager = SpotifyOAuth(
        client_id=os.getenv('SPOTIPY_CLIENT_ID'),
        client_secret=os.getenv('SPOTIPY_CLIENT_SECRET'),
        redirect_uri=os.getenv('SPOTIPY_REDIRECT_URI'),
        scope=scope,
        cache_path=".spotipyrc"
    )
    
    return spotipy.Spotify(auth_manager=auth_manager)


# ============================================================================
# Playlist ID Extraction and Validation
# ============================================================================

def extract_playlist_id(playlist_input: str) -> str:
    """
    Extract playlist ID from either a playlist ID or full Spotify URL.
    
    Supported formats:
    - Playlist ID: "5ZUZvxoKqCKvp6BqfHPb56"
    - Spotify URL: "https://open.spotify.com/playlist/5ZUZvxoKqCKvp6BqfHPb56?si=..."
    
    Args:
        playlist_input: Playlist ID or URL
        
    Returns:
        str: Extracted playlist ID
        
    Raises:
        ValueError: If input is not a valid playlist ID or URL
    """
    # Try to extract ID from URL first
    match = re.search(r'playlist/([a-zA-Z0-9]+)', playlist_input)
    if match:
        return match.group(1)
    
    # If not a URL, assume it's a direct playlist ID (alphanumeric)
    if re.match(r'^[a-zA-Z0-9]+$', playlist_input):
        return playlist_input
    
    raise ValueError(
        f"Invalid playlist input: '{playlist_input}'. "
        f"Expected a playlist ID or Spotify URL."
    )


# ============================================================================
# Track Fetching with Pagination
# ============================================================================

def fetch_all_playlist_tracks(sp: spotipy.Spotify, playlist_id: str) -> List[Dict]:
    """
    Fetch all tracks from a playlist, handling pagination.
    
    The Spotify API returns a maximum of 100 tracks per request.
    This function handles pagination to retrieve all tracks.
    
    Args:
        sp: Authenticated Spotify client
        playlist_id: ID of the playlist to fetch tracks from
        
    Returns:
        List[Dict]: List of track objects with track details
        
    Raises:
        spotipy.exceptions.SpotifyException: If API request fails
    """
    all_tracks = []
    offset = 0
    limit = 100
    
    while True:
        # Fetch a batch of tracks
        results = sp.playlist_tracks(
            playlist_id=playlist_id,
            offset=offset,
            limit=limit,
            fields="items(track(id,name,uri,is_local)),next"
        )
        
        # Add tracks to our collection
        all_tracks.extend(results['items'])
        
        # Check if there are more tracks to fetch
        if results['next'] is None:
            break
        
        offset += limit
    
    return all_tracks


# ============================================================================
# Track Processing and Deduplication
# ============================================================================

def get_track_ids_from_items(track_items: List[Dict]) -> Set[str]:
    """
    Extract track IDs from playlist track items.
    
    Filters out local files (is_local = True) since they cannot be added
    to other playlists.
    
    Args:
        track_items: List of track item objects from Spotify API
        
    Returns:
        Set[str]: Set of track IDs (excludes local files)
    """
    track_ids = set()
    
    for item in track_items:
        track = item.get('track')
        if track and not track.get('is_local', False):
            track_ids.add(track['id'])
    
    return track_ids


def get_tracks_to_add(
    source_track_ids: Set[str],
    destination_track_ids: Set[str]
) -> List[str]:
    """
    Determine which tracks need to be added.
    
    Args:
        source_track_ids: Set of track IDs in source playlist
        destination_track_ids: Set of track IDs already in destination
        
    Returns:
        List[str]: Track IDs that need to be added (not duplicates)
    """
    # Return tracks in source that are NOT in destination
    new_track_ids = list(source_track_ids - destination_track_ids)
    return sorted(new_track_ids)  # Sort for consistency


# ============================================================================
# Track Addition with Batching
# ============================================================================

def add_tracks_to_playlist(
    sp: spotipy.Spotify,
    playlist_id: str,
    track_ids: List[str],
    batch_size: int = 100
) -> int:
    """
    Add tracks to a playlist in batches.
    
    The Spotify API has a limit of 100 tracks per add request.
    This function handles batching to add all tracks.
    
    Args:
        sp: Authenticated Spotify client
        playlist_id: ID of destination playlist
        track_ids: List of track IDs to add
        batch_size: Number of tracks per batch (default 100, Spotify limit)
        
    Returns:
        int: Number of tracks successfully added
        
    Raises:
        spotipy.exceptions.SpotifyException: If API request fails
    """
    if not track_ids:
        return 0
    
    tracks_added = 0
    
    # Process tracks in batches
    for i in range(0, len(track_ids), batch_size):
        batch = track_ids[i:i + batch_size]
        
        try:
            sp.playlist_add_items(playlist_id, batch)
            tracks_added += len(batch)
            print(f"  ✓ Added batch {i // batch_size + 1}: {len(batch)} tracks")
        except Exception as e:
            print(f"  ✗ Error adding batch {i // batch_size + 1}: {str(e)}")
            raise
    
    return tracks_added


# ============================================================================
# Playlist Information Display
# ============================================================================

def get_playlist_info(sp: spotipy.Spotify, playlist_id: str) -> Dict:
    """
    Fetch basic information about a playlist.
    
    Args:
        sp: Authenticated Spotify client
        playlist_id: ID of the playlist
        
    Returns:
        Dict: Playlist information (name, owner, track count)
    """
    playlist = sp.playlist(playlist_id, fields="name,owner(display_name),tracks(total)")
    return {
        'name': playlist['name'],
        'owner': playlist['owner']['display_name'],
        'total_tracks': playlist['tracks']['total']
    }


# ============================================================================
# Main Execution
# ============================================================================

def main():
    """
    Main execution function.
    Orchestrates the playlist copy process.
    """
    # Validate arguments
    if len(sys.argv) != 3:
        print("Usage: python spotify_playlist_copy.py <source_playlist> <destination_playlist>")
        print()
        print("Arguments:")
        print("  source_playlist:      Playlist ID or full Spotify URL")
        print("  destination_playlist: Playlist ID or full Spotify URL")
        print()
        print("Examples:")
        print("  python spotify_playlist_copy.py 5ZUZvxoKqCKvp6BqfHPb56 2o5DbZ3PJXHXhWyDHvGl5Q")
        print("  python spotify_playlist_copy.py 'https://open.spotify.com/playlist/5ZUZvxoKqCKvp6BqfHPb56' ...")
        sys.exit(1)
    
    source_input = sys.argv[1]
    destination_input = sys.argv[2]
    
    try:
        # Extract playlist IDs
        print("📋 Extracting playlist IDs...")
        source_playlist_id = extract_playlist_id(source_input)
        destination_playlist_id = extract_playlist_id(destination_input)
        
        print(f"  Source:      {source_playlist_id}")
        print(f"  Destination: {destination_playlist_id}")
        print()
        
        # Initialize Spotify client
        print("🔐 Authenticating with Spotify...")
        sp = get_spotify_client()
        print("  ✓ Authentication successful")
        print()
        
        # Get playlist information
        print("📊 Fetching playlist information...")
        source_info = get_playlist_info(sp, source_playlist_id)
        destination_info = get_playlist_info(sp, destination_playlist_id)
        
        print(f"  Source:      '{source_info['name']}' ({source_info['total_tracks']} tracks)")
        print(f"  Destination: '{destination_info['name']}' ({destination_info['total_tracks']} tracks)")
        print()
        
        # Fetch all tracks
        print("🎵 Fetching tracks from source playlist...")
        source_track_items = fetch_all_playlist_tracks(sp, source_playlist_id)
        print(f"  ✓ Found {len(source_track_items)} tracks")
        
        print("🎵 Fetching tracks from destination playlist...")
        destination_track_items = fetch_all_playlist_tracks(sp, destination_playlist_id)
        print(f"  ✓ Found {len(destination_track_items)} tracks")
        print()
        
        # Extract track IDs (filtering out local files)
        print("🔄 Processing tracks...")
        source_track_ids = get_track_ids_from_items(source_track_items)
        destination_track_ids = get_track_ids_from_items(destination_track_items)
        
        # Count local files that were filtered out
        local_files_in_source = len(source_track_items) - len(source_track_ids)
        
        print(f"  Source tracks (non-local):      {len(source_track_ids)}")
        print(f"  Destination tracks (non-local): {len(destination_track_ids)}")
        if local_files_in_source > 0:
            print(f"  Local files skipped:            {local_files_in_source}")
        print()
        
        # Determine tracks to add
        tracks_to_add = get_tracks_to_add(source_track_ids, destination_track_ids)
        already_in_destination = len(source_track_ids) - len(tracks_to_add)
        
        print(f"📈 Comparison:")
        print(f"  Already in destination:   {already_in_destination}")
        print(f"  Need to add:              {len(tracks_to_add)}")
        print()
        
        # Add new tracks
        if tracks_to_add:
            print("➕ Adding new tracks to destination playlist...")
            tracks_added = add_tracks_to_playlist(sp, destination_playlist_id, tracks_to_add)
            print()
        else:
            print("✓ No new tracks to add")
            print()
            tracks_added = 0
        
        # Summary
        print("=" * 60)
        print("✅ SUMMARY")
        print("=" * 60)
        print(f"Source playlist tracks found:  {len(source_track_ids)}")
        print(f"Already in destination:        {already_in_destination}")
        print(f"Newly added to destination:    {tracks_added}")
        print("=" * 60)
        
        if tracks_added > 0:
            print(f"✓ Successfully copied {tracks_added} new track(s)!")
        else:
            print("✓ Destination playlist is up to date!")
        
        return 0
        
    except ValueError as e:
        print(f"❌ Input Error: {str(e)}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"❌ Error: {str(e)}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
