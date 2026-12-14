bl_info = {
    "author": "Diogo Valadares(DX2 aka MiauArts)",
    "name": "Node Compactor",
    "blender": (5, 30, 0),
    "category": "Node",
}

import bpy
import blf
from bpy.props import BoolProperty, FloatProperty, IntProperty, PointerProperty
from bpy.types import PropertyGroup

from mathutils import Color

RAD_TO_DEG = 57.29577951308232

def register():  
    bpy.utils.register_class(MyToolProperties)  
    bpy.types.WindowManager.my_tool_props = PointerProperty(type=MyToolProperties)
    bpy.utils.register_class(ShortLabelRename)
    bpy.utils.register_class(FitNodesWidth)
    bpy.utils.register_class(RenameAndFit)
    bpy.utils.register_class(NODE_PT_compactor)

def unregister():
    del bpy.types.WindowManager.my_tool_props    
    bpy.utils.unregister_class(MyToolProperties)
    bpy.utils.unregister_class(ShortLabelRename)
    bpy.utils.unregister_class(FitNodesWidth)
    bpy.utils.unregister_class(RenameAndFit)
    bpy.utils.unregister_class(NODE_PT_compactor)

class MyToolProperties(PropertyGroup):
    use_symbols: BoolProperty( # type: ignore
        name="Use Symbols",
        description="Use symbols when renaming the nodes for shorter names when possible. e.g.: 'Add' => '+'",
        default=True,
    )

    mnemonics: BoolProperty( # type: ignore
        name="Use Mnemonics",
        description="Instead of using ==,!=,>,^ as symbols when renaming comparisons, use mnemonics like eq,ne,gt,xor",
        default=False,
    )
    
    display_values: BoolProperty( # type: ignore
        name="Display Values",
        description="Display the value of disconected inputs in the node's label.",
        default=True,
    )

    boolean_as_numbers: BoolProperty( # type: ignore
        name="Display Boolean as Numbers",
        description="Display the value of booleans with 1's and 0's instead of True and False",
        default=True,
    )        
        
    float_precision: IntProperty( # type: ignore
        name="Float Precision",
        description="The precision on nodes with singular floating point numbers",
        default=6,
        min=1,
        max=100,
    )
    
    vector_precision: IntProperty( # type: ignore
        name="Vector Precision",
        description="The precision on nodes with vector floating point numbers",
        default=4,
        min=1,
        max=100,
    )
    
    rotation_precision: IntProperty( # type: ignore
        name="Rotation Precision",
        description="The precision on nodes with angles values",
        default=4,
        min=1,
        max=100,
    )
    
def set_label_width_on_node(node, min_width=0.0, padding=40):
    text = node.label if node.label else node.name
    font_id = 0
    blf.size(font_id, 11)
    text_width, _ = blf.dimensions(font_id, text)
    
    target_width = max(min_width, text_width + padding)
    
    if hasattr(node, "bl_width_max") and target_width > node.bl_width_max:
        node.bl_width_max = target_width
        
    node.width = target_width

def toggle_hide_unused_sockets(node, toggle = True):
    for socket in node.inputs:
        if not socket.is_linked:
            socket.hide = toggle
    for socket in node.outputs:
        if not socket.is_linked:
            socket.hide = toggle
            
def format_socket(socket, placeholder=""):
    if placeholder != "" and socket.is_linked:
        return placeholder

    props = bpy.data.window_managers["WinMan"].my_tool_props
    
    if socket.is_output:
        match socket.node.bl_idname:
            case 'FunctionNodeInputInt':
                return str(socket.node.integer)
            case 'FunctionNodeInputVector':
                coords = ", ".join(f"{v:.{props.float_precision}g}" for v in socket.node.vector)
                return f"({coords})"
            case 'ShaderNodeValue':
                return f"{socket.default_value:.{props.vector_precision}g}"
            case 'FunctionNodeInputRotation':
                val = [(v * RAD_TO_DEG) for v in socket.node.rotation_euler]
                coords = ", ".join(f"{v:.{props.rotation_precision}g}°" for v in val)
                return f"({coords})"

    val = socket.default_value

    if hasattr(val, "__len__"):
        coords = ", ".join(f"{v:.2g}" for v in val)
        return f"({coords})"

    if isinstance(val, bool):
        if(props.boolean_as_numbers): 
            return 1 if val else 0
        return val
    return f"{val:.6g}"

