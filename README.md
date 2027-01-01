# Meme Generator

Day 11 of a 99-projects series — an original, dependency-free Python meme
generator. No code or images copied from any reference repository; the
project list was inspiration only. Templates are simple colour panels, so
everything runs offline with no API key and no image library, and each meme
renders to a self-contained SVG you can open in any browser.

## Features

- Five built-in templates (midnight, sunrise, forest, neon arcade, paper
  note), each with a background, accent colour and search tags
- Add your own templates; filter by tag; pick one at random with a seed
- Classic top/bottom captions, upper-cased, word-wrapped and auto-sized so
  long text still fits the panel
- Render any meme to SVG (caption text is HTML-escaped)
- Like memes, see what is trending, search by caption or template
- Alt text for screen readers (also embedded as the SVG title) and a
  ready-to-paste share caption with hashtags
- Save/load templates and memes as JSON

## How to use

You need Python 3.10 or newer. There is nothing to install.

1. Clone the repository and move into it:

   ```bash
   git clone https://github.com/DRArto/meme-generator.git
   cd meme-generator
   ```

2. Run the built-in demo:

   ```bash
   python3 meme.py
   ```

   Example output:

   ```text
   5 templates, 2 memes
   [midnight-thoughts] One more episode, I said / It is now 3 AM (7 likes)
   [sunrise-win] Woke up at 5 AM / Day 11 of building in public (3 likes)
   SVG preview: 901 characters
   ```

3. See the templates you can use:

   ```bash
   python3 meme.py --list-templates
   ```

4. Make your own meme and save it as an SVG file, then open that file in a
   browser:

   ```bash
   python3 meme.py --template neon-arcade --top "Final boss" --bottom "One HP left" --output my-meme.svg
   ```

   Options:

   - `--template NAME` — template name from step 3 (default
     `midnight-thoughts`)
   - `--top TEXT` — top caption
   - `--bottom TEXT` — bottom caption
   - `--output FILE` — write the SVG to a file; without it, the SVG is
     printed to the terminal

5. Run the tests:

   ```bash
   python3 -m unittest discover -s tests -v
   ```

See `examples/sample_memes.json` for the JSON save format.
