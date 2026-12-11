from dotenv import load_dotenv
load_dotenv()

import gradio as gr
from src.agent.orchestrator import Orchestrator

with gr.Blocks(title="Clinic Assistant") as demo:
    gr.Markdown("## Clinic Appointment Assistant")
    chatbot = gr.Chatbot(height=450)
    box = gr.Textbox(placeholder="Type your message and press Enter", show_label=False)
    bot_state = gr.State()  # one Orchestrator per visitor

    def send(message, history, bot):
        bot = bot or Orchestrator()
        reply = bot.handle(message)
        history = history + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": reply},
        ]
        return "", history, bot

    box.submit(send, [box, chatbot, bot_state], [box, chatbot, bot_state])

demo.launch()