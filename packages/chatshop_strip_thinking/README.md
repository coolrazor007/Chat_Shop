# chatshop_strip_thinking

`chatshop_strip_thinking` is a Python package designed to provide utilities for processing and analyzing text by removing unnecessary or redundant "thinking" phrases. This can be useful for cleaning up writing, improving clarity, or preparing text for further natural language processing.

## Features

- Strip common "thinking" phrases from text
- Customizable list of phrases to remove
- Simple API for integration into larger projects

## Installation

```bash
pip install chatshop_strip_thinking
```

## Usage

```python
from chatshop_strip_thinking import strip_thinking

text = "I think that this is a good idea."
cleaned = strip_thinking(text)
print(cleaned)  # Output: "this is a good idea."
```

## Configuration

You can provide your own list of phrases to strip:

```python
custom_phrases = ["I believe", "in my opinion"]
cleaned = strip_thinking(text, phrases=custom_phrases)
```

## Logging and Debugging

This package uses Python's `logging` and will emit informative messages when logging is enabled in your application.

What it logs:
- INFO: the original text passed to [python.strip_thinking()](writing_python_packages/packages/chatshop_strip_thinking/src/chatshop/strip_thinking/strip.py:10) and the final stripped output.
- DEBUG: same as INFO (reserved for any future deeper traces).

How to enable logs in your application:
```python
import logging
logging.basicConfig(level=logging.INFO)   # or logging.DEBUG
```

When used via the example CLI [writing_python_packages/chat.py](writing_python_packages/chat.py:1):
- Use `-v`/`--verbose` to enable INFO logs.
- Use `-d`/`--debug` for DEBUG logs.
- Logs go to stderr; the final answer prints to stdout.

## License

MIT License

## Contributing

Contributions are welcome! Please open issues or submit pull requests.

## Author

ACME Corp.