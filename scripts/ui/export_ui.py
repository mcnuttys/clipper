import ffmpeg

from tkinter import *
from tkinter import ttk


class ExportUI(Toplevel):
    def __init__(self, parent, exporter):
        super().__init__(parent)

        self.title("Exporter")
        self.geometry("800x300")

        frame = Frame(self, border=5)
        frame.pack(fill="both")

        self.progress_bar = ttk.Progressbar(frame, orient="horizontal", mode="determinate")
        self.progress_bar.pack(fill="x")

        self.progress_label = Label(frame, text="0%")
        self.progress_label.place(relx=0.5, rely=0, anchor="n")

        self.frame_count = exporter.frame_count

        self.text_output = Text(frame, state="disabled")
        self.text_output.pack(fill="both", padx=5, pady=5)

        # Button(frame, text="CANCEL", command=lambda: self.cancel_export()).pack()

    def start(self):
        self.after(16, self.loop)
        self.mainloop()

    def loop(self):
        current_frame = 0
        progress = 0
        fps = 1

        self.text_output.config(state="normal")
        with open("progress.log", "r+") as file:
            for line in file.readlines():
                key, value = line.split("=")
                if key == "frame":
                    self.text_output.delete("1.0", END)

                    current_frame = int(value)
                    progress = current_frame / max(self.frame_count, 1)

                if key == "fps":
                    fps = float(value)

                self.text_output.insert(END, line)
                self.text_output.see(END)

        self.text_output.config(state="disabled")

        self.progress_bar["value"] = progress * 100
        self.progress_label.config(text=f"{round(progress*100,2)}%")

        self.after(32, self.loop)

    def cancel_export(self):
        self.process.terminate()
        self.process.wait()

        self.destroy()
