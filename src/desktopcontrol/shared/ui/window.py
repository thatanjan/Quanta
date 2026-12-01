"""The main application window: collapsible sidebar + page stack."""

from __future__ import annotations

from typing import Iterable

from gi.repository import Adw, Gio, GObject, Gtk

from .feature import Feature


def _build_menu() -> Gio.MenuModel:
    """Build the primary menu model: About and Quit."""
    menu = Gio.Menu()
    section = Gio.Menu()
    section.append("_About Desktop-Control", "app.about")
    section.append("_Quit", "app.quit")
    menu.append_section(None, section)
    return menu


class MainWindow(Adw.ApplicationWindow):
    """Window shell. Each feature is one sidebar row + one page in the view stack.

    The feature list is passed in (the app supplies it from the registry), so
    this module never imports ``desktopcontrol.features``.
    """

    def __init__(self, features: Iterable[Feature], **kwargs) -> None:
        """Build the sidebar, page stack, header bars and toast overlay."""
        super().__init__(**kwargs)
        self.set_title("Desktop-Control")
        self.set_default_size(960, 600)

        # Created first: row selection below already uses it.
        self._split = Adw.OverlaySplitView(
            min_sidebar_width=220,
            sidebar_width_fraction=0.25,
        )

        ordered = sorted(features, key=lambda f: f.order)

        # --- page stack (content side) ---
        self._view_stack = Adw.ViewStack()
        for feature in ordered:
            self._view_stack.add_titled(feature.build_page(), feature.id, feature.title)

        # --- sidebar ---
        nav_list = Gtk.ListBox(css_classes=["navigation"])
        nav_list.set_margin_top(6)
        nav_list.set_margin_bottom(6)
        nav_list.set_margin_start(6)
        nav_list.set_margin_end(6)
        nav_list.set_selection_mode(Gtk.SelectionMode.SINGLE)

        first_row = None
        for feature in ordered:
            row_box = Gtk.Box(
                spacing=12,
                margin_top=6,
                margin_bottom=6,
                margin_start=12,
                margin_end=12,
            )
            row_box.append(Gtk.Image(icon_name=feature.icon))
            row_box.append(Gtk.Label(label=feature.title, xalign=0))
            row = Gtk.ListBoxRow(child=row_box)
            # The row name doubles as the view-stack page name (see _on_row_selected).
            row.set_name(feature.id)
            nav_list.append(row)
            first_row = first_row or row
        nav_list.connect("row-selected", self._on_row_selected)
        if first_row is not None:
            nav_list.select_row(first_row)

        sidebar_bar = Adw.HeaderBar()
        sidebar_bar.set_title_widget(Adw.WindowTitle(title="Desktop-Control"))
        sidebar_toolbar = Adw.ToolbarView()
        sidebar_toolbar.add_top_bar(sidebar_bar)
        sidebar_toolbar.set_content(nav_list)

        # --- split view ---
        split = self._split
        split.set_sidebar(sidebar_toolbar)

        content_bar = Adw.HeaderBar()
        toggle = Gtk.ToggleButton(
            icon_name="sidebar-show-symbolic", tooltip_text="Toggle sidebar"
        )
        split.bind_property(
            "show-sidebar",
            toggle,
            "active",
            GObject.BindingFlags.BIDIRECTIONAL | GObject.BindingFlags.SYNC_CREATE,
        )
        content_bar.pack_start(toggle)

        menu_button = Gtk.MenuButton(icon_name="open-menu-symbolic", primary=True)
        menu_button.set_tooltip_text("Menu")
        menu_button.set_menu_model(_build_menu())
        content_bar.pack_end(menu_button)

        content_toolbar = Adw.ToolbarView()
        content_toolbar.add_top_bar(content_bar)
        content_toolbar.set_content(self._view_stack)
        split.set_content(content_toolbar)

        toast_overlay = Adw.ToastOverlay()
        toast_overlay.set_child(split)
        # AdwWindow API: content, NOT Gtk.Window.set_child (aborts at runtime).
        self.set_content(toast_overlay)

    def _on_row_selected(self, _list: Gtk.ListBox, row: Gtk.ListBoxRow | None) -> None:
        """Switch the visible page for the selected sidebar row."""
        if row is None:
            return
        self._view_stack.set_visible_child_name(row.get_name())
        # In collapsed (narrow) mode, picking a page hides the sidebar again.
        if self._split.get_collapsed():
            self._split.set_show_sidebar(False)
