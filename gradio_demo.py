import gradio as gr

import app

demo = gr.Interface(
    fn=app.run,
    inputs=[gr.Textbox(label="What do you want to learn about?", lines=3)],
    outputs=[gr.Markdown(min_height=100)],
)

demo.launch()