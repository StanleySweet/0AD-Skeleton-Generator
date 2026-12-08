"""Generate 0 A.D. skeleton definitions (art/skeletons/*.xml) from COLLADA (.dae) files.

The output follows what source/collada/StdSkeletons.cpp expects:
- bones are matched by the COLLADA node ``name`` (FCDSceneNode::GetName), so names are kept verbatim;
- the <identifier><root> must be the name of an ancestor of the skinned joints;
- nodes named "prop-*" / "prop_*" are prop points, not bones.
"""

import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET

NS = "{http://www.collada.org/2005/11/COLLADASchema}"
SCRIPT_DIRECTORY = os.path.dirname(os.path.realpath(__file__))
INPUT_DIRECTORY = os.path.join(SCRIPT_DIRECTORY, "input")
OUTPUT_DIRECTORY = os.path.join(SCRIPT_DIRECTORY, "output")

# Prop points use the same prefixes as PMDConvert.cpp.
PROP_POINT = re.compile(r"^prop[-_]")


def fcollada_name(node):
    """Node name as FCollada's FCDEntity::CleanName stores it, which is what the loader compares.

    '.' and every other character outside [A-Za-z0-9_-] become '_', a leading non-letter becomes '_'.
    A node without a name takes its id (FAXSceneImport.cpp).
    """
    name = (node.get("name") or node.get("id", ""))[:512]
    return re.sub(r"[^A-Za-z_]", "_", name[:1]) + re.sub(r"[^A-Za-z0-9_-]", "_", name[1:])


assert fcollada_name(ET.Element("node", name="Leg.L")) == "Leg_L"
assert fcollada_name(ET.Element("node", name="1-a.b")) == "_-a_b"


def get_weighted_joints(dae_root):
    """Return the joint references (sid or id) that have a non-zero weight in any skin, or None without skins."""
    skins = list(dae_root.iter(NS + "skin"))
    if not skins:
        return None
    weighted = set()
    for skin in skins:
        sources = {source.get("id"): source for source in skin.findall(NS + "source")}
        vertex_weights = skin.find(NS + "vertex_weights")
        inputs = {
            i.get("semantic"): (i.get("source")[1:], int(i.get("offset"))) for i in vertex_weights.findall(NS + "input")
        }
        names = sources[inputs["JOINT"][0]].find(NS + "Name_array").text.split()
        weights = [float(w) for w in sources[inputs["WEIGHT"][0]].find(NS + "float_array").text.split()]
        indices = [int(i) for i in vertex_weights.find(NS + "v").text.split()]
        for i in range(0, len(indices), len(inputs)):
            joint = indices[i + inputs["JOINT"][1]]
            # Joint index -1 binds to the bind shape matrix, not a bone.
            if joint >= 0 and weights[indices[i + inputs["WEIGHT"][1]]] > 0:
                weighted.add(names[joint])
    return weighted


def make_is_bone(weighted):
    """Build the bone filter: joints that deform the mesh or carry a prop point, or have a descendant that does.

    A prop point on a joint the skeleton does not list is silently dropped by the converter (PMDConvert.cpp).
    """
    cache = {}

    def is_bone(node):
        if node.tag != NS + "node" or node.get("type") != "JOINT" or PROP_POINT.match(fcollada_name(node)):
            return False
        if weighted is None:
            return True
        if node not in cache:
            cache[node] = (
                node.get("sid") in weighted
                or node.get("id") in weighted
                or any(is_bone(child) or PROP_POINT.match(fcollada_name(child)) for child in node.findall(NS + "node"))
            )
        return cache[node]

    return is_bone


def find_root_bones(node, is_bone, parent=None):
    """Return [(parent, joint)] for the top-most joints anywhere below node."""
    roots = []
    for child in node.findall(NS + "node"):
        if child.get("type") == "JOINT":
            if is_bone(child):
                roots.append((parent, child))
        else:
            roots += find_root_bones(child, is_bone, child)
    return roots


def joint_tree(group, is_bone):
    """The joints below the root joints of one armature, as nested (name, children) tuples."""

    def tree(node):
        return (fcollada_name(node), tuple(tree(child) for child in node.findall(NS + "node") if is_bone(child)))

    return tuple(tree(joint) for _, joint in group)


def add_bones(xml_parent, node, is_bone, with_target):
    """Recursively append <bone> elements for node and its child joints."""
    bone = ET.SubElement(xml_parent, "bone", name=fcollada_name(node))
    if with_target:
        ET.SubElement(bone, "target").text = fcollada_name(node)
    for child in node.findall(NS + "node"):
        if is_bone(child):
            add_bones(bone, child, is_bone, with_target)


