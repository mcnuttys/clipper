import cv2
import time

from tkinter import *

from PIL import Image, ImageTk
from tkinter import ttk


class VideoProcessorUI(Toplevel):
    def __init__(self, parent, video_processor, window_width, window_height):
        super().__init__(parent)

        self.parent = parent
        self.video_processor = video_processor
        self.window_width = window_width
        self.window_height = window_height

        self.title("Processing Video...")
        self.geometry(f"{window_width}x{window_height}")

        columns = video_processor.thread_count
        columns = min(max(columns, 1), 4)

        self.thread_image_width = int(window_width / columns)
        self.thread_image_height = int(window_height / columns)

        thread_images = []
        for i in range(video_processor.thread_count):
            img = Label(self, borderwidth=0, highlightthickness=0)
            img.grid(row=int(i / columns), column=int(i % columns))

            thread_images.append(img)

        self.thread_images = thread_images

        self.progress = ttk.Progressbar(
            self, orient="horizontal", length=window_width, mode="determinate"
        )
        self.progress_label = Label(self, text="0%")

        self.progress.place(relx=0, rely=0)
        self.progress_label.place(relx=0.5, rely=0, anchor="n")

        frame = Frame(self)
        frame.place(relx=0, rely=1, anchor="sw")

        Label(frame, text="Stats").pack(pady=5)
        self.time_remaining_label = Label(frame, text="Time Remaining: 00:00:00")
        self.time_remaining_label.pack(padx=5, pady=5)

        f = Frame(frame)
        Button(f, text="Stop", command=self.close).grid(row=0, column=0, padx=5)
        Button(f, text="Finish", command=self.finish).grid(row=0, column=1, padx=5)
        f.pack(pady=5)
        self.protocol("WM_DELETE_WINDOW", self.close)

    def update_thread_image(self, thread):
        image = self.video_processor.get_thread_image(thread)

        if image is None:
            return

        image = cv2.resize(image, (self.thread_image_width, self.thread_image_height))
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        img = ImageTk.PhotoImage(image=Image.fromarray(image))
        self.thread_images[thread].configure(image=img)
        self.thread_images[thread].image = img

    def start(self):
        self.start_time = time.time()

        self.after(10, self.loop)
        self.mainloop()

    def close(self):
        self.video_processor.cancel_processing()
        self.destroy()

    def finish(self):
        self.destroy()
        self.parent.finish_processing()

    def loop(self, update_order=0):
        self.update_thread_image(update_order)
        update_order += 1
        update_order %= self.video_processor.thread_count

        progress = self.video_processor.get_progress()

        total_time = time.time() - self.start_time
        deltaProgress = progress / total_time
        seconds = (1 - progress) / max(deltaProgress, 0.0001)

        hours = seconds // 3600
        seconds %= 3600
        minutes = seconds // 60
        seconds %= 60

        self.progress["value"] = progress * 100
        self.progress_label.config(text=f"{round(progress*100, 2)}%")
        # self.progress_label.config(text=f"Time Remaining: {round(hours):02d}:{round(minutes):02d}:{round(seconds):02d}")
        self.time_remaining_label.config(
            text=f"ETC: {round(hours):02d}:{round(minutes):02d}:{round(seconds):02d}"
        )

        if progress >= 1:
            self.finish()
            return

        self.after(30, lambda: self.loop(update_order))