def get_math_expression(node):
    '''Core method that captures what the name does and creates a name for it based on that'''
    props = bpy.data.window_managers["WinMan"].my_tool_props;
    display_values = props.display_values
    a = b = c = scale = ""
    match node.bl_idname:        
        case 'ShaderNodeMath':
            if(display_values):
                a = format_socket(node.inputs[0], "a")
                b = format_socket(node.inputs[1], "b")
                c = format_socket(node.inputs[2], "c")

            match node.operation:
                case 'ADD':              return f"{a}+{b}"
                case 'SUBTRACT':         return f"{a}-{b}"
                case 'MULTIPLY':         return f"{a}*{b}"
                case 'DIVIDE':           return f"{a}/{b}"
                case 'MULTIPLY_ADD':     return f"{a}*{b}+{c}"
                case 'POWER':            return f"{a}{b.translate(str.maketrans("0123456789.-b", "⁰¹²³⁴⁵⁶⁷⁸⁹·⁻ᵇ"))}"
                case 'LOGARITHM':        return f"log({a}; {b})"
                case 'SQRT':             return f"√{a}"
                case 'INVERSE_SQRT':     return f"1/√({a})"
                case 'ABSOLUTE':         return f"|{a}|"
                case 'EXPONENT':         return f"exp({a})"
                case 'MINIMUM':          return f"min({a}; {b})"
                case 'MAXIMUM':          return f"max({a}; {b})"
                case 'LESS_THAN':        return f"{a}<{b}"
                case 'GREATER_THAN':     return f"{a}>{b}"
                case 'SIGN':             return f"sign({a})"
                case 'COMPARE':          return f"compare({a}; {b}; {c})"
                case 'SMOOTH_MIN':       return f"smin({a}; {b}; {c})"
                case 'SMOOTH_MAX':       return f"smax({a}; {b}; {c})"
                case 'ROUND':            return f"⌊{a}⌉"
                case 'FLOOR':            return f"⌊{a}⌋"
                case 'CEIL':             return f"⌈{a}⌉"
                case 'TRUNC':            return f"trunc({a})"
                case 'FRACT':            return f"fract({a})"
                case 'MODULO':           return f"{a}%{b}"
                case 'FLOORED_MODULO':   return f"⌊{a}%{b}⌋"
                case 'WRAP':             return f"wrap({a}; {b}; {c})"
                case 'SNAP':             return f"snap({a}; {b})"
                case 'PINGPONG':         return f"pingpong({a}; {b})"
                case 'SINE':             return f"sin({a})"
                case 'COSINE':           return f"cos({a})"
                case 'TANGENT':          return f"tan({a})"
                case 'ARCSINE':          return f"asin({a})"
                case 'ARCCOSINE':        return f"acos({a})"
                case 'ARCTANGENT':       return f"atan({a})"
                case 'ARCTAN2':          return f"atan2({a}; {b})"
                case 'SINH':             return f"sinh({a})"
                case 'COSH':             return f"cosh({a})"
                case 'TANH':             return f"tanh({a})"
                case 'RADIANS':          return f"radians({a})"
                case 'DEGREES':          return f"degrees({a})"
                case _:                  return f"{node.operation}({a}; {b}; {c})"         
        case 'FunctionNodeIntegerMath':
            if(display_values):
                a = format_socket(node.inputs[0], "a")
                b = format_socket(node.inputs[1], "b")
                c = format_socket(node.inputs[2], "c")

            match node.operation:
                case 'ADD':              return f"{a}+{b}"
                case 'SUBTRACT':         return f"{a}-{b}"
                case 'MULTIPLY':         return f"{a}*{b}"
                case 'DIVIDE':           return f"{a}/{b}"
                case 'MULTIPLY_ADD':     return f"{a}*{b}+{c}"
                case 'ABSOLUTE':         return f"|{a}|"
                case 'SIGN':             return f"sign({a})"
                case 'DIVIDE_ROUND':     return f"⌈{a}/{b}⌋"
                case 'DIVIDE_FLOOR':     return f"⌊{a}/{b}⌋"
                case 'DIVIDE_CEIL':      return f"⌈{a}/{b}⌉"
                case 'FLOORED_MODULO':   return f"⌊{a}%{b}⌋"
                case 'MODULO':           return f"{a}%{b}"
                case 'WRAP':             return f"wrap({a}; {b}; {c})"
                case 'SNAP':             return f"snap({a}; {b})"
                case 'PINGPONG':         return f"pingpong({a}; {b})"
                case 'MINIMUM':          return f"min({a}; {b})"
                case 'MAXIMUM':          return f"max({a}; {b})"
                case 'GCD':              return f"gcd({a}; {b})"
                case 'LCM':              return f"lcm({a}; {b})"
                case 'POWER':            return f"{a}{b.translate(str.maketrans("0123456789.-b", "⁰¹²³⁴⁵⁶⁷⁸⁹·⁻ᵇ"))}"
                case 'NEGATE':           return f"-{a}"
                case _:                  return f"{node.operation}({a}; {b})"
        case 'ShaderNodeVectorMath':
            if(display_values):
                a = format_socket(node.inputs[0], "a")
                b = format_socket(node.inputs[1], "b")
                c = format_socket(node.inputs[2], "c")
                scale = format_socket(node.inputs[3], "s")

            match node.operation:
                case 'ADD':              return f"{a}+{b}"
                case 'SUBTRACT':         return f"{a}-{b}"
                case 'MULTIPLY':         return f"{a}*{b}"
                case 'DIVIDE':           return f"{a}/{b}"
                case 'MULTIPLY_ADD':     return f"{a}*{b}+{c}"
                case 'CROSS_PRODUCT':    return f"{a}×{b}"
                case 'PROJECT':          return f"project({a}; {b})"
                case 'REFLECT':          return f"reflect({a}; {b})"
                case 'REFRACT':          return f"refract({a}; {b}; {scale})"
                case 'FACEFORWARD':      return f"facefwd({a}; {b}; {c})"
                case 'DOT_PRODUCT':      return f"{a}·{b}"
                case 'DISTANCE':         return f"dist({a}; {b})"
                case 'LENGTH':           return f"len({a})"
                case 'SCALE':            return f"{a}*{scale}"
                case 'NORMALIZE':        return f"norm({a})"
                case 'ABSOLUTE':         return f"|{a}|"
                case 'POWER':            return f"{a}{b.translate(str.maketrans("0123456789.-b", "⁰¹²³⁴⁵⁶⁷⁸⁹·⁻ᵇ"))}"
                case 'SIGN':             return f"sign({a})"
                case 'MINIMUM':          return f"min({a}; {b})"
                case 'MAXIMUM':          return f"max({a}; {b})"            
                case 'ROUND':            return f"⌊{a}⌉"
                case 'FLOOR':            return f"⌊{a}⌋"
                case 'CEIL':             return f"⌈{a}⌉"
                case 'FRACTION':         return f"fract({a})"
                case 'MODULO':           return f"{a}%{b}"
                case 'WRAP':             return f"wrap({a}; {b}; {c})"
                case 'SNAP':             return f"snap({a}; {b})"
                case 'SINE':             return f"sin({a})"
                case 'COSINE':           return f"cos({a})"
                case 'TANGENT':          return f"tan({a})"
                case _:                  return f"{node.operation}({a}; {b})"       
        case 'FunctionNodeBooleanMath':
            if(display_values):
                a = format_socket(node.inputs[0], "a")
                b = format_socket(node.inputs[1], "b") if len(node.inputs) > 1 else ""
            
            if(not props.mnemonics):
                match node.operation:
                    case 'NOT':              return f"¬{a}"
                    case 'AND':              return f"{a}∧{b}"
                    case 'OR':               return f"{a}∨{b}"
                    case 'XNOR':             return f"{a}={b}"
                    case 'XOR':              return f"{a}≠{b}"
                    case 'IMPLY':            return f"{a}→{b}"
                    case 'NAND':             return f"{a}⊼{b}"
                    case 'NOR':              return f"{a}⊽{b}"
                    case 'NIMPLY':           return f"{a}-{b}"
                    case _:                  return f"{node.operation}({a}; {b})"
            else:
                match node.operation:
                    case 'NOT':              return f"not {a}"
                    case 'AND':              return f"{a} and {b}"
                    case 'OR':               return f"{a} or {b}"
                    case 'XNOR':             return f"{a} xnor {b}"
                    case 'XOR':              return f"{a} xor {b}"
                    case 'IMPLY':            return f"{a} imp {b}"
                    case 'NAND':             return f"{a} nand {b}"
                    case 'NOR':              return f"{a} nor {b}"
                    case 'NIMPLY':           return f"{a} nimp {b}"
                    case _:                  return f"{node.operation}({a}; {b})"
        case 'FunctionNodeCompare':
            if display_values:                       
                a = format_socket(node.inputs[0], "a")
                b = format_socket(node.inputs[1], "b")
            if not props.mnemonics:
                match node.operation:
                    case 'EQUAL':            return f"{a} = {b}"
                    case 'NOT_EQUAL':        return f"{a} ≠ {b}"
                    case 'GREATER_THAN':     return f"{a} > {b}"
                    case 'GREATER_EQUAL':    return f"{a} ≥ {b}"
                    case 'LESS_THAN':        return f"{a} < {b}"
                    case 'LESS_EQUAL':       return f"{a} ≤ {b}"
                    case _:                  return f"{node.operation}({a}; {b})"          
            else:
                match node.operation:
                    case 'EQUAL':            return f"{a} eq {b}"
                    case 'NOT_EQUAL':        return f"{a} ne {b}"
                    case 'GREATER_THAN':     return f"{a} gt {b}"
                    case 'GREATER_EQUAL':    return f"{a} ge {b}"
                    case 'LESS_THAN':        return f"{a} lt {b}"
                    case 'LESS_EQUAL':       return f"{a} le {b}"
                    case _:                  return f"{node.operation}({a}; {b})"
                
        case 'ShaderNodeValue' | 'FunctionNodeInputInt'| \
             'FunctionNodeInputBool'|'FunctionNodeInputVector'| \
             'FunctionNodeInputRotation': 
            return format_socket(node.outputs[0])    
        case 'FunctionNodeInputColor':   return "Color" 
        case 'GeometryNodeInputObject':  return "Object" if node.object == None else node.object.name
    return None

