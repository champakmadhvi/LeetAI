from manim import *

BG = "#0B1020"
BLUE = "#65A7FF"
TEAL = "#4ED6C2"
GOLD = "#FFC857"
GREEN = "#5CE0A0"
RED = "#FF7185"
MUTED = "#A8B4CC"


class VisualTeachingScene(Scene):
    """Shared design system for Manim explainers: clear hierarchy and readable labels."""
    problem_title = "Algorithm walkthrough"
    subtitle_text = "Understand the state, then understand the code"

    def construct(self):
        self.camera.background_color = BG
        title = Text(self.problem_title, font_size=34, weight=BOLD, color=WHITE).to_edge(UP, buff=0.38)
        if title.width > 12.6:
            title.scale_to_fit_width(12.6)
        subtitle = Text(self.subtitle_text, font_size=19, color=MUTED).next_to(title, DOWN, buff=0.12)
        self.play(FadeIn(title, shift=DOWN * 0.15), FadeIn(subtitle), run_time=0.8)
        self.draw_visual_story()
        self.wait(1.2)

    def panel(self, text, position, width=5.3, color=BLUE, font_size=23):
        label = Text(text, font_size=font_size, color=WHITE, line_spacing=0.85)
        if label.width > width - 0.45:
            label.scale_to_fit_width(width - 0.45)
        bg = RoundedRectangle(
            width=width, height=max(0.68, label.height + 0.38), corner_radius=0.12,
            stroke_color=color, stroke_width=1.5, fill_color="#131C31", fill_opacity=0.96,
        )
        label.move_to(bg.get_center())
        return VGroup(bg, label).move_to(position)

    def draw_visual_story(self):
        raise NotImplementedError


class ContainerWithMostWaterScene(VisualTeachingScene):
    """Deterministic reference walkthrough for LeetCode 11."""
    problem_title = "11 · Container With Most Water"
    subtitle_text = "Two pointers · Move the shorter wall inward"

    def draw_visual_story(self):
        values = [1, 8, 6, 2, 5, 4, 8, 3, 7]
        chart = Axes(
            x_range=[-0.5, 8.5, 1], y_range=[0, 9, 2],
            x_length=10.8, y_length=3.3, tips=False,
            axis_config={"include_numbers": False, "stroke_color": MUTED},
        ).shift(UP * 0.05)
        bars = VGroup()
        for index, value in enumerate(values):
            height = chart.c2p(index, value)[1] - chart.c2p(index, 0)[1]
            bar = Rectangle(
                width=0.68, height=height, fill_color=BLUE, fill_opacity=0.68,
                stroke_color=BLUE, stroke_width=1.3,
            ).move_to(chart.c2p(index, value / 2))
            bars.add(bar)
        value_labels = VGroup(*[
            Text(str(value), font_size=17, color=WHITE).next_to(bar, UP, buff=0.05)
            for value, bar in zip(values, bars)
        ])
        index_labels = VGroup(*[
            Text(str(index), font_size=14, color=MUTED).next_to(bar, DOWN, buff=0.07)
            for index, bar in enumerate(bars)
        ])
        status = self.panel(
            "Start with the widest container", DOWN * 3.05,
            width=8.5, color=TEAL, font_size=20,
        )
        self.play(
            Create(chart),
            LaggedStart(*[GrowFromEdge(bar, DOWN) for bar in bars], lag_ratio=0.05),
            FadeIn(value_labels), FadeIn(index_labels), FadeIn(status), run_time=2.0,
        )
        left, right, best = 0, len(values) - 1, 0
        left_line = DashedLine(
            chart.c2p(left, 0), chart.c2p(left, values[left]), color=GOLD, stroke_width=3,
        )
        right_line = DashedLine(
            chart.c2p(right, 0), chart.c2p(right, values[right]), color=RED, stroke_width=3,
        )
        left_label = Text("L", font_size=21, color=GOLD, weight=BOLD).next_to(
            chart.c2p(left, 0), DOWN, buff=0.3,
        )
        right_label = Text("R", font_size=21, color=RED, weight=BOLD).next_to(
            chart.c2p(right, 0), DOWN, buff=0.3,
        )
        self.play(
            GrowFromCenter(left_line), GrowFromCenter(right_line),
            FadeIn(left_label), FadeIn(right_label), run_time=0.45,
        )
        while left < right:
            width = right - left
            height = min(values[left], values[right])
            area = width * height
            best = max(best, area)
            region = Polygon(
                chart.c2p(left, 0), chart.c2p(left, height),
                chart.c2p(right, height), chart.c2p(right, 0),
                color=TEAL, fill_color=TEAL, fill_opacity=0.13, stroke_width=1,
            )
            message = self.panel(
                f"width {width} × min({values[left]}, {values[right]}) = {area}  ·  best = {best}",
                DOWN * 3.05, width=8.5, color=TEAL, font_size=20,
            )
            self.play(
                FadeIn(region), Indicate(bars[left], color=GOLD),
                Indicate(bars[right], color=RED), Transform(status, message), run_time=0.65,
            )
            self.play(FadeOut(region), run_time=0.15)
            if values[left] < values[right]:
                left += 1
            else:
                right -= 1
            if left < right:
                new_left = DashedLine(
                    chart.c2p(left, 0), chart.c2p(left, values[left]),
                    color=GOLD, stroke_width=3,
                )
                new_right = DashedLine(
                    chart.c2p(right, 0), chart.c2p(right, values[right]),
                    color=RED, stroke_width=3,
                )
                new_left_label = Text(
                    "L", font_size=21, color=GOLD, weight=BOLD,
                ).next_to(chart.c2p(left, 0), DOWN, buff=0.3)
                new_right_label = Text(
                    "R", font_size=21, color=RED, weight=BOLD,
                ).next_to(chart.c2p(right, 0), DOWN, buff=0.3)
                self.play(
                    Transform(left_line, new_left), Transform(right_line, new_right),
                    Transform(left_label, new_left_label), Transform(right_label, new_right_label),
                    run_time=0.28,
                )
        final = self.panel(
            "Maximum area = 49  ·  O(N) time  ·  O(1) auxiliary space",
            DOWN * 3.05, width=8.5, color=GREEN, font_size=20,
        )
        self.play(Transform(status, final), run_time=0.8)
