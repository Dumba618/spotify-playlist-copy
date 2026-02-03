# Spotify Playlist Copy Tool - Setup & Usage Guide

## How It Works

The script automates copying tracks from one Spotify playlist to another:

1. **Authentication**: Uses OAuth 2.0 with Spotify Web API (credentials from environment variables)
2. **Track Fetching**: Retrieves all tracks from source playlist, handling pagination (100 tracks per API call)
3. **Deduplication**: Compares with destination playlist to identify new tracks only
4. **Filtering**: Automatically skips local files (uncached tracks) that can't be shared
5. **Batch Addition**: Adds new tracks in batches of 100 (Spotify API limit)
6. **Idempotent**: Safe to run multiple times - only adds tracks not already present

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

Or manually:
```bash
pip install spotipy python-dotenv
```

### 2. Create a Spotify Developer Application

1. Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
2. Log in (create account if needed)
3. Accept the terms and create an app
4. Note your:
   - **Client ID**
   - **Client Secret**
5. Go to "Edit Settings" and set **Redirect URI** to: `http://localhost:8888/callback`

### 3. Set Environment Variables

**Option A: Using .env file (Easy)**

Create a `.env` file in the same directory as the script:

```env
SPOTIPY_CLIENT_ID=your_client_id_here
SPOTIPY_CLIENT_SECRET=your_client_secret_here
SPOTIPY_REDIRECT_URI=http://localhost:8888/callback
```

Load it before running:
```bash
# On Windows PowerShell:
Get-Content .env | ForEach-Object { if ($_ -ne "" -and -not $_.StartsWith("#")) { $parts = $_.Split("="); $ENV:$parts[0] = $parts[1] } }

# Or on Command Prompt:
for /f "tokens=*" %%i in (.env) do set %%i
```

**Option B: Set via Command Line**

```bash
# Windows PowerShell:
$env:SPOTIPY_CLIENT_ID = "your_client_id"
$env:SPOTIPY_CLIENT_SECRET = "your_client_secret"
$env:SPOTIPY_REDIRECT_URI = "http://localhost:8888/callback"

# Windows Command Prompt:
set SPOTIPY_CLIENT_ID=your_client_id
set SPOTIPY_CLIENT_SECRET=your_client_secret
set SPOTIPY_REDIRECT_URI=http://localhost:8888/callback
```

**Option C: System Environment Variables**

Set permanently in Windows Settings → Environment Variables → User variables.

### 4. Get Your Playlist IDs

**Option A: From Spotify URL**
- Right-click playlist → "Copy Link to Playlist"
- URL will look like: `https://open.spotify.com/playlist/5ZUZvxoKqCKvp6BqfHPb56?si=...`
- Playlist ID is the long alphanumeric string after `/playlist/`

**Option B: From Desktop App**
- Right-click playlist → "Copy Spotify URI"
- URI looks like: `spotify:playlist:5ZUZvxoKqCKvp6BqfHPb56`
- Playlist ID is after the last colon

## Usage

### First Run (OAuth Authentication)

On first run, a browser window will open asking you to authorize the app:

```bash
python spotify_playlist_copy.py <source_playlist> <destination_playlist>
```

1. Click **Agree** to authorize
2. You'll be redirected to `localhost:8888`
3. The script continues automatically
4. Authentication token is cached in `.spotipyrc`

### Subsequent Runs

Just run the command again - it uses the cached token:

```bash
python spotify_playlist_copy.py <source_playlist> <destination_playlist>
```

## Examples

**Using Playlist IDs:**
```bash
python spotify_playlist_copy.py 5ZUZvxoKqCKvp6BqfHPb56 2o5DbZ3PJXHXhWyDHvGl5Q
```

**Using Full URLs:**
```bash
python spotify_playlist_copy.py "https://open.spotify.com/playlist/5ZUZvxoKqCKvp6BqfHPb56?si=..." "https://open.spotify.com/playlist/2o5DbZ3PJXHXhWyDHvGl5Q?si=..."
```

**Mixed:**
```bash
python spotify_playlist_copy.py 5ZUZvxoKqCKvp6BqfHPb56 "https://open.spotify.com/playlist/2o5DbZ3PJXHXhWyDHvGl5Q"
```

## Output Example

```
📋 Extracting playlist IDs...
  Source:      5ZUZvxoKqCKvp6BqfHPb56
  Destination: 2o5DbZ3PJXHXhWyDHvGl5Q

🔐 Authenticating with Spotify...
  ✓ Authentication successful

📊 Fetching playlist information...
  Source:      'My Favorite Songs' (250 tracks)
  Destination: 'Backup Playlist' (150 tracks)

🎵 Fetching tracks from source playlist...
  ✓ Found 250 tracks

🎵 Fetching tracks from destination playlist...
  ✓ Found 150 tracks

🔄 Processing tracks...
  Source tracks (non-local):      248
  Destination tracks (non-local): 148
  Local files skipped:            2

📈 Comparison:
  Already in destination:   140
  Need to add:              108

➕ Adding new tracks to destination playlist...
  ✓ Added batch 1: 100 tracks
  ✓ Added batch 2: 8 tracks

============================================================
✅ SUMMARY
============================================================
Source playlist tracks found:  248
Already in destination:        140
Newly added to destination:    108
============================================================
✓ Successfully copied 108 new track(s)!
```

## Important Notes

- **Permissions**: Your Spotify account must own or have editor access to the destination playlist
- **Idempotent**: Running multiple times is safe - only new tracks are added
- **Large Playlists**: Handles playlists with 1000+ tracks efficiently
- **Local Files**: Skipped automatically (can't be added to other playlists)
- **Duplicates**: Prevented - tracks already in destination won't be re-added
- **Rate Limiting**: If you hit Spotify's rate limit, wait a minute and try again

## Troubleshooting

**"Environment variable 'SPOTIPY_CLIENT_ID' is not set"**
- Verify all three environment variables are set correctly
- Check for typos in variable names
- Restart terminal after setting environment variables

**"Redirect URI mismatch"**
- Ensure your Spotify app settings match the `SPOTIPY_REDIRECT_URI` exactly
- Default is `http://localhost:8888/callback`

**"The access token expired"**
- Delete `.spotipyrc` file to reset the cache
- Re-run the script to re-authenticate

**"Playlist not found"**
- Verify the playlist ID is correct
- Ensure you have access to the playlist (public or you're the owner/editor)

## License

Free to use and modify.