def check_dae(dae_root):
    """Return warnings for the mesh problems source/tools/entity/validate_dae.py reports."""
    warnings = []
    for ctr in dae_root.iter(NS + "controller"):
        for child in ctr:
            if child.tag not in (NS + "skin", NS + "asset", NS + "extra"):
                warnings.append(
                    "controller '%s' contains an invalid controller <%s>, only <skin> is supported"
                    % (ctr.get("id"), child.tag[len(NS) :])
                )
        for vcount in ctr.iter(NS + "vcount"):
            counts = (vcount.text or "").split()
            no_weight = counts.count("0")
            if no_weight:
                warnings.append(
                    "controller '%s' has %i (out of %i) vertices with no weight and no bone assigned."
                    " Use P294 to find them in Blender." % (ctr.get("id"), no_weight, len(counts))
                )
    return warnings


def build_skeleton(dae_path, weighted_only=False):
    """Return (armature name, <skeletons> element) for a .dae file.

    weighted_only drops joints that deform no vertex: smaller skeleton, but it then depends on
    the mesh, so models and animations of one rig may get different, incompatible bone IDs.
    """
    dae_root = ET.parse(dae_path).getroot()
    for warning in check_dae(dae_root):
        print("Warning: " + os.path.basename(dae_path) + ": " + warning, file=sys.stderr)
    is_bone = make_is_bone(get_weighted_joints(dae_root) if weighted_only else None)
    scene = dae_root.find(NS + "library_visual_scenes/" + NS + "visual_scene")
    if scene is None:
        raise ValueError("no <visual_scene>")

    roots = find_root_bones(scene, is_bone)
    if not roots:
        raise ValueError("no joints found")
    armatures = {}
    for parent, joint in roots:
        armatures.setdefault(id(parent), []).append((parent, joint))
    if len(armatures) > 1:
        # A copy of the same rig (same joints, same names) is harmless: the loader finds the same root in either.
        # Use the first one. Different rigs cannot be told apart, so they stay an error.
        first = next(iter(armatures.values()))
        if any(joint_tree(group, is_bone) != joint_tree(first, is_bone) for group in armatures.values()):
            raise ValueError("more than one armature, export them in separate files")
        roots = first
    armature = roots[0][0]

    # The loader walks up from a skinned joint until a name matches <root>, so with several
    # root bones only the armature node is guaranteed to be an ancestor of all of them.
    if len(roots) == 1:
        identifier = fcollada_name(roots[0][1])
    elif armature is not None:
        identifier = fcollada_name(armature)
    else:
        raise ValueError("several root joints without a parent node, add a single root bone")

    name = (
        (armature.get("name") or armature.get("id"))
        if armature is not None
        else os.path.splitext(os.path.basename(dae_path))[0]
    )

    skeletons = ET.Element("skeletons")
    standard = ET.SubElement(skeletons, "standard_skeleton", title=name.replace("_", " "), id=name.replace(" ", "_"))
    mapped = ET.SubElement(skeletons, "skeleton", title=name.replace("_", " "), target=name.replace(" ", "_"))
    ET.SubElement(ET.SubElement(mapped, "identifier"), "root").text = identifier
    for _, root in roots:
        add_bones(standard, root, is_bone, False)
        add_bones(mapped, root, is_bone, True)

    # GPUSkinnedModelRenderer.cpp ENSUREs bones + 1 (model root) <= 192.
    bone_count = len(list(standard.iter("bone")))
    if bone_count + 1 > 192:
        raise ValueError("too many bones %i/191%s" % (bone_count, "" if weighted_only else ", try --weighted-only"))
    return name, skeletons


def generate_skeletons(input_dir=INPUT_DIRECTORY, output_dir=OUTPUT_DIRECTORY, weighted_only=False):
    """Generate a skeleton file for every .dae file in input_dir. Returns the number of failures."""
    failures = 0
    for file in sorted(os.listdir(input_dir)):
        if not file.lower().endswith(".dae"):
            continue
        try:
            name, skeletons = build_skeleton(os.path.join(input_dir, file), weighted_only)
        except (ET.ParseError, ValueError) as error:
            print("Skipping " + file + ": " + str(error), file=sys.stderr)
            failures += 1
            continue
        ET.indent(skeletons)
        output_path = os.path.join(output_dir, name + ".xml")
        ET.ElementTree(skeletons).write(output_path, encoding="utf-8", xml_declaration=True)
        print("Done generating file: " + output_path)
    return failures


# Kept for callers using the old name.
generate_skeletons_blender = generate_skeletons


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--input", default=INPUT_DIRECTORY, help="folder with .dae files")
    parser.add_argument("--output", default=OUTPUT_DIRECTORY, help="folder for the skeleton .xml files")
    parser.add_argument(
        "--weighted-only",
        action="store_true",
        help="only export joints that deform the mesh (and their parents); "
        "the skeleton then depends on the mesh, use the same file for model and animations",
    )
    args = parser.parse_args()
    sys.exit(1 if generate_skeletons(args.input, args.output, args.weighted_only) else 0)
