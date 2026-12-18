"""Tkinter chatbot using OpenRouter."""
import os
import tkinter as tk
from tkinter import scrolledtext, messagebox
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)
MODEL_ID = "google/gemini-3.8-flash"

root = tk.Tk()
root.title("OpenRouter Chatbot")
root.geometry("500x600")

chat_area = scrolledtext.ScrolledText(root, wrap=tk.WORD, font=("Arial", 12))
chat_area.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
chat_area.config(state="disabled")

user_input = tk.Entry(root, font=("Arial", 14))
user_input.pack(padx=10, pady=10, fill=tk.X)

def send_message():
    user_msg = user_input.get().strip()
    if not user_msg:
        return

    chat_area.config(state="normal")
    chat_area.insert(tk.END, f"You: {user_msg}\n")
    chat_area.config(state="disabled")
    user_input.delete(0, tk.END)
    root.update_idletasks()

    try:
        response = client.chat.completions.create(
            model=MODEL_ID,
            messages=[{"role": "user", "content": user_msg}],
            temperature=0.7,
            max_tokens=300
        )
        bot_reply = response.choices[0].message.content or ""
    except Exception as exc:
        bot_reply = f"Error: {exc}"

    chat_area.config(state="normal")
    chat_area.insert(tk.END, f"Bot: {bot_reply}\n\n")
    chat_area.config(state="disabled")
    chat_area.yview(tk.END)

send_button = tk.Button(root, text="Send", command=send_message)
send_button.pack(pady=5)
root.bind("<Return>", lambda event: send_message())
root.mainloop()
