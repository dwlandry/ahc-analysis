# Architecture Patterns

**Domain:** XML-to-HTML5 graphics converter (AHC to HTML5/SVG)
**Researched:** 2026-02-04
**Confidence:** HIGH (based on well-established compiler/transformation patterns)

## Recommended Architecture

The AHC-to-HTML5 converter should follow a **multi-stage transformation pipeline** architecture, similar to compiler design. This separates concerns cleanly and makes each stage independently testable and replaceable.

```
[AHC Files] --> [Parser] --> [Internal AST] --> [Resolver] --> [Enriched AST] --> [Renderers] --> [HTML/SVG Output]
                                    |                               |
                              [Element Registry]           [Style Resolver]
                                    |                               |
                              [SQLite DB] <--------------------+
```

### Why Pipeline Architecture?

1. **Separation of concerns**: Parsing, resolution, and rendering are distinct problems
2. **Testability**: Each stage can be tested in isolation
3. **Extensibility**: New element types or output formats require changes in one place
4. **Debugging**: Issues can be traced to specific pipeline stages
5. **Industry standard**: Follows compiler architecture patterns (parsing -> semantic analysis -> code generation)

## Component Boundaries

| Component | Responsibility | Communicates With |
|-----------|---------------|-------------------|
| **AHC Parser** | Parse XML files into raw internal representation | File system, returns AST nodes |
| **Element Registry** | Map element type names to handler classes | Parser (for instantiation), Renderers (for dispatch) |
| **Dependency Resolver** | Resolve Gem references, GL.Library.* styles | SQLite database, AST nodes |
| **Style Resolver** | Convert GL.Library.* references to concrete values | SQLite database, default style definitions |
| **AST/IR Model** | Data classes representing parsed elements | All components (shared data model) |
| **Coordinate Transformer** | Convert EMU to pixels, handle positioning | Renderer, AST nodes |
| **SVG Renderers** | Convert AST nodes to SVG elements | Element Registry, Style Resolver, Output Generator |
| **Navigation Processor** | Extract OpenDisplayByName links, generate href mappings | AST nodes, Output Generator |
| **Output Generator** | Assemble final HTML5 document | All renderers, coordinate transformer |
| **Manifest Generator** | Track unresolved dependencies, missing Gems | Dependency Resolver, Output Generator |

## Data Flow

### Stage 1: Parsing (AHC XML to Internal AST)

```
Input: AHC XML file (Display, GemClass, ContextualDisplay, etc.)
Process:
  1. Load XML with lxml.etree
  2. Identify root element type (Display, GemClass, etc.)
  3. Walk ContainedElements recursively
  4. Create AST node for each element using Element Registry
  5. Preserve parent-child relationships (Groups contain children)
Output: Tree of AST nodes with raw property values
```

**Key design decision**: Use lxml over stdlib ElementTree for XPath support and performance.

### Stage 2: Dependency Resolution (Gems and Styles)

```
Input: AST with unresolved references
Process:
  1. Walk AST to find Gem elements
  2. For each Gem, lookup Definition in SQLite database
  3. Decompress (zstd) and parse referenced GemClass
  4. Recursively resolve nested Gems
  5. Build dependency graph to detect cycles
  6. Track unresolved references for manifest
Output: Enriched AST with resolved Gem definitions inline
```

**Critical path**: Gem resolution is the most complex part. Must handle:
- 4847 files in SQLite database
- Recursive resolution (Gems containing Gems)
- Cycle detection
- Graceful handling of missing definitions

### Stage 3: Style Resolution

```
Input: AST with GL.Library.* references
Process:
  1. Walk AST to find Reference elements
  2. Lookup StandardValue (SharedValue) in database
  3. Extract concrete values (colors, fonts, line thickness)
  4. Apply defaults for unresolved styles
Output: AST with concrete style values
```

**Style reference examples from samples**:
- `GL.Library.S_VesselColor` -> color hex
- `GL.Library.S_EquipmentLineColor` -> color hex
- `GL.Library.S_LightLine` -> line thickness in EMU
- `GL.Library.S_StrongTextFont` -> font specification

### Stage 4: Rendering (AST to SVG)

```
Input: Fully resolved AST
Process:
  1. Create SVG document with display dimensions
  2. Walk AST in z-order (order in ContainedElements)
  3. Dispatch each element to appropriate renderer
  4. Convert EMU coordinates to pixels
  5. Generate SVG elements with styles
Output: SVG element tree
```

**Coordinate conversion**: 914400 EMU = 1 inch, roughly 96 pixels at standard DPI
- Conversion factor: `pixels = EMU / 9525` (for 96 DPI)

### Stage 5: Output Generation (SVG to HTML5)

```
Input: SVG tree, navigation links, metadata
Process:
  1. Wrap SVG in HTML5 document structure
  2. Embed CSS for industrial theme
  3. Add JavaScript for navigation (if needed)
  4. Generate self-contained file (inline styles/scripts)
Output: Single HTML5 file
```

## Patterns to Follow

### Pattern 1: Element Registry with Visitor Pattern

