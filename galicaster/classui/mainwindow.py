# -*- coding:utf-8 -*-
# Galicaster, Multistream Recorder and Player
#
#       galicaster/classui/mainwindow
#
# Copyright (c) 2011, Teltek Video Research <galicaster@teltek.es>
#
# This work is licensed under the Creative Commons Attribution-
# NonCommercial-ShareAlike 3.0 Unported License. To view a copy of
# this license, visit http://creativecommons.org/licenses/by-nc-sa/3.0/
# or send a letter to Creative Commons, 171 Second Street, Suite 300,
# San Francisco, California, 94105, USA.
"""
Main window (GTK4)
"""
import re
from gi.repository import Gtk, Gdk

from galicaster import __version__
from galicaster.classui import message
from galicaster.classui import get_ui_path, widget_children
from galicaster.classui.strip import StripUI
from galicaster.utils.shutdown import shutdown as UtilsShutdown

from galicaster.utils.i18n import _


class GCWindow(Gtk.Window):
    """
    Main window of the capture agent (GTK4)
    """
    __gtype_name__ = 'GCWindow'

    def __init__(self, dispatcher=None, size=None, logger=None):
        super().__init__()
        self.logger = logger

        self.full_size = self.discover_size()
        self.custom_size = self.full_size
        expr = '[0-9]+[\\,x\\:][0-9]+'
        if size and re.match(expr, size):
            self.custom_size = [int(a) for a in size.split(re.search('[,x:]', size).group())]
        elif size == "auto":
            self.logger and self.logger.info("Default resolution and fullscreen: " + str(self.full_size))
        else:
            self.logger and self.logger.warning("Invalid resolution, set default. Should be 'width,height'. " + str(size))

        if self.custom_size[0] > self.full_size[0]:
            self.custom_size[0] = self.full_size[0]
            self.logger and self.logger.warning("Resolution Width is bigger than the monitor, set to monitor maximum")

        if self.custom_size[1] > self.full_size[1]:
            self.custom_size[1] = self.full_size[1]
            self.logger and self.logger.warning("Resolution height is bigger than the monitor, set to monitor maximum")

        self.set_title(_("GaliCASTER {0}").format(__version__))
        self.set_decorated(False)
        self.set_default_size(self.custom_size[0], self.custom_size[1])
        self.is_fullscreen = (self.custom_size == self.full_size)

        self.set_style()
        self.set_width_interval_class(self.custom_size[0])

        self.set_icon_name('galicaster')
        self.dispatcher = dispatcher
        if self.dispatcher:
            self.dispatcher.connect('action-quit', self.close)
            self.dispatcher.connect('action-shutdown', self.shutdown)

        self.connect('close-request', self.__on_close_request)

        self.nbox = Gtk.Notebook()
        self.nbox.set_show_tabs(False)
        self.nbox.set_vexpand(True)

        # Always-visible header with the app title and a Quit button
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        header.add_css_class('app_header')
        header.set_margin_top(4)
        header.set_margin_bottom(4)
        header.set_margin_start(10)
        header.set_margin_end(10)
        header_title = Gtk.Label(label=_("GaliCASTER {0}").format(__version__), xalign=0)
        header_title.add_css_class('app_header_title')
        header.append(header_title)
        filler = Gtk.Box()
        filler.set_hexpand(True)
        header.append(filler)
        quit_button = Gtk.Button(label=_("Quit"))
        quit_button.add_css_class('quit_button')
        quit_button.set_tooltip_text(_("Quit Galicaster"))
        quit_button.connect('clicked', self.on_quit_clicked)
        header.append(quit_button)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        vbox.append(header)
        vbox.append(self.nbox)
        vbox.append(StripUI())
        self.set_child(vbox)

        key_controller = Gtk.EventControllerKey()
        key_controller.connect('key-pressed', self.on_key_press)
        key_controller.connect('key-released', self.on_key_release)
        self.add_controller(key_controller)

    def start(self):
        """Shifts to fullscreen mode and shows the window"""
        if self.is_fullscreen:
            self.fullscreen()
        self.resize_childs()
        self.present()
        self.dispatcher and self.dispatcher.emit('gc-shown')

    def set_style(self):
        """ Apply the main style of the application from the CSS """
        style_provider = Gtk.CssProvider()
        style_provider.load_from_path(get_ui_path('style.css'))
        display = Gdk.Display.get_default()
        if display:
            Gtk.StyleContext.add_provider_for_display(
                display,
                style_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )

    def set_width_interval_class(self, size):
        """ Set the window width class: small, medium or large.
        By default is medium.
        """
        max_small = 992
        min_large = 1200
        if size < max_small:
            self.add_css_class('small')
        elif size > min_large:
            self.add_css_class('large')
        else:
            self.add_css_class('medium')

    def toggle_fullscreen(self, other=None):
        """Allows shifting between full and regular screen mode.
        For development purposes."""
        if self.is_fullscreen:
            self.is_fullscreen = False
            self.unfullscreen()
        else:
            self.is_fullscreen = True
            self.fullscreen()
        self.resize_childs()

    def resize_childs(self):
        """Resize the children upon the main window screen size."""
        current = self.nbox.get_nth_page(self.get_current_page())
        for child in widget_children(self.nbox):
            resize = getattr(child, 'resize', None)
            if callable(resize):
                resize()
        if current is None and self.logger:
            self.logger.error("Unable to get current page")

    def get_size(self):
        """Returns the current size of the main window. """
        if self.is_fullscreen:
            return self.full_size
        else:
            return self.custom_size

    def get_k1_k2(self):
        k1 = self.get_size()[0] / 1920.0
        k2 = self.get_size()[1] / 1080.0
        return k1, k2

    def discover_size(self):
        """Retrieves the size of the first monitor of the default display"""
        size = [1920, 1080]
        try:
            display = Gdk.Display.get_default()
            monitor = display.get_monitor(0) if display else None
            if monitor:
                rect = monitor.get_geometry()
                size = [rect.width, rect.height]
        except Exception:
            if self.logger:
                self.logger.error("Unable to get display size")

        return size

    def insert_page(self, page, label, cod):
        """Insert an area on the main window notebook widget"""
        self.nbox.insert_page(page, Gtk.Label(label=label), cod)

    def set_current_page(self, cod):
        """Changes active area"""
        self.nbox.set_current_page(cod)

    def get_current_page(self):
        """Gets the current page id number"""
        return self.nbox.get_current_page()

    def on_quit_clicked(self, button):
        """Ask for confirmation and quit (same flow as the window close-request)"""
        if self.dispatcher:
            self.dispatcher.emit('action-quit')

    def __on_close_request(self, window):
        """Emits the quit signal instead of closing directly"""
        if self.logger:
            self.logger.info("Close request received")
        if self.dispatcher:
            self.dispatcher.emit('action-quit')
        return True

    def close(self, signal):
        """Pops up a dialog asking to quit"""
        text = {"title": _("Quit"),
                "main": _("Are you sure you want to QUIT? "),
                }

        buttons = (("_Quit", Gtk.ResponseType.OK), ("_Cancel", Gtk.ResponseType.REJECT))
        self.dispatcher.emit("action-audio-disable-msg")
        message.PopUp(message.WARN_QUIT, text,
                      self, buttons, self.on_close_dialog_response)
        self.dispatcher.emit("action-audio-enable-msg")

    def on_close_dialog_response(self, response_id, **kwargs):
        if response_id in message.POSITIVE:
            self.do_quit()
        else:
            if self.logger:
                self.logger.info("Cancel Quit")

    def do_quit(self, element=None):
        if self.logger:
            self.logger.info("Quit Galicaster")
        if self.dispatcher:
            self.dispatcher.emit('quit')
        app = self.get_application()
        if app:
            app.quit()
        else:
            self.close()

    def shutdown(self, signal):
        """Pops up a dialog asking to shutdown the computer"""
        text = {"title": _("Shutdown"),
                "main": _("Are you sure you want to SHUTDOWN? "),
                }

        buttons = (("_Shutdown", Gtk.ResponseType.OK), ("_Cancel", Gtk.ResponseType.REJECT))
        message.PopUp(message.WARN_QUIT, text, self, buttons, self.on_shutdown_dialog_response)

    def on_shutdown_dialog_response(self, response_id, **kwargs):
        if response_id in message.POSITIVE:
            self.do_shutdown()
        else:
            if self.logger:
                self.logger.info("Cancel Shutdown")

    def do_shutdown(self, element=None):
        if self.logger:
            self.logger.info("Shutdown Galicaster")
        if self.dispatcher:
            self.dispatcher.emit('quit')
        UtilsShutdown()

    def on_key_press(self, controller, keyval, keycode, state):
        self.dispatcher.emit("action-key-press", self, keyval, state)

    def on_key_release(self, controller, keyval, keycode, state):
        self.dispatcher.emit("action-key-release", self, keyval, state)

    def get_page(self, cod):
        """Returns the notebook page widget for the given page code"""
        return self.nbox.get_nth_page(cod)
