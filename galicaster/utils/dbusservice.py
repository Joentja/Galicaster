"""
Single-instance guard over D-Bus (session bus only).

The old implementation preferred the system bus, which made startup fail
with org.freedesktop.DBus.Error.UnknownMethod when the name was owned on
the system bus without an object at the expected path (e.g. a leftover
service after removing the packaged install). A desktop app should only
use the session bus.
"""
import dbus
import dbus.service


class AlreadyRunning(Exception):
    pass


class DBusService(dbus.service.Object):
    BUS_NAME = "es.teltek.Galicaster"
    OBJECT_PATH = "/es/teltek/Galicaster"

    def __init__(self, app):
        self.app = app
        bus = dbus.SessionBus()
        if bus.name_has_owner(self.BUS_NAME):
            try:
                obj = bus.get_object(self.BUS_NAME, self.OBJECT_PATH)
                obj.show_window(dbus_interface=self.BUS_NAME)
            except dbus.DBusException:
                pass
            raise AlreadyRunning("Galicaster already running")
        bus_name = dbus.service.BusName(self.BUS_NAME, bus=bus)
        dbus.service.Object.__init__(self, bus_name, self.OBJECT_PATH)

    @dbus.service.method(dbus_interface=BUS_NAME)
    def show_window(self):
        self.app.window.present()