def rename_nodes_in_area(area):
    node_tree = area.spaces.active.edit_tree
    for node in node_tree.nodes:
        expr = get_math_expression(node)
        if expr:
            print(f"{node.name}: {expr}")
            node.label = expr
            if expr == "Color":
                node.use_custom_color = True
                node.color = Color(node.value[:3]).from_scene_linear_to_srgb()

def set_label_width_on_all_nodes(area):
    node_tree = area.spaces.active.edit_tree
    for node in node_tree.nodes:
         set_label_width_on_node(node)
         
def toggle_hide_all_unused_sockets(area, toggle = True):
    node_tree = area.spaces.active.edit_tree
    for node in node_tree.nodes:
        node.hide = toggle   
        toggle_hide_unused_sockets(node, toggle)
    
class ShortLabelRename(bpy.types.Operator):
    """Renames all the nodes of the active Geometry nodes with a shorter name containing 
    its inputs values and the mathematical symbol"""
    bl_idname = "node.short_label_rename"
    bl_label = "Short Label Rename"
    bl_options = {'REGISTER','UNDO'}
    
    def execute(self, context):  
        rename_nodes_in_area(context.area)
        return {'FINISHED'}

class FitNodesWidth(bpy.types.Operator):
    """Resizes the width of all nodes to the width of the label"""
    bl_idname = "node.fit_nodes_width"
    bl_label = "Fit Nodes Width to Label"
    bl_options = {'REGISTER','UNDO'}
    
    def execute(self, context):  
        set_label_width_on_all_nodes(context.area)
        return {'FINISHED'}
    
