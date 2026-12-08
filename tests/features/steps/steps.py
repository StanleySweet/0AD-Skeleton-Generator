import contextlib
import io
import os
import runpy
import sys
import xml.etree.ElementTree as ET
from xml.sax.saxutils import quoteattr

from behave import given, then, when

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
import skeleton_generator  # noqa: E402

HEADER = '<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema">'


def render_nodes(rows):
    children = {}
    for row in rows:
        children.setdefault(row["parent"], []).append(row)

    def render(row):
        name = row["name"]
        # A row with an id and no name gives a node without a name attribute.
        identifier = row.get("id")
        # A row can have its own key, so that two nodes may share a name.
        key = row.get("key") or identifier or name
        inner = "".join(render(child) for child in children.get(key, []) if key)
        if identifier:
            return "<node id=%s type=%s>%s</node>" % (quoteattr(identifier), quoteattr(row["type"]), inner)
        return "<node id=%s sid=%s name=%s type=%s>%s</node>" % (
            quoteattr("id_" + name),
            quoteattr(name),
            quoteattr(name),
            quoteattr(row["type"]),
            inner,
        )

    return "".join(render(row) for row in children.get("", []))


def render_dae(spec):
    scene = ""
    if spec["rows"] is not None:
        scene = "<library_visual_scenes><visual_scene>%s</visual_scene></library_visual_scenes>" % render_nodes(
            spec["rows"]
        )
    controllers = "<library_controllers>%s</library_controllers>" % "".join(spec["controllers"])
    return HEADER + scene + controllers + "</COLLADA>"


def dae(context, filename):
    return context.daes.setdefault(filename, {"rows": None, "controllers": []})


def skin_xml(identifier, names, vertices):
    """vertices: (joint index or None for no influence, weight)."""
    counts = " ".join("0" if joint is None else "1" for joint, _ in vertices)
    pairs = " ".join("%i %i" % (joint, index) for index, (joint, _) in enumerate(vertices) if joint is not None)
    weights = " ".join(str(weight) for _, weight in vertices) or "0"
    return (
        '<controller id="{i}"><skin source="#mesh">'
        '<source id="{i}-joints"><Name_array count="{n}">{names}</Name_array></source>'
        '<source id="{i}-weights"><float_array count="1">{weights}</float_array></source>'
        '<vertex_weights count="{m}">'
        '<input semantic="JOINT" source="#{i}-joints" offset="0"/>'
        '<input semantic="WEIGHT" source="#{i}-weights" offset="1"/>'
        "<vcount>{counts}</vcount><v>{pairs}</v></vertex_weights></skin></controller>"
    ).format(
        i=identifier, n=len(names), names=" ".join(names), weights=weights, m=len(vertices), counts=counts, pairs=pairs
    )


@given('a DAE "{filename}" with nodes:')
def step_nodes(context, filename):
    dae(context, filename)["rows"] = [row.as_dict() for row in context.table]


@given('the DAE "{filename}" has a copy of the armature "{name}" named "{copy}"')
def step_armature_copy(context, filename, name, copy):
    rows = dae(context, filename)["rows"]
    keys = {name: copy}
    copies = []
    for row in rows:  # rows come parent first
        parent = row["parent"]
        if row["name"] == name and not parent:
            copies.append({**row, "name": copy, "key": copy})
        elif parent in keys:
            key = row["name"] + "@" + copy
            keys[row["name"]] = key
            copies.append({**row, "parent": keys[parent], "key": key})
    rows.extend(copies)


@given('a DAE "{filename}" without a visual scene')
def step_no_scene(context, filename):
    dae(context, filename)


@given('a DAE "{filename}" with a chain of {count:d} bones')
def step_chain(context, filename, count):
    rows = [{"name": "Rig", "parent": "", "type": "NODE"}]
    rows += [{"name": "b%i" % i, "parent": "Rig" if i == 0 else "b%i" % (i - 1), "type": "JOINT"} for i in range(count)]
    dae(context, filename)["rows"] = rows


@given('a file "{filename}" containing "{text}"')
def step_raw_file(context, filename, text):
    context.raw_files[filename] = text


@given('the DAE "{filename}" has a skin with weights:')
def step_skin(context, filename):
    spec = dae(context, filename)
    names, vertices = [], []
    for row in context.table:
        joint, weight = row["joint"], row["weight"] or "0"
        if joint == "none":
            vertices.append((None, weight))
            continue
        if joint == "bind":
            vertices.append((-1, weight))
            continue
        # "id:X" names the joint by its id, which differs from its sid.
        entry = "id_" + joint[3:] if joint.startswith("id:") else joint
        if entry not in names:
            names.append(entry)
        vertices.append((names.index(entry), weight))
    spec["controllers"].append(skin_xml("skin%i" % (len(spec["controllers"]) + 1), names, vertices))


