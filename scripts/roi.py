class ROI:
    def __init__(self, x, y, w, h):
        self.x = x
        self.y = y
        self.width = w
        self.height = h

    def serialize(self):
        return f"({self.x}, {self.y}, {self.width}, {self.height})"
