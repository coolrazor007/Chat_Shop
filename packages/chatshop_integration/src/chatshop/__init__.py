from pkgutil import extend_path

# Namespace package to allow multiple distributions to share the "chatshop" top-level.
__path__ = extend_path(__path__, __name__)

__all__ = ["integration"]