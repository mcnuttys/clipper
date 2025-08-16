class Detection:
    def __init__(self, x, y, weapon):
        self.x = x
        self.y = y
        self.weapon = weapon

    def serialize(self):
        return f"{self.x},{self.y},{self.weapon}"