**What:** Use a registry to map element type names to handler classes, combined with Visitor pattern for traversal operations.

**When:** Any time you need to dispatch based on element type (parsing, rendering, validation).

**Rationale:** From research, the Visitor pattern is the standard approach for compilers traversing ASTs and performing operations like rendering. The registry pattern separates lookup logic from routing logic.

**Example:**

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Type

# Registry pattern for element handlers
class ElementRegistry:
    _handlers: Dict[str, Type['ElementHandler']] = {}

    @classmethod
    def register(cls, element_type: str):
        def decorator(handler_class):
            cls._handlers[element_type] = handler_class
            return handler_class
        return decorator

    @classmethod
    def get_handler(cls, element_type: str) -> Type['ElementHandler']:
        return cls._handlers.get(element_type, UnknownElementHandler)

# Base AST node
@dataclass
class ASTNode:
    name: str
    x: int  # EMU
    y: int  # EMU
    width: int  # EMU
    height: int  # EMU
    children: list = None

    def accept(self, visitor: 'Visitor'):
        """Visitor pattern accept method"""
        return visitor.visit(self)

# Visitor base class
class Visitor(ABC):
    @abstractmethod
    def visit(self, node: ASTNode):
        pass

# Concrete visitor for SVG rendering
class SVGRenderVisitor(Visitor):
    def __init__(self, coord_transformer):
        self.coord_transformer = coord_transformer
        self.elements = []

    def visit(self, node: ASTNode):
        handler = ElementRegistry.get_handler(type(node).__name__)
        svg_element = handler.render(node, self.coord_transformer)
        self.elements.append(svg_element)

        if node.children:
            for child in node.children:
                child.accept(self)

        return self.elements

# Element handler registration
@ElementRegistry.register('Rectangle')
class RectangleHandler:
    @staticmethod
    def render(node, transformer):
        x, y = transformer.to_pixels(node.x, node.y)
        w, h = transformer.to_pixels(node.width, node.height)
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" />'
```

### Pattern 2: Lazy Resolution with Caching

**What:** Resolve Gem definitions on-demand and cache results.

**When:** Processing Gem elements that reference definitions in the database.

**Rationale:** With 4847 files and recursive dependencies, eager loading everything would be slow. Lazy loading with caching balances memory and performance.

**Example:**

```python
from functools import lru_cache
import zstandard
import sqlite3

class GemResolver:
    def __init__(self, db_path: str):
        self.conn = sqlite3.connect(db_path)
        self.decompressor = zstandard.ZstdDecompressor()
        self._resolution_stack = []  # For cycle detection

    @lru_cache(maxsize=1024)
    def resolve(self, definition_path: str) -> 'GemClass':
        """Resolve a Gem definition by path, with caching."""
        if definition_path in self._resolution_stack:
            raise CircularDependencyError(self._resolution_stack)

        self._resolution_stack.append(definition_path)
        try:
            raw_data = self._fetch_from_db(definition_path)
            xml_data = self.decompressor.decompress(raw_data)
            gem_class = self._parse_gem_class(xml_data)

            # Recursively resolve nested Gems
            for nested_gem in gem_class.get_gem_references():
                nested_gem.resolved = self.resolve(nested_gem.definition)

            return gem_class
        finally:
            self._resolution_stack.pop()
```

### Pattern 3: Coordinate Transformer as Service

**What:** Centralize coordinate transformation logic in a single service.

**When:** Converting EMU coordinates to pixels across all renderers.

**Rationale:** EMU-to-pixel conversion needs to be consistent. A central transformer ensures uniform results and makes it easy to adjust DPI or add transformations (scaling, offset).

**Example:**

```python
@dataclass
class CoordinateTransformer:
    dpi: int = 96
    emu_per_inch: int = 914400
    scale: float = 1.0
    offset_x: int = 0
    offset_y: int = 0

    @property
    def emu_per_pixel(self) -> float:
        return self.emu_per_inch / self.dpi

    def to_pixels(self, emu_x: int, emu_y: int = None) -> tuple:
        """Convert EMU coordinates to pixels."""
        px = (emu_x / self.emu_per_pixel) * self.scale + self.offset_x
        if emu_y is not None:
            py = (emu_y / self.emu_per_pixel) * self.scale + self.offset_y
            return (px, py)
        return px

    def transform_for_group(self, group_x: int, group_y: int) -> 'CoordinateTransformer':
        """Create child transformer for nested group."""
        return CoordinateTransformer(
            dpi=self.dpi,
            scale=self.scale,
            offset_x=self.offset_x + self.to_pixels(group_x),
            offset_y=self.offset_y + self.to_pixels(group_y)
        )
```

### Pattern 4: Graceful Degradation with Placeholders

**What:** When a Gem definition cannot be resolved, render a placeholder with visual indication.

**When:** Database missing definition, circular dependency detected, or parse error.

**Rationale:** Production data will have missing references. The tool should render what it can and clearly indicate problems rather than failing entirely.

**Example:**

```python
class PlaceholderRenderer:
    @staticmethod
    def render(gem_name: str, width: int, height: int, reason: str) -> str:
        return f'''
        <g class="unresolved-gem" data-gem="{gem_name}" data-reason="{reason}">
            <rect width="{width}" height="{height}"
                  fill="#ff000020" stroke="#ff0000" stroke-dasharray="5,5"/>
            <text x="{width/2}" y="{height/2}" text-anchor="middle"
                  fill="#ff0000" font-size="10">
                [{gem_name}]
            </text>
        </g>
        '''
