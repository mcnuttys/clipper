import ffmpeg

from tkinter import *

from scripts.ui.video_player_ui import VideoPlayer


class ClipperUI(VideoPlayer):
    def __init__(self, parent, main, video_list, window_width, window_height, clipper):
        super().__init__(parent, video_list, window_width, window_height)
        self.main = main
        self.clipper = clipper

        frame = Frame(self, border=5)
        frame.place(x=0, y=0, anchor="nw")

        Label(frame, text="Detection Settings").pack()

        settings = Frame(frame, border=5)
        settings.columnconfigure(0, weight=1)
        settings.pack()

        Label(settings, text="Prev Frames: ").grid(row=0, column=0, sticky="e")
        prev_length = Spinbox(
            settings,
            from_=0,
            to=100,
            textvariable=IntVar(value=clipper.prev_length),
            command=lambda: clipper.set_prev_length(int(prev_length.get())),
        )
        prev_length.grid(row=0, column=1)

        Label(settings, text="Prev Threshold:").grid(row=1, column=0, sticky="e")
        prev_thresh = Spinbox(
            settings,
            from_=0,
            to=100,
            increment=0.1,
            textvariable=DoubleVar(value=clipper.prev_threshold),
            command=lambda: clipper.set_prev_threshold(float(prev_thresh.get())),
        )
        prev_thresh.grid(row=1, column=1)

        Label(settings, text="Next Frames: ").grid(row=2, column=0, sticky="e")
        next_length = Spinbox(
            settings,
            from_=0,
            to=100,
            textvariable=IntVar(value=clipper.next_length),
            command=lambda: clipper.set_next_length(int(next_length.get())),
        )
        next_length.grid(row=2, column=1)

        Label(settings, text="Next Threshold:").grid(row=3, column=0, sticky="e")
        next_thresh = Spinbox(
            settings,
            from_=0,
            to=100,
            increment=0.1,
            textvariable=DoubleVar(value=clipper.next_threshold),
            command=lambda: clipper.set_next_threshold(float(next_thresh.get())),
        )
        next_thresh.grid(row=3, column=1)

        Button(frame, text="Filter Detections", command=self.on_click_filter).pack(fill="x")

        Label(frame, text="Clip Settings").pack()

        settings = Frame(frame)
        settings.columnconfigure(0, weight=1)
        settings.pack()

        Label(settings, text="Start Offset (sec): ").grid(row=0, column=0)
        start_offset = Spinbox(
            settings,
            from_=-10,
            to=10,
            increment=0.1,
            textvariable=DoubleVar(value=clipper.start_offset),
            command=lambda: clipper.set_start_offset(float(start_offset.get())),
        )
        start_offset.grid(row=0, column=1)

        Label(settings, text="End Offset (sec): ").grid(row=1, column=0)
        end_offset = Spinbox(
            settings,
            from_=-10,
            to=10,
            increment=0.1,
            textvariable=DoubleVar(value=clipper.end_offset),
            command=lambda: clipper.set_end_offset(float(end_offset.get())),
        )
        end_offset.grid(row=1, column=1)

        Button(frame, text="Update Keyframes", command=lambda: self.on_click_keyframe()).pack(
            fill="x"
        )
        Button(frame, text="Export Clip", command=self.on_click_export).pack(fill="x")
        Button(frame, text="Export Image", command=self.on_click_export_image).pack(fill="x")

        self.canvas_detections_ids = []
        self.canvas_fil_detect_ids = []
        self.canvas_keyframe_ids = []

        self.draw_detections()
        self.draw_filtered_detections()
        self.draw_keyframes()

    def draw_detections(self):
        detection_data = self.clipper.detection_data

        for i in range(len(detection_data)):
            x = int((i / self.playback_thread.total_frames) * self.window_width)
            count = len(detection_data[i])

            if i >= len(self.canvas_detections_ids):
                self.canvas.create_line(x, 32, x, 32 - 8 * count, fill="#555555")
            else:
                self.canvas.coords(self.canvas_detections_ids[i], x, 0, x, 8 * count)

    def draw_filtered_detections(self):
        filtered_detections = self.clipper.filtered_detections.copy()

        for id in self.canvas_fil_detect_ids:
            frame = -1

            if len(filtered_detections) > 0:
                frame = filtered_detections.pop(0)

            if frame >= 0:
                x = int((frame / self.playback_thread.total_frames) * self.window_width)
                self.canvas.coords(id, x, 0, x, 32)
            else:
                self.canvas.coords(id, 0, 0, 0, 0)

        for frame in filtered_detections:
            x = int((frame / self.playback_thread.total_frames) * self.window_width)
            id = self.canvas.create_line(x, 0, x, 32, fill="red")

            self.canvas_fil_detect_ids.append(id)

    def draw_keyframes(self):
        keyframes = self.clipper.keyframes.copy()

        for id in self.canvas_keyframe_ids:
            keyframe = None

            if len(keyframes) > 0:
                keyframe = keyframes.pop(0)

            if keyframe is not None:
                x_start = int(
                    (keyframe["start"] / self.playback_thread.total_frames) * self.window_width
                )
                x_end = int(
                    (keyframe["end"] / self.playback_thread.total_frames) * self.window_width
                )
                self.canvas.coords(id, x_start, 0, x_end, 32)
            else:
                self.canvas.coords(id, 0, 0, 0, 0)

        for keyframe in keyframes:
            x_start = int(
                (keyframe["start"] / self.playback_thread.total_frames) * self.window_width
            )
            x_end = int(
                (keyframe["end"] / self.playback_thread.total_frames) * self.window_width
            )

            id = self.canvas.create_rectangle(x_start, 0, x_end, 32, outline="blue")
            self.canvas_keyframe_ids.append(id)

    def on_click_filter(self):
        self.clipper.filter_detections()

        self.draw_filtered_detections()

    def on_click_keyframe(self):
        self.clipper.assign_keyframes()

        self.draw_keyframes()

    def on_click_export(self):
        self.destroy()

        self.main.begom_export_from_data()
        self.parent.open_export_ui()

    def on_click_export_image(self):
        frame = self.playback_thread.current_frame

        video = self.video_list.get_video(frame)

        if video is None:
            return

        local_frame = frame - video.start_frame
        print(frame, local_frame)

        ffmpeg.input(video.path).output(
            f"./{local_frame}_%d.png",
            ss=f"{(local_frame / video.fps)}",
            frames=1,
        ).overwrite_output().run_async()

    def loop(self):
        image = self.get_current_image()

        self.update_timeline()

        self.display_image(image)
        self.after(10, self.loop)
