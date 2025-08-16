from tkinter import *
from tkinter import filedialog

from scripts.ui.clipper_ui import ClipperUI
from scripts.ui.export_ui import ExportUI
from scripts.ui.roi_editor_ui import ROIEditor
from scripts.ui.video_processor_ui import VideoProcessorUI


class MainUI(Tk):
    def __init__(self, main):
        super().__init__()
        self.main = main

        self.title("Clipper v2")

        frame = Frame(self, border=5)
        frame.pack()
        Label(frame, text="Clipper (v2)!", font=("Helvetica", 16)).pack()
        Label(frame, text="Processing Settings", font=("Helvetica", 12)).pack()

        processing_settings_frame = Frame(frame)
        processing_settings_frame.pack()
        processing_settings_frame.columnconfigure(1, weight=1)

        processing_settings_frame.rowconfigure(0, pad=5)
        processing_settings_frame.rowconfigure(1, pad=5)
        processing_settings_frame.rowconfigure(2, pad=5)
        processing_settings_frame.rowconfigure(3, pad=5)
        processing_settings_frame.rowconfigure(4, pad=5)

        self.path_width = 0
        self.video_dirs_text_area = Text(processing_settings_frame, state="disabled")
        self.set_video_dirs_text(main.video_list)

        Label(processing_settings_frame, text="Input Videos: ").grid(
            row=0, column=0, sticky="ne"
        )
        self.video_dirs_text_area.grid(row=0, column=1, sticky="ew")
        Button(processing_settings_frame, text="Browse", command=self.browse_video_dirs).grid(
            row=0, column=2, sticky="new"
        )

        self.template_path_text_area = Text(processing_settings_frame, state="disabled")
        self.set_template_dir_text(main.template_path)

        Label(processing_settings_frame, text="Template Path: ").grid(
            row=1, column=0, sticky="e"
        )
        self.template_path_text_area.grid(row=1, column=1, sticky="ew")
        Button(
            processing_settings_frame, text="Browse", command=self.browse_template_path
        ).grid(row=1, column=2, sticky="ew")

        self.thread_count_spinbox = Spinbox(
            processing_settings_frame,
            textvariable=IntVar(value=main.thread_count),
            increment=1,
            from_=1,
            to=16,
            command=lambda: self.set_thread_count(int(self.thread_count_spinbox.get())),
        )

        Label(processing_settings_frame, text="Thread Count: ").grid(
            row=2, column=0, sticky="e"
        )
        self.thread_count_spinbox.grid(row=2, column=1, columnspan=2, sticky="ew")

        self.roi_text_area = Text(processing_settings_frame, state="disabled")
        self.set_roi_text()

        Label(processing_settings_frame, text="ROI: ").grid(row=3, column=0, sticky="e")
        self.roi_text_area.grid(row=3, column=1, sticky="ew")
        Button(processing_settings_frame, text="Edit", command=self.edit_roi).grid(
            row=3, column=2, sticky="ew"
        )

        match_threshold_spinbox = Spinbox(
            processing_settings_frame,
            textvariable=DoubleVar(value=main.match_threshold),
            increment=0.1,
            from_=0,
            to=1,
            command=lambda: self.set_thread_count(float(match_threshold_spinbox.get())),
        )

        Label(processing_settings_frame, text="Match Threshold: ").grid(
            row=4, column=0, sticky="e"
        )
        match_threshold_spinbox.grid(row=4, column=1, columnspan=2, sticky="ew")

        Button(processing_settings_frame, text="Auto Export", command=self.auto_export).grid(
            row=5, column=0
        )
        Button(
            processing_settings_frame, text="Begin Processing", command=self.begin_processing
        ).grid(row=5, column=1)

        self.begin_clipping_button = Button(
            processing_settings_frame,
            text="Begin Clipping",
            state="disabled",
            command=self.begin_clipping,
        )
        self.begin_clipping_button.grid(row=5, column=2)

        Label(self, text="Export Settings", font=("Helvetica", 12)).pack()

        export_settings_frame = Frame(self, border=5)
        export_settings_frame.pack(fill="x")
        export_settings_frame.columnconfigure(1, weight=1)

        export_width_spinbox = Spinbox(
            export_settings_frame, textvariable=IntVar(value=main.output_width)
        )
        Label(export_settings_frame, text="Width: ").grid(row=0, column=0)
        export_width_spinbox.grid(row=0, column=1, sticky="ew")

        export_height_spinbox = Spinbox(
            export_settings_frame, textvariable=IntVar(value=main.output_height)
        )
        Label(export_settings_frame, text="Height: ").grid(row=1, column=0)
        export_height_spinbox.grid(row=1, column=1, sticky="ew")

        self.export_name_text = Text(export_settings_frame)
        self.set_output_text()

        Label(export_settings_frame, text="Output: ").grid(row=2, column=0)
        self.export_name_text.grid(row=2, column=1, sticky="ew")
        self.export_name_text.bind(
            "<<Modified>>", lambda event: self.on_output_name_modified(event)
        )

        self.export_button = Button(
            export_settings_frame, text="Export Video", state="disabled", command=self.export
        )
        self.export_button.grid(row=3, column=0, columnspan=2)

    def set_video_dirs_text(self, video_list):
        self.video_dirs_text_area.config(state="normal")

        self.video_dirs_text_area.delete("1.0", END)
        for video in video_list.get():
            self.video_dirs_text_area.insert(END, video.path + ", ")

        self.fit_text_area_content(self.video_dirs_text_area)
        self.video_dirs_text_area.config(state="disabled")

    def set_template_dir_text(self, template_path):
        self.template_path_text_area.config(state="normal")
        self.template_path_text_area.delete("1.0", END)
        self.template_path_text_area.insert(END, template_path)

        self.fit_text_area_content(self.template_path_text_area)
        self.template_path_text_area.config(state="disabled")

    def set_roi_text(self):
        self.roi_text_area.config(state="normal")
        self.roi_text_area.delete("1.0", END)
        self.roi_text_area.insert(END, self.main.roi.serialize())

        self.fit_text_area_content(self.roi_text_area)
        self.roi_text_area.config(state="disabled")

    def set_output_text(self):
        self.export_name_text.insert(END, self.main.output_name)

        self.fit_text_area_content(self.export_name_text)

    def fit_text_area_content(self, widget):
        max_width = 40
        width = 0

        for line in widget.get("1.0", END).split("\n"):
            if len(line) > width:
                width = len(line)

        if width > self.path_width:
            self.path_width = width

        # if width < self.path_width and width < max_width:
        #     width = max_width

        height = float(width / min(width, max_width))

        if height > 10:
            height = 10
            widget.see(END)

        widget.config(width=min(width, max_width), height=height)

    def browse_video_dirs(self):
        path = filedialog.askopenfilenames(
            initialdir="./",
            title="Input Videos...",
            filetypes=(("mp4", "*.mp4"), ("all files", "*.*")),
        )

        if path == "":
            return

        self.main.set_video_paths(path)
        self.set_video_dirs_text(self.main.video_list)

    def browse_template_path(self):
        path = filedialog.askopenfilename(
            initialdir="./",
            title="Input Template...",
            filetypes=(("png", "*.png"), ("all files", "*.*")),
        )

        if path == "":
            return

        self.main.set_template_path(path)
        self.set_template_dir_text(path)

    def set_thread_count(self, amt):
        self.main.set_thread_count(amt)

    def edit_roi(self):
        ROIEditor(self, self.main.video_list, 1920, 1080, self.main.roi).start()

    def set_roi(self, roi):
        self.roi = roi
        self.main.set_roi(roi)
        self.set_roi_text()

    def set_match_threshold(self, amt):
        self.main.set_match_threshold(amt)

    def auto_export(self):
        print("Clicked Auto-Export!")

        self.main.begin_auto_export()

    def begin_processing(self):
        self.main.begin_processing()

        VideoProcessorUI(self, self.main.video_processor, 1280, 720).start()

    def finish_processing(self):
        print("FINISH PROCESSING")
        if self.main.dispatcher.is_alive():
            self.main.dispatcher.join()

        if self.main.automatic:
            self.main.begin_clipping()

    def set_clipping_state(self, enabled):
        state = "disabled"
        if enabled:
            state = "normal"

        self.begin_clipping_button.config(state=state)

    def begin_clipping(self):
        print("Clicked Begin Clipping!")
        self.main.begin_clipping_from_file()

        ClipperUI(self, self.main, self.main.video_list, 1280, 720, self.main.clipper).start()

    def on_output_name_modified(self, event):
        if not self.export_name_text.edit_modified():
            return

        name = self.export_name_text.get("1.0", "end-1c")
        
        self.main.set_output_name(name)
        self.export_name_text.edit_modified(False)

    def set_export_state(self, enabled):
        state = "disabled"
        if enabled:
            state = "normal"

        self.export_button.config(state=state)

    def export(self):
        self.main.set_output_name(self.export_name_text.get("1.0", "end-1c"))

        self.main.begin_export()
        self.open_export_ui()

    def open_export_ui(self):
        ExportUI(self, self.main.exporter).start()
