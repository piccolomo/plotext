# Tests of the built plot, asking questions of the result rather than comparing pictures

import unittest
import time
import plotext as plt
from plotext._kernel.clink import clink


# Start from a plot of a known size, so that rows and columns can be counted
def prepare(width = 60, height = 20):
    fig = plt.figure
    fig.clear()
    plt.terminal.limit(False, False)
    fig.plot_size(width, height)
    return fig


# The rows of the built plot, with no colors in them
def rows_of(fig):
    return fig.build().string(colorless = True).rstrip("\n").split("\n")


# The plot is drawn where the data says, inside the size asked for
class canvas_tests(unittest.TestCase):

    # The plot is as wide and as tall as asked
    def test_size(self):
        fig = prepare(60, 20)
        fig.draw(fig.signal(plt.sin()))
        plot = fig.build()
        self.assertEqual(plot.size(), (60, 20))

    # A signal with no points leaves the canvas empty
    def test_empty_signal(self):
        fig = prepare()
        fig.draw(fig.signal([], []))
        painted = sum(row.count("█") + row.count("▚") for row in rows_of(fig))
        self.assertEqual(painted, 0)


# Signal line glyph style is selected through the public fluent API and reaches the C++ arm-merging renderer
class signal_line_style_tests(unittest.TestCase):

    def _render(self, values, style):
        fig = prepare(40, 16)
        fig.axes(False)
        signal = fig.signal(values).lines()
        if style is not None:
            signal.line_style(style)
        fig.draw(signal)
        return "\n".join(rows_of(fig))

    def test_default_style_is_unchanged(self):
        self.assertEqual(self._render([1, 3, 2, 5], None), self._render([1, 3, 2, 5], "default"))

    def test_style_order_and_scatter_behavior(self):
        before = prepare(40, 16)
        before.axes(False)
        before.draw(before.signal([1, 3, 2, 5]).line_style("asciichart").lines())

        after = prepare(40, 16)
        after.axes(False)
        after.draw(after.signal([1, 3, 2, 5]).lines().line_style("asciichart"))
        self.assertEqual("\n".join(rows_of(before)), "\n".join(rows_of(after)))

        plain = prepare(40, 16)
        plain.axes(False)
        plain.draw(plain.signal([1, 3, 2, 5]))
        styled = prepare(40, 16)
        styled.axes(False)
        styled.draw(styled.signal([1, 3, 2, 5]).line_style("asciichart"))
        self.assertEqual("\n".join(rows_of(plain)), "\n".join(rows_of(styled)))

        marked_line = prepare(40, 16)
        marked_line.axes(False)
        marked_line.draw(marked_line.signal([1, 3, 2, 5], marker = "X").lines().line_style("asciichart"))
        self.assertNotIn("X", "\n".join(rows_of(marked_line)))

        marked_scatter = prepare(40, 16)
        marked_scatter.axes(False)
        marked_scatter.draw(marked_scatter.signal([1, 3, 2, 5], marker = "X").line_style("asciichart"))
        self.assertIn("X", "\n".join(rows_of(marked_scatter)))

        labeled_line = prepare(40, 16)
        labeled_line.axes(False)
        labeled_line.draw(labeled_line.signal([1, 3, 2, 5], marker = "X").lines().line_style("asciichart").label("series"))
        self.assertIn("X series", "\n".join(rows_of(labeled_line)))

    def test_asciichart_public_api_renders_directional_glyphs(self):
        rendered = self._render([1, 3, 2, 5], "asciichart")
        self.assertIn("╭", rendered)
        self.assertIn("╯", rendered)
        self.assertTrue(any(glyph in rendered for glyph in "─│╮╰"))

    def test_horizontal_vertical_and_both_slopes(self):
        horizontal = self._render([2, 2, 2, 2], "asciichart")
        vertical_fig = prepare(40, 16)
        vertical_fig.axes(False)
        vertical_fig.draw(vertical_fig.signal([3, 3, 3, 3], [1, 2, 3, 4]).lines().line_style("asciichart"))
        vertical = "\n".join(rows_of(vertical_fig))
        rising = self._render([1, 2, 3, 4], "asciichart")
        falling = self._render([4, 3, 2, 1], "asciichart")
        self.assertIn("─", horizontal)
        self.assertIn("│", vertical)
        self.assertTrue(any(glyph in rising for glyph in "╭╮╰╯"))
        self.assertTrue(any(glyph in falling for glyph in "╭╮╰╯"))

    def test_all_corner_orientations_and_connected_segments(self):
        fig = prepare(40, 16)
        fig.axes(False)
        fig.ruler("x").lim(0, 8)
        fig.ruler("y").lim(0, 8)
        signal = fig.signal([1, 4, 4, 1, 1], [1, 1, 4, 4, 1]).lines().line_style("asciichart")
        fig.draw(signal)
        rendered = "\n".join(rows_of(fig))
        for corner in "╭╮╰╯":
            self.assertIn(corner, rendered)

    def test_overlapping_signals_merge_at_junction(self):
        fig = prepare(40, 16)
        fig.axes(False)
        fig.draw(fig.signal([1, 4], [2, 2]).lines().line_style("asciichart"))
        fig.draw(fig.signal([2.5, 2.5], [1, 3]).lines().line_style("asciichart"))
        self.assertIn("┼", "\n".join(rows_of(fig)))

    def test_repeated_points_render_without_failure(self):
        rendered = self._render([1, 1, 2, 2, 1], "asciichart")
        self.assertTrue(any(glyph in rendered for glyph in "─│╭╮╰╯"))

    def test_empty_and_single_point_signals(self):
        fig = prepare(40, 16)
        fig.axes(False)
        fig.draw(fig.signal([]).lines().line_style("asciichart"))
        self.assertEqual(fig.build().size(), (40, 16))

        fig = prepare(40, 16)
        fig.axes(False)
        fig.draw(fig.signal([2], marker = "X").lines().line_style("asciichart"))
        self.assertIn("X", "\n".join(rows_of(fig)))

    def test_repeated_build_is_stable(self):
        fig = prepare(40, 16)
        fig.axes(False)
        fig.draw(fig.signal([1, 3, 2, 5]).lines().line_style("asciichart"))
        first = "\n".join(rows_of(fig))
        self.assertEqual(first, "\n".join(rows_of(fig)))

    def test_identical_overlapping_signals_match_one_signal(self):
        single = prepare(40, 16)
        single.axes(False)
        single.draw(single.signal([1, 3, 2, 5]).lines().line_style("asciichart"))
        expected = "\n".join(rows_of(single))

        overlap = prepare(40, 16)
        overlap.axes(False)
        overlap.draw(overlap.signal([1, 3, 2, 5]).lines().line_style("asciichart"))
        overlap.draw(overlap.signal([1, 3, 2, 5]).lines().line_style("asciichart"))
        self.assertEqual(expected, "\n".join(rows_of(overlap)))

    def test_partial_shared_edge_matches_one_continuous_edge(self):
        single = prepare(40, 16)
        single.axes(False)
        single.ruler("x").lim(0, 8)
        single.ruler("y").lim(0, 4)
        single.draw(single.signal([1, 7], [2, 2]).lines().line_style("asciichart"))
        expected = "\n".join(rows_of(single))

        overlap = prepare(40, 16)
        overlap.axes(False)
        overlap.ruler("x").lim(0, 8)
        overlap.ruler("y").lim(0, 4)
        overlap.draw(overlap.signal([1, 5], [2, 2]).lines().line_style("asciichart"))
        overlap.draw(overlap.signal([3, 7], [2, 2]).lines().line_style("asciichart"))
        self.assertEqual(expected, "\n".join(rows_of(overlap)))

    def test_different_slope_crossing_keeps_merged_arms(self):
        fig = prepare(40, 16)
        fig.axes(False)
        fig.ruler("x").lim(0, 8)
        fig.ruler("y").lim(0, 8)
        fig.draw(fig.signal([1, 5], [1, 5]).lines().line_style("asciichart"))
        fig.draw(fig.signal([1, 5], [5, 1]).lines().line_style("asciichart"))
        rendered = "\n".join(rows_of(fig))
        self.assertGreaterEqual(rendered.count("┴"), 2)

    def test_disconnected_sections_do_not_supply_neighbour_arms(self):
        signal = plt.figure.signal([1, 2, 2, 2], [2, 2, 2, 3]).lines().line_style("asciichart")
        signal.line(2, False)
        signal._plot()
        at_shared_cell = [signal.get(i).marker()._get_model()
                          for i in range(signal.length())
                          if signal.get(i).x() == 2 and signal.get(i).y() == 2]
        self.assertIn("╴", at_shared_cell)
        self.assertIn("╷", at_shared_cell)
        self.assertFalse(any(glyph in at_shared_cell for glyph in "╭╮╰╯"))

    def test_plot_output_count_for_mixed_connection_pattern(self):
        signal = plt.figure.signal([0, 1, 1, 2, 3, 3], [0, 0, 0, 1, 1, 1]).lines().line_style("asciichart")
        signal.line(2, False).line(5, False)
        signal._plot()
        self.assertEqual(signal.length(), 15)

    def test_repeated_coordinate_cost_scales_near_linearly(self):
        def plot_time(length):
            signal = plt.figure.signal([1] * length).lines().line_style("asciichart")
            start = time.perf_counter()
            signal._plot()
            return time.perf_counter() - start

        plot_time(100)  # warm up imports, allocations, and the kernel path
        small = min(plot_time(3000) for _ in range(2))
        large = min(plot_time(12000) for _ in range(2))
        self.assertLess(large, small * 10)

    def test_invalid_style_raises(self):
        with self.assertRaises(ValueError):
            plt.figure.signal([1, 2]).line_style("unknown")

        signal = plt.figure.signal([1, 2])
        clink.signal_set_line_style(signal._pointer, 256)
        self.assertEqual(clink.signal_get_line_style(signal._pointer), 0)

    def test_style_survives_signal_copy(self):
        fig = prepare(40, 16)
        fig.axes(False)
        signal = fig.signal([1, 3, 2]).lines().line_style("asciichart")
        fig.draw(signal.copy())
        self.assertIn("╭", "\n".join(rows_of(fig)))

    # The tallest bar reaches the top row of the canvas, the shortest stays at the bottom
    def test_bar_heights(self):
        fig = prepare()
        fig.draw(fig.bar(["a", "b"], [1, 10]))
        rows = rows_of(fig)
        short_column, tall_column = rows[-1].index("a"), rows[-1].index("b")
        highest_painted_row = min(index for index, row in enumerate(rows) if "█" in row)
        self.assertIn("█", rows[highest_painted_row][tall_column - 1 : tall_column + 2])
        self.assertNotIn("█", rows[highest_painted_row][short_column - 1 : short_column + 2])

    # Nothing is painted outside the limits asked for, once they are pinned to the plot edge
    def test_limits_hold(self):
        fig = prepare()
        fig.draw(fig.signal([1] * 20))
        fig.ruler("y").lim(10, 190).alignment(lim = "edge")
        fig.ruler("x").lim(1, 20)
        painted = sum(row.count("▚") + row.count("█") + row.count("▄") for row in rows_of(fig))
        self.assertEqual(painted, 0)

    # A colorless build carries no color codes
    def test_colorless_build(self):
        fig = prepare()
        fig.draw(fig.signal(plt.sin()))
        self.assertEqual(fig.build().string(colorless = True).count("\033"), 0)


