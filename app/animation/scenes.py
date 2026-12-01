from manim import *


class ContainerWithMostWaterScene(Scene):
    """Deterministic starter scene for LeetCode 11 / two pointers."""
    def construct(self):
        values = [1, 8, 6, 2, 5, 4, 8, 3, 7]
        title = Text("Container With Most Water", font_size=34, weight=BOLD).to_edge(UP)
        subtitle = Text("Two-pointer approach", font_size=22, color=BLUE_B).next_to(title, DOWN, buff=0.15)
        self.play(FadeIn(title), FadeIn(subtitle))

        cells = VGroup()
        indices = VGroup()
        for i, value in enumerate(values):
            box = Square(side_length=0.58).set_stroke(WHITE, 1.4).set_fill(BLUE_E, opacity=0.7)
            cells.add(VGroup(box, Text(str(value), font_size=21).move_to(box)))
        cells.arrange(RIGHT, buff=0.06).move_to(DOWN * 0.15)
        for i, cell in enumerate(cells):
            indices.add(Text(str(i), font_size=15, color=GRAY_B).next_to(cell, DOWN, buff=0.12))
        self.play(LaggedStart(*[FadeIn(cell) for cell in cells], lag_ratio=0.06))
        self.play(LaggedStart(*[FadeIn(label) for label in indices], lag_ratio=0.03))

        left, right, best = 0, len(values) - 1, 0
        left_arrow = Arrow(cells[left].get_bottom() + DOWN * 0.78, cells[left].get_bottom(), buff=0.05, color=BLUE_B)
        right_arrow = Arrow(cells[right].get_bottom() + DOWN * 0.78, cells[right].get_bottom(), buff=0.05, color=ORANGE)
        left_label = Text("L", font_size=19, color=BLUE_B).next_to(left_arrow, DOWN, buff=0.02)
        right_label = Text("R", font_size=19, color=ORANGE).next_to(right_arrow, DOWN, buff=0.02)
        self.play(GrowArrow(left_arrow), GrowArrow(right_arrow), FadeIn(left_label), FadeIn(right_label))
        status = Text("Compare heights and calculate area", font_size=21).to_edge(DOWN)
        self.play(Write(status))

        while left < right:
            area = min(values[left], values[right]) * (right - left)
            best = max(best, area)
            update = Text(f"Area = {area}     Best = {best}", font_size=22).to_edge(DOWN)
            self.play(Indicate(cells[left], color=BLUE_B), Indicate(cells[right], color=ORANGE), Transform(status, update))
            if values[left] < values[right]:
                left += 1
                point = cells[left].get_bottom()
                self.play(
                    left_arrow.animate.put_start_and_end_on(point + DOWN * 0.78, point),
                    left_label.animate.next_to(point + DOWN * 0.78, DOWN, buff=0.02),
                )
            else:
                right -= 1
                point = cells[right].get_bottom()
                self.play(
                    right_arrow.animate.put_start_and_end_on(point + DOWN * 0.78, point),
                    right_label.animate.next_to(point + DOWN * 0.78, DOWN, buff=0.02),
                )
        final = Text(f"Maximum area = {best}", font_size=30, color=GREEN).to_edge(DOWN)
        self.play(Transform(status, final))
        self.wait(2)
