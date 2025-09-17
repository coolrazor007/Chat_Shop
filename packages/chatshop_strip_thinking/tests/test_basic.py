import json
import chatshop.strip_thinking as st

def test_import_and_api():
    import chatshop.strip_thinking as st
    assert st.__version__ == "0.1.0"
    assert callable(st.strip_thinking)
    assert hasattr(st, "ThinkingParser")

def test_strip_removes_think_tags():
    import chatshop.strip_thinking as st
    src = "Visible <think>secret</think> text"
    out = st.strip_thinking(src)
    # tags and hidden content should be gone, visible content preserved
    assert "<think" not in out and "</think>" not in out
    assert "Visible" in out and "text" in out
    assert "secret" not in out


def test_strip_multiple_and_nested():
    import chatshop.strip_thinking as st
    src = "A <think>one</think> B <think>two<think>nested</think></think> C"
    out = st.strip_thinking(src)
    # no think-tags or inner contents should remain
    assert "<think" not in out
    for hidden in ("one", "two", "nested"):
        assert hidden not in out
    for visible in ("A", "B", "C"):
        assert visible in out


def test_strip_preserves_punctuation_and_spacing():
    import chatshop.strip_thinking as st
    src = "Start.<think>hidden</think> End!"
    out = st.strip_thinking(src)
    # Ensure visible punctuation/text preserved and we don't create double spaces
    assert "Start." in out and "End!" in out
    assert "  " not in out    

def test_streaming_parser_collects_content_and_thinking():
    parser = st.ThinkingParser()
    chunks = [
        "Visible <think>sec",
        "ret</think> and <think>hid",
        "den</think> done"
    ]

    parsed = []
    for c in chunks:
        parsed.extend(list(parser.parse_stream_chunk(c)))
    parsed.extend(list(parser.process_final_buffer()))

    # Ensure parsed items are JSON strings and include both types
    types = [json.loads(p).get("type") for p in parsed]
    assert "content" in types
    assert "thinking" in types

    content = st.extract_content_from_parsed_stream(parsed)
    assert "secret" not in content
    assert "hidden" not in content
    assert "Visible" in content and "done" in content


def test_streaming_handles_incomplete_thought_as_thinking():
    parser = st.ThinkingParser()
    # stream ends while inside a <think>
    parsed = []
    parsed.extend(list(parser.parse_stream_chunk("Hello <think>partial")))
    parsed.extend(list(parser.process_final_buffer()))

    # the incomplete piece should be classified as thinking (not returned as content)
    assert any(json.loads(p).get("type") == "thinking" for p in parsed)
    content = st.extract_content_from_parsed_stream(parsed)
    assert "partial" not in content