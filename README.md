# Agenta

Agenta is a desktop voice assistant prototype. It records audio from your
microphone, transcribes it with [Deepgram](https://deepgram.com/), and sends
the transcript to an [OpenAI Assistant](https://platform.openai.com/docs/assistants/overview)
for a response, which is displayed in a small Tkinter window.

## How it works

`Agenta.ipynb` runs a continuous loop with two background threads:

1. **Recording** — captures microphone audio in fixed-length chunks via
   [PyAudio](https://pypi.org/project/PyAudio/) and queues them for
   processing.
2. **Processing** — writes each chunk to a temporary WAV file, sends it to
   Deepgram for transcription, then forwards the running transcript to an
   OpenAI Assistant and displays the reply in the GUI.

Click **Stop** in the window to end the session.

## Requirements

- Python 3.9+
- A working microphone
- A [Deepgram](https://deepgram.com/) API key
- An [OpenAI](https://platform.openai.com/) API key and an existing
  [Assistant ID](https://platform.openai.com/docs/assistants/overview)
- On Linux, PyAudio requires PortAudio's development headers, e.g.
  `sudo apt-get install portaudio19-dev`

## Setup

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Configure your credentials. Copy `.env.example` to `.env` and fill in
   your own values:

   ```bash
   cp .env.example .env
   ```

   ```
   DEEPGRAM_API_KEY=your-deepgram-api-key
   OPENAI_API_KEY=your-openai-api-key
   OPENAI_ASSISTANT_ID=your-openai-assistant-id
   ```

   `.env` is git-ignored — never commit real API keys.

3. Run the notebook:

   ```bash
   jupyter notebook Agenta.ipynb
   ```

   and execute all cells, or convert it to a script with
   `jupyter nbconvert --to script Agenta.ipynb` and run it directly.

## Security note

Earlier versions of this repository had live API keys committed directly in
`Agenta.ipynb`. Those keys have been removed from the code in favor of
environment variables, but **anyone who previously had access to this
repository's history should treat those keys as compromised and rotate
them** in the Deepgram and OpenAI dashboards.

## License

[MIT](LICENSE)
