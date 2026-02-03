#!/usr/bin/env python3
"""
Quick setup helper for Spotify Playlist Copy Tool
Validates environment variables and dependencies
"""

import sys
import os


def check_environment():
    """Check if all required environment variables are set."""
    print("🔍 Checking environment variables...")
    
    required_vars = {
        'SPOTIPY_CLIENT_ID': 'Spotify Client ID',
        'SPOTIPY_CLIENT_SECRET': 'Spotify Client Secret',
        'SPOTIPY_REDIRECT_URI': 'Spotify Redirect URI'
    }
    
    missing = []
    for var, description in required_vars.items():
        if os.getenv(var):
            print(f"  ✓ {var}")
        else:
            print(f"  ✗ {var} - NOT SET")
            missing.append(var)
    
    if missing:
        print(f"\n❌ Missing environment variables: {', '.join(missing)}")
        print("\nTo set them:")
        print("  1. Create a .env file with:")
        for var in missing:
            print(f"     {var}=<your_value>")
        print("  2. Or set them in your shell before running the script")
        return False
    
    print("✓ All environment variables set!\n")
    return True


def check_dependencies():
    """Check if required Python packages are installed."""
    print("📦 Checking dependencies...")
    
    required = {
        'spotipy': 'Spotify API wrapper',
        'dotenv': 'Environment variable loader'
    }
    
    missing = []
    for package, description in required.items():
        try:
            __import__(package if package != 'dotenv' else 'dotenv')
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package} - NOT INSTALLED")
            missing.append(package)
    
    if missing:
        print(f"\n❌ Missing packages: {', '.join(missing)}")
        print("\nInstall with:")
        print("  pip install -r requirements.txt")
        return False
    
    print("✓ All dependencies installed!\n")
    return True


def main():
    """Run all checks."""
    print("=" * 60)
    print("Spotify Playlist Copy Tool - Setup Check")
    print("=" * 60 + "\n")
    
    env_ok = check_environment()
    deps_ok = check_dependencies()
    
    if env_ok and deps_ok:
        print("=" * 60)
        print("✅ Setup is complete! You're ready to go.")
        print("=" * 60)
        print("\nRun the script with:")
        print("  python spotify_playlist_copy.py <source> <destination>")
        return 0
    else:
        print("=" * 60)
        print("❌ Setup incomplete. Please fix the issues above.")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())
