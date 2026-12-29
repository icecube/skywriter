"""Check the two output modes with synthetic event frames."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from skywriter import i3_to_json as converter


def event(sub_id: int) -> dict:
    """Provide the fields consumed by the JSON writer."""
    return {
        "I3EventHeader": SimpleNamespace(
            run_id=1,
            event_id=2,
            sub_event_id=sub_id,
            start_time=SimpleNamespace(mod_julian_day_double=60000),
        ),
        converter.filter_globals.alert_candidate_full_message: SimpleNamespace(
            value=json.dumps({"unique_id": "test", "frames": [], "part": sub_id})
        ),
    }


class JsonOutputTest(TestCase):
    """File and in-memory results must contain the same events."""

    def test_output_modes(self) -> None:
        """The memory option retains order, writes no files and skips frame data."""
        with (
            patch.object(converter, "i3live_json_to_frame_packet"),
            patch.object(
                converter,
                "frame_packet_to_i3live_json",
                return_value='{"converted": true, "frames": [1]}',
            ),
            TemporaryDirectory() as directory,
        ):
            folder = Path(directory)
            names: list[str] = []
            messages: list[str] = []
            for index in (2, 1):
                frame = event(index)
                converter.write_json(frame, {}, [], folder, names)
                with patch("builtins.open", side_effect=AssertionError("file opened")):
                    converter.write_json(frame, {}, [], None, messages)

            self.assertEqual(names, ["test.sub002.json", "test.sub001.json"])
            self.assertEqual(messages, [(folder / name).read_text() for name in names])
            self.assertEqual(
                [json.loads(message) for message in messages],
                [
                    {"unique_id": "test", "part": index, "converted": True}
                    for index in (2, 1)
                ],
            )
