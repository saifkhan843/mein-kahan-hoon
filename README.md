# Mein Kahan Hoon (میں کہاں ہوں)

An Urdu location finder that shows nearby landmarks on a map and reads a short Urdu description aloud.

## Features

- Shows the user's location on a map
- Creates a shareable WhatsApp location link
- Finds nearby landmarks through OpenStreetMap
- Uses Gemini to generate an Urdu description
- Uses gTTS to read the description aloud

## Run locally

1. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`, then add a Gemini API key.

3. Start the app:

   ```powershell
   streamlit run app.py
   ```

## Privacy and limits

The app sends the user's coordinates to OpenStreetMap's Overpass service to find nearby landmarks. No turn-by-turn directions are provided. Landmark availability depends on OpenStreetMap coverage.
