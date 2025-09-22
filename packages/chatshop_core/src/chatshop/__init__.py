from pkgutil import extend_path

# Make "chatshop" a namespace package so multiple distributions (chatshop_core, chatshop_config, etc.)
# can contribute subpackages under the same top-level name.
__path__ = extend_path(__path__, __name__)

__all__ = ["core"]
__version__ = "0.1.0"