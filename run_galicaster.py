#!/usr/bin/env python
# -*- coding:utf-8 -*-
# Galicaster, Multistream Recorder and Player
#
#       run_galicaster
#
# Copyright (c) 2011, Teltek Video Research <galicaster@teltek.es>
#
# This work is licensed under the Creative Commons Attribution-
# NonCommercial-ShareAlike 3.0 Unported License. To view a copy of
# this license, visit http://creativecommons.org/licenses/by-nc-sa/3.0/
# or send a letter to Creative Commons, 171 Second Street, Suite 300,
# San Francisco, California, 94105, USA.

import argparse
import sys

import gi
gi.require_version('Gst', '1.0')
gi.require_version('GstPbutils', '1.0')
gi.require_version('Gtk', '4.0')

from gi.repository import Gtk     # noqa: ignore=E402
from gi.repository import Gio     # noqa: ignore=E402
from gi.repository import GLib    # noqa: ignore=E402
from gi.repository import Gst     # noqa: ignore=E402

from galicaster import __version__
from galicaster.core import core  # noqa: ignore=E402
from galicaster.core import context
from galicaster.utils.dbusservice import AlreadyRunning

# integrate dbus-python with the GLib main loop used by GTK4
try:
    from dbus.mainloop.glib import DBusGlibLoop
    DBusGlibLoop(set_as_default=True)
except Exception:
    pass


class GalicasterApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='es.teltek.Galicaster',
                         flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.gc = None

    def do_activate(self):
        Gst.init(None)
        try:
            window = context.get_mainwindow()
            window.set_application(self)
            self.gc = core.Main()
        except AlreadyRunning as exc:
            print("Error starting Galicaster: {0}".format(exc))
            self.quit()
            return
        except Exception as exc:
            msg = "Error starting Galicaster: {0}".format(exc)
            print(msg)
            logger = context.get_logger()
            logger and logger.error(msg)
            context.get_dispatcher().emit("quit")
            self.quit()
            return

        def handler(app):
            print("SIGINT sent. Interrupted by user!")
            app.gc and app.gc.emit_quit()
            app.quit()
            return GLib.SOURCE_REMOVE

        GLib.unix_signal_add(GLib.PRIORITY_HIGH, 2, handler, self)


def main(args):
    parser = argparse.ArgumentParser()
    parser.add_argument('-v', '--version', action='version', version='Galicaster {version}'.format(version=__version__))
    parser.parse_args(args=args[1:])
    app = GalicasterApp()
    return app.run(None)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
