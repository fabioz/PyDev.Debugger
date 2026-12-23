import re
import subprocess
import sys
import zlib
from codecs import escape_decode

expected_differences = set(
    line.strip()
    for line in r"""
--- a/_pydevd_bundle/pydevd_cython.c
+++ b/_pydevd_bundle/pydevd_cython.c
-  "_pydevd_bundle\\\\pydevd_cython.pyx",
-  "_pydevd_bundle\\\\pydevd_cython.pxd",
+  "_pydevd_bundle/pydevd_cython.pyx",
+  "_pydevd_bundle/pydevd_cython.pxd",

--- a/_pydevd_frame_eval/pydevd_frame_evaluator.c
+++ b/_pydevd_frame_eval/pydevd_frame_evaluator.c
-  "_pydevd_frame_eval\\\\pydevd_frame_evaluator.pyx",
+  "_pydevd_frame_eval/pydevd_frame_evaluator.pyx",
-  "_pydevd_bundle\\\\pydevd_cython.pxd",
+  "_pydevd_bundle/pydevd_cython.pxd",


-  "_pydevd_bundle/pydevd_cython.pyx",
-  "_pydevd_bundle/pydevd_cython.pxd",
+  "_pydevd_bundle\\\\pydevd_cython.pyx",
+  "_pydevd_bundle\\\\pydevd_cython.pxd",

-  "_pydevd_frame_eval/pydevd_frame_evaluator.pyx",
+  "_pydevd_frame_eval\\\\pydevd_frame_evaluator.pyx",
-  "_pydevd_bundle/pydevd_cython.pxd",
+  "_pydevd_bundle\\\\pydevd_cython.pxd",

--- a/_pydevd_sys_monitoring/_pydevd_sys_monitoring_cython.c
+++ b/_pydevd_sys_monitoring/_pydevd_sys_monitoring_cython.c
-  "_pydevd_sys_monitoring\\\\\\\\_pydevd_sys_monitoring_cython.pyx",
+  "_pydevd_sys_monitoring/_pydevd_sys_monitoring_cython.pyx",
-  ".\\\\\\\\_pydevd_bundle\\\\\\\\pydevd_cython.pxd",
+  "./_pydevd_bundle/pydevd_cython.pxd",
-static const char __pyx_k_pydevd_sys_monitoring__pydevd_s[] = "_pydevd_sys_monitoring\\\\_pydevd_sys_monitoring_cython.pyx";
+static const char __pyx_k_pydevd_sys_monitoring__pydevd_s[] = "_pydevd_sys_monitoring/_pydevd_sys_monitoring_cython.pyx";

-  "_pydevd_sys_monitoring\\\\_pydevd_sys_monitoring_cython.pyx",
-  ".\\\\\\\\_pydevd_bundle\\\\pydevd_cython.pxd",
-static const char __pyx_k_pydevd_sys_monitoring__pydevd_s[] = "_pydevd_sys_monitoring\\_pydevd_sys_monitoring_cython.pyx";
-  ".\\\\\\\\_pydevd_bundle\\\\\\\\pydevd_cython.pxd",
-  ".\\\\_pydevd_bundle\\\\pydevd_cython.pxd",

-  "_pydevd_sys_monitoring/_pydevd_sys_monitoring_cython.pyx",
+  "_pydevd_sys_monitoring\\\\\\\\_pydevd_sys_monitoring_cython.pyx",
-  "./_pydevd_bundle/pydevd_cython.pxd",
+  ".\\\\\\\\_pydevd_bundle\\\\\\\\pydevd_cython.pxd",
-static const char __pyx_k_pydevd_sys_monitoring__pydevd_s[] = "_pydevd_sys_monitoring/_pydevd_sys_monitoring_cython.pyx";
+static const char __pyx_k_pydevd_sys_monitoring__pydevd_s[] = "_pydevd_sys_monitoring\\\\_pydevd_sys_monitoring_cython.pyx";

+  "_pydevd_sys_monitoring\\\\_pydevd_sys_monitoring_cython.pyx",
+  ".\\\\_pydevd_bundle\\\\pydevd_cython.pxd",
+static const char __pyx_k_pydevd_sys_monitoring__pydevd_s[] = "_pydevd_sys_monitoring\\_pydevd_sys_monitoring_cython.pyx";
""".splitlines()
    if line.strip()
)


# The block Cython writes in the .c files to embed the zlib-compressed module strings.
zlib_block = re.compile(
    r"^(?P<header>.*/\* compression: zlib \(\d+ bytes\) \*/)\n"
    r'(?P<data>static const char cstring\[\] = "(?P<literal>.*)";)\n'
    r"(?P<call>.*__Pyx_DecompressString\(cstring, \d+, 1\);)$",
    re.MULTILINE,
)


def decompress_zlib_block(match):
    # Long literals are split with "" (which must be removed before unescaping).
    return zlib.decompress(escape_decode(match.group("literal").replace('""', "").encode("ascii"))[0])


def equivalent_zlib_diff_lines(old_source, new_source):
    """
    Provides the diff lines which only differ because the same strings were compressed differently
    (CPython 3.14+ on Windows uses zlib-ng, whose output doesn't match the one from zlib).
    """
    old_blocks = list(zlib_block.finditer(old_source))
    new_blocks = list(zlib_block.finditer(new_source))
    lines = set()
    if len(old_blocks) == len(new_blocks):
        for old, new in zip(old_blocks, new_blocks):
            if decompress_zlib_block(old) == decompress_zlib_block(new):
                for group in ("header", "data", "call"):
                    lines.add(("-" + old.group(group)).strip())
                    lines.add(("+" + new.group(group)).strip())
    return lines


def main():
    process = subprocess.Popen("git status --porcelain".split(), stderr=subprocess.STDOUT, stdout=subprocess.PIPE)
    output, _ = process.communicate()
    if output:
        if sys.version_info[0] > 2:
            output = output.decode("utf-8")

        files = set()
        for line in output.splitlines():
            filename = line[3:]
            files.add(filename.strip())

        files.discard(".travis_install_python_deps.sh")
        files.discard("miniconda.sh")
        files.discard("build_tools/check_no_git_modifications.py")
        found_unexpected = True
        if files:
            found_unexpected = False
            allowed_differences = set(expected_differences)
            for filename in files:
                if filename.endswith(".c"):
                    old_source = subprocess.check_output(["git", "show", "HEAD:%s" % (filename,)]).decode("utf-8")
                    with open(filename, encoding="utf-8") as stream:
                        new_source = stream.read()
                    allowed_differences.update(equivalent_zlib_diff_lines(old_source.replace("\r\n", "\n"), new_source))

            output = subprocess.check_output("git diff".split())
            for line in output.decode("utf-8").splitlines():
                if line.startswith("+") or line.startswith("-"):
                    if line.strip() not in allowed_differences:
                        print("Found unexpected: %r" % (line,))
                        found_unexpected = True

        if files and found_unexpected:
            # If there are modifications, show a diff of the modifications and fail the script.
            # (we're mostly interested in modifications to the .c generated files by cython).
            print("Found modifications in git:\n%s " % (output,))
            print("Files: %s" % (files,))
            print("----------- diff -------------")
            subprocess.call("git diff".split())
            print("----------- end diff -------------")
            sys.exit(1)


if __name__ == "__main__":
    main()
