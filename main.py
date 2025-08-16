from os import getcwd, path

from scripts.clipper import Clipper
from scripts.detection import Detection
from scripts.exporter import Exporter
from scripts.roi import ROI
from scripts.video import VideoList
from scripts.video_processor import VideoProcessor

from scripts.ui.main_ui import MainUI


class Main:
    def __init__(self):
        self.set_video_paths(("input.mp4",))
        self.set_template_path("template.png")

        self.thread_count = 16
        self.roi = ROI(1920, 40, 572, 200)
        self.match_threshold = 0.8

        self.automatic = False

        self.output_name = "output.mp4"
        self.output_width = 2560
        self.output_height = 1440

    def open_ui(self):
        self.main_ui = MainUI(self)

        self.main_ui.set_clipping_state(path.exists("./detections_cache"))
        self.main_ui.set_export_state(path.exists("./keyframe_cache"))

        self.main_ui.mainloop()

    def set_video_paths(self, video_paths: tuple):
        self.video_list = VideoList(video_paths)

    def set_template_path(self, template_path: str):
        self.template_path = template_path

    def set_thread_count(self, amt):
        self.thread_count = amt

    def set_roi(self, roi):
        self.roi = roi

    def set_match_threshold(self, amt):
        self.match_threshold = amt

    def set_output_name(self, name):
        self.output_name = name

    def set_output_width(self, value):
        self.output_width = value

    def set_output_height(self, value):
        self.output_height = value

    def begin_auto_export(self):
        self.automatic = True
        self.main_ui.begin_processing()

    def begin_processing(self, await_processing=False):
        self.video_processor = VideoProcessor(
            self,
            self.video_list,
            self.template_path,
            self.thread_count,
            self.roi,
            self.match_threshold,
        )
        self.dispatcher = self.video_processor.begin_processing()

        if await_processing:
            self.dispatcher.join()

    def finish_processing(self):
        detections = self.video_processor.detections

        print("BEGIN DETECTION CACHE FILE WRITE")
        with open("detections_cache", "w") as file:
            for detection in detections:
                data = f"{len(detection)},"

                for detection_info in detection:
                    data += detection_info.serialize() + ","

                file.write(data + "\n")

        print("END DETECTION CACHE FILE WRITE")

    def begin_clipping(self):
        print("BEGIN CLIPPING")
        if self.dispatcher.is_alive():
            print("Dispatcher Alive")
            self.dispatcher.join()
            print("Dispatcher Dead")

        detections = self.video_processor.detections
        self.begin_clipping_from_data(detections)

    def begin_clipping_from_file(self):
        detections = []
        with open("detections_cache", "r") as file:
            for line in file.readlines():
                data = line.split(",")
                length = int(data.pop(0))

                raw_detection = []
                for i in range(0, length * 3, 3):
                    raw_detection.append(Detection(data[i], data[i + 1], data[i + 2]))

                detections.append(raw_detection)

        self.begin_clipping_from_data(detections)

    def begin_clipping_from_data(self, detections):
        self.clipper = Clipper(self, self.video_list, detections)
        self.clipper.filter_detections()
        self.clipper.assign_keyframes()

        with open("keyframe_cache", "w") as file:
            for keyframe in self.clipper.keyframes:
                file.write(f"{int(keyframe["start"])},{int(keyframe["end"])}\n")

        if self.automatic:
            self.automatic = False
            self.main_ui.export()

    def begin_export_from_file(self):
        keyframes = []

        with open("keyframe_cache", "r") as file:
            for line in file.readlines():
                data = line.split(",")
                keyframes.append({"start": data[0], "end": data[1]})

        self.exporter = Exporter(
            self.video_list, keyframes, self.output_name, self.output_width, self.output_height
        )

    def begom_export_from_data(self):
        keyframes = self.clipper.keyframes

        self.exporter = Exporter(
            self.video_list, keyframes, self.output_name, self.output_width, self.output_height
        )

    def begin_export(self):
        self.begin_export_from_file()


m = Main()
# m.begin_processing(True)
# m.begin_clipping()
# m.begin_export()

# m.begin_clipping_from_file()
# m.begin_export()

# m.begin_export_from_file()

m.open_ui()
