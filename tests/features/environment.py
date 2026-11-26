import os
import shutil
import tempfile


def before_scenario(context, scenario):
    context.work = tempfile.mkdtemp()
    context.input = os.path.join(context.work, "input")
    context.output = os.path.join(context.work, "output")
    os.mkdir(context.input)
    os.mkdir(context.output)
    context.daes = {}
    context.raw_files = {}
    context.exit_code = None
    context.stdout = ""
    context.stderr = ""
    context.failures = None


def after_scenario(context, scenario):
    shutil.rmtree(context.work, ignore_errors=True)