```

## Anti-Patterns to Avoid

### Anti-Pattern 1: Monolithic Parser

**What:** Single massive function that parses XML, resolves dependencies, and generates output.

**Why bad:**
- Impossible to test individual stages
- Changes ripple through entire codebase
- Cannot add new output formats without rewriting
- Debugging becomes archaeology

**Instead:** Follow the pipeline architecture with clear stage boundaries.

### Anti-Pattern 2: Type-Based Conditionals Everywhere

**What:** Giant if/elif chains checking element types throughout the code.

**Why bad:**
- Adding new element type requires changes in multiple places
- Easy to miss a branch
- Violates Open/Closed principle

**Instead:** Use Element Registry + Visitor pattern. New elements require only adding a handler class.

### Anti-Pattern 3: Inline Database Access

**What:** Scattered SQLite queries throughout parsing and rendering code.

**Why bad:**
- Database schema changes break everything
- Cannot mock for testing
- Connection management becomes chaotic

**Instead:** Encapsulate all database access in Resolver classes with clean interfaces.

### Anti-Pattern 4: Hardcoded Style Values

**What:** Embedding color values, font names, and sizes directly in renderers.

**Why bad:**
- Cannot support different themes
- GL.Library.* references require special handling everywhere
- Changing the industrial theme requires editing every renderer

**Instead:** Style Resolver provides a uniform interface. Renderers only see concrete values.

### Anti-Pattern 5: String Concatenation for SVG

**What:** Building SVG output with string concatenation and f-strings.

**Why bad:**
- XML escaping bugs
- Malformed output hard to debug
- No structural validation

**Instead:** Use svgwrite library or lxml.etree to build SVG as a proper tree structure.

## Scalability Considerations

| Concern | Small (10 displays) | Medium (100 displays) | Large (1000+ displays) |
|---------|--------------------|-----------------------|------------------------|
| **Memory** | Load all in memory | Lazy Gem resolution, LRU cache | Streaming parsing, bounded cache |
| **Database** | Single connection | Connection pooling | Index optimization, batch queries |
| **Output** | Single HTML per display | Batch processing | Parallel processing per display |
| **Gem Cache** | Unlimited | 1024-entry LRU | External cache (Redis) |

For this project (4847 files, ~1000 displays), the **Medium** approach is appropriate:
- Lazy Gem resolution with LRU caching
- Single database connection (SQLite handles this well)
- Batch processing displays sequentially
- Monitor memory usage, adjust cache size if needed

## Build Order (Dependencies)

Based on component dependencies, suggested implementation order:

```
Phase 1: Foundation
  1. AST/IR Model (data classes) - No dependencies
  2. Coordinate Transformer - No dependencies
  3. Element Registry - Depends on AST Model

Phase 2: Parsing
  4. AHC Parser (basic elements) - Depends on Element Registry, AST Model
  5. Style Resolver (with defaults) - Depends on AST Model

Phase 3: Resolution
  6. Database Access Layer - No dependencies
  7. Gem Resolver - Depends on Database, Parser
  8. Style Resolver (database lookup) - Depends on Database

Phase 4: Rendering
  9. Basic Shape Renderers - Depends on Registry, Transformer
  10. Text Renderer - Depends on Registry, Style Resolver
  11. Freeform/Path Renderer - Depends on Registry

Phase 5: Integration
  12. Navigation Processor - Depends on Parser
  13. Output Generator - Depends on all Renderers
  14. Manifest Generator - Depends on Resolver
```

## Sources

**Confidence: HIGH** - Based on well-established software patterns

Architecture patterns:
- [Visitor Pattern - Wikipedia](https://en.wikipedia.org/wiki/Visitor_pattern) - Standard pattern for AST traversal
- [Python Registry Pattern](https://dev.to/dentedlogic/stop-writing-giant-if-else-chains-master-the-python-registry-pattern-ldm) - Element dispatch approach
- [Python AST Module](https://docs.python.org/3/library/ast.html) - Visitor/NodeTransformer patterns

XML processing:
- [lxml Tutorial](https://lxml.de/tutorial.html) - Parser best practices
- [lxml Performance](https://lxml.de/performance.html) - Why lxml over stdlib
- [Python XML Wiki](https://wiki.python.org/moin/PythonXml) - XML library comparison

SVG generation:
- [svgwrite Documentation](https://svgwrite.readthedocs.io/) - Python SVG generation library
- Note: svgwrite is unmaintained but stable; alternative is direct lxml element building

Pipeline architecture:
- Based on compiler design principles (parsing -> semantic analysis -> code generation)
- Verified pattern used by TypeDoc, Docling, and other document transformation tools
