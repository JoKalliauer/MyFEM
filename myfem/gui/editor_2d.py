# AI created the file
# Author: Copilot
# Copyright, License: GPLv3
# Created: 2026-11-23

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-11-24 23:24 CET: Copilot: Adds selection, context menus, and mouse-wheel zoom
# 2026-11-28 22:03 CET: Copilot: Displays loads, support reactions, and result diagrams
# 2026-12-05 19:45 CET: Copilot: Projects 3D models onto x-z or x-y planes
# 2026-12-22 02:11 CET: Claude Opus 5.6: Draws hinges, springs, buckling shapes, six internal
#   forces, deflections, and envelopes
# 2026-12-22 09:52 CET: Claude Opus 5.6: Hides parts of the drawing and zooms to the model
# 2026-12-23 22:25 CET: Claude Opus 5.6: Draws distributed loads in local axes and per projected
#   length
# 2026-12-25 07:50 CET: Claude Opus 5.6: Arranges texts without overlaps, keeps symbols readable at
#   every zoom, and pans with the middle button
# 2026-12-26 20:03 CET: Claude Opus 5.6: Draws springs between nodes, offset beam ends, model IQ100,
#   jumps, and kinks
# 2026-12-26 22:03 CET: Claude Opus 5.6: Draws sliding supports as a triangle or block with a
#   parallel line
# 2026-12-27 10:15 CET: Claude Opus 5.6: Draws beams one after the other, with a preview of the
#   next one
# 2026-12-27 11:20 CET: Claude Opus 5.6: Zooms to a window, and chooses places for supports
# 2026-12-27 15:45 CET: Claude Opus 5.6: Shows the whole structure despite many texts at one place
# 2026-12-29 01:12 CET: Claude Opus 5.6: Draws gray what is switched off, and has a context menu for beams

"""Interactive 2D canvas for entering 3D models through planar projections."""

import itertools
import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Literal

from PySide6.QtCore import QEvent, QLineF, QPoint, QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QKeyEvent,
    QKeySequence,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPixmap,
    QPolygonF,
    QResizeEvent,
    QTransform,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QGraphicsItem,
    QGraphicsLineItem,
    QGraphicsPathItem,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsView,
    QRubberBand,
    QStyleOptionGraphicsItem,
    QToolTip,
    QWidget,
)

from myfem.beam_results import Deflections
from myfem.buckling_results import BucklingShape
from myfem.distributed_loads import beam_axes
from myfem.inactive import acts, beams_off, nodes_left_out
from myfem.structural_options import IMPOSED_LOADS, validate_distributed_load
from myfem.transform import Vector, support_axes

# Parts of the drawing that can be hidden, with their names in the View menu.
VIEW_PARTS = {
    "grid": "&Grid",
    "axes": "&Axes",
    "background": "&Background image",
    "node_names": "&Node names",
    "fibers": "Reference &fibers",
    "supports": "&Supports",
    "loads": "&Loads",
    "load_values": "Load &values",
    "reactions": "Support &reactions",
    "reaction_values": "Reaction val&ues",
    "diagram_points": "&Points of the diagrams",
    "result_values": "Values at the &diagrams",
}
_PIXELS_PER_METER = 30.0  # at zoom 1
_GRID_STEP = 0.5  # m, finest automatic grid
_MIN_GRID_PIXELS = 12.0  # Closer lines on the screen are left out.
_ENDLESS = 1e6
_NODE_SNAP_RADIUS = 15.0
_BEAM_NODE_SNAP_RADIUS = 2 * _NODE_SNAP_RADIUS
_NODE_DISC = 6.0  # A click here always means the node.
_NODE_PRIORITY_RADIUS = 11.0  # A click here means the node, not a beam or load.
_DEFAULT_AREA = QRectF(-30, -20, 60, 40)  # m
_REFERENCE_FIBER_COLOR = "#747c85"
_REFERENCE_FIBER_OFFSET = 7.0
_ZOOM_FACTOR = 1.15
_MIN_ZOOM = 0.2
_MAX_ZOOM = 20.0
_MAX_FIT = 10.0
_LEAST_SHARE = 0.25  # of the view that the structure takes, despite many texts
_LARGEST_DIAGRAMS = 2.5  # Diagrams grow up to this zoom.
_LOAD_COLOR = "#1976d2"
_INACTIVE_COLOR = "#a3abb4"  # Beams, loads, and supports that are switched off
_LOAD_ARROW_LENGTH = 24.0
_LOAD_ARROW_HEAD = 7.0
_NODE_COLOR = "#c62828"
_NODE_PEN_COLOR = "#8e1b1b"
_PENDING_COLOR = "#f2a541"
_REACTION_COLOR = "#2e7d32"
_REACTION_ARROW_LENGTH = 42.0
_BUCKLING_COLOR = "#d84315"
_BUCKLING_AMPLITUDE = 45.0
_DIAGRAM_HEIGHT = 60.0
_MIN_POINT_DISTANCE = 12.0  # Closer points of the diagrams are left out.
_DIAGRAM_COLOR = "#7b1fa2"
_DEFLECTION_COLOR = "#00796b"
_EXTEND_SELECTION = (
    Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier
)


CanvasMode = Literal["select", "node", "beam", "support", "measure"]


class _SelectionFrame(QRubberBand):
    """A solid blue frame, or a dashed green one that also takes what it crosses."""

    crossing = False

    def paintEvent(self, event: QPaintEvent) -> None:
        color = QColor("#2e7d32" if self.crossing else "#1565c0")
        painter = QPainter(self)
        style = Qt.PenStyle.DashLine if self.crossing else Qt.PenStyle.SolidLine
        painter.setPen(QPen(color, 1, style))
        color.setAlpha(40)
        painter.setBrush(color)
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))


def _touches(frame: QRectF, line: QLineF) -> bool:
    """Return whether a part of a line lies in a frame."""
    if frame.contains(line.p1()) or frame.contains(line.p2()):
        return True
    corners = [
        *(frame.topLeft(), frame.topRight()),
        *(frame.bottomRight(), frame.bottomLeft()),
    ]
    return any(
        line.intersects(QLineF(corners[index - 1], corners[index]))[0]
        == QLineF.IntersectionType.BoundedIntersection
        for index in range(4)
    )


def _smooth_path(points: list[QPointF]) -> QPainterPath:
    """Return a smooth curve through all points."""
    path = QPainterPath(points[0])
    for index, (tail, tip) in enumerate(itertools.pairwise(points)):
        before = points[max(index - 1, 0)]
        after = points[min(index + 2, len(points) - 1)]
        path.cubicTo(tail + (tip - before) / 6, tip - (after - tail) / 6, tip)
    return path


@dataclass
class _Label:
    """A text that is moved until it does not cover other texts."""

    item: QGraphicsSimpleTextItem
    anchor: QPointF
    direction: QPointF
    gap: float
    rank: float  # Low ranks are placed first.
    optional: bool = False  # Left out if there is no free place.


