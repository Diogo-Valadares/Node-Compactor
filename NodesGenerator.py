#This file was created purely to test the addon, it should not be included in the final build.

import bpy
import random
from itertools import product

# =====================================================
# Settings
# =====================================================

random.seed(42)

COL_SPACING = 260
ROW_SPACING = 140
GRID_PADDING_X = 2400

START_X = 0
START_Y = 0

# =====================================================
# Geometry Nodes tree
# =====================================================

obj = bpy.context.active_object

if obj is None:
    raise RuntimeError("No active object")

modifier = next(
    (m for m in obj.modifiers if m.type == "NODES"),
    None
)

if modifier is None:
    raise RuntimeError("No Geometry Nodes modifier found")

tree = modifier.node_group

# =====================================================
# Clear tree
# =====================================================

tree.nodes.clear()

# =====================================================
# Helpers
# =====================================================

def set_random_default(socket):
    try:
        value = socket.default_value
    except:
        return

    try:
        if isinstance(value, bool):
            socket.default_value = random.choice((True, False))

        elif isinstance(value, int):
            socket.default_value = random.randint(-20, 20)

        elif isinstance(value, float):
            socket.default_value = random.uniform(-10.0, 10.0)

        elif hasattr(value, "__len__"):

            if len(value) == 3:
                socket.default_value = (
                    random.uniform(-10, 10),
                    random.uniform(-10, 10),
                    random.uniform(-10, 10),
                )

            elif len(value) == 4:
                socket.default_value = (
                    random.random(),
                    random.random(),
                    random.random(),
                    random.random(),
                )
    except:
        pass


def get_all_operations(node_type):

    temp = tree.nodes.new(node_type)

    try:
        ops = [
            item.identifier
            for item in temp.bl_rna.properties["operation"].enum_items
        ]
    finally:
        tree.nodes.remove(temp)

    return ops


def get_socket_patterns(max_inputs):
    """
    Generates:
    [False, False]
    [True, False]
    [False, True]
    [True, True]

    or, for 3 inputs:

    [False,False,False]
    [True ,False,False]
    ...
    [True ,True ,True]
    """

    return list(product([False, True], repeat=max_inputs))


def compatible_output(node, input_socket):

    for output in node.outputs:
        try:
            if output.type == input_socket.type:
                return output
        except:
            pass

    return None


def build_grid(node_type, grid_x):

    operations = get_all_operations(node_type)

    # Determine maximum input count needed
    max_inputs = 0

    probe = tree.nodes.new(node_type)

    try:
        for op in operations:

            try:
                probe.operation = op
            except:
                continue

            max_inputs = max(max_inputs, len(probe.inputs))
    finally:
        tree.nodes.remove(probe)

    patterns = get_socket_patterns(min(max_inputs, 3))

    # -------------------------------------------------

    for row, operation in enumerate(operations):

        y = START_Y - row * ROW_SPACING

        row_nodes = []

        # Create all variants for this operation
        for col, pattern in enumerate(patterns):

            x = grid_x + col * COL_SPACING

            node = tree.nodes.new(node_type)

            try:
                node.operation = operation
            except:
                tree.nodes.remove(node)
                continue

            node.location = (x, y)

            for inp in node.inputs:
                set_random_default(inp)

            row_nodes.append((node, pattern))

        # Create links from the node to the left
        for col in range(1, len(row_nodes)):

            node, pattern = row_nodes[col]
            prev_node, _ = row_nodes[col - 1]

            input_count = min(len(node.inputs), len(pattern))

            for input_index in range(input_count):

                if not pattern[input_index]:
                    continue

                inp = node.inputs[input_index]

                out = compatible_output(prev_node, inp)

                if out is None:
                    continue

                try:
                    tree.links.new(out, inp)
                except:
                    pass


# =====================================================
# Build all grids
# =====================================================

x = START_X

# Shader Math
build_grid(
    "ShaderNodeMath",
    x
)

x += GRID_PADDING_X

# Vector Math
build_grid(
    "ShaderNodeVectorMath",
    x
)

x += GRID_PADDING_X

# Integer Math
build_grid(
    "FunctionNodeIntegerMath",
    x
)

x += GRID_PADDING_X

# Boolean Math
build_grid(
    "FunctionNodeBooleanMath",
    x
)

x += GRID_PADDING_X

# comparison
build_grid(
    "FunctionNodeCompare",
    x
)

print("Generated complete math test layout.")