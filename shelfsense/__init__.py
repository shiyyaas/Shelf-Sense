"""ShelfSense research prototype.

Modules are deliberately independent: `data` (manifests, planograms, splits,
conversion), `infer` (detector adapters), `analysis` (counting, slot states),
`evaluation` (metrics). `pipeline` wires them together for a single observation.
"""

__version__ = "0.1.0"
