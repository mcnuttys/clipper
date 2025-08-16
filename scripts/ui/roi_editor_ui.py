import cv2
from tkinter import *

from scripts.ui.video_player_ui import VideoPlayer


class ROIEditor(VideoPlayer):
    def __init__(self, parent, video_list, window_width, window_height, roi):
        super().__init__(parent, video_list, window_width, window_height)

        self.roi = roi

        frame = Frame(self)
        frame.place(x=0, y=0)

        Label(frame, text="ROI EDITOR").pack()
        self.__roi_setting(
            frame,
            "x",
            roi.x,
            command=lambda v: setattr(self.roi, "x", v),
            max=10000,
        )
        self.__roi_setting(
            frame,
            "y",
            roi.y,
            command=lambda v: setattr(self.roi, "y", v),
            max=10000,
        )
        self.__roi_setting(
            frame,
            "width",
            roi.width,
            command=lambda v: setattr(self.roi, "width", v),
            max=10000,
        )
        self.__roi_setting(
            frame,
            "height",
            roi.height,
            command=lambda v: setattr(self.roi, "height", v),
            max=10000,
        )
        Button(frame, text="Apply", command=self.apply_changes).pack(padx=5, pady=5, fill="x")

    def __roi_setting(self, frame, setting, value, command, min=0, max=10000):
        f = Frame(frame)
        f.columnconfigure(0, weight=1)

        Label(f, text=setting + ":").grid(row=0, column=0, sticky="e")
        s = Spinbox(
            f,
            from_=int(min),
            to=int(max),
            textvariable=IntVar(value=value),
            command=lambda: command(int(s.get())),
        )
        s.grid(row=0, column=1, sticky="e")

        f.pack(padx=5, pady=5, fill="x")

    def loop(self):
        image = self.get_current_image()

        cv2.rectangle(
            image,
            (self.roi.x, self.roi.y),
            (self.roi.x + self.roi.width, self.roi.y + self.roi.height),
            (0, 255, 0),
            4,
        )

        self.display_image(image)

        self.update_timeline()

        self.after(10, self.loop)

    def apply_changes(self):
        self.parent.set_roi(self.roi)