class _Occupied:
    """Find texts and lines near a rectangle quickly."""

    _CELL = 32

    def __init__(self) -> None:
        self._texts: dict[tuple[int, int], list[QRectF]] = {}
        self._points: dict[tuple[int, int], list[tuple[float, float]]] = {}

    def _cells(self, area: QRectF) -> itertools.product:
        return itertools.product(
            range(int(area.left() // self._CELL), int(area.right() // self._CELL) + 1),
            range(int(area.top() // self._CELL), int(area.bottom() // self._CELL) + 1),
        )

    def add_text(self, area: QRectF) -> None:
        for cell in self._cells(area):
            self._texts.setdefault(cell, []).append(area)

    def add_point(self, x: float, y: float) -> None:
        cell = int(x // self._CELL), int(y // self._CELL)
        self._points.setdefault(cell, []).append((x, y))

    def covers_text(self, area: QRectF) -> bool:
        return any(
            area.intersects(other)
            for cell in self._cells(area)
            for other in self._texts.get(cell, ())
        )

    def points_in(self, area: QRectF) -> int:
        left, right, top, bottom = (
            area.left(),
            area.right(),
            area.top(),
            area.bottom(),
        )
        return sum(
            left <= x <= right and top <= y <= bottom
            for cell in self._cells(area)
            for x, y in self._points.get(cell, ())
        )


def _major_factor(step: float) -> int:
    """Return how many grid steps lie between two stronger lines."""
    leading = step / 10 ** math.floor(math.log10(step) + 1e-9)
    return 2 if abs(leading - 5) < 1e-6 else 5


class _Grid(QGraphicsItem):
    """Draw grid lines over the visible area only, so the grid never ends."""

    def __init__(self, canvas: ModelCanvas2D) -> None:
        super().__init__()
        self._canvas = canvas
        self.setFlag(self.GraphicsItemFlag.ItemUsesExtendedStyleOption)

    def boundingRect(self) -> QRectF:
        return QRectF(-_ENDLESS, -_ENDLESS, 2 * _ENDLESS, 2 * _ENDLESS)

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionGraphicsItem,
        widget: QWidget | None = None,
    ) -> None:
        area = option.exposedRect
        scale = self._canvas.transform().m11()
        minor = self._canvas.grid_step * self._canvas.pixels_per_meter
        major = minor * _major_factor(self._canvas.grid_step)
        for step, color in ((minor, "#e5eaf0"), (major, "#d0d9e3")):
            if step * scale < _MIN_GRID_PIXELS:
                continue
            painter.setPen(QPen(QColor(color), 1 / scale))
            for index in range(
                math.floor(area.left() / step), math.ceil(area.right() / step) + 1
            ):
                x = index * step
                painter.drawLine(QPointF(x, area.top()), QPointF(x, area.bottom()))
            for index in range(
                math.floor(area.top() / step), math.ceil(area.bottom() / step) + 1
            ):
                y = index * step
                painter.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))


class ModelCanvas2D(QGraphicsView):
    """Display a model in the x-z plane and emit requests for graphical input."""

    node_position_clicked = Signal(float, float)
    node_selected = Signal(str)
    object_selected = Signal(str, str)
    several_selected = Signal(int, int)  # numbers of nodes and beams
    object_double_clicked = Signal(str, str)
    node_context_requested = Signal(str, QPoint)
    beam_context_requested = Signal(str, QPoint)
    load_context_requested = Signal(str, QPoint)
    message_requested = Signal(str)
    point_measured = Signal(float, float)  # not snapped to the grid
    beam_chain_ended = Signal()
    # Support tool: node or "" for a free place, its coordinates, and whether to go on
    support_place_clicked = Signal(str, float, float, bool)
    support_nodes_framed = Signal(list, bool)
    support_places_chosen = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._view_plane: Literal["xz", "xy"] = "xz"
        self._axis_names: list[QGraphicsSimpleTextItem] = []
        self._pixels_per_meter = _PIXELS_PER_METER
        self._model_area = _DEFAULT_AREA
        self._pan_start: tuple[QPointF, QPointF] | None = None
        self._labels: list[_Label] = []
        self._diagram_height = _DIAGRAM_HEIGHT
        self.setObjectName("model_canvas_2d")
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setBackgroundBrush(QColor("#fbfcfe"))
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        # Bars that come and go would shift the drawing while zooming.
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.NoAnchor)
        self._mode: CanvasMode = "select"
        self._zooming = False  # The next frame sets the visible area.
        # Places for new supports in m, to the right and down
        self._support_places: list[tuple[float, float]] = []
        self._node_places: dict[str, QPointF] = {}  # m, to the right and down
        self._node_positions: dict[str, QPointF] = {}  # in the scene
        self._beam_endpoints: list[tuple[str, str, str]] = []
        self._supports: list[tuple[str, bool, bool, bool]] = []
        self._support_springs: dict[str, tuple[bool, ...]] = {}
        # Clockwise turn of inclined supports on the screen in degrees.
        self._support_turns: dict[str, float] = {}
        self._background: tuple[QPixmap, float, float, float, float] | None = None
        # Places of the beam ends in m, which can lie beside the nodes
        self._beam_ends: dict[str, tuple[QPointF, QPointF]] = {}
        self._beam_hinges: dict[str, tuple[bool, bool]] = {}
        # Beam ends with a rotational spring in the plane, and springs between nodes
        self._sprung_ends: dict[str, tuple[bool, bool]] = {}
        self._couplings: list[tuple[str, str]] = []
        self._hinged_nodes: set[str] = set()
        self._loads: list[dict[str, object]] = []
        self._load_color = _LOAD_COLOR
        self._inactive_beams: set[str] = set()
        self._inactive_nodes: set[str] = set()
        self._local_axes: dict[str, tuple[Vector, Vector, Vector]] = {}
        self._support_reactions: dict[str, tuple[float, float]] = {}
        self._beam_diagrams: dict[str, dict[str, list[tuple[float, float]]]] = {}
        self._lower_diagrams: dict[str, dict[str, list[tuple[float, float]]]] = {}
        self._extremes: dict[str, dict[str, tuple[float, float]]] = {}
        self._deflections: Deflections = {}
        self._beam_lengths: dict[str, float] = {}
        self._hidden: frozenset[str] = frozenset()
        self._fixed_grid_step = 0.0
        self._result_diagram: str | None = None
        self._beam_axes: dict[str, dict[str, tuple[float, float, float]]] = {}
        self._shear_drawing: Literal["axes", "forces"] = "forces"
        self._like_iq100 = False
        self._buckling_shape: BucklingShape | None = None
        self._shape_is_influence_line = False
        self._shape_hinges: list[tuple[str, float]] | None = None
        self._buckling_caption = ""
        self._selected_object: tuple[str, str] | None = None
        # Two or more nodes and beams, or empty if at most one object is selected.
        self._selected_group: list[tuple[str, str]] = []
        self._frame_origin: QPoint | None = None
        self._frame = _SelectionFrame(QRubberBand.Shape.Rectangle, self.viewport())
        self._pending_node_id: str | None = None
        self._mouse_pixel: QPoint | None = None  # None outside of the canvas
        self.setMinimumSize(360, 300)
        self.viewport().setMouseTracking(True)
        self.set_model(None)
        self._move_to(QPointF(0, 0))

    def wheelEvent(self, event: QWheelEvent) -> None:
        delta = event.angleDelta().y() or event.pixelDelta().y()
        if delta == 0:
            super().wheelEvent(event)
            return

        steps = max(-20.0, min(20.0, delta / 120.0))
        zoom = self.zoom * _ZOOM_FACTOR**steps
        pixel = event.position()
        place = self.mapToScene(pixel.toPoint()) / self._pixels_per_meter
        self._set_view(max(self._min_zoom(), min(_MAX_ZOOM, zoom)), place, pixel)
        event.accept()

    @property
    def pixels_per_meter(self) -> float:
        """The scale of the scene, without the transformation of the view."""
        return self._pixels_per_meter

    @property
    def zoom(self) -> float:
        """The scale of the drawing; 1 shows 30 pixels per meter.

        Only the coordinates are scaled, so symbols and texts keep their size, and
        zooming in makes room between them.
        """
        return self.transform().m11() * self._pixels_per_meter / _PIXELS_PER_METER

    def _set_view(
        self, zoom: float, place: QPointF, pixel: QPointF | None = None
    ) -> None:
        """Set the zoom and show a place in m at a pixel, by default the middle."""
        self._set_pixels_per_meter(_PIXELS_PER_METER * zoom)
        self.resetTransform()
        center = place * self._pixels_per_meter
        if pixel is not None:
            center += QRectF(self.viewport().rect()).center() - pixel
        self._move_to(center)

    def _set_pixels_per_meter(self, value: float) -> None:
        if value == self._pixels_per_meter:
            return
        self._pixels_per_meter = value
        self._node_positions = {
            name: place * value for name, place in self._node_places.items()
        }
        self._redraw_model()

    def _move_to(self, center: QPointF) -> None:
        """Show a point of the scene in the middle, also outside of the model."""
        scale = self.transform().m11()
        size = self.viewport().size()
        visible = QRectF(0, 0, size.width() / scale, size.height() / scale)
        visible.moveCenter(center)
        area = self._model_area
        factor = self._pixels_per_meter
        whole = QRectF(area.topLeft() * factor, area.size() * factor)
        self.setSceneRect(whole.united(visible))
        self.centerOn(center)
        self.place_axis_names()

    def view_state(self) -> tuple[float, QTransform, QRectF, int, int]:
        """Return the zoom and place of the view for restore_view()."""
        return (
            self._pixels_per_meter,
            self.transform(),
            self.sceneRect(),
            self.horizontalScrollBar().value(),
            self.verticalScrollBar().value(),
        )

    def restore_view(self, state: tuple[float, QTransform, QRectF, int, int]) -> None:
        """Return to a view that was read with view_state()."""
        pixels_per_meter, transform, area, across, down = state
        self._set_pixels_per_meter(pixels_per_meter)
        self.setTransform(transform)
        self.setSceneRect(area)
        self.horizontalScrollBar().setValue(across)
        self.verticalScrollBar().setValue(down)
        self.place_axis_names()

    def _min_zoom(self) -> float:
        """Return the smallest scale, which still allows seeing a large model."""
        size = self.viewport().size()
        width, height = (
            length * _PIXELS_PER_METER
            for length in (self._model_area.width(), self._model_area.height())
        )
        return min(_MIN_ZOOM, size.width() / width, size.height() / height)

    @property
    def grid_step(self) -> float:
        """The distance of the grid lines in m, to which clicks snap."""
        if self._fixed_grid_step:
            return self._fixed_grid_step
        smallest = _MIN_GRID_PIXELS / (_PIXELS_PER_METER * self.zoom)
        step, factors = _GRID_STEP, itertools.cycle((2, 2, 2.5))
        while step < smallest:
            step *= next(factors)
        return step

    def set_grid_step(self, step: float) -> None:
        """Set the distance of the grid lines in m; 0 fits it to the zoom."""
        self._fixed_grid_step = step
        self.viewport().update()

    def _snapped(self, position: QPointF) -> tuple[float, float]:
        """Return the nearest grid point in m, to the right and down."""
        step = self.grid_step
        x, down = (
            round(round(value / self._pixels_per_meter / step) * step, 6)
            for value in (position.x(), position.y())
        )
        return x, down

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.place_axis_names()

    def scrollContentsBy(self, dx: int, dy: int) -> None:
        super().scrollContentsBy(dx, dy)
        self.place_axis_names()

    def place_axis_names(self) -> None:
        """Keep the names of the axes at the edge of the visible area."""
        if not self._axis_names:
            return
        size = self.viewport().size()
        origin = self.mapFromScene(QPointF(0, 0))
        for name, along_x in zip(self._axis_names, (True, False), strict=True):
            box = name.boundingRect()
            right, bottom = size.width() - box.width(), size.height() - box.height()
            if along_x:
                x, y = right - 8, max(4, min(bottom - 4, origin.y() + 4))
            else:
                # Each name stands at the positive end of its axis.
                x = max(4, min(right - 4, origin.x() + 6))
                y = bottom - 8 if self._view_plane == "xz" else 8
            name.setPos(self.mapToScene(round(x), round(y)))

    def _fit_scene_rect(self) -> None:
        """Let the view scroll over the whole model and some space around it."""
        area = QPolygonF(list(self._node_places.values())).boundingRect()
        margin = max(area.width(), area.height()) / 2
        area = _DEFAULT_AREA.united(area.adjusted(-margin, -margin, margin, margin))
        if area != self._model_area:
            self._model_area = area
            self._move_to(self._center())

    def _center(self) -> QPointF:
        return self.mapToScene(self.viewport().rect().center())

    def set_background_image(
        self,
        image: QPixmap | None,
        x: float = 0.0,
        coordinate: float = 0.0,
        width: float = 1.0,
        opacity: float = 0.5,
    ) -> None:
        """Set an image behind the model by its top left corner and width in m."""
        if image is None or image.isNull():
            if self._background is None:
                return
            self._background = None
        else:
            self._background = (image, x, coordinate, width, opacity)
        self._redraw_model()

    def _draw_background(self) -> None:
        if self._background is None or "background" in self._hidden:
            return
        image, x, coordinate, width, opacity = self._background
        item = self._scene.addPixmap(image)
        item.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        item.setScale(width * self._pixels_per_meter / image.width())
        down = coordinate if self._view_plane == "xz" else -coordinate
        item.setPos(x * self._pixels_per_meter, down * self._pixels_per_meter)
        item.setOpacity(opacity)
        item.setZValue(-1)
        item.setData(0, "background")

    def set_mode(self, mode: CanvasMode) -> None:
        """Set the active canvas input tool."""
        self._mode = mode
        self._show_cursor()

    def _show_cursor(self) -> None:
        self.setCursor(
            Qt.CursorShape.ArrowCursor
            if self._mode == "select" and not self._zooming
            else Qt.CursorShape.CrossCursor
        )

    @property
    def zooming(self) -> bool:
        """Return whether the next frame sets the visible area."""
        return self._zooming

    def set_zooming(self, zooming: bool) -> None:
        """Let the next frame set the visible area; the active tool goes on afterwards."""
        self._zooming = zooming
        self._frame_origin = None
        self._frame.hide()
        self._show_cursor()

    def _zoom_to_frame(self, area: QRect) -> None:
        view = self.viewport().size()
        # A small margin keeps all of the frame visible despite whole pixels.
        factor = 0.95 * min(view.width() / area.width(), view.height() / area.height())
        middle = self._scene_area(area).center() / self._pixels_per_meter
        zoom = max(self._min_zoom(), min(_MAX_ZOOM, self.zoom * factor))
        self._set_view(zoom, middle)

    def set_support_places(self, places: list[tuple[float, float]]) -> None:
        """Mark places in m where supports will be added."""
        down = 1 if self._view_plane == "xz" else -1
        self._support_places = [(x, down * coordinate) for x, coordinate in places]
        self.viewport().update()

    @property
    def mode(self) -> CanvasMode:
        """Return the active input tool."""
        return self._mode

    def set_pending_node(self, node_id: str | None) -> None:
        """Highlight the start of the next beam and preview the beam to the mouse."""
        self._pending_node_id = node_id
        self._redraw_model()
        self.viewport().update()

    def _node_or_grid_point(self, position: QPointF) -> tuple[str | None, QPointF]:
        """Return the node at a click or, without one, the nearest grid point."""
        node_id = self._nearest_node(position, maximum_distance=_BEAM_NODE_SNAP_RADIUS)
        if node_id is not None:
            return node_id, self._node_positions[node_id]
        return None, QPointF(*self._snapped(position)) * self._pixels_per_meter

    def beam_preview(self) -> QLineF | None:
        """Return the next beam in the scene as a click at the mouse would create it."""
        start = self._node_positions.get(self._pending_node_id or "")
        if self._mode != "beam" or start is None or self._mouse_pixel is None:
            return None
        _, end = self._node_or_grid_point(self.mapToScene(self._mouse_pixel))
        return QLineF(start, end)

    def drawForeground(self, painter: QPainter, rect: QRectF | QRect) -> None:
        super().drawForeground(painter, rect)
        line = self.beam_preview()
        if line is not None:
            pen = QPen(QColor("#334155"), 1)
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.drawLine(line)
        painter.setPen(QPen(QColor(_NODE_PEN_COLOR), 1.5))
        painter.setBrush(QColor(_PENDING_COLOR))
        for x, down in self._support_places:
            painter.drawEllipse(QPointF(x, down) * self._pixels_per_meter, 6, 6)

    def set_model(self, model: dict[str, object] | None) -> None:
        """Replace the displayed geometry with a compiled model."""
        self._node_places = {}
        self._node_positions = {}
        self._beam_endpoints = []
        self._supports = []
        self._support_springs = {}
        self._support_turns = {}
        self._beam_ends = {}
        self._beam_hinges = {}
        self._sprung_ends = {}
        self._couplings = []
        self._hinged_nodes = set()
        self._loads = []
        self._inactive_beams = set()
        self._inactive_nodes = set()
        self._support_reactions = {}
        self._beam_diagrams = {}
        self._lower_diagrams = {}
        self._extremes = {}
        self._deflections = {}
        self._beam_lengths = {}
        self._result_diagram = None
        self._buckling_shape = None
        self._clear_scene()
        if model is None:
            self._selected_object = None
            self._selected_group = []
            self._draw_grid()
            return
        view_plane = model.get("view_plane", "xz")
        if view_plane not in ("xz", "xy"):
            raise ValueError("Model view_plane must be 'xz' or 'xy'")
        self._view_plane = view_plane

        node_records = model.get("nodes")
        beam_records = model.get("beams")
        if not isinstance(node_records, list) or not isinstance(beam_records, list):
            raise TypeError("Model nodes and beams must be lists")

        for record in node_records:
            if not isinstance(record, dict):
                raise TypeError("Each model node must be an object")
            identifier = record.get("id")
            x = record.get("x")
            y = record.get("y")
            z = record.get("z")
            if (
                not isinstance(identifier, str)
                or isinstance(x, bool)
                or not isinstance(x, (int, float))
                or isinstance(y, bool)
                or not isinstance(y, (int, float))
                or isinstance(z, bool)
                or not isinstance(z, (int, float))
            ):
                raise TypeError("Each model node must have an id and numeric x, y, z")
            vertical = z if self._view_plane == "xz" else -y
            place = QPointF(float(x), float(vertical))
            self._node_places[identifier] = place
            if record.get("hinge"):
                self._hinged_nodes.add(identifier)
            self._node_positions[identifier] = place * self._pixels_per_meter

        for record in beam_records:
            if not isinstance(record, dict):
                raise TypeError("Each model beam must be an object")
            identifier = record.get("id")
            start_id = record.get("node_start")
            end_id = record.get("node_end")
            if (
                not isinstance(identifier, str)
                or not isinstance(start_id, str)
                or not isinstance(end_id, str)
                or start_id not in self._node_positions
                or end_id not in self._node_positions
            ):
                raise TypeError(
                    "Each model beam must have an id and reference existing nodes"
                )
            self._beam_endpoints.append((identifier, start_id, end_id))
            self._beam_lengths[identifier] = float(record.get("length", 1.0))
            down = (2, 1) if self._view_plane == "xz" else (1, -1)
            self._beam_ends[identifier] = tuple(
                self._node_places[node]
                + QPointF(float(offset[0]), down[1] * float(offset[down[0]]))
                for node, offset in (
                    (start_id, record.get("offset_start", (0, 0, 0))),
                    (end_id, record.get("offset_end", (0, 0, 0))),
                )
            )
            # Local y is out of plane in x-z; local z is out of plane in x-y.
            hinge = "Ry" if self._view_plane == "xz" else "Rz"
            self._beam_hinges[identifier] = (
                hinge in record.get("releases_start", []),
                hinge in record.get("releases_end", []),
            )

            self._sprung_ends[identifier] = tuple(
                hinge in record.get(key, {}) for key in ("springs_start", "springs_end")
            )

        self._couplings = [
            (str(spring["node_start"]), str(spring["node_end"]))
            for spring in model.get("springs", [])
        ]
        self._inactive_beams = beams_off(model)
        self._inactive_nodes = nodes_left_out(model)
        self._local_axes = beam_axes(model)
        self._fit_scene_rect()

        support_records = model.get("supports")
        if not isinstance(support_records, list):
            raise TypeError("Model supports must be a list")
        for record in support_records:
            if not isinstance(record, dict):
                raise TypeError("Each model support must be an object")
            node_id = record.get("node")
            dx = record.get("DX")
            projected_translation = record.get(
                "DZ" if self._view_plane == "xz" else "DY"
            )
            projected_rotation = record.get("RY" if self._view_plane == "xz" else "RZ")
            if (
                not isinstance(node_id, str)
                or node_id not in self._node_positions
                or not isinstance(dx, bool)
                or not isinstance(projected_translation, bool)
                or not isinstance(projected_rotation, bool)
            ):
                raise TypeError("Each support must define its projected restraints")
            self._supports.append(
                (node_id, dx, projected_translation, projected_rotation)
            )
            springs = record.get("springs", {})
            projected = (
                ("DX", "DZ", "RY") if self._view_plane == "xz" else ("DX", "DY", "RZ")
            )
            self._support_springs[node_id] = tuple(dof in springs for dof in projected)
            across = support_axes(record)[0]
            down = across[2] if self._view_plane == "xz" else -across[1]
            if math.hypot(across[0], down) > 1e-9:
                self._support_turns[node_id] = math.degrees(math.atan2(down, across[0]))

        load_records = model.get("loads")
        if not isinstance(load_records, list):
            raise TypeError("Model loads must be a list")
        beam_ids = {beam_id for beam_id, _, _ in self._beam_endpoints}
        for record in load_records:
            if not isinstance(record, dict):
                raise TypeError("Each model load must be an object")
            load_type = record.get("type")
            direction = record.get("direction")
            case = record.get("case")
            if load_type == "node":
                node_id = record.get("node")
                if (
                    not isinstance(node_id, str)
                    or node_id not in self._node_positions
                    or direction not in ("FX", "FY", "FZ", "MX", "MY", "MZ")
                    or not isinstance(case, str)
                    or not self._is_number(record.get("value"))
                ):
                    raise TypeError(
                        "Each nodal load must define a valid node and value"
                    )
            elif load_type == "beam_point":
                beam_id = record.get("beam")
                if (
                    not isinstance(beam_id, str)
                    or beam_id not in beam_ids
                    or direction not in ("FX", "FY", "FZ", "MX", "MY", "MZ")
                    or not isinstance(case, str)
                    or not self._is_number(record.get("value"))
                    or not self._is_number(record.get("position"))
                ):
                    raise TypeError(
                        "Each point load must define a valid beam and value"
                    )
            elif load_type == "beam_distributed":
                beam_id = record.get("beam")
                if (
                    not isinstance(beam_id, str)
                    or beam_id not in beam_ids
                    or not isinstance(case, str)
                    or any(
                        not self._is_number(record.get(key))
                        for key in (
                            "value_start",
                            "value_end",
                            "position_start",
                            "position_end",
                        )
                    )
                ):
                    raise TypeError(
                        "Each distributed load must define a valid beam, "
                        "values, and positions"
                    )
                validate_distributed_load(record)
            elif load_type in IMPOSED_LOADS:
                if record.get("beam") not in beam_ids:
                    raise TypeError("Each beam load must reference a valid beam")
            elif load_type != "self_weight":
                raise TypeError(f"Unsupported 3D load type: {load_type!r}")
            self._loads.append(record)
        if self._selected_object is not None:
            kind, identifier = self._selected_object
            available_ids = {
                "node": set(self._node_positions),
                "beam": {beam_id for beam_id, _, _ in self._beam_endpoints},
                "support": {node_id for node_id, _, _, _ in self._supports},
                "load": {str(index) for index in range(len(self._loads))},
            }
            if identifier not in available_ids.get(kind, set()):
                self._selected_object = None
        present = set(self._all_objects())
        self._set_group([item for item in self._selected_group if item in present])
        self._redraw_model()

    def set_support_reactions(self, reactions: dict[str, tuple[float, float]]) -> None:
        """Display the two projected support reaction components in kN."""
        validated: dict[str, tuple[float, float]] = {}
        for node_id, values in reactions.items():
            if (
                not isinstance(node_id, str)
                or not isinstance(values, tuple)
                or len(values) != 2
                or any(
                    isinstance(value, bool) or not isinstance(value, (int, float))
                    for value in values
                )
            ):
                raise TypeError(
                    "Support reactions must map node IDs to two projected force values"
                )
            validated[node_id] = (float(values[0]), float(values[1]))
        self._support_reactions = validated
        self._redraw_model()

    def set_beam_diagrams(
        self,
        diagrams: dict[str, dict[str, list[tuple[float, float]]]],
        axes: dict[str, dict[str, tuple[float, float, float]]] | None = None,
        extremes: dict[str, dict[str, tuple[float, float]]] | None = None,
        lower: dict[str, dict[str, list[tuple[float, float]]]] | None = None,
    ) -> None:
        """Set sampled internal forces in kN or kNm and the local beam axes.

        ``extremes`` holds the exact maximum and minimum of each diagram. For an
        envelope, ``diagrams`` are the upper and ``lower`` the lower limits.
        """
        self._beam_diagrams = diagrams
        self._beam_axes = axes or {}
        self._extremes = extremes or {}
        self._lower_diagrams = lower or {}
        self._redraw_model()

    def has_results(self) -> bool:
        """Return whether the results of a calculation belong to this drawing."""
        return bool(self._beam_diagrams)

    def set_deflections(self, deflections: Deflections) -> None:
        """Set global displacements in mm along the beams."""
        self._deflections = deflections
        self._redraw_model()

    def set_hidden_parts(self, parts: Iterable[str]) -> None:
        """Hide these VIEW_PARTS and show all others."""
        self._hidden = frozenset(parts)
        kind = self._selected_object[0] if self._selected_object else ""
        if f"{kind}s" in self._hidden:
            self._selected_object = None
        self._redraw_model()

    def zoom_to_model(self) -> None:
        """Show the whole model with its loads and results.

        If many texts would leave little room for the structure, show only that whole.
        """
        self._zoom_to(self._drawn_area)
        nodes = self._node_area()
        size, scale = self.viewport().size(), self.transform().m11()
        share = max(nodes.width() / size.width(), nodes.height() / size.height())
        if nodes.size().isNull() or share * scale > _LEAST_SHARE:
            return
        if self.zoom < _MAX_FIT * 0.999:
            self._zoom_to(self._node_area)

    def _drawn_area(self) -> QRectF:
        area = QRectF()
        for item in self._scene.items():
            if item.isVisible() and item.data(0) not in ("grid", "axes", "background"):
                area = area.united(item.sceneBoundingRect())
        return area

    def _node_area(self) -> QRectF:
        return QPolygonF(list(self._node_positions.values())).boundingRect()

    def _zoom_to(self, find_area: Callable[[], QRectF]) -> None:
        """Show an area of the scene; symbols in it may keep their size."""
        for _ in range(8):  # The bounds of the symbols depend on the zoom.
            area = find_area()
            if area.isEmpty() and area.size().isNull():
                self._set_view(1.0, QPointF(0, 0))
                return
            size, scale = self.viewport().size(), self.transform().m11()
            factor = min(
                size.width() / (area.width() + 40), size.height() / (area.height() + 40)
            )
            zoom = self.zoom * factor / scale
            zoom = max(self._min_zoom(), min(_MAX_FIT, zoom))
            done = abs(zoom / self.zoom - 1) < 0.001
            self._set_view(zoom, area.center() / self._pixels_per_meter)
            if done:
                break

    @property
    def view_plane(self) -> Literal["xz", "xy"]:
        """The displayed plane of the current model."""
        return self._view_plane

    def set_shear_drawing(
        self, shear_drawing: Literal["axes", "forces"], like_iq100: bool = False
    ) -> None:
        """Draw positive shear along the local axis, or follow the forces.

        ``like_iq100`` shows all diagrams with the signs and sides of IQ 100.
        """
        self._shear_drawing = shear_drawing
        self._like_iq100 = like_iq100
        self._redraw_model()

    def _diagram_side(self, beam_id: str, name: str) -> int:
        """Return 1 to draw positive values towards the reference fiber, else -1.

        Moments are drawn on the tension side: My stretches +z, and Mz -y.
        """
        if name in ("N", "T"):
            return -1 if self._like_iq100 and name == "N" else 1
        axis, side = ("z", 1) if name in ("Vz", "My") else ("y", 1)
        if name == "Mz" or (name in ("Vy", "Vz") and self._shear_drawing == "forces"):
            side = -1
        vector = self._beam_axes.get(beam_id, {}).get(axis)
        if vector is None or beam_id not in self._beam_ends:
            return side
        start, end = self._ends_of(beam_id)
        vertical = vector[2] if self._view_plane == "xz" else -vector[1]
        along = -(end.y() - start.y()) * vector[0] + (end.x() - start.x()) * vertical
        # An axis normal to the canvas has no visible side.
        return side if along >= -1e-6 else -side

    def _shown_sign(self, beam_id: str, name: str) -> int:
        """Return the sign with which values are written.

        IQ 100 draws positive moments towards the reference fiber, and positive axial
        and shear forces on the other side. The local axes do not matter there.
        """
        if not self._like_iq100 or name not in ("Vy", "Vz", "My", "Mz"):
            return 1
        side = self._diagram_side(beam_id, name)
        return side if name in ("My", "Mz") else -side

    def set_result_diagram(self, diagram: str | None) -> None:
        """Select an internal force, or ``u`` for the deflection line."""
        self._result_diagram = diagram
        self._redraw_model()

    def set_buckling_shape(
        self,
        shape: BucklingShape | None,
        caption: str = "",
        influence_line: bool = False,
        hinges: list[tuple[str, float]] | None = None,
    ) -> None:
        """Draw a shape with values up to 1 over the undeformed beams, or hide it.

        An influence line may jump, so it is not smoothed, and it is closed
        with the beam axis. ``hinges`` (beam, relative position) marks plastic
        hinges of a collapse mechanism, which has kinks and is not smoothed.
        """
        self._shape_hinges = hinges
        self._buckling_shape = shape
        self._shape_is_influence_line = influence_line
        self._buckling_caption = caption
        self._redraw_model()

    def _draw_grid(self) -> None:
        if "grid" not in self._hidden:
            grid = _Grid(self)
            grid.setData(0, "grid")
            self._scene.addItem(grid)
        if "axes" in self._hidden:
            return
        pen = QPen(QColor("#b4c0cc"), 1)
        pen.setCosmetic(True)
        self._axis_names = [
            self._scene.addSimpleText("x (m) →"),
            self._scene.addSimpleText(
                "z (m) ↓" if self._view_plane == "xz" else "y (m) ↑"
            ),
        ]
        for name in self._axis_names:
            name.setFlag(name.GraphicsItemFlag.ItemIgnoresTransformations)
        for item in (
            self._scene.addLine(-_ENDLESS, 0, _ENDLESS, 0, pen),
            self._scene.addLine(0, -_ENDLESS, 0, _ENDLESS, pen),
            *self._axis_names,
        ):
            item.setData(0, "axes")
        self.place_axis_names()

    def _add_label(
        self,
        text: str,
        part: str,
        color: str,
        anchor: QPointF,
        direction: QPointF,
        gap: float = 4.0,
    ) -> None:
        """Add a text of one of the VIEW_PARTS, preferably in this direction."""
        label = self._scene.addSimpleText(text)
        label.setData(0, part)
        label.setBrush(QColor(color))
        label.setVisible(part not in self._hidden)
        rank = {"node_names": 0, "reaction_values": 2}.get(part, 3)
        self._labels.append(_Label(label, anchor, direction, gap, rank))

    def _suitable_diagram_height(self) -> float:
        """Return a height at which the diagrams of a truss do not mix."""
        height = self._enlarged(_DIAGRAM_HEIGHT)
        beams_at: dict[str, int] = {}
        for _, start, end in self._beam_endpoints:
            for node in (start, end):
                beams_at[node] = beams_at.get(node, 0) + 1
        if max(beams_at.values(), default=0) < 3:
            return height
        lengths = sorted(
            math.hypot(along.x(), along.y())
            for start, end in map(self._ends_of, self._beam_ends)
            for along in [end - start]
        )
        return min(height, max(10.0, 0.35 * lengths[len(lengths) // 2]))

    def _enlarged(self, size: float) -> float:
        """Let the size of results grow with the zoom, within limits."""
        return size * max(1.0, min(_LARGEST_DIAGRAMS, self.zoom))

    def _occupied(self) -> _Occupied:
        """Collect the lines and fixed texts that labels should avoid."""
        occupied = _Occupied()
        moving = {id(label.item) for label in self._labels}
        lines: list[tuple[QPointF, QPointF]] = []
        for item in self._scene.items():
            if not item.isVisible() or item.data(0) in ("axes", "grid", "result_fill"):
                continue
            if isinstance(item, QGraphicsSimpleTextItem):
                if id(item) not in moving:
                    occupied.add_text(item.sceneBoundingRect())
            elif isinstance(item, QGraphicsLineItem):
                line = item.line()
                lines.append((item.mapToScene(line.p1()), item.mapToScene(line.p2())))
            elif isinstance(item, QGraphicsPathItem):
                path = item.path()
                points = [
                    item.mapToScene(path.pointAtPercent(index / 60))
                    for index in range(61)
                ]
                lines.extend(itertools.pairwise(points))
            elif not isinstance(item, QGraphicsPixmapItem):
                box = item.sceneBoundingRect()
                if max(box.width(), box.height()) < 60:
                    for x in (box.left() + 1, box.center().x(), box.right() - 1):
                        for y in (box.top() + 1, box.center().y(), box.bottom() - 1):
                            occupied.add_point(x, y)
        lengths = [math.hypot((b - a).x(), (b - a).y()) for a, b in lines]
        step = max(6.0, sum(lengths) / 8000)
        for (start, end), length in zip(lines, lengths, strict=True):
            count = max(1, round(length / step))
            for index in range(count + 1):
                point = start + (end - start) * (index / count)
                occupied.add_point(point.x(), point.y())
        return occupied

    def _arrange_labels(self) -> None:
        """Place all texts beside each other, near the objects they belong to."""
        labels = [label for label in self._labels if label.item.isVisible()]
        if not labels:
            return
        occupied = self._occupied()
        for label in sorted(labels, key=lambda label: label.rank):
            size = label.item.boundingRect()
            width, height = size.width(), size.height()
            angle = math.atan2(label.direction.y(), label.direction.x())
            best: tuple[float, QRectF] | None = None
            far = (0, 10, 22, 36) if label.optional else (0, 10, 22, 36, 52, 70, 90)
            for extra, turn in itertools.product(far, (0, 1, -1, 2, -2, 3, -3, 4)):
                price = 0.3 * extra + 1.5 * abs(turn)
                if best is not None and price >= best[0]:
                    continue
                x = math.cos(angle + turn * math.pi / 4)
                y = math.sin(angle + turn * math.pi / 4)
                largest = max(abs(x), abs(y))
                # The box touches a circle around the anchor from outside.
                center = label.anchor + QPointF(
                    x * (label.gap + extra) + x / largest * width / 2,
                    y * (label.gap + extra) + y / largest * height / 2,
                )
                area = QRectF(0, 0, width, height)
                area.moveCenter(center)
                if occupied.covers_text(area):
                    continue
                price += 2.0 * occupied.points_in(area)
                if best is None or price < best[0]:
                    best = price, area
                if price == 0:
                    break
            if best is None:
                if label.optional:
                    self._scene.removeItem(label.item)
                    continue
                best = self._place_beside(label, occupied)
            area = best[1]
            label.item.setPos(area.topLeft())
            occupied.add_text(area)
            if label.item.data(0) == "result_value":
                paper = self._scene.addRect(
                    area, QPen(Qt.PenStyle.NoPen), QBrush(QColor(255, 255, 255, 190))
                )
                paper.setData(0, "result_fill")
                paper.setZValue(1)

    @staticmethod
    def _place_beside(label: _Label, occupied: _Occupied) -> tuple[float, QRectF]:
        """Find a free place further away, in rows above each other."""
        area = label.item.boundingRect()
        area.moveCenter(label.anchor)
        while occupied.covers_text(area):
            area.translate(0, -area.height())
        return 0.0, area

    def _clear_scene(self) -> None:
        self._axis_names = []
        self._labels = []
        self._scene.clear()

    def _redraw_model(self) -> None:
        self._clear_scene()
        self._draw_background()
        name = self._result_diagram
        self._diagram_height = self._suitable_diagram_height()
        largest = max(
            (
                abs(value)
                for diagrams in (self._beam_diagrams, self._lower_diagrams)
                for diagram in diagrams.values()
                for _, value in diagram.get(name or "", [])
            ),
            default=0.0,
        )
        self._draw_grid()
        beam_pen = QPen(QColor("#26384d"), 3)
        fiber_pen = QPen(QColor(_REFERENCE_FIBER_COLOR), 1)
        support_pen = QPen(QColor("#46525e"), 1.5)
        selected_pen = QPen(QColor("#e67700"), 4)
        inactive_pen = QPen(QColor(_INACTIVE_COLOR), 2, Qt.PenStyle.DashLine)
        self._draw_connections()
        for beam_id in self._beam_ends:
            start, end = self._ends_of(beam_id)
            pen = inactive_pen if beam_id in self._inactive_beams else beam_pen
            if self._is_selected(("beam", beam_id)):
                pen = selected_pen
            self._scene.addLine(start.x(), start.y(), end.x(), end.y(), pen)
            dx = end.x() - start.x()
            dz = end.y() - start.y()
            length = math.hypot(dx, dz)
            offset_x = -dz / length * _REFERENCE_FIBER_OFFSET
            offset_z = dx / length * _REFERENCE_FIBER_OFFSET
            unit_x = dx / length
            unit_z = dz / length
            dash_length = min(12.0, length * 0.1)
            dash_gap = dash_length * 0.4
            dash_spacing = dash_length + dash_gap
            for dash_index in () if "fibers" in self._hidden else (-1, 0, 1):
                dash_center = length / 2 + dash_index * dash_spacing
                dash_start = dash_center - dash_length / 2
                dash_end = dash_center + dash_length / 2
                self._scene.addLine(
                    start.x() + unit_x * dash_start + offset_x,
                    start.y() + unit_z * dash_start + offset_z,
                    start.x() + unit_x * dash_end + offset_x,
                    start.y() + unit_z * dash_end + offset_z,
                    fiber_pen,
                )
            if name is not None:
                for upper, diagrams in (
                    (True, self._beam_diagrams),
                    (False, self._lower_diagrams),
                ):
                    samples = diagrams.get(beam_id, {}).get(name)
                    if samples:
                        self._draw_result_diagram(beam_id, start, end, samples, largest)
                        self._draw_diagram_values(
                            beam_id, start, end, samples, largest, upper
                        )

        loads = [] if "loads" in self._hidden else self._loads
        if loads:
            self._draw_strain_labels()
        for load in loads:
            load_type = load["type"]
            self._load_color = self._color_of(load)
            if load_type == "self_weight" or load_type in IMPOSED_LOADS:
                continue  # Self-weight acts everywhere; strains are only labeled.
            if load_type == "node":
                self._draw_nodal_load(
                    self._node_positions[str(load["node"])],
                    str(load["direction"]),
                    float(load["value"]),
                )
                continue
            for beam_record_id in self._beam_ends:
                if beam_record_id == load["beam"]:
                    start, end = self._ends_of(beam_record_id)
                    if load_type == "beam_point":
                        fraction = float(load["position"]) / (
                            math.hypot(end.x() - start.x(), end.y() - start.y())
                            / self._pixels_per_meter
                        )
                        position = QPointF(
                            start.x() + (end.x() - start.x()) * fraction,
                            start.y() + (end.y() - start.y()) * fraction,
                        )
                        self._draw_point_load(
                            position, str(load["direction"]), float(load["value"])
                        )
                    else:
                        self._draw_distributed_load(load, start, end)
                    break

        self._draw_hinges()
        self._draw_buckling_shape()
        if self._result_diagram == "u":
            self._draw_deflections()
        supports = [] if "supports" in self._hidden else self._supports
        for node_id, dx, projected_translation, projected_rotation in supports:
            pen = (
                QPen(QColor("#e67700"), 2.5)
                if self._selected_object == ("support", node_id)
                else inactive_pen
                if node_id in self._inactive_nodes
                else support_pen
            )
            springs = self._support_springs[node_id]
            others = set(self._scene.items())
            if any(springs):
                self._draw_springs(self._node_positions[node_id], springs, pen)
            if dx or projected_translation or projected_rotation or not any(springs):
                self._draw_support(
                    self._node_positions[node_id],
                    dx,
                    projected_translation,
                    projected_rotation,
                    pen,
                )
            if self._support_turns.get(node_id):
                for item in set(self._scene.items()) - others:
                    item.setTransformOriginPoint(
                        self._node_positions[node_id] - item.pos()
                    )
                    item.setRotation(self._support_turns[node_id])

        for node_id, (fx, vertical_force) in self._support_reactions.items():
            if "reactions" in self._hidden or node_id not in self._node_positions:
                continue
            support = next(
                (support for support in self._supports if support[0] == node_id),
                None,
            )
            if support is not None:
                _, dx, projected_translation, _ = support
                springs = self._support_springs[node_id]
                # An inclined support can have both components.
                turned = bool(self._support_turns.get(node_id))
                self._draw_support_reactions(
                    self._node_positions[node_id],
                    fx if dx or springs[0] or turned else 0.0,
                    vertical_force
                    if projected_translation or springs[1] or turned
                    else 0.0,
                )

        support_states = {
            node_id: (dx, projected_translation, projected_rotation)
            for node_id, dx, projected_translation, projected_rotation in self._supports
        }
        node_pen = QPen(QColor(_NODE_PEN_COLOR), 1.5)
        for identifier, position in self._node_positions.items():
            is_pending = identifier == self._pending_node_id or self._is_selected(
                ("node", identifier)
            )
            self._scene.addEllipse(
                QRectF(position.x() - 5, position.y() - 5, 10, 10),
                node_pen,
                QColor(
                    _PENDING_COLOR
                    if is_pending
                    else "#ffffff"
                    if identifier in self._hinged_nodes
                    else _NODE_COLOR
                ),
            )
            dx, projected_translation, projected_rotation = support_states.get(
                identifier, (False, False, False)
            )
            left = (dx and not projected_translation) or (
                projected_rotation and not (dx and projected_translation)
            )
            self._add_label(
                identifier,
                "node_names",
                "#24364b",
                position,
                QPointF(-1 if left else 1, -1),
                8.0,
            )
        self._arrange_labels()

    def _draw_result_diagram(
        self,
        beam_id: str,
        start: QPointF,
        end: QPointF,
        samples: list[tuple[float, float]],
        largest: float,
    ) -> None:
        """Draw one diagram; all beams share the scale given by ``largest``."""
        if start == end:
            return
        pen = QPen(QColor(_DIAGRAM_COLOR), 2)
        pen.setCosmetic(True)
        brush = QBrush(QColor(_DIAGRAM_COLOR))
        points = [
            self._diagram_point(beam_id, start, end, sample, largest)
            for sample in samples
        ]
        fill = QColor(_DIAGRAM_COLOR)
        fill.setAlpha(28)
        area = self._scene.addPolygon(
            QPolygonF([start, *points, end]), QPen(Qt.PenStyle.NoPen), QBrush(fill)
        )
        area.setData(0, "result_fill")
        area.setZValue(-0.5)
        edge = QPen(QColor(_DIAGRAM_COLOR), 1)
        edge.setCosmetic(True)
        for node, point in ((start, points[0]), (end, points[-1])):
            path = QPainterPath(node)
            path.lineTo(point)
            self._scene.addPath(path, edge).setData(0, "result_edge")
        for tail, tip in itertools.pairwise(points):
            self._scene.addLine(tail.x(), tail.y(), tip.x(), tip.y(), pen)
        length = math.hypot(end.x() - start.x(), end.y() - start.y())
        first, last = samples[0], samples[-1]
        slope = (last[1] - first[1]) / ((last[0] - first[0]) or 1)
        straight = all(
            abs(first[1] + slope * (position - first[0]) - value) < 0.005 * largest
            for position, value in samples
        )
        needless = straight or length / 10 < _MIN_POINT_DISTANCE
        for point in () if needless or "diagram_points" in self._hidden else points:
            self._scene.addEllipse(
                QRectF(point.x() - 2.5, point.y() - 2.5, 5, 5), pen, brush
            )

    def _diagram_point(
        self,
        beam_id: str,
        start: QPointF,
        end: QPointF,
        sample: tuple[float, float],
        largest: float,
        beyond: float = 0.0,
    ) -> QPointF:
        """Return the place of a sample, optionally some pixels further outside."""
        position, value = sample
        along = end - start
        length = math.hypot(along.x(), along.y())
        height = value * self._diagram_side(beam_id, str(self._result_diagram))
        offset = self._diagram_height * height / largest if largest > 1e-12 else 0.0
        offset += math.copysign(beyond, height)
        normal = QPointF(-along.y(), along.x()) / length
        return start + along * min(max(position / 10, 0.0), 1.0) + normal * offset

    def _draw_diagram_values(
        self,
        beam_id: str,
        start: QPointF,
        end: QPointF,
        samples: list[tuple[float, float]],
        largest: float,
        upper: bool,
    ) -> None:
        """Write the extreme values and the values at the beam ends."""
        if "result_values" in self._hidden or start == end:
            return
        values = [value for _, value in samples]
        limit = max(map(abs, values))
        if limit < 0.0005:
            return
        exact = self._extremes.get(beam_id, {}).get(str(self._result_diagram))
        shown = list(samples)
        highest, lowest = values.index(max(values)), values.index(min(values))
        # An envelope has its own lines for the maxima and the minima.
        use_highest = (
            upper if self._lower_diagrams else values[highest] >= -values[lowest]
        )
        if values[highest] * values[lowest] > 0 and (
            values[highest] - values[lowest] < max(0.005 * limit, 0.05 * largest)
        ):
            # One value is enough for an almost constant diagram: the extreme one.
            chosen = [len(samples) // 2]
            value = values[highest if use_highest else lowest]
            if exact is not None:
                value = exact[0 if use_highest else 1]
            shown[chosen[0]] = (samples[chosen[0]][0], value)
        else:
            chosen = [highest, lowest, 0, len(samples) - 1]
            if self._lower_diagrams:
                chosen.pop(1 if upper else 0)
            if exact is not None:
                # The extremes hold for the whole envelope: the line of the maxima
                # must not get the minimum of the beam, and vice versa.
                envelope = bool(self._lower_diagrams)
                if upper or not envelope:
                    shown[highest] = (samples[highest][0], exact[0])
                if not (upper and envelope):
                    shown[lowest] = (samples[lowest][0], exact[1])
        sign = self._shown_sign(beam_id, str(self._result_diagram))
        written: list[tuple[float, float]] = []
        for index in chosen:
            position, value = shown[index]
            if abs(value) < 0.0005 or any(
                abs(position - other) < 1.5 and abs(value - number) < 0.1 * limit
                for other, number in written
            ):
                continue
            written.append((position, value))
            tip = self._diagram_point(beam_id, start, end, samples[index], largest)
            outside = self._diagram_point(
                beam_id, start, end, samples[index], largest, 1.0
            )
            self._draw_value(
                tip,
                outside - tip,
                f"{value * sign:.3f}",
                _DIAGRAM_COLOR,
                2 - abs(value) / largest,
            )

    def _draw_value(
        self,
        tip: QPointF,
        direction: QPointF,
        text: str,
        color: str,
        rank: float = 1.0,
    ) -> None:
        """Write a value beside ``tip``; large values with a low rank come first."""
        # Beams that meet at a node often have the same value there.
        if any(
            label.optional
            and label.item.text() == text
            and (label.anchor - tip).manhattanLength() < 3
            for label in self._labels
        ):
            return
        item = self._scene.addSimpleText(text)
        item.setData(0, "result_value")
        item.setBrush(QColor(color))
        item.setZValue(2)
        self._labels.append(_Label(item, tip, direction, 4.0, rank, optional=True))

    def _draw_deflections(self) -> None:
        """Draw the deflection line; its largest displacement has a fixed size."""

        def projected(point: tuple[float, float, float, float]) -> QPointF:
            _, dx, dy, dz = point
            return QPointF(dx, dz if self._view_plane == "xz" else -dy)

        sizes = {
            beam_id: [
                math.hypot(projected(point).x(), projected(point).y())
                for point in points
            ]
            for beam_id, points in self._deflections.items()
        }
        largest = max((max(size) for size in sizes.values()), default=0.0)
        if largest <= 0:
            return
        pen = QPen(QColor(_DEFLECTION_COLOR), 2.5)
        pen.setCosmetic(True)
        written: list[QPointF] = []
        for beam_id in self._beam_ends:
            if beam_id not in sizes:
                continue
            start, end = self._ends_of(beam_id)
            places = [
                start
                + (end - start) * point[0]
                + projected(point) * (self._enlarged(_BUCKLING_AMPLITUDE) / largest)
                for point in self._deflections[beam_id]
            ]
            self._scene.addPath(_smooth_path(places), pen).setData(0, "deflection")
            size = max(sizes[beam_id])
            index = sizes[beam_id].index(size)
            # Beams that share the node with the largest displacement share the label.
            if (
                "result_values" not in self._hidden
                and size >= max(0.0005, 0.01 * largest)
                and all((places[index] - p).manhattanLength() > 15 for p in written)
            ):
                written.append(places[index])
                direction = projected(self._deflections[beam_id][index]) / size
                self._draw_value(
                    places[index], direction, f"{size:.3f} mm", _DEFLECTION_COLOR
                )

    def _values_at(self, position: QPointF) -> str:
        """Return the results at the calculated point of a beam near the pointer."""
        name = self._result_diagram
        beam_id = self._nearest_beam(position) if name is not None else None
        if beam_id is None:
            return ""
        start, end = self._ends_of(beam_id)
        along = end - start
        share = QPointF.dotProduct(position - start, along) / QPointF.dotProduct(
            along, along
        )
        if name == "u":
            points = self._deflections.get(beam_id)
            if not points:
                return ""
            nearest = min(points, key=lambda point: abs(point[0] - share))
            place = nearest[0]
            text = "\n".join(
                f"{axis} = {value:.3f} mm"
                for axis, value in zip(("u_x", "u_y", "u_z"), nearest[1:], strict=True)
                if axis != ("u_y" if self._view_plane == "xz" else "u_z") or value
            )
        else:
            values: list[float] = []
            place = 0.0
            for diagrams in (self._beam_diagrams, self._lower_diagrams):
                samples = diagrams.get(beam_id, {}).get(str(name), [])
                if samples:
                    place = min(
                        (p for p, _ in samples), key=lambda p: abs(p / 10 - share)
                    )
                    # Two samples lie at both sides of a jump.
                    values += [v for p, v in samples if abs(p - place) < 1e-4]
            if not values:
                return ""
            place /= 10
            unit = "kN" if str(name)[0] in "NV" else "kNm"
            shown = dict.fromkeys(f"{value:.3f}" for value in values)
            text = f"{name} = {' / '.join(shown)} {unit}"
        node = next(node for name, node, _ in self._beam_endpoints if name == beam_id)
        distance = f"{place * self._beam_lengths.get(beam_id, 1.0):.4g}"
        return f"{beam_id}, {distance} m from {node}\n{text}"

    def _color_of(self, load: dict[str, object]) -> str:
        """Return the color of a load, which is gray if it does not act."""
        acting = acts(load, self._inactive_beams, self._inactive_nodes)
        return _LOAD_COLOR if acting else _INACTIVE_COLOR

    def _draw_strain_labels(self) -> None:
        """Write temperature, prestress, and jumps next to their beams."""
        for beam_id in self._beam_ends:
            texts = []
            self._load_color = _INACTIVE_COLOR
            for load in self._loads:
                if load.get("beam") != beam_id:
                    continue
                before = len(texts)
                if load["type"] == "beam_prestress":
                    texts.append(f"P = {float(load['value']) / 1000:g} kN")
                elif load["type"] == "beam_temperature":
                    gradient = (
                        "gradient_z" if self._view_plane == "xz" else "gradient_y"
                    )
                    if load["uniform"]:
                        texts.append(f"ΔT = {float(load['uniform']):g} K")
                    if load[gradient]:
                        texts.append(f"gradient {float(load[gradient]):g} K/m")
                elif load["type"] == "beam_jump":
                    turn = load["direction"][0] == "R"
                    texts.append(
                        f"{load['direction']} jump {1000 * float(load['value']):g} "
                        f"{'mrad' if turn else 'mm'} at {float(load['position']):g} m"
                    )
                if self._color_of(load) == _LOAD_COLOR:
                    self._load_color = _LOAD_COLOR
                else:
                    texts[before:] = [f"({text}: off)" for text in texts[before:]]
            if texts:
                label = self._scene.addSimpleText(", ".join(texts))
                label.setData(0, "strain_label")
                label.setBrush(QColor(self._load_color))
                start, end = self._ends_of(beam_id)
                middle = (start + end) / 2
                width = label.boundingRect().width()
                label.setPos(middle + QPointF(-width / 2, 10))

    def _draw_buckling_shape(self) -> None:
        if self._buckling_shape is None:
            return
        pen = QPen(QColor(_BUCKLING_COLOR), 2.5)
        pen.setCosmetic(True)
        largest = 0.0
        for beam_id in self._beam_ends:
            start, end = self._ends_of(beam_id)
            points = []
            for fraction, dx, dy, dz in self._buckling_shape.get(beam_id, []):
                vertical = dz if self._view_plane == "xz" else -dy
                largest = max(largest, math.hypot(dx, vertical))
                points.append(
                    start
                    + (end - start) * fraction
                    + QPointF(dx, vertical) * self._enlarged(_BUCKLING_AMPLITUDE)
                )
            if len(points) < 2:
                continue
            if self._shape_is_influence_line:
                path = QPainterPath(start)
                for point in (*points, end, start):
                    path.lineTo(point)
                self._scene.addPath(path, pen).setData(0, "influence")
                continue
            if self._shape_hinges is not None:
                path = QPainterPath(points[0])
                for point in points[1:]:
                    path.lineTo(point)
                self._scene.addPath(path, pen).setData(0, "buckling")
                fractions = [entry[0] for entry in self._buckling_shape[beam_id]]
                for hinge_beam, fraction in self._shape_hinges:
                    if hinge_beam != beam_id:
                        continue
                    index = min(
                        range(len(points)),
                        key=lambda number: abs(fractions[number] - fraction),
                    )
                    marker = self._scene.addEllipse(
                        QRectF(points[index].x() - 5, points[index].y() - 5, 10, 10),
                        pen,
                        QBrush(QColor(_BUCKLING_COLOR)),
                    )
                    marker.setData(0, "plastic_hinge")
                continue
            self._scene.addPath(_smooth_path(points), pen).setData(0, "buckling")

        caption = self._buckling_caption
        translations = (
            abs(value)
            for points in self._buckling_shape.values()
            for point in points
            for value in point[1:]
        )
        if self._shape_is_influence_line:
            if not any(translations):
                caption += "\nThis influence line is zero everywhere."
            elif largest < 0.1:
                caption += "\nThe moving load acts out of the displayed plane."
        elif not any(translations):
            caption += "\nThis mode only twists beams; the drawing cannot show it."
        elif largest < 0.1:
            plane = "x-z" if self._view_plane == "xz" else "x-y"
            caption += f"\nThis mode moves out of the displayed {plane} plane."
        label = self._scene.addSimpleText(caption)
        label.setData(0, "buckling_caption")
        label.setBrush(QColor(_BUCKLING_COLOR))
        positions = self._node_positions.values()
        label.setPos(
            min(position.x() for position in positions),
            max(position.y() for position in positions)
            + self._enlarged(_BUCKLING_AMPLITUDE)
            + 20,
        )

    def _draw_distributed_load(
        self, load: dict[str, object], start: QPointF, end: QPointF
    ) -> None:
        direction = str(load["direction"])
        value_start, value_end = float(load["value_start"]), float(load["value_end"])
        position_start = float(load["position_start"])
        position_end = float(load["position_end"])
        dx = end.x() - start.x()
        dz = end.y() - start.y()
        length = math.hypot(dx, dz)
        if length == 0:
            return

        length_m = length / self._pixels_per_meter
        fraction_start = max(0.0, min(1.0, position_start / length_m))
        fraction_end = max(0.0, min(1.0, position_end / length_m))
        if fraction_end < fraction_start:
            fraction_start, fraction_end = fraction_end, fraction_start

        loaded_start = QPointF(
            start.x() + dx * fraction_start,
            start.y() + dz * fraction_start,
        )
        loaded_end = QPointF(
            start.x() + dx * fraction_end,
            start.y() + dz * fraction_end,
        )
        load_pen = QPen(QColor(self._load_color), 2)
        load_pen.setCosmetic(True)
        load_brush = QBrush(QColor(self._load_color))

        span = math.hypot(
            loaded_end.x() - loaded_start.x(),
            loaded_end.y() - loaded_start.y(),
        )
        max_value = max(abs(value_start), abs(value_end))
        arrow_count = max(2, min(8, round(span / 45.0)))
        tail_points: list[QPointF] = []
        screen_vector = self._distributed_load_vector(load)
        for index in range(arrow_count):
            fraction = index / (arrow_count - 1) if arrow_count > 1 else 0.5
            point = QPointF(
                loaded_start.x() + (loaded_end.x() - loaded_start.x()) * fraction,
                loaded_start.y() + (loaded_end.y() - loaded_start.y()) * fraction,
            )
            value = value_start + (value_end - value_start) * fraction
            sign = 1.0 if value >= 0 else -1.0
            relative_length = abs(value) / max_value if max_value != 0 else 1.0
            arrow_length = _LOAD_ARROW_LENGTH * max(0.35, relative_length)
            if screen_vector is None:
                tail = point
            else:
                tail = QPointF(
                    point.x() - sign * screen_vector[0] * arrow_length,
                    point.y() - sign * screen_vector[1] * arrow_length,
                )
            tail_points.append(tail)

        if tail_points and screen_vector is None:
            for point in tail_points:
                self._scene.addEllipse(
                    QRectF(point.x() - 3, point.y() - 3, 6, 6), load_pen, load_brush
                )
        elif tail_points and screen_vector is not None:
            sign_start = 1.0 if value_start >= 0 else -1.0
            sign_end = 1.0 if value_end >= 0 else -1.0
            start_relative = abs(value_start) / max_value if max_value != 0 else 1.0
            end_relative = abs(value_end) / max_value if max_value != 0 else 1.0
            tail_start = QPointF(
                loaded_start.x()
                - sign_start
                * screen_vector[0]
                * _LOAD_ARROW_LENGTH
                * max(0.35, start_relative),
                loaded_start.y()
                - sign_start
                * screen_vector[1]
                * _LOAD_ARROW_LENGTH
                * max(0.35, start_relative),
            )
            tail_end = QPointF(
                loaded_end.x()
                - sign_end
                * screen_vector[0]
                * _LOAD_ARROW_LENGTH
                * max(0.35, end_relative),
                loaded_end.y()
                - sign_end
                * screen_vector[1]
                * _LOAD_ARROW_LENGTH
                * max(0.35, end_relative),
            )
            self._scene.addPolygon(
                QPolygonF(
                    (
                        loaded_start,
                        loaded_end,
                        tail_end,
                        tail_start,
                    )
                ),
                load_pen,
                QBrush(Qt.BrushStyle.NoBrush),
            )

        for index, tail in enumerate(tail_points):
            if screen_vector is None:
                continue
            fraction = index / (arrow_count - 1) if arrow_count > 1 else 0.5
            point = QPointF(
                loaded_start.x() + (loaded_end.x() - loaded_start.x()) * fraction,
                loaded_start.y() + (loaded_end.y() - loaded_start.y()) * fraction,
            )
            self._scene.addLine(tail.x(), tail.y(), point.x(), point.y(), load_pen)

            unit_x = (point.x() - tail.x()) / math.hypot(
                point.x() - tail.x(), point.y() - tail.y()
            )
            unit_z = (point.y() - tail.y()) / math.hypot(
                point.x() - tail.x(), point.y() - tail.y()
            )
            perpendicular_x = -unit_z
            perpendicular_z = unit_x
            base_x = point.x() - unit_x * _LOAD_ARROW_HEAD
            base_z = point.y() - unit_z * _LOAD_ARROW_HEAD
            self._scene.addPolygon(
                QPolygonF(
                    (
                        QPointF(point.x(), point.y()),
                        QPointF(
                            base_x + perpendicular_x * _LOAD_ARROW_HEAD * 0.6,
                            base_z + perpendicular_z * _LOAD_ARROW_HEAD * 0.6,
                        ),
                        QPointF(
                            base_x - perpendicular_x * _LOAD_ARROW_HEAD * 0.6,
                            base_z - perpendicular_z * _LOAD_ARROW_HEAD * 0.6,
                        ),
                    )
                ),
                load_pen,
                load_brush,
            )

        midpoint = QPointF(
            (loaded_start.x() + loaded_end.x()) * 0.5,
            (loaded_start.y() + loaded_end.y()) * 0.5,
        )
        start_value = abs(value_start)
        end_value = abs(value_end)
        if max(start_value, end_value) >= 1000:
            start_text = f"{start_value / 1000:.3g}"
            end_text = f"{end_value / 1000:.3g}"
            unit = "kN/m"
        else:
            start_text = f"{start_value:.3g}"
            end_text = f"{end_value:.3g}"
            unit = "N/m"
        signed_start = f"{'+' if value_start >= 0 else '-'}{start_text}"
        signed_end = f"{'+' if value_end >= 0 else '-'}{end_text}"
        label_text = (
            f"{direction} {signed_start}–{signed_end} {unit}"
            if value_start != value_end
            else f"{direction} {signed_start} {unit}"
        )
        if load.get("reference") == "projected":
            label_text += " (projected)"
        tail = (tail_points[0] + tail_points[-1]) / 2
        outside = tail - midpoint
        if outside.manhattanLength() < 1:
            outside = QPointF(0, -1)
        self._add_label(label_text, "load_values", self._load_color, tail, outside)

    @staticmethod
    def _is_number(value: object) -> bool:
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    def _draw_nodal_load(self, position: QPointF, direction: str, value: float) -> None:
        self._draw_point_load(position, direction, value)

    def _distributed_load_vector(
        self, load: dict[str, object]
    ) -> tuple[float, float] | None:
        """Return the direction on the screen, or None if it is normal to the view."""
        direction = str(load["direction"])
        if direction not in ("Fy", "Fz"):
            return self._projected_load_vector(direction)
        axes = self._local_axes[str(load["beam"])]
        axis = axes["xyz".index(direction[1])]
        across, down = axis[0], axis[2] if self._view_plane == "xz" else -axis[1]
        length = math.hypot(across, down)
        return (across / length, down / length) if length > 1e-9 else None

    def _projected_load_vector(self, direction: str) -> tuple[float, float] | None:
        if direction == "FX":
            return (1.0, 0.0)
        if self._view_plane == "xz" and direction == "FZ":
            return (0.0, 1.0)
        if self._view_plane == "xy" and direction == "FY":
            return (0.0, -1.0)
        return None

    def _draw_point_load(self, position: QPointF, direction: str, value: float) -> None:
        pen = QPen(QColor(self._load_color), 2)
        pen.setCosmetic(True)
        screen_vector = self._projected_load_vector(direction)
        if direction.startswith("M") or screen_vector is None:
            self._scene.addEllipse(
                QRectF(position.x() - 9, position.y() - 9, 18, 18),
                pen,
                QBrush(Qt.BrushStyle.NoBrush),
            )
            anchor, direction_out, gap = position, QPointF(1, -1), 14.0
        else:
            sign = 1 if value >= 0 else -1
            dx = screen_vector[0] * sign
            dy = screen_vector[1] * sign
            tail = QPointF(
                position.x() - dx * _LOAD_ARROW_LENGTH,
                position.y() - dy * _LOAD_ARROW_LENGTH,
            )
            self._scene.addLine(tail.x(), tail.y(), position.x(), position.y(), pen)
            perpendicular = QPointF(-dy, dx)
            base = QPointF(
                position.x() - dx * _LOAD_ARROW_HEAD,
                position.y() - dy * _LOAD_ARROW_HEAD,
            )
            self._scene.addPolygon(
                QPolygonF(
                    (
                        position,
                        QPointF(
                            base.x() + perpendicular.x() * _LOAD_ARROW_HEAD * 0.6,
                            base.y() + perpendicular.y() * _LOAD_ARROW_HEAD * 0.6,
                        ),
                        QPointF(
                            base.x() - perpendicular.x() * _LOAD_ARROW_HEAD * 0.6,
                            base.y() - perpendicular.y() * _LOAD_ARROW_HEAD * 0.6,
                        ),
                    )
                ),
                pen,
                QBrush(QColor(self._load_color)),
            )
            anchor, direction_out, gap = tail, tail - position, 4.0

        if direction.startswith("M"):
            unit = "kN·m" if abs(value) >= 1000 else "N·m"
            shown_value = abs(value) / 1000 if abs(value) >= 1000 else abs(value)
        else:
            unit = "kN" if abs(value) >= 1000 else "N"
            shown_value = abs(value) / 1000 if abs(value) >= 1000 else abs(value)
        sign = "+" if value >= 0 else "-"
        self._add_label(
            f"{direction} {sign}{shown_value:.3g} {unit}",
            "load_values",
            self._load_color,
            anchor,
            direction_out,
            gap,
        )

    def _draw_support_reactions(self, position: QPointF, fx: float, fz: float) -> None:
        reaction_pen = QPen(QColor(_REACTION_COLOR), 2.5)
        reaction_pen.setCosmetic(True)
        reaction_brush = QBrush(QColor(_REACTION_COLOR))
        max_value = max(abs(fx), abs(fz))
        if max_value == 0:
            return

        if abs(fx) > 1e-12:
            length = _REACTION_ARROW_LENGTH * max(0.35, abs(fx) / max_value)
            tip = position
            tail = QPointF(
                position.x() - (1.0 if fx >= 0 else -1.0) * length,
                position.y(),
            )
            self._draw_reaction_arrow(
                tail,
                tip,
                reaction_pen,
                reaction_brush,
            )
            self._add_label(
                f"Rx = {fx:.3f} kN",
                "reaction_values",
                _REACTION_COLOR,
                tail,
                tail - tip,
            )

        if abs(fz) > 1e-12:
            length = _REACTION_ARROW_LENGTH * max(0.35, abs(fz) / max_value)
            vertical_sign = 1.0 if self._view_plane == "xz" else -1.0
            tip = position
            tail = QPointF(
                position.x(),
                position.y() - vertical_sign * (1.0 if fz >= 0 else -1.0) * length,
            )
            self._draw_reaction_arrow(
                tail,
                tip,
                reaction_pen,
                reaction_brush,
            )
            vertical_axis = "Rz" if self._view_plane == "xz" else "Ry"
            self._add_label(
                f"{vertical_axis} = {fz:.3f} kN",
                "reaction_values",
                _REACTION_COLOR,
                tail,
                tail - tip,
            )

    def _draw_reaction_arrow(
        self,
        tail: QPointF,
        tip: QPointF,
        pen: QPen,
        brush: QBrush,
    ) -> None:
        self._scene.addLine(tail.x(), tail.y(), tip.x(), tip.y(), pen)
        dx = tip.x() - tail.x()
        dz = tip.y() - tail.y()
        length = math.hypot(dx, dz)
        if length == 0:
            return
        unit_x = dx / length
        unit_z = dz / length
        perpendicular_x = -unit_z
        perpendicular_z = unit_x
        base_x = tip.x() - unit_x * _LOAD_ARROW_HEAD
        base_z = tip.y() - unit_z * _LOAD_ARROW_HEAD
        self._scene.addPolygon(
            QPolygonF(
                (
                    QPointF(tip.x(), tip.y()),
                    QPointF(
                        base_x + perpendicular_x * _LOAD_ARROW_HEAD * 0.6,
                        base_z + perpendicular_z * _LOAD_ARROW_HEAD * 0.6,
                    ),
                    QPointF(
                        base_x - perpendicular_x * _LOAD_ARROW_HEAD * 0.6,
                        base_z - perpendicular_z * _LOAD_ARROW_HEAD * 0.6,
                    ),
                )
            ),
            pen,
            brush,
        )

    def _draw_hinges(self) -> None:
        """Mark in-plane moment releases with open circles beside the nodes.

        A node that hinges all its beams is itself drawn as an open circle.
        """
        pen = QPen(QColor("#26384d"), 1.5)
        for beam_id in self._beam_ends:
            ends = self._ends_of(beam_id)
            for released, sprung, near, far in zip(
                self._beam_hinges[beam_id],
                self._sprung_ends[beam_id],
                ends,
                reversed(ends),
                strict=True,
            ):
                length = math.hypot(far.x() - near.x(), far.y() - near.y())
                if not (released or sprung) or length == 0:
                    continue
                center = near + (far - near) * (min(11.0, length / 3) / length)
                circle = self._scene.addEllipse(
                    QRectF(center.x() - 4, center.y() - 4, 8, 8),
                    pen,
                    QColor("#ffffff"),
                )
                circle.setData(0, "hinge")
                if sprung:
                    self._draw_springs(center, (False, False, True), pen)

    def _ends_of(self, beam_id: str) -> tuple[QPointF, QPointF]:
        """Return both ends of a beam on the canvas."""
        start, end = self._beam_ends[beam_id]
        return start * self._pixels_per_meter, end * self._pixels_per_meter

    def _draw_connections(self) -> None:
        """Draw rigid offsets as thick lines and springs between nodes as zigzags."""
        rigid = QPen(QColor("#8a97a5"), 5)
        for beam_id, *nodes in self._beam_endpoints:
            for node, end in zip(nodes, self._ends_of(beam_id), strict=True):
                line = QLineF(self._node_positions[node], end)
                if line.length() > 1e-6:
                    self._scene.addLine(line, rigid).setData(0, "offset")
        pen = QPen(QColor("#46525e"), 1.5)
        for nodes in self._couplings:
            line = QLineF(*(self._node_positions[node] for node in nodes))
            length = line.length()
            if length < 1e-6:
                # Both nodes lie at one place, or behind each other.
                self._draw_springs(line.p1(), (False, False, True), pen)
                continue
            along = (line.p2() - line.p1()) / length
            across = QPointF(-along.y(), along.x()) * min(6.0, length / 5)
            size = min(12.0, length / 4)
            points = [line.p1()]
            for index in range(9):
                side = 0 if index in (0, 8) else (-1) ** index
                place = length / 2 + (index - 4) * size / 4
                points.append(line.p1() + along * place + across * side)
            path = QPainterPath(line.p1())
            for point in [*points[1:], line.p2()]:
                path.lineTo(point)
            self._scene.addPath(path, pen).setData(0, "coupling")

    def _draw_springs(
        self, position: QPointF, springs: tuple[bool, ...], pen: QPen
    ) -> None:
        """Draw zigzags for translational and a spiral for rotational springs."""
        x, z = position.x(), position.y()
        zigzag = [
            (0, 5),
            (0, 8),
            (5, 10),
            (-5, 14),
            (5, 18),
            (-5, 22),
            (0, 24),
            (0, 27),
        ]
        horizontal, vertical, rotational = springs
        paths = []
        if vertical:
            paths.append([(x + across, z + along) for across, along in zigzag])
            paths.append([(x - 10, z + 27), (x + 10, z + 27)])
        if horizontal:
            paths.append([(x - along, z + across) for across, along in zigzag])
            paths.append([(x - 27, z - 10), (x - 27, z + 10)])
        if rotational:
            spiral = [index * math.pi / 8 for index in range(25)]
            paths.append(
                [
                    (
                        x + (7 + angle) * math.cos(angle),
                        z + (7 + angle) * math.sin(angle),
                    )
                    for angle in spiral
                ]
            )
        for points in paths:
            path = QPainterPath(QPointF(*points[0]))
            for point in points[1:]:
                path.lineTo(QPointF(*point))
            item = self._scene.addPath(path, pen)
            item.setData(0, "spring")

    def _draw_support(
        self, position: QPointF, dx: bool, dz: bool, ry: bool, pen: QPen
    ) -> None:
        x = position.x()
        z = position.y()
        brush = QBrush(QColor("#fbfcfe"))
        if dx and dz and ry:
            top = z + 5
            base = z + 13
            self._scene.addRect(
                QRectF(x - 9, top, 18, base - top), pen, QBrush(QColor("#dce2e8"))
            )
            self._scene.addLine(x - 10, base, x + 10, base, pen)
            for offset in (-8, -2, 4):
                self._scene.addLine(x + offset, base, x + offset - 4, base + 5, pen)
        elif dx and dz:
            self._scene.addPolygon(
                QPolygonF(
                    (
                        QPointF(x, z + 5),
                        QPointF(x - 10, z + 19),
                        QPointF(x + 10, z + 19),
                    )
                ),
                pen,
                brush,
            )
            self._scene.addLine(x - 11, z + 20, x + 11, z + 20, pen)
            for offset in (-8, -2, 4):
                self._scene.addLine(x + offset, z + 20, x + offset - 4, z + 25, pen)
        elif dx or dz:
            # Like a fixed support, but with a parallel line instead of the hatching
            if ry:
                outline = ((-10, 5), (-10, 13), (10, 13), (10, 5))
            else:
                outline = ((0, 5), (-10, 19), (10, 19))
            base = outline[1][1]

            def point(across: float, away: float) -> QPointF:
                if dz:
                    return QPointF(x + across, z + away)
                return QPointF(x + away, z - across)

            self._scene.addPolygon(
                QPolygonF([point(*corner) for corner in outline]),
                pen,
                QBrush(QColor("#dce2e8")) if ry else brush,
            )
            self._scene.addLine(QLineF(point(-11, base + 5), point(11, base + 5)), pen)
        elif ry:
            self._scene.addEllipse(QRectF(x - 8, z - 8, 16, 16), pen)
        else:
            self._scene.addPolygon(
                QPolygonF(
                    (
                        QPointF(x, z - 6),
                        QPointF(x + 6, z),
                        QPointF(x, z + 6),
                        QPointF(x - 6, z),
                    )
                ),
                pen,
                brush,
            )

        if ry and (dx != dz):
            rotation_axis = "RY" if self._view_plane == "xz" else "RZ"
            label = self._scene.addSimpleText(rotation_axis)
            label.setBrush(pen.color())
            label.setPos(x + 22, z - 18)

    def _nearest_node(
        self,
        position: QPointF,
        maximum_distance: float = _NODE_SNAP_RADIUS,
    ) -> str | None:
        nearest_id: str | None = None
        nearest_distance = maximum_distance
        for identifier, node_position in self._node_positions.items():
            distance = (position - node_position).manhattanLength()
            if distance < nearest_distance:
                nearest_id = identifier
                nearest_distance = distance
        return nearest_id

    def _nearest_support(self, position: QPointF) -> str | None:
        if "supports" in self._hidden:
            return None
        for node_id, dx, dz, ry in self._supports:
            node_position = self._node_positions[node_id]
            across = position.x() - node_position.x()
            down = position.y() - node_position.y()
            turn = math.radians(self._support_turns.get(node_id, 0.0))
            offset_x = across * math.cos(turn) + down * math.sin(turn)
            offset_z = down * math.cos(turn) - across * math.sin(turn)
            spring_x, spring_z, _ = self._support_springs[node_id]
            if (spring_z and abs(offset_x) <= 12 and 8 <= offset_z <= 30) or (
                spring_x and abs(offset_z) <= 12 and -30 <= offset_x <= -8
            ):
                return node_id
            if dx and dz:
                hit = abs(offset_x) <= 15 and 3 <= offset_z <= 27
            elif dz:
                hit = abs(offset_x) <= 15 and 3 <= offset_z <= 26
            elif dx:
                hit = 3 <= offset_x <= 26 and abs(offset_z) <= 15
            elif ry:
                radius = math.hypot(offset_x, offset_z)
                hit = 8 <= radius <= 12
            else:
                hit = abs(offset_x) + abs(offset_z) <= 8
            if hit:
                return node_id
        return None

    def _nearest_beam(self, position: QPointF) -> str | None:
        nearest_id: str | None = None
        nearest_distance = 8.0
        for beam_id in self._beam_ends:
            start, end = self._ends_of(beam_id)
            direction = end - start
            length_squared = direction.x() ** 2 + direction.y() ** 2
            projection = (
                (position - start).x() * direction.x()
                + (position - start).y() * direction.y()
            ) / length_squared
            projection = min(1.0, max(0.0, projection))
            closest = start + direction * projection
            distance = math.hypot(
                position.x() - closest.x(), position.y() - closest.y()
            )
            if distance < nearest_distance:
                nearest_id = beam_id
                nearest_distance = distance
        return nearest_id

    def _nearest_load(self, position: QPointF) -> str | None:
        if "loads" in self._hidden:
            return None
        nearest_index: str | None = None
        nearest_distance = 30.0
        for index, load in enumerate(self._loads):
            distance = self._load_hit_distance(position, load)
            if distance is None:
                continue
            if distance < nearest_distance:
                nearest_index = str(index)
                nearest_distance = distance
        return nearest_index

    @staticmethod
    def _distance_to_segment(
        position: QPointF,
        start: QPointF,
        end: QPointF,
    ) -> float:
        segment = end - start
        length_squared = segment.x() ** 2 + segment.y() ** 2
        if length_squared == 0:
            return math.hypot(position.x() - start.x(), position.y() - start.y())
        projection = (
            (position - start).x() * segment.x() + (position - start).y() * segment.y()
        ) / length_squared
        projection = min(1.0, max(0.0, projection))
        closest = start + segment * projection
        return math.hypot(position.x() - closest.x(), position.y() - closest.y())

    def _load_hit_distance(
        self,
        position: QPointF,
        load: dict[str, object],
    ) -> float | None:
        load_type = load["type"]
        if load_type == "self_weight" or load_type in IMPOSED_LOADS:
            return None
        if load_type == "node":
            anchor = self._node_positions[str(load["node"])]
            direction = str(load["direction"])
            value = float(load["value"])
            return self._point_load_hit_distance(position, anchor, direction, value)

        if load["beam"] not in self._beam_ends:
            return None
        start, end = self._ends_of(str(load["beam"]))
        dx = end.x() - start.x()
        dy = end.y() - start.y()
        length = math.hypot(dx, dy)
        if length == 0:
            return None

        if load_type == "beam_point":
            fraction = float(load["position"]) * self._pixels_per_meter / length
            anchor = QPointF(
                start.x() + dx * fraction,
                start.y() + dy * fraction,
            )
            return self._point_load_hit_distance(
                position,
                anchor,
                str(load["direction"]),
                float(load["value"]),
            )

        if load_type != "beam_distributed":
            return None
        length_m = length / self._pixels_per_meter
        fraction_start = max(
            0.0,
            min(1.0, float(load["position_start"]) / length_m),
        )
        fraction_end = max(
            0.0,
            min(1.0, float(load["position_end"]) / length_m),
        )
        loaded_start = QPointF(
            start.x() + dx * fraction_start,
            start.y() + dy * fraction_start,
        )
        loaded_end = QPointF(
            start.x() + dx * fraction_end,
            start.y() + dy * fraction_end,
        )
        value_start = float(load["value_start"])
        value_end = float(load["value_end"])
        max_value = max(abs(value_start), abs(value_end))
        span = math.hypot(
            loaded_end.x() - loaded_start.x(),
            loaded_end.y() - loaded_start.y(),
        )
        arrow_count = max(2, min(8, round(span / 45.0)))
        screen_vector = self._distributed_load_vector(load)
        nearest: float | None = None
        for index in range(arrow_count):
            fraction = index / (arrow_count - 1) if arrow_count > 1 else 0.5
            point = QPointF(
                loaded_start.x() + (loaded_end.x() - loaded_start.x()) * fraction,
                loaded_start.y() + (loaded_end.y() - loaded_start.y()) * fraction,
            )
            value = value_start + (value_end - value_start) * fraction
            sign = 1.0 if value >= 0 else -1.0
            relative_length = abs(value) / max_value if max_value != 0 else 1.0
            arrow_length = _LOAD_ARROW_LENGTH * max(0.35, relative_length)
            if screen_vector is None:
                if (
                    math.hypot(position.x() - point.x(), position.y() - point.y())
                    <= 8.0
                ):
                    continue
                distance = abs(
                    math.hypot(position.x() - point.x(), position.y() - point.y()) - 3.0
                )
                nearest = distance if nearest is None else min(nearest, distance)
                continue
            tail = QPointF(
                point.x() - sign * screen_vector[0] * arrow_length,
                point.y() - sign * screen_vector[1] * arrow_length,
            )
            if (
                math.hypot(
                    position.x() - point.x(),
                    position.y() - point.y(),
                )
                <= 8.0
            ):
                continue
            distance = self._distance_to_segment(position, tail, point)
            nearest = distance if nearest is None else min(nearest, distance)
        return nearest

    def _point_load_hit_distance(
        self,
        position: QPointF,
        anchor: QPointF,
        direction: str,
        value: float,
    ) -> float:
        anchor_distance = math.hypot(
            position.x() - anchor.x(),
            position.y() - anchor.y(),
        )
        if anchor_distance <= 8.0:
            return 1000.0
        if direction.startswith("M"):
            return abs(anchor_distance - 9.0)
        screen_vector = self._projected_load_vector(direction)
        if screen_vector is None:
            return abs(anchor_distance - 9.0)
        sign = 1 if value >= 0 else -1
        dx = screen_vector[0] * sign
        dy = screen_vector[1] * sign
        tail = QPointF(
            anchor.x() - dx * _LOAD_ARROW_LENGTH,
            anchor.y() - dy * _LOAD_ARROW_LENGTH,
        )
        return self._distance_to_segment(position, tail, anchor)

    def _node_priority(self, position: QPointF, node_id: str | None) -> float:
        """Return the distance to a node, or infinity if a short beam is meant."""
        if node_id is None:
            return math.inf
        place = self._node_positions[node_id]
        distance = math.hypot(position.x() - place.x(), position.y() - place.y())
        lengths = [
            math.hypot(difference.x(), difference.y())
            for beam_id, *nodes in self._beam_endpoints
            if node_id in nodes
            for start, end in [self._ends_of(beam_id)]
            for difference in [end - start]
        ]
        # The middle third of a short beam stays free for selecting the beam.
        return math.inf if distance > min(lengths, default=math.inf) / 3 else distance

    def _object_at(self, position: QPointF) -> tuple[str, str] | None:
        node_id = self._nearest_node(position)
        near = self._node_priority(position, node_id)
        if node_id is not None and near <= _NODE_DISC:
            return "node", node_id
        support_id = self._nearest_support(position)
        if support_id is not None:
            return "support", support_id
        if node_id is not None and near <= _NODE_PRIORITY_RADIUS:
            return "node", node_id

        candidates: list[tuple[float, str, str]] = []
        if node_id is not None:
            node_position = self._node_positions[node_id]
            candidates.append(
                (
                    math.hypot(
                        position.x() - node_position.x(),
                        position.y() - node_position.y(),
                    ),
                    "node",
                    node_id,
                )
            )

        beam_id = self._nearest_beam(position)
        if beam_id is not None:
            start, end = self._ends_of(beam_id)
            direction = end - start
            length_squared = direction.x() ** 2 + direction.y() ** 2
            projection = (
                (position - start).x() * direction.x()
                + (position - start).y() * direction.y()
            ) / length_squared
            projection = min(1.0, max(0.0, projection))
            closest = start + direction * projection
            candidates.append(
                (
                    math.hypot(
                        position.x() - closest.x(),
                        position.y() - closest.y(),
                    ),
                    "beam",
                    beam_id,
                )
            )

        load_id = self._nearest_load(position)
        if load_id is not None:
            load_index = int(load_id)
            load = self._loads[load_index]
            distance = self._load_hit_distance(position, load)
            if distance is not None:
                candidates.append((distance, "load", load_id))

        if candidates:
            priority = {"load": 0, "node": 1, "beam": 2}
            return min(
                candidates,
                key=lambda candidate: (
                    candidate[0],
                    priority[candidate[1]],
                ),
            )[1:]
        return None

    def _all_objects(self) -> list[tuple[str, str]]:
        return [("node", node_id) for node_id in self._node_positions] + [
            ("beam", beam_id) for beam_id, _, _ in self._beam_endpoints
        ]

    def _is_selected(self, item: tuple[str, str]) -> bool:
        return item == self._selected_object or item in self._selected_group

    def _set_group(self, items: list[tuple[str, str]]) -> None:
        """Store a selection as a group or, for a single object, as that object."""
        if len(items) > 1:
            self._selected_group, self._selected_object = items, None
        elif self._selected_group:
            self._selected_group = []
            self._selected_object = items[0] if items else None

    def selected_nodes_and_beams(self) -> tuple[list[str], list[str]]:
        """Return the identifiers of all selected nodes and beams."""
        items = [item for item in self._all_objects() if self._is_selected(item)]
        return (
            [name for kind, name in items if kind == "node"],
            [name for kind, name in items if kind == "beam"],
        )

    def select_nodes_and_beams(self, nodes: list[str], beams: list[str]) -> None:
        """Select the named nodes and beams instead of the current selection."""
        wanted = {("node", name) for name in nodes} | {("beam", name) for name in beams}
        items = [item for item in self._all_objects() if item in wanted]
        if len(items) < 2:
            self._select_object(items[0] if items else None)
            return
        self._set_group(items)
        self._redraw_model()
        self.several_selected.emit(
            sum(kind == "node" for kind, _ in items),
            sum(kind == "beam" for kind, _ in items),
        )

    def select_all(self) -> None:
        """Select all nodes and beams."""
        self.select_nodes_and_beams(
            list(self._node_positions),
            [beam_id for beam_id, _, _ in self._beam_endpoints],
        )

    def _toggle_object(self, item: tuple[str, str]) -> None:
        nodes, beams = self.selected_nodes_and_beams()
        names = nodes if item[0] == "node" else beams
        if item[1] in names:
            names.remove(item[1])
        else:
            names.append(item[1])
        self.select_nodes_and_beams(nodes, beams)

    def _scene_area(self, area: QRect) -> QRectF:
        return QRectF(
            self.mapToScene(area.topLeft()), self.mapToScene(area.bottomRight())
        )

    def places_of(self, nodes: Iterable[str]) -> dict[str, tuple[float, float]]:
        """Return x and the vertical coordinate of nodes in m."""
        sign = 1 if self._view_plane == "xz" else -1
        places = {name: self._node_places[name] for name in nodes}
        return {name: (p.x(), sign * p.y()) for name, p in places.items()}

    def _nodes_in(self, area: QRect) -> list[str]:
        frame = self._scene_area(area)
        return [
            name
            for name, place in self._node_positions.items()
            if frame.contains(place)
        ]

    def _select_in_frame(self, area: QRect, extend: bool, crossing: bool) -> None:
        """Select the nodes in a frame and the beams that lie in it completely.

        With ``crossing``, beams that lie in it partly are selected as well.
        """
        frame = self._scene_area(area)
        inside = set(self._nodes_in(area))
        beams = {
            beam_id
            for beam_id, start, end in self._beam_endpoints
            if (start in inside and end in inside)
            or (
                crossing
                and _touches(
                    frame,
                    QLineF(*self._ends_of(beam_id)),
                )
            )
        }
        if extend:
            old_nodes, old_beams = self.selected_nodes_and_beams()
            inside.update(old_nodes)
            beams.update(old_beams)
        self.select_nodes_and_beams(list(inside), list(beams))

    def _select_object(self, selected: tuple[str, str] | None) -> None:
        self._selected_group = []
        self._selected_object = selected
        self._redraw_model()
        self.object_selected.emit(*(selected or ("", "")))

    def selected_object(self) -> tuple[str, str] | None:
        """Return the currently selected canvas object."""
        return self._selected_object

    def clear_selection(self) -> None:
        """Clear the selected object and redraw the canvas."""
        self._select_object(None)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.MiddleButton:
            self._pan_start = event.position(), self._center()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        if self._zooming:
            if event.button() == Qt.MouseButton.LeftButton:
                self._frame_origin = event.position().toPoint()
            else:
                self.set_zooming(False)
            event.accept()
            return
        if event.button() == Qt.MouseButton.RightButton:
            if self._mode == "support" and self._support_places:
                self.support_places_chosen.emit()
                event.accept()
                return
            if self._mode == "beam" and self._pending_node_id is not None:
                self.beam_chain_ended.emit()
                event.accept()
                return
            position = self.mapToScene(event.position().toPoint())
            selected = self._object_at(position)
            if selected is not None:
                kind, identifier = selected
                if selected not in self._selected_group:
                    self._select_object(selected)
                global_position = self.viewport().mapToGlobal(
                    event.position().toPoint()
                )
                if kind == "node":
                    self.node_context_requested.emit(identifier, global_position)
                elif kind == "beam":
                    self.beam_context_requested.emit(identifier, global_position)
                elif kind == "load":
                    self.load_context_requested.emit(identifier, global_position)
                event.accept()
                return
        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return

        position = self.mapToScene(event.position().toPoint())
        if self._mode == "measure":
            down = position.y() / self._pixels_per_meter
            self.point_measured.emit(
                position.x() / self._pixels_per_meter,
                down if self._view_plane == "xz" else -down,
            )
        elif self._mode == "node":
            x, vertical_screen = self._snapped(position)
            coordinate = (
                vertical_screen if self._view_plane == "xz" else -vertical_screen
            )
            snapped_position = QPointF(
                x * self._pixels_per_meter, vertical_screen * self._pixels_per_meter
            )
            taken = min(
                _NODE_SNAP_RADIUS, 0.5 * self.grid_step * self._pixels_per_meter
            )
            if self._nearest_node(snapped_position, taken) is not None:
                self.message_requested.emit("A node already exists at this position.")
            else:
                self.node_position_clicked.emit(x, coordinate)
        elif self._mode == "beam":
            node_id, _ = self._node_or_grid_point(position)
            if node_id is not None:
                self.node_selected.emit(node_id)
            else:
                x, vertical_screen = self._snapped(position)
                coordinate = (
                    vertical_screen if self._view_plane == "xz" else -vertical_screen
                )
                self.node_position_clicked.emit(x, coordinate)
        elif self._mode == "support":
            self._frame_origin = event.position().toPoint()  # Decided at the release.
        elif self._mode == "select":
            selected = self._object_at(position)
            extend = bool(event.modifiers() & _EXTEND_SELECTION)
            if selected is None:
                self._frame_origin = event.position().toPoint()
                if not extend:
                    self._select_object(None)
            elif extend and selected[0] in ("node", "beam"):
                self._toggle_object(selected)
            else:
                self._select_object(selected)
        event.accept()

    def leaveEvent(self, event: QEvent) -> None:
        self._mouse_pixel = None
        self.viewport().update()
        super().leaveEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        self._mouse_pixel = event.position().toPoint()
        if self._mode == "beam" and self._pending_node_id is not None:
            self.viewport().update()
        if self._pan_start is not None:
            start, center = self._pan_start
            self._move_to(center - (event.position() - start) / self.transform().m11())
            event.accept()
            return
        if self._frame_origin is None:
            if self._result_diagram is not None:
                text = self._values_at(self.mapToScene(event.position().toPoint()))
                QToolTip.showText(event.globalPosition().toPoint(), text, self)
            super().mouseMoveEvent(event)
            return
        position = event.position().toPoint()
        distance = (position - self._frame_origin).manhattanLength()
        if self._frame.isVisible() or distance >= QApplication.startDragDistance():
            self._frame.crossing = (
                self._mode == "select"
                and not self._zooming
                and position.x() < self._frame_origin.x()
            )
            self._frame.setGeometry(QRect(self._frame_origin, position).normalized())
            self._frame.show()
            self._frame.update()
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.MiddleButton:
            self._pan_start = None
            self._show_cursor()
            event.accept()
            return
        if self._frame_origin is None or event.button() != Qt.MouseButton.LeftButton:
            super().mouseReleaseEvent(event)
            return
        origin, end = self._frame_origin, event.position().toPoint()
        self._frame_origin = None
        framed = self._frame.isVisible()
        self._frame.hide()
        area = QRect(origin, end).normalized()
        extend = bool(event.modifiers() & _EXTEND_SELECTION)
        event.accept()
        if self._zooming:
            if framed:
                self.set_zooming(False)
                self._zoom_to_frame(area)
        elif self._mode == "support":
            if framed:
                self.support_nodes_framed.emit(self._nodes_in(area), extend)
            else:
                self._choose_support_place(self.mapToScene(origin), extend)
        elif framed:
            self._select_in_frame(area, extend, crossing=end.x() < origin.x())

    def _choose_support_place(self, position: QPointF, extend: bool) -> None:
        node_id, place = self._node_or_grid_point(position)
        place = place / self._pixels_per_meter  # A copy: the node must not move.
        coordinate = place.y() if self._view_plane == "xz" else -place.y()
        self.support_place_clicked.emit(
            node_id or "", round(place.x(), 6), round(coordinate, 6), extend
        )

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.matches(QKeySequence.StandardKey.SelectAll):
            self.select_all()
            event.accept()
            return
        if (
            event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            and self._mode == "support"
            and self._support_places
        ):
            self.support_places_chosen.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.MiddleButton:
            self.zoom_to_model()
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton and self._mode == "select":
            selected = self._object_at(self.mapToScene(event.position().toPoint()))
            if selected is not None:
                self._select_object(selected)
                self.object_double_clicked.emit(*selected)
                event.accept()
                return
        super().mouseDoubleClickEvent(event)
