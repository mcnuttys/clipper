import cv2
import threading
import time

from tkinter import *
from PIL import Image, ImageTk


class VideoPlayer(Toplevel):
    def __init__(self, parent, video_list, window_width, window_height):
        super().__init__(parent)
        self.parent = parent
        self.window_width = window_width
        self.window_height = window_height

        self.video_list = video_list

        self.title("Video Player")
        # self.geometry(f"{window_width}x{window_height}")

        self.img = Label(self, borderwidth=0, highlightthickness=0)
        self.img.pack()

        self.playback_thread = PlaybackThread(video_list)

        frame = Frame(self)
        frame.place(relx=0.5, anchor="n")

        Button(frame, text="<", command=lambda: self.playback_thread.step(-1)).grid(
            row=0, column=0
        )
        Button(frame, text="PLAY", command=lambda: self.playback_thread.play()).grid(
            row=0, column=1
        )
        Button(frame, text="PAUSE", command=lambda: self.playback_thread.pause()).grid(
            row=0, column=2
        )
        Button(frame, text=">", command=lambda: self.playback_thread.step(1)).grid(
            row=0, column=3
        )

        self.canvas = Canvas(
            self, height=32, border=0, highlightthickness=0, background="black"
        )
        self.canvas.pack(fill="x")
        self.canvas.bind("<Button-1>", lambda event: self.on_click(event))

        self.scrubber_id = None

        self.protocol("WM_DELETE_WINDOW", self.close)

    def start(self):
        self.after(0, self.loop)
        self.mainloop()

    def get_current_image(self):
        return self.playback_thread.current_image

    def display_image(self, image):
        if image is None:
            return

        image = cv2.resize(image, (self.window_width, self.window_height))
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        img = ImageTk.PhotoImage(image=Image.fromarray(image))
        self.img.config(image=img)
        self.img.image = img

    def update_timeline(self):
        x = (
            self.playback_thread.current_frame / self.playback_thread.total_frames
        ) * self.window_width

        if self.scrubber_id is None:
            self.scrubber_id = self.canvas.create_line(x, 0, x, 32, fill="white")
        else:
            self.canvas.coords(self.scrubber_id, x, 0, x, 32)
            self.canvas.tag_raise(self.scrubber_id)

    def on_click(self, event):
        frame = int((event.x / self.window_width) * self.playback_thread.total_frames)
        self.playback_thread.goto(frame)

    def loop(self):
        self.display_image(self.get_current_image())
        self.update_timeline()

        self.after(10, self.loop)

    def close(self):
        self.playback_thread.pause()
        self.destroy()


class PlaybackThread:
    def __init__(self, video_list):
        self.video_list = video_list

        self.__playing = False

        self.total_frames = video_list.total_frames
        self.videos = {}

        for video in video_list.get():
            cap = cv2.VideoCapture(video.path)
            self.videos[video.path] = cap

        self.thread = None
        self.current_frame = 0

        cap = self.videos[video_list.get_video(0).path]
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        _, self.current_image = cap.read()

    def play(self):
        if self.thread and self.thread.is_alive:
            self.__playing = False
            self.thread.join()

        self.__playing = True
        self.thread = threading.Thread(target=lambda: self.playback(self.current_frame))
        self.thread.start()

    def pause(self):
        self.__playing = False

        if self.thread and self.thread.is_alive:
            self.thread.join()

    def step(self, amt):
        self.pause()

        self.current_frame += amt

        if self.current_frame <= 0:
            self.current_frame = 0

        if self.current_frame > self.total_frames:
            self.current_frame = self.total_frames

        video = self.video_list.get_video(self.current_frame)
        cap = self.videos[video.path]
        cap.set(cv2.CAP_PROP_POS_FRAMES, self.current_frame - video.start_frame)
        _, self.current_image = cap.read()

    def goto(self, frame):
        was_playing = self.__playing

        self.step(frame - self.current_frame)

        if was_playing:
            self.play()

    def playback(self, start_frame):
        self.current_frame = start_frame

        video = self.video_list.get_video(self.current_frame)
        cap = self.videos[video.path]

        cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame - video.start_frame)
        last_time = time.time()

        while self.__playing:
            dt = int((time.time() - last_time) * 1000)
            last_time = time.time()

            if self.current_frame >= video.end_frame:
                video = self.video_list.get_video(self.current_frame)

                if video is None:
                    return

                cap = self.videos[video.path]

            ret, frame = cap.read()

            if not ret:
                break

            self.current_image = frame
            self.current_frame += 1

            delay = video.delay - dt
            cv2.waitKey(delay)