@given('the DAE "{filename}" has a morph controller "{identifier}"')
def step_morph(context, filename, identifier):
    dae(context, filename)["controllers"].append('<controller id="%s"><morph/></controller>' % identifier)


@given('the DAE "{filename}" has an asset and an extra in its controller')
def step_asset_extra(context, filename):
    controllers = dae(context, filename)["controllers"]
    controllers[-1] = controllers[-1].replace("</skin>", "</skin><asset/><extra/>")


@given('the DAE "{filename}" has a controller with an empty vcount')
def step_empty_vcount(context, filename):
    dae(context, filename)["controllers"].append(
        '<controller id="c"><skin><vertex_weights><vcount/></vertex_weights></skin></controller>'
    )


def write_inputs(context):
    for filename, spec in context.daes.items():
        with open(os.path.join(context.input, filename), "w", encoding="utf-8") as file:
            file.write(render_dae(spec))
    for filename, text in context.raw_files.items():
        with open(os.path.join(context.input, filename), "w", encoding="utf-8") as file:
            file.write(text)


def generate(context, function, weighted_only):
    write_inputs(context)
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        context.failures = function(context.input, context.output, weighted_only)
    context.stdout, context.stderr = out.getvalue(), err.getvalue()


@when("I generate the skeletons")
def step_generate(context):
    generate(context, skeleton_generator.generate_skeletons, False)


@when("I generate the skeletons with --weighted-only")
def step_generate_weighted(context):
    generate(context, skeleton_generator.generate_skeletons, True)


@when("I generate the skeletons with the legacy name")
def step_generate_legacy(context):
    generate(context, skeleton_generator.generate_skeletons_blender, False)


@when('I run the script with "{arguments}"')
def step_run(context, arguments):
    write_inputs(context)
    argv = ["skeleton_generator.py"] + arguments.replace("INPUT", context.input).replace(
        "OUTPUT", context.output
    ).split()
    out, err = io.StringIO(), io.StringIO()
    old_argv, sys.argv = sys.argv, argv
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                runpy.run_path(os.path.join(ROOT, "skeleton_generator.py"), run_name="__main__")
            except SystemExit as exit_:
                context.exit_code = exit_.code
    finally:
        sys.argv = old_argv
    context.stdout, context.stderr = out.getvalue(), err.getvalue()


@then("no file is skipped")
def step_none_skipped(context):
    assert context.failures == 0, context.stderr


@then("{count:d} file is skipped")
def step_count_skipped(context, count):
    assert context.failures == count, (context.failures, context.stderr)


@then('the file "{filename}" is skipped with "{message}"')
def step_skipped(context, filename, message):
    assert context.failures == 1, (context.failures, context.stderr)
    assert "Skipping %s: " % filename in context.stderr and message in context.stderr, context.stderr


def skeleton(context, name):
    return ET.parse(os.path.join(context.output, name + ".xml")).getroot()


@then('the skeleton "{name}" has the bones "{bones}"')
def step_bones(context, name, bones):
    found = [bone.get("name") for bone in skeleton(context, name).find("standard_skeleton").iter("bone")]
    assert found == bones.split(","), found


@then('the skeleton "{name}" maps the bones "{bones}"')
def step_targets(context, name, bones):
    bones_xml = list(skeleton(context, name).find("skeleton").iter("bone"))
    assert [bone.get("name") for bone in bones_xml] == bones.split(",")
    assert [bone.find("target").text for bone in bones_xml] == bones.split(",")


@then('the skeleton "{name}" has the identifier "{identifier}"')
def step_identifier(context, name, identifier):
    assert skeleton(context, name).find("skeleton/identifier/root").text == identifier


@then('the output names it "{name}" with the title "{title}" and the id "{identifier}"')
def step_names(context, name, title, identifier):
    root = skeleton(context, name)
    standard, mapped = root.find("standard_skeleton"), root.find("skeleton")
    assert (standard.get("title"), standard.get("id")) == (title, identifier)
    assert (mapped.get("title"), mapped.get("target")) == (title, identifier)


@then('the output folder has the files "{files}"')
def step_files(context, files):
    assert sorted(os.listdir(context.output)) == files.split(","), os.listdir(context.output)


@then("the error output is empty")
def step_stderr_empty(context):
    assert context.stderr == "", context.stderr


@then('the error output contains "{text}"')
def step_stderr_contains(context, text):
    assert text in context.stderr, context.stderr


@then('the error output does not contain "{text}"')
def step_stderr_lacks(context, text):
    assert text not in context.stderr, context.stderr


@then('the output contains "{text}"')
def step_stdout_contains(context, text):
    assert text in context.stdout, context.stdout


@then("the exit code is {code:d}")
def step_exit_code(context, code):
    assert context.exit_code == code, context.exit_code
