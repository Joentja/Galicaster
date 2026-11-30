#!/usr/bin/env bash
# Headless smoke test for the GTK4 rebuild: imports, profile loading,
# pipeline construction and a short record/stop cycle with the Test profile.
# Usage: bash tools/verify_gtk4.sh   (run from the repo root on a machine with
# python3-gi, GTK4 and GStreamer installed)
set -u
cd "$(dirname "$0")/.."

echo "== 1. import check (Gtk 4.0, Gst 1.0) =="
python3 - <<'EOF'
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Gst', '1.0')
from gi.repository import Gtk, Gst
Gst.init(None)
print("Gtk", Gtk.get_major_version(), ".", Gtk.get_minor_version(), ".", Gtk.get_micro_version())
print("Gst", Gst.version_string())
sink = Gst.ElementFactory.find('gtk4paintablesink')
print("gtk4paintablesink:", "available" if sink else "NOT installed (previews fall back to fakesink)")
import galicaster.core.conf, galicaster.core.core, galicaster.recorder.service
import galicaster.classui.mainwindow, galicaster.classui.recorderui
import galicaster.classui.listing, galicaster.classui.playerui, galicaster.classui.metadata
print("all GTK4 modules import OK")
EOF
[ $? -eq 0 ] || { echo "IMPORT CHECK FAILED"; exit 1; }

echo "== 2. profile loading =="
python3 - <<'EOF'
from galicaster.core.conf import Conf
conf = Conf(conf_file='conf.ini', conf_dist_file='conf-dist.ini', profile_folder='profiles')
conf.reload()
for name, p in conf.get_profiles().items():
    print("profile:", name, "->", [(t.name, t.device, t.flavor) for t in p.tracks])
conf.change_current_profile('Test')
print("current:", conf.get_current_profile().name)
EOF
[ $? -eq 0 ] || { echo "PROFILE CHECK FAILED"; exit 1; }

echo "== 3. short record/stop cycle with the Test profile (headless, fakesink previews) =="
python3 - <<'EOF'
import time, tempfile, os
import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst
Gst.init(None)
from galicaster.core import context
from galicaster.core.conf import Conf
from galicaster.core.dispatcher import Dispatcher
from galicaster.mediapackage.repository import Repository
from galicaster.recorder.service import RecorderService

conf = Conf(conf_file='conf.ini', conf_dist_file='conf-dist.ini', profile_folder='profiles')
conf.reload()
conf.change_current_profile('Test')

logger = context.get_logger()
dispatcher = Dispatcher()
tmp = tempfile.mkdtemp(prefix='gc-verify-')
repo = Repository(root=tmp, hostname='verify-host', logger=logger)
rec = RecorderService(dispatcher, repo, None, conf, logger)

assert rec.preview(), "preview failed (status: %s)" % rec.status
mp = rec.create_mp()
mp.manual = True
assert rec.record(mp), "record failed (status: %s)" % rec.status
time.sleep(5)
assert rec.stop(), "stop failed (status: %s)" % rec.status

mp_dir = mp.getURI()
assert mp_dir and os.path.isdir(mp_dir), "mediapackage folder missing: %s" % mp_dir
files = sorted(os.listdir(mp_dir))
print("recorded files:", files)
assert any(f.endswith('.avi') for f in files), "no video track file"
assert any(f.endswith('.xml') for f in files), "no manifest"
print("RECORD/STOP CYCLE OK")
EOF
[ $? -eq 0 ] || { echo "RECORD CYCLE FAILED"; exit 1; }

echo "ALL CHECKS PASSED"