# The legend appears by itself and lists only what carries a label
class legend_tests(unittest.TestCase):

    # A labelled signal puts its label on the plot
    def test_label_shows(self):
        fig = prepare()
        fig.draw(fig.signal(plt.sin()).label("wave"))
        self.assertTrue(any("wave" in row for row in rows_of(fig)))

    # A signal left unlabelled brings no legend with it
    def test_no_label_no_legend(self):
        fig = prepare()
        fig.draw(fig.signal(plt.sin()))
        self.assertFalse(any("┌─" in row[1:] for row in rows_of(fig)[1:-1]))

    # Of two signals only the labelled one is listed
    def test_only_labelled_listed(self):
        fig = prepare()
        fig.draw(fig.signal(plt.sin()).label("named"))
        fig.draw(fig.signal(plt.sin(phase = 1)))
        rows = rows_of(fig)
        self.assertTrue(any("named" in row for row in rows))

    # The legend switched off stays hidden even with labels around
    def test_legend_off(self):
        fig = prepare()
        fig.draw(fig.signal(plt.sin()).label("wave"))
        fig.legend(False)
        self.assertFalse(any("wave" in row for row in rows_of(fig)))


# A grid of subplots fills the size of the figure
class subplot_tests(unittest.TestCase):

    # Four panels build together at the size of the figure
    def test_grid_size(self):
        fig = prepare(80, 24)
        fig.subplots(2, 2)
        for row in [1, 2]:
            for col in [1, 2]:
                panel = fig.subplot(row, col)
                panel.draw(panel.signal(plt.sin()))
        self.assertEqual(fig.build().size(), (80, 24))

    # Each panel takes its share of the figure width
    def test_panel_share(self):
        fig = prepare(80, 24)
        fig.subplots(1, 2)
        for col in [1, 2]:
            panel = fig.subplot(1, col)
            panel.draw(panel.signal(plt.sin()))
        fig.build()
        self.assertEqual(fig.subplot(1, 1).size()[0], 40)
