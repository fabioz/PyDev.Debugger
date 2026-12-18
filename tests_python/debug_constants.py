import os
import shutil
import sys
import platform

TEST_CYTHON = os.getenv("PYDEVD_USE_CYTHON", None) == "YES"
PYDEVD_TEST_VM = os.getenv("PYDEVD_TEST_VM", None)

IS_PY36_OR_GREATER = sys.version_info[0:2] >= (3, 6)
IS_PY311_OR_GREATER = sys.version_info[0:2] >= (3, 11)
IS_PY311 = sys.version_info[0:2] == (3, 11)
IS_PY312 = sys.version_info[0:2] == (3, 12)
IS_CPYTHON = platform.python_implementation() == "CPython"
IS_PYPY = platform.python_implementation() == "PyPy"

TODO_PYPY = IS_PYPY  # Code which needs to be fixed in pypy.

IS_PY36 = False
if sys.version_info[0] == 3 and sys.version_info[1] == 6:
    IS_PY36 = True

TEST_DJANGO = False
TEST_FLASK = False
TEST_CHERRYPY = False
TEST_GEVENT = False

try:
    import django

    TEST_DJANGO = True
except:
    pass

try:
    import flask

    TEST_FLASK = True
except:
    pass

try:
    import cherrypy

    TEST_CHERRYPY = True
except:
    pass

try:
    import gevent

    TEST_GEVENT = True
except:
    pass


def _attach_debugger_available():
    # Linux attach injects code with gdb. lldb is used only when requested.
    if not sys.platform.startswith("linux"):
        return True
    prefer_lldb = os.environ.get("PYDEVD_ATTACH_PREFER_LLDB", "").strip().lower() in ("1", "true", "yes")
    if prefer_lldb and shutil.which("lldb"):
        return True
    return shutil.which("gdb") is not None


ATTACH_DEBUGGER_AVAILABLE = _attach_debugger_available()
