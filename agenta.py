"""Agenta: records microphone audio, transcribes it with Deepgram, and gets
a response from an OpenAI Assistant, shown in a small Tkinter window.

Usage:
    python agenta.py

Requires DEEPGRAM_API_KEY, OPENAI_API_KEY, and OPENAI_ASSISTANT_ID to be set
(e.g. via a local .env file). See README.md for setup instructions.
"""

import os
import queue
import threading
import time
import tkinter as tk
import wave
from tkinter import ttk

import openai
import pyaudio
from deepgram import (
    DeepgramClient,
    DeepgramClientOptions,
    FileSource,
    PrerecordedOptions,
)
from dotenv import load_dotenv

load_dotenv()

DEEPGRAM_API_KEY = os.environ.get("DEEPGRAM_API_KEY")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
ASSISTANT_ID = os.environ.get("OPENAI_ASSISTANT_ID")

if not all([DEEPGRAM_API_KEY, OPENAI_API_KEY, ASSISTANT_ID]):
    raise RuntimeError(
        "Missing required environment variables. Set DEEPGRAM_API_KEY, OPENAI_API_KEY, "
        "and OPENAI_ASSISTANT_ID (e.g. in a local .env file). See README.md for setup."
    )

openai.api_key = OPENAI_API_KEY
client = openai.OpenAI(api_key=OPENAI_API_KEY)

# Audio recording settings
CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100
RECORD_SECONDS = 20

# Global variables
audio_queue = queue.Queue()
is_recording = True


def record_audio():
    p = pyaudio.PyAudio()
    stream = p.open(format=FORMAT,
                    channels=CHANNELS,
                    rate=RATE,
                    input=True,
                    frames_per_buffer=CHUNK)

    print("* Recording started")

    while is_recording:
        frames = []
        for _ in range(0, int(RATE / CHUNK * RECORD_SECONDS)):
            data = stream.read(CHUNK)
            frames.append(data)

        audio_queue.put(frames)

    print("* Recording stopped")

    stream.stop_stream()
    stream.close()
    p.terminate()


def send_to_deepgram(deepgram, filename):
    try:
        with open(filename, 'rb') as file:
            buffer_data = file.read()
        payload: FileSource = {
            "buffer": buffer_data,
        }
        options = PrerecordedOptions(
                model="nova-2",
                language="en",
                smart_format=True,
                diarize=True,
            )

        response = deepgram.listen.rest.v("1").transcribe_file(payload, options)
        print("Successfully sent audio to Deepgram")
        return response["results"]["channels"][0]["alternatives"][0]["transcript"]
    except Exception as e:
        print(f"Error sending to Deepgram: {str(e)}")
        return None


def send_to_openai(transcription):
    try:
        # Create a thread
        thread = client.beta.threads.create()

        # Add a message to the thread
        client.beta.threads.messages.create(
            thread_id=thread.id,
            role="user",
            content=f"{transcription}"
        )

        # Run the assistant
        run = client.beta.threads.runs.create(
            thread_id=thread.id,
            assistant_id=ASSISTANT_ID
        )

        # Wait for the run to complete
        while run.status != "completed":
            time.sleep(1)
            run = client.beta.threads.runs.retrieve(thread_id=thread.id, run_id=run.id)

        # Get the assistant's response
        messages = client.beta.threads.messages.list(thread_id=thread.id)
        assistant_message = next(msg for msg in messages if msg.role == "assistant")

        return assistant_message.content[0].text.value

    except Exception as e:
        print(f"Error using OpenAI Assistant: {str(e)}")
        return None


def main():
    global is_recording, ASSISTANT_ID

    # Create a tkinter window
    window = tk.Tk()
    window.title("AGENTA")
    window.configure(bg="#E294C2")  # Magenta background color

    # Create a text box to display the output
    output_text = tk.Text(window, width=80, height=20, bg="#E294C2", fg="#E7E767", font=("Cormorant Garamond", 25), bd=0)
    output_text.pack(padx=0, pady=0)

    # Function to update the output text box
    def update_output(text):
        output_text.insert(tk.END, text + "\n")
        output_text.see(tk.END)  # Scroll to the bottom of the text box

    # Define the process_audio function
    def process_audio(update_output):
        deepgram = DeepgramClient(
            DEEPGRAM_API_KEY,
            DeepgramClientOptions(verbose=True)
        )
        full_transcription = ""

        while is_recording or not audio_queue.empty():
            if not audio_queue.empty():
                frames = audio_queue.get()

                # Save audio to temporary file
                temp_filename = "temp_audio.wav"
                wf = wave.open(temp_filename, 'wb')
                wf.setnchannels(CHANNELS)
                wf.setsampwidth(pyaudio.PyAudio().get_sample_size(FORMAT))
                wf.setframerate(RATE)
                wf.writeframes(b''.join(frames))
                wf.close()

                # Send to Deepgram
                transcription = send_to_deepgram(deepgram, temp_filename)
                if transcription:
                    full_transcription = full_transcription + "\n" + transcription
                    print(full_transcription)

                    # Send to OpenAI
                    interpretation = send_to_openai(full_transcription)
                    if interpretation:
                        update_output("Interpretation: " + interpretation)

                # Clean up temporary file
                os.remove(temp_filename)

            time.sleep(1)

    # Function to stop the recording and processing threads
    def stop_process():
        global is_recording
        is_recording = False
        record_thread.join()
        process_thread.join()
        window.destroy()

    # Start the recording and processing threads
    record_thread = threading.Thread(target=record_audio)
    process_thread = threading.Thread(target=process_audio, args=(update_output,))

    record_thread.start()
    process_thread.start()

    # Create a button to stop the process
    stop_button = ttk.Button(window, text="Stop", command=stop_process)
    style = ttk.Style()
    style.configure("TButton", font=("Cormorant Garamond", 20), foreground="#E7E767", background="#E294C2", relief="flat", padding=5)
    stop_button.pack(padx=10, pady=10)

    # Run the tkinter event loop
    window.mainloop()


if __name__ == "__main__":
    main()