class RenameAndFit(bpy.types.Operator):
    """Renames all the nodes of the active Geometry nodes with a shorter name containing 
    its inputs values and the mathematical symbol and resizes the width of all nodes 
    to the width of the label"""
    bl_idname = "node.rename_and_fit"
    bl_label = "Rename Nodes and Fit Width"
    bl_options = {'REGISTER','UNDO'}
    
    def execute(self, context):          
        rename_nodes_in_area(context.area)
        set_label_width_on_all_nodes(context.area)
        return {'FINISHED'}
    
class NODE_PT_compactor(bpy.types.Panel):
    bl_idname = "NODE_PT_compactor"
    
    bl_label = "Node Compactor"
    bl_category = "Compact"
    
    bl_space_type = "NODE_EDITOR"
    bl_region_type = "UI"
    

    def draw(self, context):
        layout = self.layout
        props = context.window_manager.my_tool_props

        box = layout.box()
        box.label(text="Label Formatting", icon='FONT_DATA')
        
        col = box.column(align=True)
        col.prop(props, "use_symbols", text="Use Symbols")
        col.prop(props, "mnemonics", text="Use Mnemonics")
        col.prop(props, "display_values", text="Show Values")
        
        sub = col.row()
        sub.enabled = props.display_values
        sub.prop(props, "boolean_as_numbers", text="Booleans as 0/1")

        box = layout.box()
        box.label(text="Decimal Precision", icon='PREFERENCES')
        
        row = box.row(align=True)
        row.prop(props, "float_precision", text="Float")
        row.prop(props, "vector_precision", text="Vector")
        row.prop(props, "rotation_precision", text="Angles")

        layout.separator(factor=0.5)

        col = layout.column(align=True)
        
        row = col.row(align=True)
        row.operator(ShortLabelRename.bl_idname, text="Rename", icon='SORTALPHA')
        row.operator(FitNodesWidth.bl_idname, text="Fit Width", icon='ARROW_LEFTRIGHT')
        
        row = col.row(align=True)
        row.scale_y = 1.4  # Makes the main button slightly taller and easier to click
        row.operator(RenameAndFit.bl_idname, text="Rename & Fit", icon='CHECKMARK')
    
if __name__ == "__main__":
    register()