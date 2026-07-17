import math


class CursorSmoother:
    def __init__(
        self,
        deadzone_px=3,
        slow_alpha=0.28,
        fast_alpha=0.78,
        fast_distance_px=140,
        jump_limit_px=260,
    ):
        self.deadzone_px = deadzone_px
        self.slow_alpha = slow_alpha
        self.fast_alpha = fast_alpha
        self.fast_distance_px = fast_distance_px
        self.jump_limit_px = jump_limit_px
        self.x = None
        self.y = None

    def reset(self):
        self.x = None
        self.y = None

    def filter(self, target_x, target_y):
        target_x = float(target_x)
        target_y = float(target_y)

        if self.x is None or self.y is None:
            self.x = target_x
            self.y = target_y
            return int(round(self.x)), int(round(self.y)), True

        dx = target_x - self.x
        dy = target_y - self.y
        distance = math.hypot(dx, dy)

        if distance <= self.deadzone_px:
            return int(round(self.x)), int(round(self.y)), False

        if distance > self.jump_limit_px:
            scale = self.jump_limit_px / distance
            target_x = self.x + dx * scale
            target_y = self.y + dy * scale
            dx = target_x - self.x
            dy = target_y - self.y
            distance = self.jump_limit_px

        speed_factor = min(1.0, distance / max(1.0, self.fast_distance_px))
        alpha = self.slow_alpha + (self.fast_alpha - self.slow_alpha) * speed_factor

        self.x += dx * alpha
        self.y += dy * alpha
        return int(round(self.x)), int(round(self.y)), True
