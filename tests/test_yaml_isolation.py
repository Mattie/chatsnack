"""Chat string styles belong to transcripts, even when writers share a process."""

import os
import subprocess
import sys
import textwrap

from chatsnack.yamlformat import YAML as ChatYAML


def test_chat_dump_leaves_other_yaml_writers_alone():
    """Start clean so an earlier chat save cannot contaminate the baseline."""
    script = textwrap.dedent(r"""
        from io import StringIO

        from ruamel.yaml import YAML
        from chatsnack import Sampler
        from chatsnack.yamlformat import YAML as ChatYAML

        value = "source-span:example:s0002"

        def render(writer):
            # Exercise two strings that chat transcripts format as literal blocks.
            stream = StringIO()
            writer.dump({"evidence": value, "memo": "a # note"}, stream)
            return stream.getvalue()

        existing = YAML()
        baseline = render(existing)
        handler = existing.representer.yaml_representers[str]
        expected_asset = f"data: {value}\n"
        assert Sampler(data=value).yaml == expected_asset

        chat = {
            "messages": [{"user": value}, {"assistant": None}],
            "params": {"temperature": 0.5, "stream": True},
        }
        expected_chat = (
            f"messages:\n  - user: |-\n      {value}\n  - assistant:\n"
            "params:\n  temperature: 0.5\n  stream: true\n"
        )
        assert ChatYAML.dumps(chat) == expected_chat
        assert render(existing) == baseline, "existing writer changed"
        assert render(YAML()) == baseline, "new writer changed"
        assert YAML().representer.yaml_representers[str] is handler
        assert Sampler(data=value).yaml == expected_asset
        assert ChatYAML.dumps(chat) == expected_chat
    """)
    # The child runs plain Python, so optimization would strip its assertions.
    env = dict(os.environ, PYTHONOPTIMIZE="0")
    result = subprocess.run([sys.executable, "-c", script], env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_transcript_styles_survive_import_and_export():
    """Preserve quoted assets, explicit nulls and literal tool results byte for byte."""
    asset = "sha256:" + "a" * 64
    chat = {
        "messages": [
            {"user": asset},
            {"assistant": None},
            {"tool": {"tool_call_id": "call_123", "content": "result: ok"}},
        ]
    }
    transcript = (
        "messages:\n"
        f"  - user: '{asset}'\n"
        "  - assistant:\n"
        "  - tool:\n"
        "      tool_call_id: call_123\n"
        "      content: |-\n"
        "        result: ok\n"
    )
    assert ChatYAML.dumps(chat) == transcript
    assert ChatYAML.dumps(ChatYAML.loads(transcript)) == transcript
